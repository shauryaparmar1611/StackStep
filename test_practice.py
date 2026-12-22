import re
import unittest
from unittest.mock import patch

from activities import ACTIVITIES
from app import app
from practice import TOPICS, exercises, target_step


def cursor(page):
    return re.search(r'name="cursor" value="([^"]+)"', page)[1]


class PracticeTests(unittest.TestCase):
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
                if activity.conversion != (topic not in {"sign", "pop", "placement"}):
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
