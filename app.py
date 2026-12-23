import os
import json
from http.client import HTTPConnection, HTTPException
import re
import secrets
from dataclasses import replace
from fractions import Fraction
from hashlib import blake2s
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for

from activities import ACTIVITIES, MAX_EXPRESSION_LENGTH
from conversion import PRECEDENCE, ConversionState
from hints import HELP_CHOICES, MAX_REASONING_LENGTH, conversion_hint_context, hint_context, select_hint
from simulator import OPS, ORDER_SENSITIVE
from practice import TOPICS, exercises, practice_topic, target_step

app = Flask(__name__)
app.config.update(SECRET_KEY=secrets.token_bytes(32), MAX_CONTENT_LENGTH=4096,
                  HINT_MODEL=os.getenv("STACKSTEP_MODEL"))
MAX_CONVERSION_PREDICTION = 200


ASSET_VERSIONS = {
    asset: blake2s((Path(app.static_folder) / asset).read_bytes(), digest_size=8).hexdigest()
    for asset in ("style.css", "lesson.js", "ui.js", "dm-sans.woff2")
}


@app.template_global()
def asset_url(filename):
    return url_for("static", filename=filename, v=ASSET_VERSIONS[filename])


def parse_stack(raw):
    text = raw.strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1].strip()
        if not text:
            return []
    number = r"[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
    if len(raw) > 100 or not re.fullmatch(rf"{number}(?:(?:\s*,\s*|\s+){number})*", text):
        raise ValueError("Enter integers, fractions, or exact decimals separated by commas or spaces.")
    try:
        return [Fraction(part) for part in text.replace(",", " ").split()]
    except ZeroDivisionError:
        raise ValueError("A fraction in your prediction needs a nonzero denominator.") from None


def parse_conversion(output, operators):
    if max(len(output), len(operators)) > MAX_CONVERSION_PREDICTION:
        raise ValueError("Use up to 200 characters per prediction.")
    return ConversionState(
        () if output.strip() == "[]" else tuple(output.split()),
        () if operators.strip() == "[]" else tuple(operators.split()),
    )


@app.get("/")
def home():
    return render_template("home.html", activities=ACTIVITIES)


@app.get("/model-status")
def model_status():
    model = app.config["HINT_MODEL"]
    if not model:
        return {"ready": False}
    connection = HTTPConnection("127.0.0.1", 8080, timeout=1)
    try:
        connection.request("GET", "/v1/models")
        response = connection.getresponse()
        if response.status == 200:
            models = json.loads(response.read(65536))["data"]
            return {"ready": any(item["id"] == model for item in models)}
    except (HTTPException, OSError, ValueError, KeyError, TypeError):
        pass
    finally:
        connection.close()
    return {"ready": False}


