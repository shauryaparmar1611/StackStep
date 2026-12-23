import unittest
from fractions import Fraction

from simulator import trace


class SimulatorTests(unittest.TestCase):
    def test_division_keeps_fractional_values_exact(self):
        for expression, prefix in (("1 3 / -6 *", False), ("* / 1 3 -6", True)):
            with self.subTest(expression=expression):
                history = trace(expression, prefix=prefix)
                self.assertEqual(history[-1], [-2])
                self.assertIn(Fraction(1, 3), history[-2])
        self.assertEqual(trace("0 8 /")[-1], [0])

    def test_subtraction(self):
        self.assertEqual(trace("7 2 -"), [[7], [7, 2], [5]])
        self.assertEqual(trace("3 8 -")[-1], [-5])

    def test_preserve_lower_stack(self):
        self.assertEqual(trace("2 3 4 * +"), [[2], [2, 3], [2, 3, 4], [2, 12], [14]])

    def test_signed_numbers(self):
        self.assertEqual(trace("  -12   5 + "), [[-12], [-12, 5], [-7]])

    def test_independent_copies(self):
        steps = trace("1 2 +")
        steps[0].append(9)
        self.assertEqual(steps[1:], [[1, 2], [3]])

    def test_underflow(self):
        for expr in ("+", "1 -", "1 2 + *"):
            with self.assertRaisesRegex(ValueError, "two operands"):
                trace(expr)

    def test_unknown(self):
        for expr in ("2 1 %", "3.5", "x"):
            with self.assertRaisesRegex(ValueError, "Unknown"):
                trace(expr)

    def test_leftovers_and_empty(self):
        for expr in ("1 2", " ", "1 2 3 +"):
            with self.assertRaisesRegex(ValueError, "exactly one"):
                trace(expr)
