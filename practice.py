"""Targeted exercises and the step used to measure independent completion."""
TOPICS = {
    "pop": "Pop order", "placement": "Operand placement", "sign": "Signed subtraction",
    "quotient": "Division calculation",
    "priority": "Operator precedence", "tie": "Equal precedence",
    "boundary": "Parentheses", "output": "Output direction",
}
HINT_TOPICS = {
    "pop_top": "pop", "order": "placement", "prefix_order": "placement",
    "subtract_calculation": "sign", "sign": "sign",
    "division_order": "placement", "prefix_division_order": "placement",
    "division_calculation": "quotient",
    "conversion_postfix_operator": "priority", "conversion_prefix_operator": "priority",
    "conversion_prefix_tie": "tie", "conversion_postfix_tie": "tie",
    "conversion_boundary": "boundary", "conversion_group_end": "boundary",
    "conversion_parentheses": "boundary", "conversion_emit_left": "output",
    "conversion_emit_right": "output", "conversion_prepend_prompt": "output",
    "conversion_append_prompt": "output",
}


def exercises(topic, activity, original, *, source_result=None, operator=None):
    """Mirror the scan direction while keeping each conversion target meaningful."""
    if topic not in TOPICS or activity.conversion != (topic in {"priority", "tie", "boundary", "output"}):
        return []
    if activity.conversion:
        forms = {
            "priority": ("a*b+c", "a+b*c"),
            "tie": ("a-b+c", "a-b+c"),
            "boundary": ("(a+b)*c", "a*(b+c)"),
            "output": ("a*b-c", "a-b*c"),
        }
        form = forms[topic][activity.reverse]
        examples = [form.translate(str.maketrans("abc", letters))
                    for letters in ("xyz", "pqr", "mns", "uvw")]
    elif topic == "quotient" or (topic in {"pop", "placement"} and
                                 (operator or ("/" if "/" in original.split() else "-")) == "/"):
        pairs = [(9, 4), (3, 8), (12, 5), (2, 9)]
        if source_result and abs(source_result) > 1:
            pairs = [pairs[1], pairs[0], pairs[3], pairs[2]]
        examples = [f"/ {a} {b}" if activity.reverse else f"{a} {b} /" for a, b in pairs]
        if source_result is not None:
            examples = [expr for expr in examples if activity.solve(expr)[1][-1] != [source_result]]
    else:
        pairs = {
            "pop": [(9, 4), (4, 11), (8, 2), (2, 6)],
            "placement": [(4, 11), (12, 5), (3, 8), (6, 2)],
            "sign": [(3, 11), (12, 7), (2, 11), (15, 6)],
        }
        choices = pairs[topic]
        if source_result:
            # Alternate signs, beginning with the opposite of the actual operation.
            # For a nested expression the final answer can have a different sign.
            for index, (left, right) in enumerate(choices):
                if (left - right) * source_result < 0 and abs(left - right) != abs(source_result):
                    choices = choices[index:] + choices[:index]
                    break
        examples = [f"- {a} {b}" if activity.reverse else f"{a} {b} -" for a, b in choices]
    original_tokens = activity.solve(original)[0]
    return [expr for expr in examples if activity.solve(expr)[0] != original_tokens][:3]


def target_step(topic):
    if topic == "boundary":
        return 4
    return 3 if topic in {"tie", "output", "priority"} else 2


def practice_topic(context, hint=None):
    if hint and hint.reason == "unclear":
        return None
    if hint and hint.source == "model" and context.reasoning_hints:
        return HINT_TOPICS.get(hint.hint_id)
    if context.observation == "operands_reversed":
        return "placement"
    if getattr(context, "step_kind", "") == "binary operator":
        return {"equal": "tie", "parenthesis": "boundary"}.get(
            context.precedence_relation, HINT_TOPICS.get(context.fallback_id, "priority"))
    if context.observation in {"parenthesis_in_output", "operand_added_at_wrong_end"}:
        return HINT_TOPICS.get(context.fallback_id)
    if getattr(context, "token", None) == "-":
        return "sign"
    if getattr(context, "token", None) == "/":
        return "quotient"
    return None