@app.get("/<mode>")
@app.post("/<action>", defaults={"mode": "postfix"})
@app.post("/<mode>/<action>")
def lesson(mode, action=None):
    if mode not in ACTIVITIES or action not in (None, "check", "hint", "next", "reset",
                                               "custom", "example", "retry", "twin", "drill", "advance"):
        abort(404)
    activity = ACTIVITIES[mode]
    base = "" if mode == "postfix" else f"/{mode}"
    practice_url = url_for("lesson", mode=mode, _method="GET")
    prefix = f"{mode}-" if base else ""
    number_key, step_key = f"{prefix}number", f"{prefix}step"
    custom_key, revision_key = f"{prefix}custom", f"{prefix}revision"
    misses_key = f"{prefix}misses"
    hints_key = f"{prefix}hint_count"
    hinted_steps_key = f"{prefix}hinted_steps"
    repeated_misses_key = f"{prefix}repeated_misses"
    twin_offer_key, twin_active_key = f"{prefix}twin_offer", f"{prefix}twin_active"
    score_keys = (misses_key, hints_key, hinted_steps_key, repeated_misses_key, twin_offer_key)
    drill_key = f"{prefix}drill"
    event_key = f"{prefix}event"
    event = session.pop(event_key, None) if request.method == "GET" else None
    custom_error = custom_input = ""

    if action == "reset":
        for key in (number_key, step_key, custom_key, revision_key, twin_active_key, drill_key, *score_keys):
            session.pop(key, None)
        return redirect(practice_url, 303)
    if action == "custom":
        custom_input = request.form.get("expression", "")
        try:
            session[custom_key] = activity.custom_expression(custom_input)
        except ValueError as exc:
            custom_error = str(exc)
        else:
            for key in score_keys:
                session.pop(key, None)
            session[step_key] = 0
            session[revision_key] = secrets.token_hex(8)
            session.pop(twin_active_key, None)
            session.pop(drill_key, None)
            return redirect(practice_url, 303)
    if action == "example":
        chosen = request.form.get("example", type=int)
        if chosen is not None and 0 <= chosen < len(activity.examples):
            for key in score_keys:
                session.pop(key, None)
            session[number_key] = chosen
            session[step_key] = 0
            session.pop(custom_key, None)
            session.pop(revision_key, None)
            session.pop(twin_active_key, None)
            session.pop(drill_key, None)
            return redirect(practice_url, 303)
        custom_error = "Choose an example from the list."

    number = session.get(number_key, 0)
    step = session.get(step_key, 0)
    custom = session.get(custom_key)
    expression = custom or activity.examples[number]
    tokens, history = activity.solve(expression)
    empty_state = ConversionState() if activity.conversion else []
    current = history[step - 1] if step else empty_state
    complete = step == len(history)
    last = number == len(activity.examples) - 1 and not custom
    token_index = None
    if step < len(tokens):
        token_index = len(tokens) - 1 - step if activity.reverse else step
    token = tokens[token_index] if token_index is not None else None
    cursor = f"{prefix}{session.get(revision_key, number)}-{step}"
    error = raw = raw_operators = ""
    reasoning = ""
    reasoning_available = (
        token in PRECEDENCE and bool(current.operators) if activity.conversion else token in ORDER_SENSITIVE
    )
    hint = None
    drill = session.get(drill_key)
    active = session.get(twin_active_key)
    topic = drill["topic"] if drill else active

    def offer_follow_up(suggestion):
        result = history[step][-1] if not activity.conversion and token in ORDER_SENSITIVE else None
        problems = exercises(suggestion, activity, expression, source_result=result, operator=token)
        if problems:
            session[twin_offer_key] = {"topic": suggestion, "expression": problems[0], "step": step}

    def start_exercise(problem):
        for key in score_keys:
            session.pop(key, None)
        session[custom_key] = problem
        session[step_key] = 0
        session[revision_key] = secrets.token_hex(8)
        return redirect(practice_url, 303)

    help_choice = request.form.get("help_choice", "decide")
    if help_choice not in HELP_CHOICES:
        help_choice = "decide"

    if action in ("check", "hint", "next", "retry", "twin", "drill", "advance"):
        if request.form.get("cursor") != cursor:
            error = "The lesson changed. Check the current step and try again."
        elif action in ("twin", "drill"):
            offer = session.get(twin_offer_key)
            selected = offer and offer["topic"] if action == "twin" else request.form.get("topic")
            problems = exercises(selected, activity, expression)
            if problems:
                if action == "drill":
                    session[drill_key] = dict(topic=selected, problems=problems, index=0, independent=0)
                    session.pop(twin_active_key, None)
                else:
                    session[twin_active_key] = selected
                    session.pop(drill_key, None)
                return start_exercise(offer["expression"] if action == "twin" else problems[0])
            error = "Choose an available practice topic."
        elif action == "advance":
            if drill and complete and drill["index"] < 2:
                drill["index"] += 1
                session[drill_key] = drill
                return start_exercise(drill["problems"][drill["index"]])
            error = "Finish this problem first."
        elif action in ("next", "retry"):
            if complete and action == "next" and not last and not custom:
                for key in score_keys:
                    session.pop(key, None)
                session[number_key] = number + 1
                session[step_key] = 0
            elif complete and action == "retry" and custom:
                session.pop(drill_key, None)
                session.pop(twin_active_key, None)
                for key in score_keys:
                    session.pop(key, None)
                session[step_key] = 0
                session[revision_key] = secrets.token_hex(8)
            return redirect(practice_url, 303)
        elif not complete:
            limit = MAX_CONVERSION_PREDICTION if activity.conversion else 100
            raw = request.form.get("prediction", "")[:limit + 1]
            raw_operators = request.form.get("operators", "")[:MAX_CONVERSION_PREDICTION + 1]
            if reasoning_available:
                reasoning = request.form.get("reasoning", "")[:MAX_REASONING_LENGTH].strip()
            try:
                guess = parse_conversion(raw, raw_operators) if activity.conversion else parse_stack(raw)
            except ValueError as exc:
                guess = None
                if action == "check":
                    error = str(exc)
            if not error:
                event = dict(id=secrets.token_hex(8), mode=mode, expression=expression, step=step + 1,
                             cursor=cursor, hints_before=session.get(hints_key, 0),
                             hinted_this_step=step in session.get(hinted_steps_key, []),
                             token=token or "End", action=action,
                             correct=None if action == "hint" else guess == history[step],
                             first=step not in session.get(misses_key, []),
                             practice="drill" if drill else "follow-up" if active else "exercise",
                             target=topic, focus=bool(topic and step == target_step(topic)))
            if action == "hint" or (not error and guess != history[step]):
                if activity.conversion:
                    observation_guess = guess if guess != ConversionState() else None
                    context = conversion_hint_context(token, current, observation_guess, history[step],
                                                      help_choice, prefix=activity.reverse)
                else:
                    context = hint_context(tokens, token_index, current, guess, history[step],
                                           help_choice, prefix=activity.reverse, custom=bool(custom))
                context = replace(context, reasoning=reasoning)
            if action == "hint":
                hint = select_hint(context, model=app.config["HINT_MODEL"])
                suggestion = practice_topic(context, hint)
                inferred = hint.source == "model" and bool(context.reasoning_hints)
                event.update(source=hint.source, reason=hint.reason, hint=hint.hint_id,
                             suggestion=suggestion, inferred=inferred, text=hint.text)
                if suggestion and not drill and guess != history[step] and (inferred or guess is not None):
                    offer_follow_up(suggestion)
                session[hints_key] = session.get(hints_key, 0) + 1
                hinted_steps = session.get(hinted_steps_key, [])
                if step not in hinted_steps:
                    session[hinted_steps_key] = [*hinted_steps, step]
                app.logger.info("Hint source=%s id=%s reason=%s",
                                hint.source, hint.hint_id, hint.reason)
            elif guess == history[step]:
                if topic and step == target_step(topic):
                    independent = step not in session.get(misses_key, []) and step not in session.get(hinted_steps_key, [])
                    event["independent"] = independent
                    if drill and independent:
                        drill["independent"] += 1
                        session[drill_key] = drill
                session[event_key] = event
                session[step_key] = step + 1
                return redirect(practice_url, 303)
            elif not error:
                event["suggestion"] = practice_topic(context)
                event["observation"] = context.observation
                previous_offer = session.get(twin_offer_key, {})
                if context.observation == "operands_reversed" and not drill and previous_offer.get("step") != step:
                    offer_follow_up("placement")
                misses = session.get(misses_key, [])
                if step not in misses:
                    session[misses_key] = [*misses, step]
                else:
                    repeated_misses = session.get(repeated_misses_key, [])
                    if step not in repeated_misses:
                        session[repeated_misses_key] = [*repeated_misses, step]
                error = ("Try again. Your output and operator stack are unchanged."
                         if activity.conversion else "Try again. Your stack is unchanged.")
                if context.observation == "operands_reversed":
                    side = "left" if activity.reverse else "right"
                    symbol = "division slash" if token == "/" else "minus sign"
                    error += f" Check the order. The first pop goes on the {side} of the {symbol}."

    retried = set(session.get(misses_key, []))
    hinted = set(session.get(hinted_steps_key, []))
    repeated_misses = set(session.get(repeated_misses_key, []))
    completed_steps = set(range(step))
    full_credit = len(completed_steps - retried - hinted)
    guided_credit = len(completed_steps & (hinted - repeated_misses))
    half_credit = len(completed_steps & ((hinted & repeated_misses) | (retried - repeated_misses - hinted)))
    hint_count = session.get(hints_key, 0)
    penalty = (hint_count // 3) * 0.5
    score = max(0, full_credit + guided_credit * 0.75 + half_credit * 0.5 - penalty)
    operands = None
    previous_operation = None
    if not activity.conversion:
        if step:
            previous_op = tokens[-step] if activity.reverse else tokens[step-1]
            if previous_op in OPS:
                first, second = reversed(history[step-2][-2:])
                left, right = (first, second) if activity.reverse else (second, first)
                previous_operation = f"{left} {previous_op} {right} = {current[-1]}"
        index = step - 1 if complete else step
        op = tokens[-1-index] if activity.reverse else tokens[index]
        if op in OPS:
            left, right = history[index-1][-2:]
            if activity.reverse:
                left, right = right, left
            operands = dict(left=left, right=right, op=op, unlocked=complete or step in retried)
    offer = session.get(twin_offer_key)
    if event and complete:
        event.update(score=score, possible=len(history), completed=True)
    return render_template("lesson.html", tokens=tokens, current=current, step=step, operands=operands,
                           previous_operation=previous_operation,
                           full_credit=full_credit, guided_credit=guided_credit,
                           half_credit=half_credit, score=score,
                           assisted_steps=retried | hinted, hint_count=hint_count,
                           token_index=token_index, token=token, total_steps=len(history),
                           number=number, total=len(activity.examples),
                           complete=complete, mode=mode, base=base, activity=activity,
                           activities=ACTIVITIES, custom=custom,
                           custom_input=custom_input[:MAX_EXPRESSION_LENGTH],
                           custom_error=custom_error, max_expression_length=MAX_EXPRESSION_LENGTH,
                           last=last, cursor=cursor, error=error, hint=hint, raw=raw,
                           raw_operators=raw_operators, max_prediction=MAX_CONVERSION_PREDICTION,
                           help_choice=help_choice, help_choices=HELP_CHOICES,
                           reasoning=reasoning, reasoning_available=reasoning_available,
                           max_reasoning_length=MAX_REASONING_LENGTH,
                           twin_offer=offer and offer["expression"], offer=offer and offer["topic"],
                           event=event, topics=TOPICS, drill=drill, topic=topic,
                           twin_active=session.get(twin_active_key, False),
                           twin_unaided=topic and target_step(topic) not in (retried | hinted))


@app.after_request
def no_stale_pages(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    elif response.status_code in (200, 304):
        version = ASSET_VERSIONS.get(request.view_args["filename"])
        if version and request.args.get("v") == version:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return response


if __name__ == "__main__":
    app.logger.setLevel("INFO")
    app.run(host="127.0.0.1", port=int(os.environ.get("STACKSTEP_PORT", "5000")))
