"""Run labeled, synthetic conversion notes against the live hint selector."""

import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path

from activities import ACTIVITIES
from hints import conversion_hint_context, select_hint


# Each group reuses the same wrong prediction for both learner notes.
# Labels were assigned before running the model.
CASES = (
    ("infix-to-postfix", "a*b+c", 3, ("a b", "* +"), (
        ("conversion_postfix_operator", "I thought the arriving operator should go right on top of multiplication."),
        ("conversion_emit_right", "I know multiplication needs to come off. I put it before the output already there."),
    )),
    ("infix-to-prefix", "a+b*c", 3, ("b c", "* +"), (
        ("conversion_prefix_operator", "I figured the newest plus would sit on the pending multiplication without a comparison."),
        ("conversion_emit_left", "I removed the correct operator but wrote it at the tail of the output."),
    )),
    ("infix-to-postfix", "a-b+c", 3, ("a b", "- +"), (
        ("conversion_postfix_tie", "These operators bind equally. Doesn't that mean I can keep both pending?"),
        ("conversion_emit_right", "The minus can come off. I am confused about whether to attach it before or after the current output."),
    )),
    ("infix-to-prefix", "a-b+c", 3, ("+ b c", "-"), (
        ("conversion_prefix_tie", "I thought a tie meant the one already waiting should go out in the right-to-left scan."),
        ("conversion_emit_left", "When a pending operator comes off, I can't remember which end of the output gets it."),
    )),
    ("infix-to-postfix", "a*(b+c)", 4, ("a b *", "( +"), (
        ("conversion_boundary", "I reached across the opening bracket for the star. Is that allowed?"),
        ("conversion_emit_right", "I get the grouping rule. When an operator does come off, do I add it at the front of the output?"),
    )),
    ("infix-to-prefix", "(a+b)*c", 4, ("* b c", ") +"), (
        ("conversion_boundary", "Does the round bracket stop me from taking out a waiting operator outside the group?"),
        ("conversion_emit_left", "I know how to handle the group. My doubt is where a removed operator joins the output."),
    )),
)

# Different expressions and notes, labeled before running the revised prompt.
FRESH_CASES = (
    ("infix-to-postfix", "p*q-r", 3, ("p q", "* -"), (
        ("conversion_postfix_operator", "I kept multiplication waiting and just pushed subtraction above it."),
        ("conversion_emit_right", "I knew the star was ready to leave the stack; I didn't know whether to put it before the letters."),
    )),
    ("infix-to-prefix", "x+y-z", 3, ("- y z", "+"), (
        ("conversion_prefix_tie", "I thought matching priority meant I should release the one that was already waiting."),
        ("conversion_emit_left", "No issue choosing what to pop. I keep tacking an emitted sign onto the far right."),
    )),
    ("infix-to-postfix", "p+(q*r)", 4, ("p q +", "( *"), (
        ("conversion_boundary", "The plus is below that round mark. I thought I could pull it through anyway."),
        ("conversion_emit_right", "I understand how groups work. Where does a sign go once it actually leaves the pile?"),
    )),
    ("infix-to-prefix", "p*q+r", 3, ("+ q r", "*"), (
        ("conversion_prefix_operator", "I think a pending plus beats a new times sign. Should the plus move before I push it?"),
        ("conversion_emit_left", "The step of choosing the operator is clear; I appended it instead of putting it at the front."),
    )),
)


# Separate synthetic check, labeled before comparing either selector.
CHECK_CASES = (
    ("infix-to-postfix", "m*n+k", 3, ("m n", "* +"), (
        ("conversion_postfix_operator", "Does adding outrank multiplying? I let the star stay put."),
        ("conversion_emit_right", "Star comes out for sure but do i write it ahead of m n?"),
    )),
    ("infix-to-prefix", "g-h*j", 3, ("h j", "* -"), (
        ("conversion_emit_left", "I sent the star out after both variables, was that backwards?"),
        ("conversion_prefix_operator", "I assumed minus was stronger so it covers the star."),
    )),
    ("infix-to-postfix", "r+s*t", 3, ("r s +", "*"), (
        ("conversion_emit_right", "If something leaves the stack does it become the first thing on my answer line?"),
        ("conversion_postfix_operator", "I just pop every time another operation comes along no matter the rank."),
    )),
    ("infix-to-prefix", "d*e-f", 3, ("- e f", "*"), (
        ("conversion_prefix_operator", "Should the multiplication wait for subtraction to finish?"),
        ("conversion_emit_left", "Once its out im lost, which side of the letters do i write on"),
    )),
    ("infix-to-postfix", "a*b*c", 3, ("a b", "* *"), (
        ("conversion_postfix_tie", "Two multiplications are level so i saved both for later"),
        ("conversion_emit_right", "I already removed the star but my answer starts with it."),
    )),
    ("infix-to-prefix", "u*v*w", 3, ("* v w", "*"), (
        ("conversion_emit_left", "I know the equal rank rule. Do popped symbols go last like in postfix?"),
        ("conversion_prefix_tie", "Same strength so I treated this just like scanning forwards."),
    )),
    ("infix-to-postfix", "z-(x*y)", 4, ("z x -", "( *"), (
        ("conversion_boundary", "Can i skip the curved thing to reach the minus underneath"),
        ("conversion_emit_right", "Brackets make sense. I need help deciding which end to add symbols to."),
    )),
    ("infix-to-prefix", "(m-n)*k", 4, ("* n k", ") -"), (
        ("conversion_emit_left", "After taking a sign off I always stick it behind the stuff I've written."),
        ("conversion_boundary", "Does a closing paren block the star even though we're going backwards?"),
    )),
)


def evaluate(model, cases=CASES):
    from app import parse_conversion

    rows = []
    for mode, expression, step, wrong, notes in cases:
        activity = ACTIVITIES[mode]
        tokens, history = activity.solve(expression)
        assert parse_conversion(*wrong) != history[step]
        token = tokens[-1 - step] if activity.reverse else tokens[step]
        context = conversion_hint_context(token, history[step - 1], parse_conversion(*wrong),
                                          history[step], "decide", prefix=activity.reverse)
        for expected, reasoning in notes:
            selected = select_hint(replace(context, reasoning=reasoning), model=model)
            rows.append({"mode": mode, "expression": expression, "token": token, "wrong": wrong,
                         "note": reasoning, "expected": expected, "preset": context.fallback_id,
                         "qwen": asdict(selected), "match": selected.hint_id == expected})
    return {
        "model": model, "cases": len(rows),
        "live": sum(row["qwen"]["source"] == "model" for row in rows),
        "qwen_correct": sum(row["qwen"]["source"] == "model" and row["match"] for row in rows),
        "preset_correct": sum(row["preset"] == row["expected"] for row in rows),
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fresh", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = evaluate(args.model, CHECK_CASES if args.check else FRESH_CASES if args.fresh else CASES)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}, indent=2))
