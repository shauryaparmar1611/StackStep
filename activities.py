"""Practice modes and their predefined examples."""

from dataclasses import dataclass
import re

from simulator import trace
from conversion import conversion_trace, infix_tokens


MAX_EXPRESSION_LENGTH = 160
MAX_TOKENS = 23
MAX_OPERAND_LENGTH = 5
MAX_CONVERSION_TOKEN_LENGTH = 12
POSTFIX_EXAMPLES = ("7 2 -", "2 7 -", "2 3 4 * +")


@dataclass(frozen=True)
class Activity:
    label: str
    summary: tuple[str, str]
    examples: tuple[str, ...]
    format_tip: str
    reverse: bool = False
    conversion: bool = False

    def solve(self, expression):
        if self.conversion:
            tokens = infix_tokens(expression)
            return tokens, conversion_trace(tokens, prefix=self.reverse)
        tokens = expression.split()
        return tokens, trace(expression, prefix=self.reverse)

    def custom_expression(self, expression):
        if not expression.strip():
            raise ValueError("Enter an expression to practice.")
        if len(expression) > MAX_EXPRESSION_LENGTH:
            raise ValueError(f"Use up to {MAX_EXPRESSION_LENGTH} characters.")
        tokens = infix_tokens(expression) if self.conversion else expression.split()
        if len(tokens) > MAX_TOKENS:
            raise ValueError(f"Use up to {MAX_TOKENS} tokens and {MAX_EXPRESSION_LENGTH} characters.")
        if self.conversion:
            if any(len(token) > MAX_CONVERSION_TOKEN_LENGTH for token in tokens):
                raise ValueError(f"Keep each operand to at most {MAX_CONVERSION_TOKEN_LENGTH} characters.")
            return expression.strip()
        if any(len(token) > MAX_OPERAND_LENGTH and re.fullmatch(r"[+-]?[0-9]+", token)
               for token in tokens):
            raise ValueError("Keep each integer to at most five characters, including its sign.")
        self.solve(expression)
        return " ".join(tokens)


ACTIVITIES = {
    "postfix": Activity(
        "Postfix",
        ("In postfix, the operator comes after its operands, like 7 2 −.",
         "Read left to right and predict the whole stack after each token."),
        POSTFIX_EXAMPLES,
        "Separate integers and +, −, or * with spaces. Type - for subtraction.",
    ),
    "prefix": Activity(
        "Prefix",
        ("In prefix, the operator comes before its operands, like − 7 2.",
         "Read right to left. The first value popped is the left operand."),
        ("- 7 2", "- 2 7", "+ 2 * 3 4"),
        "Separate integers and +, −, or * with spaces. Type - for subtraction.",
        reverse=True,
    ),
    "infix-to-postfix": Activity(
        "Infix to Postfix",
        ("Infix puts operators between operands. Conversion moves each operator after its operands.",
         "Read left to right. Use an operator stack to handle precedence and parentheses."),
        ("A + B * C", "(7 - 2) * 3", "8 - 3 - 2"),
        "Use integers or names with +, -, *, and parentheses. Spaces in the expression are optional.",
        conversion=True,
    ),
    "infix-to-prefix": Activity(
        "Infix to Prefix",
        ("Infix puts operators between operands. Conversion moves each operator before its operands.",
         "Read right to left. Use an operator stack and add emitted tokens to the front of the output."),
        ("A + B * C", "(7 - 2) * 3", "8 - 3 - 2"),
        "Use integers or names with +, -, *, and parentheses. Spaces in the expression are optional.",
        reverse=True,
        conversion=True,
    ),
}
