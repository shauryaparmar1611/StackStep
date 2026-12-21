"""Checked prompt examples using lesson facts and hint IDs only."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HintExample:
    activity: str
    situation: str
    hint_id: str


EXAMPLES = (
    HintExample("postfix", "Subtraction operands reversed. First pop is the right operand.", "order"),
    HintExample("postfix", "Subtraction can produce a negative value. Check the operand order.", "sign"),
    HintExample("postfix", "Prediction keeps the product but drops lower stack entries.", "keep_operator"),
    HintExample("postfix", "Pushing an operand must preserve the existing stack.", "keep_push"),
    HintExample("postfix", "A number is highlighted. Append it to the right of the existing stack.", "push"),
    HintExample("postfix", "Addition replaces the top pair with their sum.", "add"),
    HintExample("postfix", "Multiplication replaces the top pair with their product.", "multiply"),
    HintExample("prefix", "Subtraction operands reversed. First pop is the left operand.", "prefix_order"),
    HintExample("prefix", "For multiplication, pop the left operand first and then the right.", "prefix_operation"),
    HintExample("prefix", "The prediction loses an entry below the two operands.", "keep_operator"),
    HintExample("prefix", "The stack keeps its old entries when an operand is pushed.", "keep_push"),
    HintExample("prefix", "Subtraction uses the first pop on the left of the minus sign.", "prefix_subtract"),
    HintExample("prefix", "An operand is highlighted. It goes on the right of the value stack.", "push"),
    HintExample("infix-to-postfix", "The pending and incoming operators tie. Emit the pending one first.", "conversion_postfix_tie"),
    HintExample("infix-to-prefix", "The pending and incoming operators tie. Keep the pending one on the stack.", "conversion_prefix_tie"),
    HintExample("infix-to-postfix", "Before pushing an operator, emit pending operators of higher or equal precedence in this group.", "conversion_postfix_operator"),
    HintExample("infix-to-prefix", "Before pushing an operator, emit only pending operators with higher precedence in this group.", "conversion_prefix_operator"),
    HintExample("infix-to-postfix", "The operand was added at the wrong end. Postfix output grows to the right.", "conversion_append_prompt"),
    HintExample("infix-to-prefix", "The operand was added at the wrong end. Prefix output grows to the left.", "conversion_prepend_prompt"),
    HintExample("conversion", "The prediction puts a grouping parenthesis in the output.", "conversion_parentheses"),
    HintExample("conversion", "The scan has ended but the prediction still has pending operators.", "conversion_finish_prompt"),
    HintExample("conversion", "The prediction changes the operator stack while processing an operand.", "conversion_keep_stack"),
)


def prompt_examples(activity, allowed_ids):
    return [
        {"activity": activity, "situation": example.situation, "id": example.hint_id}
        for example in EXAMPLES
        if example.activity in (activity, "conversion") and example.hint_id in allowed_ids
    ]
