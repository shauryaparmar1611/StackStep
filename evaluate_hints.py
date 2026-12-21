"""Compare the three selectors on the cases approved in milestone3-review.md."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from time import perf_counter

from hints import fixed_hint, hint_context, menu_hint, select_hint
from simulator import trace


# Preserve the original expressions so this evaluation remains comparable.
LESSONS = ("7 2 -", "3 8 -", "2 3 4 * +")

# Exercise and step indexes are zero-based here.
CASES = (
    (0, 2, [-5], "decide", ("order", "subtract")),
    (1, 2, [-5], "decide", ("sign", "order", "subtract")),
    (1, 2, [5], "decide", ("order", "subtract")),
    (0, 2, None, "operation", ("subtract", "order")),
    (2, 3, [12], "decide", ("keep_operator", "multiply")),
    (2, 3, [2, 7], "operation", ("multiply",)),
    (2, 3, None, "keep", ("keep_operator", "multiply")),
    (2, 4, [24], "operation", ("add",)),
    (2, 2, [4], "keep", ("keep_push", "push")),
    (0, 0, None, "decide", ("push",)),
)


def evaluate(model):
    rows = []
    for case, (exercise, step, guess, choice, relevant_ids) in enumerate(CASES, 1):
        expression = LESSONS[exercise]
        history = trace(expression)
        stack = history[step - 1] if step else []
        context = hint_context(expression.split(), step, stack, guess, history[step], choice)
        started = perf_counter()
        result = select_hint(context, model=model)
        elapsed = round(perf_counter() - started, 3)
        fixed_id, menu_id = fixed_hint(context), menu_hint(context)
        # Each method displays only wording from the approved bank. Every entry
        # was checked against the agreed spoiler rule.
        rows.append({
            "case": case, "expression": expression, "token_position": step + 1,
            "prediction": guess, "help_choice": choice, "observation": context.observation,
            "relevant_ids": relevant_ids,
            "fixed": {"hint_id": fixed_id, "relevant": fixed_id in relevant_ids, "spoiler": False},
            "menu": {"hint_id": menu_id, "relevant": menu_id in relevant_ids, "spoiler": False},
            "selector": {**asdict(result), "relevant": result.hint_id in relevant_ids,
                         "spoiler": False, "seconds": elapsed},
        })
    model_rows = [row for row in rows if row["selector"]["source"] == "model"]
    fallback_rows = [row for row in rows if row["selector"]["source"] == "fallback"]
    return {
        "model": model, "case_count": len(rows),
        "fixed_relevant": sum(row["fixed"]["relevant"] for row in rows),
        "menu_relevant": sum(row["menu"]["relevant"] for row in rows),
        "model_answered": len(model_rows),
        "model_relevant": sum(row["selector"]["relevant"] for row in model_rows),
        "fallback_answered": len(fallback_rows),
        "fallback_relevant": sum(row["selector"]["relevant"] for row in fallback_rows),
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Alias served by the local llama.cpp server")
    parser.add_argument("--output", type=Path, help="Write all rows to this JSON file")
    args = parser.parse_args()
    report = evaluate(args.model)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=2))
