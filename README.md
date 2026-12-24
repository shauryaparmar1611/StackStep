# StackStep · Expression practice

A local tutor for stack-based expression practice. Predict each step in Postfix, Prefix, Infix to Postfix, or Infix to Prefix. All four modes support division and custom expressions. Python grades each step, and optional local Qwen selects approved hints.

[Watch the 2:48 demo](https://youtu.be/y36VIt8TEbM) · [Windows quick start](#windows-quick-start) · [Learner check](#informal-learner-check) · [Hint evaluation](#current-hint-evaluation)

![StackStep home screen showing all four learning modes](submission/images/01-stackstep-home.png)

See the [side-by-side Qwen hint comparison](submission/images/03-live-qwen-hint-comparison.png), an [exact-fraction division exercise](submission/images/07-exact-fraction-division.png), or the [full submission image gallery](submission/images).

## Windows quick start

You need Python 3.12 or newer with the Windows `py` launcher. The first launch needs internet access to install Flask. Practice and preset hints work without downloading a model.

1. Extract the ZIP or open the StackStep project folder.
2. Double-click `Start.cmd`. It creates a virtual environment, installs Flask, runs the tests, and starts StackStep.
3. Open [StackStep on localhost](http://127.0.0.1:5000) and select **Postfix**. For `7 2 -`, submit `7`, then `7 2`, then try `-5`. Select **Get a hint** to see **Preset hint (fallback)**, then submit `5` to finish.

Keep the launcher window open while practicing. Press Ctrl+C to stop it. If port 5000 is busy, set `$env:STACKSTEP_PORT = '5050'` in PowerShell, run `.\Start.cmd`, and use the displayed address.

The project author confirmed that StackStep worked on a second device using the preset-only testing ZIP.

Alternatively, open PowerShell inside the project folder and run these commands with Python 3.12 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe simulator.py
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe app.py
```

Expect three traces, then the test results. For simulator tests alone run `py -m unittest test_simulator`. A virtual environment keeps dependencies separate from your other projects.

A clean-copy run from the review branch reached the home page in **24.6 seconds** on Windows with Python 3.14.2 already installed. That included creating the virtual environment, fetching Flask dependencies with the pip cache disabled, and passing all 35 tests. Edge received a preset hint and completed the exercise in **25.9 seconds** from launch using scripted inputs. The clean folder had no model files.

## Walkthrough

StackStep opens to a home page with links to all four practice modes. Choose a mode to begin and use the StackStep logo to return home.

The sun or moon button beside Restart lesson switches between dark and light themes. The browser saves this choice locally. Reduced motion settings disable the moving background and spring effects.

**Why did you choose that?** is optional on subtraction, division, and conversion operator steps with a pending operator or parenthesis. With **Help me decide**, Get a hint sends up to 240 characters of explanation to the local model. For conversion, the model can identify confusion about precedence, ties, group boundaries, or the end of the output. Python checks whether the selected hint applies to that step. Flask keeps the note out of the session.

After an incorrect binary step or at completion, use **Replay** or **Compare** to watch the top two values move into their operand positions. Comparisons show the current operation with its evaluated operands. Prefix pops left first and postfix pops right first. Reduced-motion mode shows the final positions immediately.

The model status checks the configured local model list on page load and periodically while visible. A particular request can still time out or return an invalid choice. Check the label under each hint for its actual source. For vague notes, the app can ask for clarification while showing a preset.

When a hint suggests a practice topic, take the offered follow-up or finish first. **Session report** counts checked attempts and first-try accuracy for the current mode. It shows related retries and AI suggestions separately. The highest combined count selects a three-problem drill, with AI suggestions breaking ties. These are practice recommendations, not verified diagnoses. Each drill checks the target step for hints and retries, including intermediate conversion steps.

If a subtraction or division prediction matches the reversed calculation, StackStep gives a free reminder about the first pop and offers a follow-up with the same operator. After a reversal on `7 2 -`, for example, the follow-up is `4 11 -`. A division follow-up can switch from a quotient above one to a quotient below one. Finish the current exercise first or take the follow-up immediately. A reversed result alone cannot establish why the learner made the mistake.

Reports use session storage in this tab. Open **Save or clear session data** in the report. **Download session JSON** and **Download attempts CSV** include expressions, graded attempts, hint text and source, scores and target outcomes across modes. Use an optional tester code such as T1. To include future checked answers, conversion stack predictions and notes submitted with hints, enable recording before practising and keep it on for download. Turning it off omits those fields from the download. **Clear session report** removes the stored report across modes. Review the file before sharing it.

| Correct attempt | Unaided | With a hint |
| --- | ---: | ---: |
| First | 1 | 0.75 |
| Second | 0.5 | 0.75 |
| Third or later | 0 | 0.5 |

Guided retries deliberately earn extra credit to encourage students to ask for help when stuck. Every three hints in an exercise deduct 0.5 points, with a minimum score of zero. The report tracks independent success on follow-up steps separately.

1. For 7 2 -, enter 7, then [7, 2]. Try [-5]. The minus sign and [7, 2] must stay put. Ask for a hint, then enter [5].
2. Choose Next exercise. For `2 7 -`, enter 2, then [2, 7], then [-5]. The same two values have swapped places. Now 7 pops first and goes to the right of the minus sign.
3. For 2 3 4 * +, enter [2], [2, 3], [2, 3, 4], [2, 12], [14]. Choose Practice again to reset.

Use the tabs at the top to switch activities. **Choose an example or enter your own** in each tab opens the expression picker.

| Tab | Try | What to predict at each step |
| --- | --- | --- |
| Postfix | `7 2 -` | The entire value stack, reading left to right. |
| Prefix | `- 7 2` | The entire value stack, reading right to left. |
| Infix to Postfix | `A + B * C` | The output and operator stack, reading left to right. Complete the final **End** step to get `A B C * +`. |
| Infix to Prefix | `A + B * C` | The output and operator stack, reading right to left. Add emitted tokens to the front. Complete the final **End** step to get `+ A * B C`. |

Solving supports space-separated signed integers and `+`, `-`, `*`, `/`. Division keeps results exact. Enter a fraction such as `1/3` or an equivalent terminating decimal such as `0.25` for `1/4`. Solving rejects division by zero. Conversion also supports names such as `total` and parentheses, and only checks expression structure. A sign on a number must touch the digits, as in `-2`. Infix spacing is optional. Multiplication and division share precedence and group from the left, so `24 / 3 * 2` converts to `24 3 / 2 *` or `* / 24 3 2`.

## How it works

![StackStep architecture showing the browser, Flask, Python grading, optional local Qwen, preset fallback, and session report](submission/images/06-stackstep-architecture.png)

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

### Local hint response time

On a Windows laptop with an Intel Core i5-1235U, llama.cpp b13549 ran Qwen2.5-1.5B-Instruct Q4_K_M on four CPU threads. The median Flask hint response was **505 ms** for a standard hint and **363 ms** for a hint with a learner explanation. Each median uses 12 live responses after one warm-up for that path. These timings include the local request to the model, validation, and Flask rendering. They exclude model startup and browser rendering. [Raw latency samples](hint-latency.json)

On a newly launched model process, Windows reported **1.63 GiB** resident at readiness and **1.68 GiB** peak resident memory during the hint checks. Readiness took **1.8 s**, and the first live Flask hint request after readiness took **2.55 s**. This run used a 1.12 GB GGUF already on disk, about 16 GiB of system RAM, and zero GPU layers. The 24.6-second clean Windows quickstart was a separate preset-only path for users without model files. It timed installing Flask and opening the app. [Cold-start and memory measurements](local-model-profile.json)

With the model running, repeat the measurement with:

```powershell
.\.venv\Scripts\python.exe measure_hint_latency.py --model qwen2.5-1.5b-instruct-q4_k_m --output .stackstep-model/hint-latency-rerun.json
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

## Learner-explanation evaluation

The [frozen cases](reasoning_cases.py) define 28 synthetic notes. Within each expression, the wrong stack stays identical while the explanation varies. A match means the selected hint addresses the labeled difficulty: deciding what pops first, placing an operand, or calculating a signed difference. Four expressions were held out as a separate 14-case group. The comparison used the checker-driven preset, fixed keyword rules on the note, and local Qwen with the note and approved hint choices.

| Method | Development | Held-out expressions |
| --- | ---: | ---: |
| Preset | 5/14 | 5/14 |
| Keyword rules | 10/14 | 13/14 |
| Local Qwen | 5/14 | 5/14 |

The first prompt gave Qwen the checker observation, the approved hints, and the learner note in one request. It chose operand placement for all 28 cases. Reversing the hint and schema order changed some choices with the same note, which showed that the selection depended partly on option order. The [original per-case results](reasoning-hint-evaluation.json) record that run. The command below runs the current prompt.

```powershell
.\.venv\Scripts\python.exe evaluate_reasoning.py --model qwen2.5-1.5b-instruct-q4_k_m --output .stackstep-model/reasoning-rerun.json
```

The revised prompt classifies the note as a question about popping, operand placement, or arithmetic. Python maps the label to a valid hint for the current mode and uses the preset fallback if the model output cannot be parsed. The revised prompt matched 12/14 of the original development cases. Codex wrote and labeled the [18 fresh synthetic cases](reasoning_fresh_cases.py) before testing the revised prompt on them. They cover new expressions with six cases per hint category. The original keyword rules and preset were used unchanged.

| Method | Fresh cases |
| --- | ---: |
| Preset | 6/18 |
| Keyword rules | 7/18 |
| Local Qwen, revised prompt | 17/18 |

The [fresh per-case results](reasoning-fresh-evaluation.json) include choices, misses and fallback status. Qwen selected all three hint categories and returned all 18 responses without fallback. Its one miss treated “the result needed a dash” as operand placement. This is an evaluation of hint relevance on synthetic notes.

Two selected examples illustrate the distinction in a live walkthrough. Both used the same wrong prediction, `[-5]`, at the subtraction step of `7 2 -`.

| Learner note | Qwen selected | Keyword rules selected |
| --- | --- | --- |
| I got the subtraction part but i can never tell which comes off first. | Pop order | Operand placement |
| My arithmetic is fine. I treated the top tile as the amount I start with. | Operand placement | Arithmetic |

Both requests returned live AI hints in the same exercise. The [demo script](submission/demo-script.md) shows how to reproduce the comparison. These are illustrative examples rather than additional cases in the scored benchmark.

```powershell
.\.venv\Scripts\python.exe evaluate_reasoning.py --model qwen2.5-1.5b-instruct-q4_k_m --suite fresh --output reasoning-fresh-evaluation.json
```

The correctness suite checks 500 seeded expressions against Python's parser and arithmetic. Each goes through both infix conversions and their corresponding solvers, with zero mismatches. Separate tests cover empty and malformed custom input, extra whitespace, and signed multi-digit operands.

### Conversion reasoning

After the [development run](conversion-reasoning-evaluation.json), the original prompt missed two output placement questions and one group boundary on [eight additional notes](conversion-reasoning-fresh.json). Python now narrows the model's choices using the operator stack. Short examples distinguish deciding **whether to pop** from deciding **where to write** a popped operator. The preset can also detect a disturbed group boundary or operators emitted at the wrong end with an otherwise correct stack.

| Synthetic notes | Original Qwen | Revised Qwen | Original preset | Revised preset |
| --- | --- | --- | --- | --- |
| [Development rerun](conversion-dev-retest.json) | 10/12 | 12/12 | 4/12 | 6/12 |
| [Eight reused for tuning](conversion-retest.json) | 5/8 | 8/8 | 3/8 | 4/8 |
| Separate comparison, [before](conversion-check-before.json) and [after](conversion-check-after.json) | 9/16 | 14/16 | 6/16 | 8/16 |

Codex wrote and labeled the 16 comparison notes before either run. Each pair shares a wrong prediction but calls for different hints. A match requires the intended hint ID. Qwen gets credit only for live selections (one fallback before, none after). The original aggregate was visible during development. Only the first 20 notes were used to tune examples. A preset that ignores the note can match at most one per pair. The revised model confused automatic popping with output placement and missed a placement question that mentioned equal rank. These small synthetic tests measure hint selection, not learner progress.

```powershell
.\.venv\Scripts\python.exe evaluate_conversion_reasoning.py --model qwen2.5-1.5b-instruct-q4_k_m --fresh --output .stackstep-model/conversion-rerun.json
.\.venv\Scripts\python.exe evaluate_conversion_reasoning.py --model qwen2.5-1.5b-instruct-q4_k_m --check --output .stackstep-model/conversion-check.json
```

## Informal learner check

Three people with different levels of stack experience each completed two postfix exercises. All three later explained that in `7 2 -`, the top value `2` pops first and goes on the right of the minus sign.

| Exercise | Correct on first subtraction attempt | Hints used | Finished |
| --- | --- | --- | --- |
| First, `7 2 -` | 1/3 | 3 | 3/3 |
| Second, `4 11 -` twice and `3 8 -` once | 2/3 | 1 | 3/3 |

Nobody requested a hint before answering the second subtraction. Of the two who initially answered `-5` on `7 2 -`, one solved `4 11 -` independently on the first try. The other answered `7`, used one hint and finished. This small [informal check](learner-check.md) shows why we ask for both an explanation and another prediction. The exercises differed and there was no control group, so the results cannot establish what caused the change.

**Separate replay of two learner notes.** The session records gave expected hint categories but did not identify the hints actually shown or their source. We replayed both notes locally with the same prediction of `-5` and the default help setting. Qwen2.5-1.5B and the enhanced keyword rules each matched both labels (2/2). The preset matched 1/2. It chose operand placement for both, missing the question about pop order. The third participant supplied no note. These results are separate from the 42 synthetic cases below.

## Simulated division walkthroughs

Ten scripted cases exercise the same Flask routes a learner uses, with the local model disabled to check preset behavior. Each case starts with a fresh session. These are authored test scenarios and are separate from the three informal learner sessions and the synthetic hint-selection benchmark.

| Case | Mode and expression | Scripted mistake | Verified outcome |
| --- | --- | --- | --- |
| S01 | Postfix `8 2 /` | Entered `0.25` | Right-side first-pop hint, then accepted `4` |
| S02 | Prefix `/ 8 2` | Entered `1/4` | Left-side first-pop hint, then accepted `4` |
| S03 | Postfix `1 3 /` | Rounded to `0.33` | Division procedure hint, then accepted exact `1/3` |
| S04 | Prefix `/ -7 2` | Entered `-2/7` | Left-side first-pop hint, then accepted `-3.5` |
| S05 | Postfix `0 8 /` | Entered `1/0` | Denominator error, then accepted `0` |
| S06 | Prefix `/ 8 - 2 2` | Submitted a zero-divisor expression | Rejected it before starting the exercise |
| S07 | Infix to Postfix `A/B*C` | Kept `/` on the stack at the tie | Equal-precedence hint, then reached `A B / C *` |
| S08 | Infix to Prefix `A/B*C` | Popped `*` at the tie | Equal-precedence hint, then reached `* / A B C` |
| S09 | Infix to Postfix `A/B/C` | Kept both divisions on the stack at the tie | Equal-precedence hint, then reached `A B / C /` |
| S10 | Infix to Prefix `A/B/C` | Popped the first scanned division at the tie | Equal-precedence hint, then reached `/ / A B C` |

All ten cases passed. Nine completed the exercise after the scripted retry. The zero-divisor expression was rejected as expected. Run both walkthrough tests with `python -m unittest test_practice.PracticeTests.test_simulated_division_solving_walkthroughs test_practice.PracticeTests.test_simulated_division_conversion_walkthroughs`.

## Current hint evaluation

Run the following on two freshly started local model processes, restarting the model between commands. The first path gets the first request after startup. Each path then measures 20 warm selector calls with a monotonic clock. The comparison reuses development data. The new keyword baseline includes synonyms, simple negation handling and conversion rules.

```powershell
.\.venv\Scripts\python.exe run_eval.py --first standard --output .stackstep-model/standard.json
.\.venv\Scripts\python.exe run_eval.py --first note --output .stackstep-model/note.json
```

| Synthetic set | Preset | Stronger keywords | StackStep selector |
| --- | --- | --- | --- |
| Subtraction | 6/18 | 17/18 | 17/18 |
| Conversion | 8/16 | 13/16 | 14/16 |
| Vague or unrelated messages | 0/8 | 4/8 | 7/8 |
| All synthetic cases | 14/42 | 34/42 | 38/42 |

**What does the optional 1.12 GB model add?** Qwen can interpret free-text explanations locally. On 34 specific notes it matched 31 intended hints, compared with 30 for stronger keyword rules. The largest difference came from recognizing unrelated questions. The keyword baseline is an evaluation tool. The app uses presets when the model is unavailable.

The eight unclear cases repeat four phrases in two contexts. Both methods used the same Python check for “idk” and “I guessed”, accounting for four correct decisions each. Of the four remaining cases, Qwen declined to classify three and the keyword rules declined none. Qwen misread a football question as an output-placement question in conversion. The 7/8 figure combines Python and Qwen. These small, reused samples leave performance on new student phrasing open.

The [standard-first run](evaluation-standard.json) and [note-first run](evaluation-note.json) include prompts, response labels, confusion counts, per-category matches, token counts and latency samples. The model and CPU configuration are in the [machine profile](local-model-profile.json). First calls took 3.82 seconds for standard and 2.82 seconds for notes after model readiness. In their respective first runs the warm medians were **509 ms** for standard hints and **393 ms** for notes, with p95 of 806 and 695 ms. (The note classifier generated a median of 2 tokens versus 11 for standard JSON replies. Prompt reuse also varied, so the timing gap cannot be attributed to one factor.)

For the optional browser tests install Playwright in the development environment and set CHROMIUM_PATH to the Edge executable. Run browser_check.py for the original preset flow and browser_practice.py for replay, reports, downloads and drills. The latter also supports STACKSTEP_MODEL with a running local server.

### Why the 1.12 GB download?

I compared three local models with the same prompts and 42 synthetic cases on this laptop. Each ran in a fresh llama.cpp process on four CPU threads. Times below are the median of 20 warm selector calls per path in this comparison. Peak RAM is the model server's Windows peak working set.

| Qwen2.5 Instruct | Download | Matched | Standard | With note | Peak RAM | Demo hints |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.5B Q4_K_M | 1.12 GB | 38/42 | 615 ms | 425 ms | 1.71 GiB | 3/3 |
| 1.5B Q2_K | 753 MB | 26/42 | 379 ms | 593 ms | 0.84 GiB | 2/3 |
| 0.5B Q4_K_M | 491 MB | 18/42 | 353 ms | 293 ms | 0.54 GiB | 1/3 |

The smallest model chose arithmetic for every subtraction note. The 753 MB model chose output placement for every conversion note. The 1.5B Q4_K_M model preserved all three demo hints, so it remains the recommended download. All totals include the same four Python guard decisions. [Per-case results, demo checks and timing samples](model-comparison.json)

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

The Flask templates load compiled Tailwind CSS, bundled JavaScript, Lucide icons and DM Sans from `static/`. The vanilla JavaScript in `frontend/ui.js` imports `animate` and `hover` from `framer-motion/dom`, the DOM entry point of framer-motion 12.43.0. It runs without React.

After setup, Edge reloaded the home page and all four modes with Wi-Fi disconnected, the browser cache disabled and external requests blocked. The preset flow passed at 1280 and 375 pixels, including real tile movement on desktop and reduced motion at phone width. To repeat the checks, run `browser_practice.py` as described above. Initial dependency installation and optional model downloads require internet access.

To edit the design, change the frontend sources or templates. With Node.js installed, rebuild the local assets from the project directory.

```powershell
npm.cmd ci
npm.cmd run build
```

Restart StackStep after rebuilding so Flask serves the new asset versions.

## Build record

A clean Windows copy with Python 3.14.2 and no existing virtual environment passed all 28 tests through `Start.cmd`. Edge completed a Postfix exercise. A second run used the previously downloaded llama.cpp archive and Qwen weights provisioned in the clean copy. Edge showed a local AI hint, switched to the preset hint after the model stopped, and accepted the correct retry. Port 5050 was used because port 5000 was occupied.

A scripted walkthrough verified both subtraction examples. The [informal learner check](#informal-learner-check) records three subsequent sessions.

The student specified the learning flow, first two examples, stack convention and scope. ChatGPT generated the simulator, Flask app, interface, tests, launcher and documentation, chose the third example and ran the tests. All 12 Python tests passed in the Linux workspace. Automated Chromium runs at 1280 and 375 pixels completed all exercises, hint, retry and reset. The student reported running `Start.cmd` on Windows, passing all 12 tests and starting Flask on port 5000.

Codex reproduced the scroll jump on Windows and updated the lesson page to restore the scroll position after an answer or hint. All 12 Python tests passed again. Playwright ran the full lesson and reset in headless Microsoft Edge at 1280 and 375 pixels wide, verifying scroll position after Enter, Check answer, Get a hint and a correct retry.

The student approved the hint bank, ten evaluation cases and scoring rules in [the Milestone 3 review](milestone3-review.md). Codex implemented the model call, menu, ID validation, fallback, tests and evaluation runner. That milestone measured hint relevance and answer disclosure on synthetic cases.

The student requested four labeled tabs, two-line explanations and a choice of predefined or custom exercises in each tab. Codex added and tested Prefix and custom solving first, then added the two conversion activities and checked custom input and tab navigation in Edge at 1280 and 375 pixels wide. All 22 Python tests passed.

The student requested local AI hints in all tabs for predefined and custom input. Codex added contextual hint selection, tested that custom content stays out of model requests, and ran the ten-case Qwen comparison. All 24 Python tests passed.

The student requested a more colorful interface and grading. Codex added a distinct theme for each activity and first-try scores per exercise. All 27 Python tests passed, and Edge completed the four-tab flow at 1280 and 375 pixels wide.
