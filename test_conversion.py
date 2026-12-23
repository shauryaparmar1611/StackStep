import unittest

from conversion import ConversionState, conversion_trace, infix_tokens


class ConversionTests(unittest.TestCase):
    def test_precedence_grouping_and_left_associativity(self):
        cases = (
            ("A+B*C", "A B C * +", "+ A * B C"),
            ("(A+B)*C", "A B + C *", "* + A B C"),
            ("8-3-2", "8 3 - 2 -", "- - 8 3 2"),
            ("8-(3-2)", "8 3 2 - -", "- 8 - 3 2"),
            ("A - -2 * (b + +3)", "A -2 b +3 + * -", "- A * -2 + b +3"),
            ("((42))", "42", "42"),
        )
        for expression, postfix, prefix in cases:
            with self.subTest(expression=expression):
                tokens = infix_tokens(expression)
                self.assertEqual(conversion_trace(tokens)[-1], ConversionState(tuple(postfix.split())))
                self.assertEqual(conversion_trace(tokens, prefix=True)[-1],
                                 ConversionState(tuple(prefix.split())))

    def test_operator_movement_uses_a_separate_finish_step_when_needed(self):
        tokens = infix_tokens("A + B * C")
        self.assertEqual(conversion_trace(tokens), [
            ConversionState(("A",)),
            ConversionState(("A",), ("+",)),
            ConversionState(("A", "B"), ("+",)),
            ConversionState(("A", "B"), ("+", "*")),
            ConversionState(("A", "B", "C"), ("+", "*")),
            ConversionState(("A", "B", "C", "*", "+")),
        ])
        self.assertEqual(conversion_trace(tokens, prefix=True), [
            ConversionState(("C",)),
            ConversionState(("C",), ("*",)),
            ConversionState(("B", "C"), ("*",)),
            ConversionState(("*", "B", "C"), ("+",)),
            ConversionState(("A", "*", "B", "C"), ("+",)),
            ConversionState(("+", "A", "*", "B", "C")),
        ])

    def test_malformed_infix_is_rejected(self):
        for expression in ("", "A+", "()", "(A+B", "A+B)", "A B", "2(A+B)",
                           "A // B", "A**B", "-(A+B)", "(+)", "A + <script>"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                infix_tokens(expression)
