# StackStep · Expression practice

A local tutor for students learning stacks and expression notation. Solve postfix and prefix expressions step by step, or convert infix to postfix or prefix. A local AI model can choose an approved hint for predefined and custom expressions in every tab.

## Windows quick start

If you have a ZIP, extract it first. Open the StackStep folder and double-click Start.cmd. The launcher creates a private Python environment, installs Flask on first use (internet required), runs the tests and starts the local server. Open http://127.0.0.1:5000 and keep the terminal open. Stop with Ctrl+C.

If port 5000 is busy, set `$env:STACKSTEP_PORT = '5050'` in PowerShell before running `Start.cmd` or `app.py`, then open the address shown in the terminal.

Alternatively, open PowerShell inside the project folder and run these commands with Python 3.12 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe simulator.py
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe app.py
```

Expect three traces, then the test results. For simulator tests alone run `py -m unittest test_simulator`. A virtual environment keeps dependencies separate from your other projects.

## Walkthrough

The sun or moon button beside Restart lesson switches between dark and light themes. The browser saves this choice locally. Reduced motion settings disable the moving background and spring effects.

Each exercise shows the percentage of attempted steps solved on the first check. Hints are free. Amber segments mark steps that needed a retry. Switching modes keeps the current score for each mode, and starting a new exercise clears its score.

1. For 7 2 -, enter 7, then [7, 2]. Try [-5]. The minus sign and [7, 2] must stay put. Ask for a hint, then enter [5].
2. Choose Next exercise. Enter 3, then [3, 8], then [-5]. The negative result is correct because 8 is the right operand.
3. For 2 3 4 * +, enter [2], [2, 3], [2, 3, 4], [2, 12], [14]. Choose Practice again to reset.

Use the tabs at the top to switch activities. **Choose an example or enter your own** in each tab opens the expression picker.

| Tab | Try | What to predict at each step |
| --- | --- | --- |
| Postfix | `7 2 -` | The entire value stack, reading left to right. |
| Prefix | `- 7 2` | The entire value stack, reading right to left. |
| Infix to Postfix | `A + B * C` | The output and operator stack, reading left to right. Complete the final **End** step to get `A B C * +`. |
| Infix to Prefix | `A + B * C` | The output and operator stack, reading right to left. Add emitted tokens to the front. Complete the final **End** step to get `+ A * B C`. |

Solving supports space-separated signed integers and `+`, `-`, `*`. Conversion also supports names such as `total` and parentheses. A sign on a number must touch the digits, as in `-2`. Infix spacing is optional, and operators at the same precedence group from the left.

## How it works

- simulator.py copies the value stack after each token. Postfix pops the right operand first. Prefix pops the left operand first.
- conversion.py tokenizes infix expressions and traces changes to the output and operator stack. A conversion step advances when both predictions match.
- app.py computes the traces on the server. The signed session cookie stores each activity's progress, selected example and custom expression if one is active. The form identifies the displayed step so stale submissions cannot skip ahead. Hints leave progress in place.
- hints.py sends the lesson context, a fixed observation label, the learner's help choice and the allowed hint IDs and wording to the local model. For custom expressions, the context describes features such as operator type, scan direction and stack depth. The custom expression, names, operand values and raw predictions stay in Flask. Python validates the returned ID and shows its preset text.
- hint_examples.py supplies checked examples that pair a situation with an appropriate hint ID. For example, a reversed prefix subtraction gets an operand-order clue that puts the first pop on the left. Python computes whether the prediction matches and sends that status with the context. It narrows the choices using the recognized mistake or requested help, then rejects IDs outside that list. The examples contain rules and hint IDs without operand values or worked answers.
- templates/lesson.html and static/ provide the responsive page. JavaScript selects a previous guess for editing and guards against double clicks.
- Each activity remembers its own progress when you switch modes. Browser windows in the same session share that progress. Restarting Flask resets sessions.

## Run with local AI on Windows

The local model uses llama.cpp and Qwen2.5-1.5B-Instruct Q4_K_M. On a fresh copy, extract the Windows x64 CPU archive into `.stackstep-model\llama` and save the GGUF into `.stackstep-model`. The downloads are available from [llama.cpp build b13549](https://github.com/ggml-org/llama.cpp/releases/tag/b13549) and the [Qwen model repository](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51). The folder is ignored by Git.

In a PowerShell window in the StackStep folder, start the model server and leave it running.

```powershell
.\.stackstep-model\llama\llama-server.exe --model .stackstep-model\qwen2.5-1.5b-instruct-q4_k_m.gguf --alias qwen2.5-1.5b-instruct-q4_k_m --host 127.0.0.1 --port 8080 --ctx-size 2048 --threads 4 --n-gpu-layers 0
```

In a second PowerShell window, configure and start StackStep.

```powershell
$env:STACKSTEP_MODEL = 'qwen2.5-1.5b-instruct-q4_k_m'
.\Start.cmd
```

In any tab, **Selected by local AI** identifies a valid model choice. Stop the model server and request another hint to see **Preset hint (fallback)**. A timeout, malformed response, or invalid ID also uses the fallback. To start entirely in preset mode, clear the setting before running `Start.cmd`.

```powershell
Remove-Item Env:STACKSTEP_MODEL -ErrorAction SilentlyContinue
```

Run the approved comparison against the same live model with:

```powershell
.\.venv\Scripts\python.exe evaluate_hints.py --model qwen2.5-1.5b-instruct-q4_k_m --output hint-evaluation.json
```

## Four-tab hint evaluation

The [initial four-tab run](practice-hint-evaluation.json) covered ten synthetic cases, with predefined and custom input in every tab. The cases include operand reversal, operator precedence, parentheses and the final operator-stack flush. Each case checks that the wrong submission and hints preserve progress, then verifies that the correct retry advances.

Qwen selected a relevant hint on 10/10 cases. The preset fallback also scored 10/10. The hint text gave no tracked answer in either path. These cases measure whether a hint addresses the step or mistake. The comparison did not measure learner improvement.

```powershell
.\.venv\Scripts\python.exe evaluate_practice_hints.py --model qwen2.5-1.5b-instruct-q4_k_m --output practice-hint-evaluation.json
```

The [reliability check](hint-reliability-evaluation.json) reran those ten cases and added seven expressions distinct from the prompt examples. With the checker-provided status and checked examples in place, Qwen and the preset fallback each selected a relevant hint in 17/17 cases and exposed zero tracked answers. All 26 Python tests passed, and all four tabs provided preset hints and accepted a correct retry after the model server was stopped.

```powershell
.\.venv\Scripts\python.exe evaluate_practice_hints.py --model qwen2.5-1.5b-instruct-q4_k_m --include-check-cases --output hint-reliability-evaluation.json
```

## Milestone 3 evaluation

One CPU run per case on Windows with Qwen2.5-1.5B-Instruct Q4_K_M and llama.cpp b13549. See the [approved rubric](milestone3-review.md) and the [raw final outcomes](hint-evaluation.json).

| Selector | Relevant hints | Answer spoilers |
| --- | ---: | ---: |
| Fixed hint per operation | 10/10 | 0 |
| Direct menu mapping | 10/10 | 0 |
| Local model, final run | 10/10 | 0 |

The [initial model run](hint-evaluation-initial.json) selected relevant hints on 3/10 cases. It often picked a clue about retaining lower entries when there were none. Codex narrowed the choice list when the stack has no entries to preserve and clarified the prompt, then reran the same cases. All ten final responses were from the real model. The model tied both baselines on this same case set. For the valid negative prediction case, it chose the general subtraction clue, which the approved rubric accepts.

All 16 Python tests passed, including when run through `Start.cmd`. The launcher served the lesson on port 5000. Playwright completed the lesson and checked menu behavior and scroll restoration in Edge at both 1280 and 375 pixels wide in preset mode. A live Flask test verified the model hint and a correct retry. The flow also passed with the model server stopped. Timeout, malformed output and invalid IDs were exercised with mocks, separately from the scored comparison.

## Optional browser test

Playwright is only for automated browser tests. The script starts its own temporary server in preset mode.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe browser_check.py
```

