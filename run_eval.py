"""Reproduce synthetic comparisons and measure the live local hint paths."""
import argparse
from collections import Counter
from dataclasses import replace
import json
from math import ceil
from pathlib import Path
import re
from statistics import median
from time import perf_counter

from activities import ACTIVITIES
from app import parse_conversion
from evaluate_conversion_reasoning import CHECK_CASES
from hints import benchmark_trace, conversion_hint_context, hint_context, select_hint, vague_note
from reasoning_fresh_cases import FRESH_GROUPS
from simulator import trace

MODEL = "qwen2.5-1.5b-instruct-q4_k_m"


def keywords(context):
    note = context.reasoning.lower().replace("’", "'")
    if vague_note(note):
        return "unclear"
    # Discard claims of confidence and explicit denials before matching terms.
    note = re.sub(r"\b(?:i (?:already )?(?:know|understand|get)|no issue|didn't swap|did not swap)\b[^.,;?!]*", "", note)
    note = re.sub(r"[^.,;?!]*(?:is fine|makes sense|is clear)\b", "", note)
    if getattr(context, "token", None) == "-":
        if re.search(r"negative|positive|magnitude|distance|gap|calculate|result|answer|arithmetic|sign of", note):
            return "subtract_calculation"
        if re.search(r"which (?:end|value|tile|one)|comes? (?:off|out)|pop from|top of|oldest|newest|unstack|grab|pull from", note):
            return "pop_top"
        return context.reasoning_hints["B"]
    for label, pattern in (
        ("D", "output|front|append|write|wrote|letters|which side|answer line|go last|behind"),
        ("C", "bracket|paren|group|curved|underneath|outside"),
        ("B", "same|equal|level|tie|matching"),
    ):
        if label in context.reasoning_hints and re.search(pattern, note):
            return context.reasoning_hints[label]
    return context.fallback_id


def cases():
    for _, prefix, expression, wrong, examples in FRESH_GROUPS:
        history = trace(expression, prefix=prefix)
        context = hint_context(expression.split(), 0 if prefix else 2, history[-2], [wrong],
                               history[-1], "decide", prefix=prefix, custom=True)
        for goal, note in examples:
            label = {"pop": "A", "placement": "B", "calculation": "C"}[goal]
            case = replace(context, reasoning=note)
            yield "subtraction", expression, case, case.reasoning_hints[label]
    arithmetic = context
    for mode, expression, step, wrong, notes in CHECK_CASES:
        activity = ACTIVITIES[mode]
        tokens, history = activity.solve(expression)
        token = tokens[-1-step] if activity.reverse else tokens[step]
        context = conversion_hint_context(token, history[step-1], parse_conversion(*wrong),
                                          history[step], "decide", prefix=activity.reverse)
        for expected, note in notes:
            yield "conversion", expression, replace(context, reasoning=note), expected
    for example, expression in ((arithmetic, "- 17 28"), (context, expression)):
        for note in ("idk", "I guessed", "Who won the football match?", "Can you recommend a movie?"):
            yield "unclear", expression, replace(example, reasoning=note), "unclear"


def measure(context, model, prompts):
    metadata = {}
    token = benchmark_trace.set(metadata)
    try:
        start = perf_counter()
        choice = select_hint(context, model=model)
        elapsed = round(1000 * (perf_counter() - start), 1)
    finally:
        benchmark_trace.reset(token)
    request = metadata.get("request")
    prompt = None
    if request:
        system = request["messages"][0]["content"]
        prompt = prompts.setdefault(system, len(prompts))
    usage = metadata.get("usage") or {}
    timings = metadata.get("timings") or {}
    return dict(ms=elapsed, source=choice.source, reason=choice.reason, hint=choice.hint_id,
                raw=choice.raw_response, prompt=prompt, input_tokens=usage.get("prompt_tokens"),
                output_tokens=usage.get("completion_tokens"), evaluated_tokens=timings.get("prompt_n"))


def run(model, cold_path):
    prompts = {}
    base = hint_context(["7", "2", "-"], 2, [7, 2], [-5], [5], "decide")
    notes = [note for *_, examples in FRESH_GROUPS for _, note in examples]
    latency = {}
    for path in (cold_path, "standard" if cold_path == "note" else "note"):
        samples = [measure(replace(base, reasoning=notes[i % len(notes)] if path == "note" else ""),
                           model, prompts) for i in range(21)]
        times = sorted(s["ms"] for s in samples[1:] if s["source"] == "model")
        if not times:
            raise RuntimeError("No live samples. Check the local model server.")
        latency[path] = dict(first=samples[0], warm=samples[1:], live=len(times),
                             p50_ms=median(times), p95_ms=times[ceil(.95 * len(times))-1])
    rows = []
    matrices = {}
    for group, expression, context, expected in cases():
        sample = measure(context, model, prompts)
        actual = sample["hint"] if sample["source"] == "model" else (
            "unclear" if sample["reason"] == "unclear" else "fallback")
        predictions = dict(preset=context.fallback_id, keywords=keywords(context), selector=actual)
        rows.append(dict(group=group, expression=expression, prefix=context.prefix,
                         note=context.reasoning, expected=expected, predictions=predictions, **sample))
        for method, predicted in predictions.items():
            counts = matrices.setdefault(group, {}).setdefault(method, {}).setdefault(expected, Counter())
            counts[predicted] += 1
    summary = {}
    for group, methods in matrices.items():
        summary[group] = {}
        for method, matrix in methods.items():
            summary[group][method] = {label: [counts[label], sum(counts.values())]
                                      for label, counts in matrix.items()}
            print(group, method, sum(counts[label] for label, counts in matrix.items()))
    return dict(model=model, first_path=cold_path, latency=latency, prompts=list(prompts),
                per_label_correct_total=summary, confusion=matrices, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--first", choices=("standard", "note"), default="standard")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.model, args.first), indent=2) + "\n", encoding="utf-8")
