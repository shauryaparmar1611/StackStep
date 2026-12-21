import os
import re
import secrets
from dataclasses import replace
from hashlib import blake2s
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for

from activities import ACTIVITIES, MAX_EXPRESSION_LENGTH
from conversion import PRECEDENCE, ConversionState
from hints import HELP_CHOICES, MAX_REASONING_LENGTH, conversion_hint_context, hint_context, select_hint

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
    if len(raw) > 100 or not re.fullmatch(r"[+-]?[0-9]+(?:(?:\s*,\s*|\s+)[+-]?[0-9]+)*", text):
        raise ValueError("Enter integers separated by commas or spaces.")
    return [int(part) for part in text.replace(",", " ").split()]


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


@app.get("/<mode>")
@app.post("/<action>", defaults={"mode": "postfix"})
@app.post("/<mode>/<action>")
def lesson(mode, action=None):
    if mode not in ACTIVITIES or action not in (None, "check", "hint", "next", "reset",
                                               "custom", "example", "retry", "twin"):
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
    custom_error = custom_input = ""

    if action == "reset":
        for key in (number_key, step_key, custom_key, revision_key, twin_active_key, *score_keys):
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
        token in PRECEDENCE and bool(current.operators) if activity.conversion else token == "-"
    )
    hint = None
    help_choice = request.form.get("help_choice", "decide")
    if help_choice not in HELP_CHOICES:
        help_choice = "decide"

    if action in ("check", "hint", "next", "retry", "twin"):
        if request.form.get("cursor") != cursor:
            error = "The lesson changed. Check the current step and try again."
        elif action == "twin":
            twin = session.get(twin_offer_key)
            if twin and not activity.conversion:
                for key in score_keys:
                    session.pop(key, None)
                session[custom_key] = twin
                session[step_key] = 0
                session[revision_key] = secrets.token_hex(8)
                session[twin_active_key] = True
                return redirect(practice_url, 303)
            error = "There is no follow-up problem for this step."
        elif action in ("next", "retry"):
            if complete and action == "next" and not last and not custom:
                for key in score_keys:
                    session.pop(key, None)
                session[number_key] = number + 1
                session[step_key] = 0
            elif complete and action == "retry" and custom:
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
            if action == "hint":
                if activity.conversion:
                    observation_guess = guess if guess != ConversionState() else None
                    context = conversion_hint_context(token, current, observation_guess, history[step],
                                                      help_choice, prefix=activity.reverse)
                else:
                    context = hint_context(tokens, token_index, current, guess, history[step],
                                           help_choice, prefix=activity.reverse, custom=bool(custom))
                context = replace(context, reasoning=reasoning)
                hint = select_hint(context, model=app.config["HINT_MODEL"])
                if hint.source == "model" and hint.hint_id == "pop_top" and guess != history[step]:
                    twins = ("- 9 4", "- 4 9") if activity.reverse else ("9 4 -", "4 9 -")
                    session[twin_offer_key] = twins[1] if " ".join(tokens) == twins[0] else twins[0]
                session[hints_key] = session.get(hints_key, 0) + 1
                hinted_steps = session.get(hinted_steps_key, [])
                if step not in hinted_steps:
                    session[hinted_steps_key] = [*hinted_steps, step]
                app.logger.info("Hint source=%s id=%s reason=%s",
                                hint.source, hint.hint_id, hint.reason)
            elif guess == history[step]:
                session[step_key] = step + 1
                return redirect(practice_url, 303)
            elif not error:
                misses = session.get(misses_key, [])
                if step not in misses:
                    session[misses_key] = [*misses, step]
                else:
                    repeated_misses = session.get(repeated_misses_key, [])
                    if step not in repeated_misses:
                        session[repeated_misses_key] = [*repeated_misses, step]
                error = ("Try again. Your output and operator stack are unchanged."
                         if activity.conversion else "Try again. Your stack is unchanged.")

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
    return render_template("lesson.html", tokens=tokens, current=current, step=step,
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
                           twin_offer=session.get(twin_offer_key),
                           twin_active=session.get(twin_active_key, False),
                           twin_unaided=(step - 1) not in (retried | hinted))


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
