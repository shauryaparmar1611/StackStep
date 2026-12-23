"""Independent arithmetic checks across the four activities."""

import ast
from fractions import Fraction
from operator import add, mul, neg, pos, sub
from random import Random
import unittest

from activities import ACTIVITIES


SEED = 20261220
COUNT = 500


def expression(rng, depth, operators=(' + ', '-', ' * ')):
    if depth == 0 or rng.random() < 0.3:
        return str(rng.randint(-999, 999))
    left, right = expression(rng, depth - 1, operators), expression(rng, depth - 1, operators)
    text = f"{left}{rng.choice(operators)}{right}"
    return f"({text})" if rng.random() < 0.5 else text


def python_value(node):
    if isinstance(node, ast.Constant):
        return Fraction(node.value)
    if isinstance(node, ast.UnaryOp):
        return {ast.UAdd: pos, ast.USub: neg}[type(node.op)](python_value(node.operand))
    if isinstance(node.op, ast.Div):
        return python_value(node.left) / python_value(node.right)
    calculate = {ast.Add: add, ast.Sub: sub, ast.Mult: mul}[type(node.op)]
    return calculate(python_value(node.left), python_value(node.right))


class RoundTripTests(unittest.TestCase):
    def assert_round_trip(self, original, expected):
        for order in ("postfix", "prefix"):
            _, conversions = ACTIVITIES[f"infix-to-{order}"].solve(original)
            converted = conversions[-1]
            self.assertEqual(converted.operators, ())
            _, solved = ACTIVITIES[order].solve(" ".join(converted.output))
            self.assertEqual(solved[-1], [expected], (order, converted.output))

    def test_generated_infix_round_trips(self):
        rng = Random(SEED)
        for _ in range(COUNT):
            original = expression(rng, 3)
            with self.subTest(original=original):
                expected = python_value(ast.parse(original, mode="eval").body)
                self.assert_round_trip(original, expected)

    def test_generated_division_round_trips(self):
        rng = Random(SEED + 1)
        checked = 0
        for _ in range(COUNT * 2):
            left = expression(rng, 2, (" + ", "-", " * ", " / "))
            right = expression(rng, 2, (" + ", "-", " * ", " / "))
            original = f"({left}) / ({right})"
            try:
                expected = python_value(ast.parse(original, mode="eval").body)
            except ZeroDivisionError:
                continue
            with self.subTest(original=original):
                self.assert_round_trip(original, expected)
            checked += 1
            if checked == COUNT:
                break
        self.assertEqual(checked, COUNT)
