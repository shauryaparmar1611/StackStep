import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from conversion import ConversionState
from hints import conversion_hint_context, hint_context, select_hint


class HintTests(unittest.TestCase):
    def test_unclear_notes_use_a_preset_without_a_diagnosis(self):
        for context in (self.context, conversion_hint_context(
                "+", ConversionState(("a", "b"), ("*",)), None,
                ConversionState(("a", "b", "*"), ("+",)), "decide")):
            with patch("hints.request_hint", return_value="U") as request:
                vague = select_hint(replace(context, reasoning="idk!"), model="test")
                request.assert_not_called()
                unrelated = select_hint(replace(context, reasoning="What time is it?"), model="test")
                for choice in (vague, unrelated):
                    self.assertEqual((choice.source, choice.reason, choice.hint_id),
                                     ("fallback", "unclear", context.fallback_id))

    def test_conversion_topics_follow_stack_and_reject_unavailable_labels(self):
        for stack, labels, fallback in (
            (("+", "("), "CD", "conversion_boundary"),
            (("-",), "BD", "conversion_postfix_tie"),
            (("*",), "AD", "conversion_postfix_operator"),
            (("(", "-"), "BCD", "conversion_postfix_tie"),
        ):
            with self.subTest(stack=stack):
                current = ConversionState(("secret",), stack)
                expected = ConversionState(("secret",), ("+",))
                context = replace(conversion_hint_context("+", current, current, expected, "decide"),
                                  reasoning="What do I do here?")
                self.assertEqual(set(context.reasoning_hints), set(labels))
                with patch("hints.post_chat", return_value=next(iter(set("ABCD") - set(labels)))) as post:
                    result = select_hint(context, model="test")
                self.assertEqual((result.source, result.hint_id), ("fallback", fallback))
                self.assertNotIn("secret", json.dumps(post.call_args.args[0]))

    def test_preset_spots_emitted_operator_at_opposite_end(self):
        for prefix, hint in ((True, "conversion_emit_left"), (False, "conversion_emit_right")):
            current = ConversionState(("x", "y"), ("*",))
            front = ConversionState(("*", "x", "y"), ("+",))
            back = ConversionState(("x", "y", "*"), ("+",))
            guess, expected = (back, front) if prefix else (front, back)
            context = conversion_hint_context("+", current, guess, expected, "decide", prefix=prefix)
            self.assertEqual(select_hint(context).hint_id, hint)

    def setUp(self):
        self.context = hint_context("7 2 -".split(), 2, [7, 2], [-5], [5], "decide")

    def test_reasoning_classification_validates_labels_and_omits_stack_data(self):
        note = "Which end of the stack should I start with?"
        context = replace(self.context, reasoning=note)
        with patch("hints.post_chat", return_value="A.") as post:
            self.assertEqual(select_hint(context, model="test").hint_id, "pop_top")
        payload, host_port, _ = post.call_args.args
        self.assertEqual(host_port, 8080)
        self.assertIn(note, payload["messages"][-1]["content"])
        self.assertNotIn("current_stack", json.dumps(payload))
        self.assertNotIn("-5", json.dumps(payload))

        for output in ("UNKNOWN", "A plus an answer", '{"id":"pop_top"}'):
            with self.subTest(output=output), patch("hints.post_chat", return_value=output):
                result = select_hint(context, model="test")
                self.assertEqual((result.hint_id, result.source), ("order", "fallback"))

    def test_model_failures_use_approved_fallback(self):
        cases = (
            ("unavailable", ConnectionRefusedError()),
            ("timeout", TimeoutError()),
            ("malformed", "I choose order"),
            ("malformed", '{"id":"order","answer":[5]}'),
            ("invalid_id", '{"id":"multiply"}'),
            ("invalid_id", '{"id":"sign"}'),
            ("invalid_id", '{"id":"print_answer"}'),
        )
        for reason, outcome in cases:
            with self.subTest(reason=reason, outcome=outcome):
                with patch("hints.request_hint", side_effect=[outcome]):
                    result = select_hint(self.context, model="test-model")
                self.assertEqual((result.source, result.reason, result.hint_id),
                                 ("fallback", reason, "order"))

    def test_model_request_contains_only_structured_lesson_data(self):
        with patch("hints.HTTPConnection") as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps({
                "choices": [{"message": {"content": json.dumps({"id": "order"})}}],
            }).encode()
            result = select_hint(self.context, model="test-model")
        self.assertEqual((result.source, result.hint_id), ("model", "order"))
        self.assertEqual(connection.call_args.args, ("127.0.0.1", 8080))
        method, path, body, _ = connection.return_value.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/chat/completions"))
        payload = json.loads(body)
        state = json.loads(payload["messages"][1]["content"])
        self.assertEqual(set(state), {"expression", "highlighted_token", "position",
                                      "current_stack_top_on_right", "observation",
                                      "prediction_status", "requested_help", "allowed_hints"})
        self.assertEqual(state["observation"], "operands_reversed")
        self.assertEqual(state["prediction_status"], "needs_retry")
        self.assertEqual(set(state["allowed_hints"]), {"subtract", "order"})
        self.assertIn("Checked examples", payload["messages"][0]["content"])
        self.assertIn("First pop is the right operand", payload["messages"][0]["content"])
        self.assertNotIn("-5", body)

    def test_status_is_computed_from_the_checkers_expected_state(self):
        tokens = ("-", "3", "8")
        for guess, status in ((None, "no_prediction"), ([-5], "matches"), ([5], "needs_retry")):
            context = hint_context(tokens, 0, [8, 3], guess, [-5], "decide", prefix=True)
            self.assertEqual(context.prediction_status, status)
        before = ConversionState(("X",), ())
        expected = ConversionState(("X",), ("+",))
        for guess, status in ((None, "no_prediction"), (expected, "matches"), (before, "needs_retry")):
            context = conversion_hint_context("+", before, guess, expected, "decide")
            self.assertEqual(context.prediction_status, status)

    def test_custom_contexts_omit_operands_and_predictions_from_wire_request(self):
        contexts = (
            hint_context(["-", "5631", "2147"], 0, [2147, 5631], [-3484], [3484],
                         "decide", prefix=True, custom=True),
            conversion_hint_context("PrivateName", ConversionState(("OtherName",), ("+",)),
                                    ConversionState(("PrivateName", "OtherName"), ("+",)),
                                    ConversionState(("OtherName", "PrivateName"), ("+",)),
                                    "decide"),
        )
        for context in contexts:
            with self.subTest(context=context):
                with patch("hints.HTTPConnection") as connection:
                    response = connection.return_value.getresponse.return_value
                    response.status = 200
                    response.read.return_value = json.dumps({
                        "choices": [{"message": {"content": json.dumps({"id": context.fallback_id})}}],
                    }).encode()
                    result = select_hint(context, model="test-model")
                self.assertEqual(result.source, "model")
                body = connection.return_value.request.call_args.args[2]
                for private in ("5631", "2147", "3484", "PrivateName", "OtherName"):
                    self.assertNotIn(private, body)

    def test_conversion_rejects_a_bank_hint_for_the_wrong_mistake(self):
        current = ConversionState(("Y",), ("*",))
        context = conversion_hint_context(
            "X", current, ConversionState(("Y", "X"), ("*",)),
            ConversionState(("X", "Y"), ("*",)), "decide", prefix=True,
        )
        self.assertEqual(context.observation, "operand_added_at_wrong_end")
        self.assertIn("conversion_prepend_prompt", context.allowed_ids)
        self.assertNotIn("conversion_keep_stack", context.allowed_ids)
        with patch("hints.request_hint", return_value='{"id":"conversion_keep_stack"}'):
            result = select_hint(context, model="test-model")
        self.assertEqual((result.source, result.hint_id), ("fallback", "conversion_prepend_prompt"))
