"""Trace infix conversion one input token at a time."""

from dataclasses import dataclass
import re


PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2}
OPERAND = re.compile(r"[+-]?[0-9]+|[A-Za-z][A-Za-z0-9_]*")


@dataclass(frozen=True)
class ConversionState:
    output: tuple[str, ...] = ()
    operators: tuple[str, ...] = ()


def infix_tokens(expression):
    tokens = []
    index = depth = 0
    needs_operand = True
    while index < len(expression):
        char = expression[index]
        if char.isspace():
            index += 1
            continue
        token = char
        if needs_operand:
            if char == "(":
                depth += 1
            else:
                match = OPERAND.match(expression, index)
                if not match:
                    raise ValueError(f"Expected an operand at character {index + 1}.")
                token = match.group()
                needs_operand = False
        elif char in PRECEDENCE:
            needs_operand = True
        elif char == ")" and depth:
            depth -= 1
        else:
            raise ValueError(f"Expected an operator or matching closing parenthesis at character {index + 1}.")
        tokens.append(token)
        index += len(token)

    if needs_operand:
        raise ValueError("The expression needs an operand.")
    if depth:
        raise ValueError("Close every opening parenthesis.")
    return tokens


def conversion_trace(tokens, *, prefix=False):
    operators = []
    output = []
    history = []
    opening, closing = (")", "(") if prefix else ("(", ")")

    # Prefix scans from the right. Equal precedence stays on the operator
    # stack during that scan so the original operators remain left-associative.
    for token in reversed(tokens) if prefix else tokens:
        if token == opening:
            operators.append(token)
        elif token == closing:
            while operators[-1] != opening:
                output.append(operators.pop())
            operators.pop()
        elif token in PRECEDENCE:
            threshold = PRECEDENCE[token] + int(prefix)
            while operators and PRECEDENCE.get(operators[-1], 0) >= threshold:
                output.append(operators.pop())
            operators.append(token)
        else:
            output.append(token)
        history.append(ConversionState(tuple(reversed(output) if prefix else output), tuple(operators)))

    if operators:
        output.extend(reversed(operators))
        history.append(ConversionState(tuple(reversed(output) if prefix else output)))
    return history


def conversion_hint_id(token, *, prefix):
    if token is None:
        return "conversion_finish"
    if token in PRECEDENCE:
        return "conversion_prefix_operator" if prefix else "conversion_postfix_operator"
    opening, closing = (")", "(") if prefix else ("(", ")")
    if token == opening:
        return "conversion_group_start"
    if token == closing:
        return "conversion_group_end"
    return "conversion_prepend" if prefix else "conversion_append"
