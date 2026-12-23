import re
import unittest
from unittest.mock import patch

from app import app


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.enterContext(patch.dict(app.config, {"HINT_MODEL": None}))

    def test_reasoning_only_affects_hint_selection(self):
        self.send("0-0", "7")
        self.send("0-1", "7 2")
        note = "I cannot tell which end to pop from."
        fields = {"cursor": "0-2", "prediction": "-5", "reasoning": note}
        with patch.dict(app.config, {"HINT_MODEL": "test-model"}):
            with patch("hints.request_hint", return_value=" A\n") as request_model:
                page = self.client.post("/hint", data=fields).get_data(as_text=True)
                self.assertEqual(request_model.call_args.args[0].reasoning, note)
                self.assertIn("Which value comes off first", page)
                self.assertIn("Selected by local AI", page)
                wrong = self.client.post("/check", data=fields).get_data(as_text=True)
                self.assertIn("Try again", wrong)
                request_model.assert_called_once()
        with self.client.session_transaction() as state:
            self.assertNotIn(note, str(dict(state)))
            self.assertEqual(state["step"], 2)
        self.assertIn("Exercise complete!", self.send("0-2", "5"))

    def test_pop_order_hint_offers_a_fresh_follow_up_and_reports_unaided_result(self):
        self.send("0-0", "7")
        self.send("0-1", "7 2")
        values = {"cursor": "0-2", "prediction": "-5", "reasoning": "Which end do I pop from?"}
        with patch.dict(app.config, {"HINT_MODEL": "test-model"}):
            with patch("hints.request_hint", return_value="A"):
                page = self.client.post("/hint", data=values).get_data(as_text=True)
        self.assertIn("Try a pop-order follow-up", page)
        self.assertIn("4 11 -", page)
        self.assertIn('value="0-2"', page)
        page = self.send("0-2", "5")
        self.assertIn("Try a pop-order follow-up", page)
        self.assertIn("lesson changed", self.send("0-2", path="/twin"))
        page = self.send("0-3", path="/twin")
        self.assertIn("Pop-order follow-up", page)
        self.assertIn("0 hints used", page)
        cursor = re.search(r'name="cursor" value="([^"]+)"', page)[1].rsplit("-", 1)[0]
        for step, answer in enumerate(("4", "4 11", "-7")):
            page = self.send(f"{cursor}-{step}", answer)
        self.assertIn("follow-up subtraction on the first try without a hint", page)
        self.assertNotIn("Try a pop-order follow-up", page)

    def test_conversion_reasoning_routes_output_direction_without_advancing(self):
        base = "/infix-to-prefix"
        cursor = "infix-to-prefix-0"
        for step, (prediction, operators) in enumerate((("C", ""), ("C", "*"), ("B C", "*"))):
            self.client.post(f"{base}/check", data={"cursor": f"{cursor}-{step}",
                             "prediction": prediction, "operators": operators})
        fields = {"cursor": f"{cursor}-3", "prediction": "B C", "operators": "* +",
                  "reasoning": "Which end of the output receives a popped operator?"}
        with patch.dict(app.config, {"HINT_MODEL": "test-model"}):
            with patch("hints.request_hint", return_value="D"):
                page = self.client.post(f"{base}/hint", data=fields).get_data(as_text=True)
            with patch("hints.request_hint", return_value="B"):
                fallback = self.client.post(f"{base}/hint", data=fields).get_data(as_text=True)
        self.assertIn("left end of the prefix output", page)
        self.assertIn("Selected by local AI", page)
        self.assertIn(f'value="{cursor}-3"', page)
        self.assertIn("Preset hint (fallback)", fallback)
        with self.client.session_transaction() as state:
            self.assertNotIn(fields["reasoning"], str(dict(state)))

    def test_custom_input_messages_and_valid_signed_numbers_in_all_modes(self):
        exercises = (
            ("", "  -12   5  +  ", "1 @ +", "Unknown token"),
            ("/prefix", "  +   -12  5  ", "+ 1 @", "Unknown token"),
            ("/infix-to-postfix", "  (-12  +  5) ", "(-12 + 5", "Close every opening parenthesis"),
            ("/infix-to-prefix", "  (-12  +  5) ", "-12 + @", "Expected an operand"),
        )
        for base, valid, invalid, message in exercises:
            with self.subTest(base=base):
                path = f"{base}/custom"
                empty = self.client.post(path, data={"expression": "   "})
                self.assertEqual(empty.status_code, 200)
                self.assertIn("Enter an expression to practice.", empty.get_data(as_text=True))
                error = self.client.post(path, data={"expression": invalid})
                self.assertEqual(error.status_code, 200)
                self.assertIn(message, error.get_data(as_text=True))
                valid_response = self.client.post(path, data={"expression": valid}, follow_redirects=True)
                self.assertEqual(valid_response.status_code, 200)
                self.assertIn("Custom exercise", valid_response.get_data(as_text=True))

    def test_versioned_assets_cache_without_caching_lesson_state(self):
        page = self.client.get("/")
        self.assertEqual(page.cache_control.no_store, True)
        asset = re.search(r'href="(/static/style\.css\?v=[a-f0-9]+)"', page.get_data(as_text=True))[1]
        with self.client.get(asset) as response:
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.cache_control.immutable)
        with self.client.get("/static/style.css?v=old") as response:
            self.assertFalse(response.cache_control.immutable)

    def test_home_links_to_each_mode_and_preserves_active_exercise(self):
        self.send("0-0", "7")
        for _ in range(2):
            self.send("0-1", "2")
        self.send("0-1", path="/hint")
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Choose a practice mode", page)
        for mode in ("postfix", "prefix", "infix-to-postfix", "infix-to-prefix"):
            self.assertIn(f'href="/{mode}"', page)
        self.assertIn("<strong>1.5/3</strong>", self.send("0-1", "7 2"))

    def send(self, cursor, value="", path="/check", help_choice="decide"):
        response = self.client.post(path, data={"cursor": cursor, "prediction": value,
                                                "help_choice": help_choice},
                                    follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_wrong_hint_retry(self):
        self.send("0-0", "7")
        self.send("0-1", "[7, 2]")
        wrong = self.send("0-2", "-5")
        self.assertIn("Try again", wrong)
        hint = self.send("0-2", "-5", "/hint")
        self.assertIn("first number you pop", hint)
        self.assertIn("Preset hint (fallback)", hint)
        for page in (wrong, hint):
            self.assertIn("<code>7</code><code>2</code>", page)
            self.assertNotIn("<code>5</code>", page)
            self.assertIn('value="0-2"', page)
        self.assertIn("Exercise complete!", self.send("0-2", "5"))

    def test_full_and_half_credit_are_awarded_once_per_step(self):
        self.send("0-0", "7")
        self.send("0-1", "2", "/hint")
        self.send("0-1", "7 2")
        self.send("0-2", "-5")
        page = self.send("0-2", "6")
        self.assertIn("<strong>1.75/3</strong>", page)
        self.assertNotIn("1.75/3", self.client.get("/prefix").get_data(as_text=True))
        completed = self.send("0-2", "5")
        self.assertIn("<strong>1.75/3</strong>", completed)
        self.assertIn("1 full-credit · 1 guided · 0 half-credit", completed)
        self.assertNotIn("1.75/3", self.send("0-3", path="/next"))

    def test_correct_second_check_receives_guided_credit_when_a_hint_was_used(self):
        self.send("0-0", "8")
        self.assertIn("<strong>0.5/3</strong>", self.send("0-0", "7"))
        self.send("0-1", "7")
        self.send("0-1", path="/hint")
        self.assertIn("<strong>1.25/3</strong>", self.send("0-1", "7 2"))

    def test_three_guided_steps_outscore_three_unaided_second_tries(self):
        for step, correct in enumerate(("7", "7 2", "5")):
            self.send(f"0-{step}", path="/hint")
            guided = self.send(f"0-{step}", correct)
        self.assertIn("<strong>1.75/3</strong>", guided)
        self.send("", path="/reset")
        for step, correct in enumerate(("7", "7 2", "5")):
            self.send(f"0-{step}", "99")
            retry = self.send(f"0-{step}", correct)
        self.assertIn("<strong>1.5/3</strong>", retry)

    def test_hint_penalties_accumulate_and_reset_per_exercise(self):
        self.send("0-0", "7")
        self.send("0-1", "7 2")
        for index, expected in enumerate(("2", "2", "1.5", "1.5", "1.5", "1"), 1):
            with self.subTest(hints=index):
                page = self.send("0-2", path="/hint")
                self.assertIn("Preset hint (fallback)", page)
                self.assertIn(f"<strong>{expected}/3</strong>", page)
        self.assertIn("0 hints used", self.client.get("/prefix").get_data(as_text=True))
        self.assertIn("6 hints used", self.send("stale", path="/hint"))
        self.assertIn("<strong>1.75/3</strong>", self.send("0-2", "5"))
        self.assertIn("6 hints used", self.send("0-3", path="/hint"))
        self.assertIn("0 hints used", self.send("0-3", path="/next"))
        for _ in range(3):
            page = self.send("1-0", path="/hint")
        self.assertIn("<strong>0/3</strong>", page)
        self.assertIn("0 hints used", self.send("", path="/reset"))

    def test_model_hint_uses_approved_text_and_leaves_progress_unchanged(self):
        self.send("0-0", "7")
        self.send("0-1", "7 2")
        with patch.dict(app.config, {"HINT_MODEL": "test-model"}):
            with patch("hints.request_hint", return_value='{"id":"order"}') as model:
                page = self.send("0-2", "-5", "/hint")
        self.assertIn("Selected by local AI", page)
        self.assertIn("first number you pop", page)
        self.assertNotIn('{"id":"order"}', page)
        context = model.call_args.args[0]
        self.assertEqual(context.observation, "operands_reversed")
        self.assertEqual(context.stack, [7, 2])
        with self.client.session_transaction() as state:
            self.assertEqual(dict(state), {"step": 2, "hint_count": 1, "hinted_steps": [2],
                                           "twin_offer": {"topic": "placement", "expression": "4 11 -", "step": 2}})

    def test_fallback_honors_help_choice(self):
        self.send("0-0", "7")
        hint = self.send("0-1", "", "/hint", help_choice="keep")
        self.assertIn("Which entries will you copy", hint)
        self.assertIn('value="keep" selected', hint)

    def test_future_states_stay_on_server(self):
        page = self.send("0-0", "7")
        self.assertNotIn("[7, 2]", page)
        with self.client.session_transaction() as state:
            self.assertEqual(dict(state), {"step": 1})

    def test_stale_and_early(self):
        self.send("0-0", "7")
        self.assertIn("lesson changed", self.send("0-0", "7 2"))
        self.assertIn('value="0-1"', self.send("0-1", path="/next"))

    def test_invalid(self):
        for raw in ["", "7.0.1", "7,", "7<script>", "7,,2", "[7", "7"*101]:
            self.assertIn("Enter integers", self.send("0-0", raw))

    def test_full_lesson_and_reset(self):
        exercises = [["7", "7 2", "5"], ["2", "2,7", "[-5]"],
                     ["2", "2 3", "2 3 4", "2,12", "14"], ["7", "7 2", "3.5"]]
        for n, answers in enumerate(exercises):
            for i, value in enumerate(answers):
                page = self.send(f"{n}-{i}", value)
            if n < len(exercises) - 1:
                self.assertIn("Next exercise", page)
                self.send(f"{n}-{len(answers)}", path="/next")
        self.assertIn("Lesson complete!", page)
        self.assertIn('value="0-0"', self.send("", path="/reset"))

    def test_prefix_reads_right_to_left_and_preserves_postfix_progress(self):
        self.send("0-0", "7")
        self.assertIn('aria-current="step">2<', self.client.get("/prefix").get_data(as_text=True))
        for step, value in enumerate(("2", "2 7")):
            page = self.send(f"prefix-0-{step}", value, "/prefix/check")
        self.assertIn('aria-current="step">-<', page)
        self.assertIn("Try again", self.send("prefix-0-2", "-5", "/prefix/check"))
        self.assertIn("left operand", self.send("prefix-0-2", "-5", "/prefix/hint"))
        self.assertIn("Exercise complete!", self.send("prefix-0-2", "5", "/prefix/check"))
        self.assertIn('value="0-1"', self.client.get("/postfix").get_data(as_text=True))

    def test_custom_solving_validates_and_reuses_the_expression(self):
        for base, expression, answers in (("", "-3 4 *", ("-3", "-3 4", "-12")),
                                          ("/prefix", "* -3 4", ("4", "4 -3", "-12"))):
            with self.subTest(expression=expression):
                response = self.client.post(f"{base}/custom", data={"expression": expression},
                                            follow_redirects=True)
                page = response.get_data(as_text=True)
                self.assertIn("Custom exercise", page)
                cursor = re.search(r'name="cursor" value="([^"]+)"', page)[1]
                with patch.dict(app.config, {"HINT_MODEL": "test-model"}):
                    with patch("hints.request_hint", return_value='{"id":"push_prompt"}') as model:
                        hint = self.send(cursor, path=f"{base}/hint")
                        self.assertTrue(model.call_args.args[0].custom)
                self.assertIn("Selected by local AI", hint)
                self.assertNotIn("<strong>-12</strong>", hint)
                invalid = self.client.post(f"{base}/custom", data={"expression": "3 +"})
                self.assertIn("needs two operands", invalid.get_data(as_text=True))
                for step, answer in enumerate(answers):
                    self.assertIn(f'value="{cursor[:-1]}{step}"', page)
                    page = self.send(f"{cursor[:-1]}{step}", answer, f"{base}/check")
                self.assertIn("<strong>-12</strong>", page)
                page = self.send(f"{cursor[:-1]}3", path=f"{base}/retry")
                self.assertIn("Custom exercise", page)
                self.assertIn("Empty stack", page)
                self.assertIn("lesson changed", self.send(cursor, answers[0], f"{base}/check"))
                response = self.client.post(f"{base}/example", data={"example": "1"},
                                            follow_redirects=True)
                self.assertIn("Exercise 2 of 4", response.get_data(as_text=True))

    def test_conversion_checks_both_fields_and_hints_without_advancing(self):
        for mode, first, operator, rows, result in (
            ("infix-to-postfix", "A", "+", (("A", "+"), ("A B", "+"),
             ("A B", "+ *"), ("A B C", "+ *"), ("A B C * +", "")), "A B C * +"),
            ("infix-to-prefix", "C", "*", (("C", "*"), ("B C", "*"),
             ("* B C", "+"), ("A * B C", "+"), ("+ A * B C", "")), "+ A * B C"),
        ):
            with self.subTest(mode=mode):
                page = self.client.get(f"/{mode}").get_data(as_text=True)
                self.assertIn(f'aria-current="step">{first}<', page)
                self.send(f"{mode}-0-0", first, f"/{mode}/check")
                response = self.client.post(f"/{mode}/check",
                                            data={"cursor": f"{mode}-0-1", "prediction": first})
                self.assertIn("Try again", response.get_data(as_text=True))
                page = self.send(f"{mode}-0-1", first, f"/{mode}/hint")
                self.assertIn("Preset hint", page)
                self.assertIn(f'aria-current="step">{operator}<', page)
                self.assertNotIn('class="converted-expression"', page)
                for step, (output, stack) in enumerate(rows, 1):
                    response = self.client.post(f"/{mode}/check", follow_redirects=True,
                                                data={"cursor": f"{mode}-0-{step}",
                                                      "prediction": output, "operators": stack})
                    self.assertNotIn("Try again", response.get_data(as_text=True))
                self.assertIn(f'class="converted-expression">{result}<', response.get_data(as_text=True))

    def test_conversion_model_output_cannot_spoil_answer_or_advance(self):
        mode = "/infix-to-prefix"
        self.send("infix-to-prefix-0-0", "C", f"{mode}/check")
        with patch.dict(app.config, {"HINT_MODEL": "test-model"}):
            outcomes = (
                ('{"id":"conversion_compare"}', "Selected by local AI"),
                ('{"id":"conversion_compare","answer":"spoiler marker"}', "Preset hint (fallback)"),
                ('{"id":"conversion_postfix_operator"}', "Preset hint (fallback)"),
            )
            for output, label in outcomes:
                with self.subTest(output=output):
                    with patch("hints.request_hint", return_value=output):
                        page = self.send("infix-to-prefix-0-1", "C", f"{mode}/hint")
                    self.assertIn(label, page)
                    self.assertNotIn("spoiler marker", page)
                    self.assertNotIn('class="converted-expression"', page)
                    self.assertIn('aria-current="step">*<', page)
                    self.assertIn('value="infix-to-prefix-0-1"', page)
