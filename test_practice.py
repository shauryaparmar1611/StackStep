import re
import unittest
from unittest.mock import patch

from activities import ACTIVITIES
from app import app
from conversion import ConversionState
from hints import conversion_hint_context
from practice import TOPICS, exercises, target_step


def cursor(page):
    return re.search(r'name="cursor" value="([^"]+)"', page)[1]


class PracticeTests(unittest.TestCase):
    def test_simulated_division_solving_walkthroughs(self):
        # Authored predictions and retries. These cases are not learner sessions.
        cases = (
            ("S01", "postfix", "8 2 /", ("8", "8 2"), "0.25", "4",
             "first pop goes on the right", "right of the slash"),
            ("S02", "prefix", "/ 8 2", ("2", "2 8"), "1/4", "4",
             "first pop goes on the left", "left of the slash"),
            ("S03", "postfix", "1 3 /", ("1", "1 3"), "0.33", "1/3",
             "Your stack is unchanged", "Divide the second value popped by the first"),
            ("S04", "prefix", "/ -7 2", ("2", "2 -7"), "-2/7", "-3.5",
             "first pop goes on the left", "left of the slash"),
            ("S05", "postfix", "0 8 /", ("0", "0 8"), "1/0", "0",
             "needs a nonzero denominator", None),
            ("S06", "prefix", "/ 8 - 2 2", (), None, None,
             "division by zero is undefined", None),
        )
        with patch.dict(app.config, {"HINT_MODEL": None}):
            for case, mode, expression, setup, wrong, retry, feedback, hint_text in cases:
                with self.subTest(case=case):
                    client = app.test_client()
                    path = "" if mode == "postfix" else "/prefix"
                    page = client.post(path+"/custom", data={"expression": expression},
                                       follow_redirects=True).get_data(as_text=True)
                    if wrong is None:
                        self.assertIn(feedback, page)
                        continue
                    for prediction in setup:
                        page = client.post(path+"/check", data={"cursor": cursor(page), "prediction": prediction},
                                           follow_redirects=True).get_data(as_text=True)
                    checkpoint = cursor(page)
                    fields = {"cursor": checkpoint, "prediction": wrong}
                    page = client.post(path+"/check", data=fields).get_data(as_text=True)
                    self.assertIn(feedback, page)
                    self.assertEqual(cursor(page), checkpoint)
                    if hint_text:
                        page = client.post(path+"/hint", data=fields).get_data(as_text=True)
                        self.assertIn(hint_text, page)
                        self.assertIn("Preset hint (fallback)", page)
                        self.assertEqual(cursor(page), checkpoint)
                    page = client.post(path+"/check", data={**fields, "prediction": retry},
                                       follow_redirects=True).get_data(as_text=True)
                    self.assertIn("Exercise complete!", page)

    def test_simulated_division_conversion_walkthroughs(self):
        cases = (
            ("S07", "postfix", "A/B*C", "A B", "/ *", "A B / C *"),
            ("S08", "prefix", "A/B*C", "* B C", "/", "* / A B C"),
            ("S09", "postfix", "A/B/C", "A B", "/ /", "A B / C /"),
            ("S10", "prefix", "A/B/C", "/ B C", "/", "/ / A B C"),
        )
        with patch.dict(app.config, {"HINT_MODEL": None}):
            for case, order, expression, wrong_output, wrong_stack, final in cases:
                with self.subTest(case=case):
                    client = app.test_client()
                    path = f"/infix-to-{order}"
                    page = client.post(path+"/custom", data={"expression": expression},
                                       follow_redirects=True).get_data(as_text=True)
                    _, states = ACTIVITIES[f"infix-to-{order}"].solve(expression)
                    for step, state in enumerate(states):
                        checkpoint = cursor(page)
                        if step == 3:
                            fields = {"cursor": checkpoint, "prediction": wrong_output, "operators": wrong_stack}
                            page = client.post(path+"/check", data=fields).get_data(as_text=True)
                            self.assertIn("Your output and operator stack are unchanged.", page)
                            self.assertEqual(cursor(page), checkpoint)
                            page = client.post(path+"/hint", data=fields).get_data(as_text=True)
                            self.assertIn("equal precedence" if order == "postfix" else "equal-precedence", page)
                            self.assertIn("Preset hint (fallback)", page)
                            self.assertEqual(cursor(page), checkpoint)
                        page = client.post(path+"/check", data={
                            "cursor": checkpoint, "prediction": " ".join(state.output),
                            "operators": " ".join(state.operators),
                        }, follow_redirects=True).get_data(as_text=True)
                    self.assertIn(f'class="converted-expression">{final}</strong>', page)

    def test_conversion_hints_distinguish_division_precedence_ties_by_direction(self):
        for prefix in (False, True):
            mode = "prefix" if prefix else "postfix"
            tokens, states = ACTIVITIES[f"infix-to-{mode}"].solve("24 / 3 * 2")
            token = list(reversed(tokens) if prefix else tokens)[3]
            previous = states[2]
            wrong = ConversionState(previous.output, (token,) if prefix else ("/", "*"))
            hint = conversion_hint_context(token, previous, wrong, states[3], "decide", prefix=prefix)
            self.assertEqual(hint.observation, "equal_precedence_mishandled")
            self.assertEqual(hint.fallback_id, f"conversion_{mode}_tie")

    def test_reversed_division_gives_mode_specific_hint_and_division_follow_up(self):
        for mode, inputs, side in (
            ("postfix", ("7", "7 2"), "right"),
            ("prefix", ("2", "2 7"), "left"),
        ):
            with self.subTest(mode=mode):
                client = app.test_client()
                path = "" if mode == "postfix" else "/prefix"
                page = client.post(path+"/example", data={"example": "3"},
                                   follow_redirects=True).get_data(as_text=True)
                for prediction in inputs:
                    page = client.post(path+"/check", data={"cursor": cursor(page), "prediction": prediction},
                                       follow_redirects=True).get_data(as_text=True)
                fields = {"cursor": cursor(page), "prediction": "2/7"}
                wrong = client.post(path+"/check", data=fields).get_data(as_text=True)
                self.assertIn(f"first pop goes on the {side} of the division slash", wrong)
                with patch.dict(app.config, {"HINT_MODEL": None}):
                    hint = client.post(path+"/hint", data=fields).get_data(as_text=True)
                self.assertIn(f"{side} of the slash", hint)
                twin = client.post(path+"/twin", data=fields, follow_redirects=True).get_data(as_text=True)
                self.assertIn("Operand placement follow-up", twin)
                self.assertIn(">/<", twin)

    def test_division_by_zero_is_rejected_without_replacing_current_lesson(self):
        for mode, expression in (("postfix", "8 1 1 - /"), ("prefix", "/ 8 - 1 1")):
            with self.subTest(mode=mode):
                client = app.test_client()
                path = "" if mode == "postfix" else "/prefix"
                initial = client.get("/"+mode).get_data(as_text=True)
                page = client.post(path+"/custom", data={"expression": expression}).get_data(as_text=True)
                self.assertIn("division by zero is undefined", page)
                self.assertEqual(cursor(page), cursor(initial))

    def test_follow_up_avoids_repeating_the_reversed_prediction(self):
        for mode in ("postfix", "prefix"):
            activity = ACTIVITIES[mode]
            for topic in ("placement", "pop", "sign"):
                for original in range(-12, 13):
                    if original == 0:
                        continue
                    problem = exercises(topic, activity, activity.examples[0], source_result=original)[0]
                    result = activity.solve(problem)[1][-1][-1]
                    self.assertLess(result * original, 0)
                    self.assertNotEqual(result, -original)

    def test_reversed_answer_offers_opposite_sign_without_charging_for_a_hint(self):
        for mode, expression, inputs, expected, side in (
            ("postfix", "7 2 -", ["7", "7 2", "-5"], "4 11 -", "right"),
            ("prefix", "- 2 7", ["7", "7 2", "5"], "- 12 5", "left"),
            ("postfix", "7 2 - 10 -", ["7", "7 2", "-5"], "4 11 -", "right"),
        ):
            client = app.test_client()
            path = "" if mode == "postfix" else "/prefix"
            page = client.post(path+"/custom", data={"expression": expression},
                               follow_redirects=True).get_data(as_text=True)
            for answer in inputs:
                self.assertNotIn("Last operation", page)
                page = client.post(path+"/check", data={"cursor": cursor(page), "prediction": answer},
                                   follow_redirects=True).get_data(as_text=True)
            self.assertIn(f"first pop goes on the {side}", page)
            self.assertIn("0 hints used", page)
            self.assertIn(expected, page)
            page = client.post(path+"/check", data={"cursor": cursor(page),
                               "prediction": str(-int(inputs[-1]))}, follow_redirects=True).get_data(as_text=True)
            self.assertIn("Last operation", page)
            self.assertIn(expected, page)
            page = client.post(path+"/twin", data={"cursor": cursor(page)},
                               follow_redirects=True).get_data(as_text=True)
            self.assertIn("Operand placement follow-up", page)

    def test_every_drill_in_both_directions(self):
        for mode, activity in ACTIVITIES.items():
            for topic in TOPICS:
                if activity.conversion != (topic not in {"sign", "pop", "placement", "quotient"}):
                    continue
                with self.subTest(mode=mode, topic=topic):
                    problems = exercises(topic, activity, activity.examples[0])
                    self.assertEqual(len(set(problems)), 3)
                    client = app.test_client()
                    path = "/" + mode
                    page = client.get(path).get_data(as_text=True)
                    if mode == "postfix":
                        path = ""
                    for index, problem in enumerate(problems):
                        action = "/drill" if index == 0 else "/advance"
                        previous = cursor(page)
                        page = client.post(path+action, data={"cursor": previous, "topic": topic},
                                           follow_redirects=True).get_data(as_text=True)
                        self.assertIn(f"Drill {index+1}/3", page)
                        stale = client.post(path+action, data={"cursor": previous, "topic": topic})
                        self.assertIn("lesson changed", stale.get_data(as_text=True))
                        tokens, history = activity.solve(problem)
                        target = target_step(topic)
                        self.assertLess(target, len(tokens))
                        for step, expected in enumerate(history):
                            fields = {"cursor": cursor(page)}
                            if step == target and index == 1:
                                client.post(path+"/hint", data=fields)
                            if activity.conversion:
                                fields.update(prediction=" ".join(expected.output),
                                              operators=" ".join(expected.operators))
                            else:
                                fields["prediction"] = " ".join(map(str, expected))
                            page = client.post(path+"/check", data=fields,
                                               follow_redirects=True).get_data(as_text=True)
                    self.assertIn("2 of 3 target steps solved independently", page)

    def test_conversion_twin_measures_operator_not_final_flush(self):
        client = app.test_client()
        path = "/infix-to-postfix"
        page = client.get(path).get_data(as_text=True)
        for output, operators in (("A",""), ("A","+"), ("A B","+")):
            page = client.post(path+"/check", data={"cursor": cursor(page), "prediction": output,
                               "operators": operators}, follow_redirects=True).get_data(as_text=True)
        with patch.dict(app.config, HINT_MODEL="test"), patch("hints.request_hint", return_value="A"):
            page = client.post(path+"/hint", data={"cursor": cursor(page), "reasoning": "Do I pop plus?",
                               "prediction": "A B +", "operators": "*"}).get_data(as_text=True)
        self.assertIn("Practise operator precedence", page)
        page = client.post(path+"/twin", data={"cursor": cursor(page)},
                           follow_redirects=True).get_data(as_text=True)
        for step, state in enumerate(ACTIVITIES["infix-to-postfix"].solve("x*y+z")[1]):
            if step == 3:
                client.post(path+"/check", data={"cursor": cursor(page), "prediction":"x y"})
            page = client.post(path+"/check", data={"cursor": cursor(page),
                               "prediction": " ".join(state.output), "operators": " ".join(state.operators)},
                               follow_redirects=True).get_data(as_text=True)
        self.assertIn("Target step completed with a hint or retry", page)
