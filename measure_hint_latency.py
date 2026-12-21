"""Measure warm local hints through Flask's request handler."""

import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from app import app
from reasoning_fresh_cases import FRESH_GROUPS


def measure(model):
    measurements = {}
    with app.test_client() as client:
        app.config.update(TESTING=True, HINT_MODEL=model)
        client.post("/check", data={"cursor": "0-0", "prediction": "7"})
        client.post("/check", data={"cursor": "0-1", "prediction": "7 2"})
        notes = [note for _, _, _, _, cases in FRESH_GROUPS for _, note in cases]
        for name, inputs in (
            ("standard", [""] * 13),
            ("with_reasoning", notes[:13]),
        ):
            samples = []
            for trial, note in enumerate(inputs):
                fields = {"cursor": "0-2", "prediction": "-5", "reasoning": note}
                started = perf_counter()
                response = client.post("/hint", data=fields)
                elapsed = round((perf_counter() - started) * 1000, 1)
                if response.status_code != 200 or "Selected by local AI" not in response.get_data(as_text=True):
                    raise RuntimeError(f"{name} trial {trial + 1} did not return a live model hint")
                if trial:
                    samples.append(elapsed)
            measurements[name] = {"median_ms": round(median(samples), 1), "samples_ms": samples}
    return {
        "model": model,
        "warmups_per_path": 1,
        "exercise": "7 2 -",
        "standard_inputs": "same wrong prediction without a note",
        "reasoning_inputs": "same wrong prediction with different synthetic notes",
        "measurements": measurements,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = measure(args.model)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
