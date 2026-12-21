"""Check live hints and preset fallback through Flask on synthetic practice cases."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
from unittest.mock import patch

from activities import ACTIVITIES
from app import app
from hints import select_hint


@dataclass(frozen=True)
class Case:
    mode: str
    exercise: int | str
    prior: tuple[str | tuple[str, str], ...]
    wrong: str | tuple[str, str]
    correct: str | tuple[str, str]
    relevant: tuple[str, ...]


CASES = (
    Case("postfix", 0, ("7", "7 2"), "-5", "5", ("order", "subtract")),
    Case("postfix", "42 13 -", ("42", "42 13"), "-29", "29", ("order", "subtract")),
    Case("prefix", 0, ("2", "2 7"), "-5", "5", ("prefix_order", "prefix_subtract")),
    Case("prefix", "- 13 42", ("42", "42 13"), "29", "-29", ("prefix_order", "prefix_subtract")),
    Case("infix-to-postfix", 0, (("A", ""),), ("A +", ""), ("A", "+"),
         ("conversion_postfix_operator", "conversion_compare")),
    Case("infix-to-postfix", "X-Y-Z", (("X", ""), ("X", "-"), ("X Y", "-")),
         ("X Y", "- -"), ("X Y -", "-"),
         ("conversion_postfix_tie", "conversion_postfix_operator")),
    Case("infix-to-prefix", 0, (("C", ""), ("C", "*"), ("B C", "*")),
         ("B C", "* +"), ("* B C", "+"), ("conversion_prefix_operator",)),
    Case("infix-to-prefix", "First-Second-Third",
         (("Third", ""), ("Third", "-"), ("Second Third", "-")),
         ("- Second Third", "-"), ("Second Third", "- -"),
         ("conversion_prefix_tie", "conversion_prefix_operator")),
    Case("infix-to-postfix", "(-2+3)",
         (("", "("), ("-2", "("), ("-2", "( +"), ("-2 3", "( +")),
         ("-2 3 + (", ""), ("-2 3 +", ""),
         ("conversion_group_end", "conversion_parentheses")),
    Case("infix-to-prefix", "23+51", (("51", ""), ("51", "+"), ("23 51", "+")),
         ("23 51", "+"), ("+ 23 51", ""), ("conversion_finish", "conversion_finish_prompt")),
)

# Different expressions from the initial evaluation. These cases are absent
# from the checked examples, which describe situations without operands.
CHECK_CASES = (
    Case("postfix", "6 11 -", ("6", "6 11"), "5", "-5", ("order", "subtract")),
    Case("prefix", "- -9 -4", ("-4", "-4 -9"), "5", "-5", ("prefix_order", "prefix_subtract")),
    Case("postfix", "9 2 4 + *", ("9", "9 2", "9 2 4"), "6", "9 6", ("keep_operator", "add")),
    Case("infix-to-postfix", "base+scale-factor",
         (("base", ""), ("base", "+"), ("base scale", "+")),
         ("base scale", "+ -"), ("base scale +", "-"),
         ("conversion_postfix_tie", "conversion_postfix_operator")),
    Case("infix-to-prefix", "base+scale-factor",
         (("factor", ""), ("factor", "-"), ("scale factor", "-")),
         ("- scale factor", "+"), ("scale factor", "- +"),
         ("conversion_prefix_tie", "conversion_prefix_operator")),
    Case("infix-to-prefix", "left*right", (("right", ""), ("right", "*")),
         ("right left", "*"), ("left right", "*"),
         ("conversion_prepend_prompt", "conversion_prepend")),
    Case("infix-to-postfix", "North+South", (("North", ""), ("North", "+")),
         ("South North", "+"), ("North South", "+"),
         ("conversion_append_prompt", "conversion_append")),
)

def cursor_of(page):
    return re.search(r'name="cursor" value="([^"]+)"', page)[1]


def run_case(case, model):
    base = "" if case.mode == "postfix" else f"/{case.mode}"
    client = app.test_client()
    if isinstance(case.exercise, str):
        source = "custom"
        expression = case.exercise
        page = client.post(f"{base}/custom", data={"expression": expression},
                           follow_redirects=True).get_data(as_text=True)
    else:
        source = "predefined"
        expression = ACTIVITIES[case.mode].examples[case.exercise]
        page = client.post(f"{base}/example", data={"example": case.exercise},
                           follow_redirects=True).get_data(as_text=True)

    def submit(action, cursor, prediction):
        output, operators = prediction if isinstance(prediction, tuple) else (prediction, "")
        return client.post(f"{base}/{action}", data={
            "cursor": cursor, "prediction": output, "operators": operators,
        })

    for earlier in case.prior:
        response = submit("check", cursor_of(page), earlier)
        assert response.status_code == 303, case
        page = client.get(f"/{case.mode}").get_data(as_text=True)
    before = cursor_of(page)
    wrong_page = submit("check", before, case.wrong).get_data(as_text=True)
    assert "Try again" in wrong_page and cursor_of(wrong_page) == before, case

    def try_hint(model_name):
        def record(context, **kwargs):
            selected = select_hint(context, **kwargs)
            observed.append((context.observation, selected))
            return selected

        observed = []
        with patch.dict(app.config, {"HINT_MODEL": model_name}), patch("app.select_hint", side_effect=record):
            shown = submit("hint", before, case.wrong).get_data(as_text=True)
        observation, selected = observed[0]
        assert cursor_of(shown) == before and selected.text in shown, case
        label = "Selected by local AI" if selected.source == "model" else "Preset hint (fallback)"
        assert label in shown, case
        assert 'class="converted-expression"' not in shown and "You finished with" not in shown, case
        answer = case.correct[0] if isinstance(case.correct, tuple) else case.correct
        # Check the actual next values/output rather than generic directions such
        # as "move it to the right." All case answers here contain a value or name.
        disclosed = bool(re.search(rf"(?<![\w+-]){re.escape(answer)}(?!\w)", selected.text))
        return {**asdict(selected), "text": selected.text, "observation": observation,
                "relevant": selected.hint_id in case.relevant, "answer_in_hint": disclosed}

    live = try_hint(model)
    fallback = try_hint(None)
    assert submit("check", before, case.correct).status_code == 303, case
    return {"mode": case.mode, "exercise_source": source, "expression": expression,
            "prior": case.prior, "wrong": case.wrong, "correct": case.correct,
            "relevant_ids": case.relevant, "live": live, "fallback_disabled": fallback,
            "wrong_and_hints_preserved_progress": True, "correct_retry_advanced": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--include-check-cases", action="store_true",
                        help="Also run the separate seven-expression reliability check")
    args = parser.parse_args()
    cases = CASES + CHECK_CASES if args.include_check_cases else CASES
    rows = [run_case(case, args.model) for case in cases]
    live = [row["live"] for row in rows if row["live"]["source"] == "model"]
    summary = {
        "model": args.model, "cases": len(rows), "real_model_responses": len(live),
        "real_model_relevant": sum(result["relevant"] for result in live),
        "preset_relevant": sum(row["fallback_disabled"]["relevant"] for row in rows),
        "answers_exposed": sum(row[key]["answer_in_hint"] for row in rows
                               for key in ("live", "fallback_disabled")),
    }
    args.output.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(summary, indent=2))
