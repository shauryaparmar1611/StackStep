"""Compare three hint policies against the frozen reasoning cases."""

import argparse
import json
from pathlib import Path
import re
from time import perf_counter

from dataclasses import replace
from hints import hint_context, select_hint
from reasoning_cases import GROUPS
from reasoning_fresh_cases import FRESH_GROUPS
from simulator import trace


def keyword_hint(sentence, placement):
    """Fixed, ordered keyword baseline. Includes common terms for all three topics."""
    sentence = sentence.lower()
    if re.search(r"\b(sign|positive|negative|magnitude|arithmetic|calculate|gap|loss)\b|\+/-", sentence):
        return "subtract_calculation"
    if re.search(r"\b(which end|which tile|which way|oldest|newest|older|newer|bottom|comes out)\b", sentence):
        return "pop_top"
    return placement


def evaluate(model, groups=GROUPS):
    rows = []
    for split, prefix, expression, wrong, cases in groups:
        tokens = expression.split()
        history = trace(expression, prefix=prefix)
        context = hint_context(tokens, 0 if prefix else len(tokens) - 1, history[-2],
                               [wrong], history[-1], "decide", prefix=prefix, custom=True)
        placement = "prefix_order" if prefix else "order"
        labels = {"placement": placement, "pop": "pop_top", "calculation": "subtract_calculation"}
        for focus, sentence in cases:
            expected = labels[focus]
            keyword = keyword_hint(sentence, placement)
            start = perf_counter()
            model_hint = select_hint(replace(context, reasoning=sentence), model=model)
            elapsed = round((perf_counter() - start) * 1000)
            rows.append({
                "case": len(rows) + 1, "split": split, "expression": expression,
                "wrong_stack": [wrong], "reasoning": sentence,
                "goal": focus, "expected": expected,
                "preset": {"hint": context.fallback_id, "match": context.fallback_id == expected},
                "keywords": {"hint": keyword, "match": keyword == expected},
                "qwen": {"hint": model_hint.hint_id, "match": model_hint.hint_id == expected,
                         "source": model_hint.source, "reason": model_hint.reason,
                         "raw": model_hint.raw_response, "elapsed_ms": elapsed},
            })

    totals = {}
    for split in dict.fromkeys(row["split"] for row in rows):
        cases = [row for row in rows if row["split"] == split]
        totals[split] = {"cases": len(cases), **{
            method: sum(row[method]["match"] for row in cases)
            for method in ("preset", "keywords", "qwen")
        }, "qwen_fallbacks": sum(row["qwen"]["source"] != "model" for row in cases)}
    return {"model": model, "totals": totals, "cases": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--suite", choices=("original", "development", "fresh"), default="original")
    options = parser.parse_args()
    groups = {
        "original": GROUPS,
        "development": tuple(group for group in GROUPS if group[0] == "development"),
        "fresh": FRESH_GROUPS,
    }[options.suite]
    result = evaluate(options.model, groups)
    options.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=2))