## Editing the interface

The ready-to-use CSS, JavaScript and DM Sans font are bundled in `static/`. To edit the design, change `frontend/style.css`, `frontend/ui.js` or the template. With Node.js installed, rebuild Tailwind CSS and the Framer Motion and Lucide bundle from the project directory.

```powershell
npm.cmd ci
npm.cmd run build
```

Restart StackStep after rebuilding so Flask serves the new asset versions.

## Build record

A clean Windows copy with Python 3.14.2 and no existing virtual environment passed all 28 tests through `Start.cmd`. Edge completed a Postfix exercise. A second run used the previously downloaded llama.cpp archive and Qwen weights provisioned in the clean copy. Edge showed a local AI hint, switched to the preset hint after the model stopped, and accepted the correct retry. Port 5050 was used because port 5000 was occupied.

The [learner-check guide](learner-check.md) describes a short observation session for beginners. A scripted walkthrough verified both subtraction examples. Human learner observations are pending.

The student specified the learning flow, first two examples, stack convention and scope. ChatGPT generated the simulator, Flask app, interface, tests, launcher and documentation, chose the third example and ran the tests. All 12 Python tests passed in the Linux workspace. Automated Chromium runs at 1280 and 375 pixels completed all exercises, hint, retry and reset. The student reported running `Start.cmd` on Windows, passing all 12 tests and starting Flask on port 5000.

Codex reproduced the scroll jump on Windows and updated the lesson page to restore the scroll position after an answer or hint. All 12 Python tests passed again. Playwright ran the full lesson and reset in headless Microsoft Edge at 1280 and 375 pixels wide, verifying scroll position after Enter, Check answer, Get a hint and a correct retry.

The student approved the hint bank, ten evaluation cases and scoring rules in [the Milestone 3 review](milestone3-review.md). Codex implemented the model call, menu, ID validation, fallback, tests and evaluation runner. The comparison scores hint relevance and answer disclosure on synthetic cases. No learner outcomes were measured.

The student requested four labeled tabs, two-line explanations and a choice of predefined or custom exercises in each tab. Codex added and tested Prefix and custom solving first, then added the two conversion activities and checked custom input and tab navigation in Edge at 1280 and 375 pixels wide. All 22 Python tests passed.

The student requested local AI hints in all tabs for predefined and custom input. Codex added contextual hint selection, tested that custom content stays out of model requests, and ran the ten-case Qwen comparison. All 24 Python tests passed.

The student requested a more colorful interface and grading. Codex added a distinct theme for each activity and first-try scores per exercise. All 27 Python tests passed, and Edge completed the four-tab flow at 1280 and 375 pixels wide.
