"""Trace space-separated stack expressions, with the stack top on the right."""
import operator
import re
from fractions import Fraction

OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul,
       "/": lambda left, right: Fraction(left) / right}
ORDER_SENSITIVE = {"-", "/"}


def trace(expression, *, prefix=False):
    stack = []
    history = []
    tokens = expression.split()
    indexes = range(len(tokens) - 1, -1, -1) if prefix else range(len(tokens))
    for index in indexes:
        token = tokens[index]
        if token in OPS:
            if len(stack) < 2:
                raise ValueError(f"Token {index + 1} needs two operands")
            first, second = stack.pop(), stack.pop()
            left, right = (first, second) if prefix else (second, first)
            if token == "/" and right == 0:
                raise ValueError(f"Token {index + 1}: division by zero is undefined.")
            stack.append(OPS[token](left, right))
        elif re.fullmatch(r"[+-]?[0-9]+", token):
            stack.append(int(token))
        else:
            raise ValueError(f"Unknown token at position {index + 1}: {token}")
        history.append(stack.copy())

    if len(stack) != 1:
        raise ValueError("An expression must leave exactly one value")
    return history


if __name__ == "__main__":
    for example in ("7 2 -", "2 7 -", "2 3 4 * +"):
        print(example, "=>", trace(example))
