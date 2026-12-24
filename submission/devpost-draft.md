# StackStep

**Track** · AI + Education

**Short description** · A local tutor for learning stacks and expression notation. Predict each stack state, get hints that leave the answer to you, and see your first-try accuracy.

## The problem and who it affects

When beginners evaluate an expression by hand, an incorrect final answer can hide where they went wrong. With postfix subtraction, a common mistake is using the first value popped as the left operand. A negative result can still be correct, so checking the sign alone cannot tell you whether you used the operands in the right order.

StackStep is designed for introductory computer science and data structures students, learners preparing for exams or interviews, and teaching labs with limited budgets. Students can practice at their own pace and use the follow-up to check whether they can apply the rule unaided. After setup, practice and hints can run offline. Local inference has no per-call API fee and sends no learner explanations to an external inference service.

## What it does

StackStep lets you practice postfix evaluation, prefix evaluation, infix-to-postfix conversion, and infix-to-prefix conversion. It highlights one token at a time and asks you to predict the full stack. During conversion, you predict both the operator stack and the output. You can use a built-in exercise or enter your own expression. A first try without a hint earns one point. A correct step with a hint by the second try earns 0.75, and an unaided second try earns 0.5. Every three hints cost half a point. I deliberately reward guided retries to encourage students to ask for help when stuck. The follow-up measures independent success separately.

Try `7 2 -` followed by `2 7 -`. Swapping the same two operands changes the result from `5` to `-5`. In both cases, the first pop is the right operand. After an incorrect prediction you can replay the pops in both notations. The app offers a follow-up with a different sign and magnitude, then checks whether you solve the target step independently. A session report groups retries and AI suggestions by topic and recommends a three-problem drill.

## How we built it

A Python simulator computes each expected state. All four modes support division. In the solving modes, Python grades exact quotients, identifies reversed operands and offers a fresh division problem. When you request a hint, local Qwen2.5 selects from approved hints. You can add a short explanation on subtraction, division or conversion operator steps. That lets the model distinguish issues such as precedence from confusion about which end of the output receives a popped operator. The app checks whether the learner solves the target step of a follow-up unaided. Flask validates the hint choice and uses a labeled preset if the local model is unavailable or its output is unusable.

The interface uses Flask templates, compiled Tailwind CSS and plain JavaScript. The operand replay uses the DOM API from `framer-motion/dom`. All styles, scripts, icons and fonts are served locally. After setup, I disconnected Wi-Fi and verified that Edge could reload all four modes, animate the stack and complete exercises with preset hints.

## What shipped during ForgeHacks

The Dec 21–24 review builds shipped the four practice modes and custom input, then added explanation-based local hints, operand replay, targeted follow-ups, session reports and division across all four modes. I also added correctness and model benchmarks, ran an informal learner check, and recorded a demo showing live Qwen hint selection and preset fallback.

## What learners tried

Three people tried StackStep informally and all finished both exercises. Two initially answered `-5` for `7 2 -`. On the follow-up `4 11 -`, one got `-7` immediately without help. The other reversed the operands again and finished after one hint. All three could later explain that `2` pops first and goes on the right in `7 2 -`. That gap between explaining the rule and applying it is why StackStep checks a fresh problem.

I replayed the two typed explanations locally after the sessions. Both accompanied the same wrong answer. One described operand placement and the other asked about pop order. Qwen and keyword rules each matched both expected hints. The preset matched one. The three sessions showed that participants could complete the flow and gave an early indication of how they applied the rule to a fresh problem. The notes do not identify which hints the learners saw. A controlled lab pilot could compare follow-up accuracy by hint strategy and use session exports to capture the hint source and fallback reason.

## What we verified

I confirmed that StackStep worked on a second device using the preset-only testing ZIP.

Ten simulated division walkthroughs passed across all four modes. They cover reversed operands, exact fractions, division by zero and `*` / `/` precedence ties. The scripts tested preset behavior through the same routes the app uses. The three learner sessions are reported separately.

On 17 scripted cases, the preset and Qwen each selected 17 relevant hints with zero tracked answers revealed. To test whether a learner's explanation could change the hint, I kept the incorrect prediction fixed and varied the explanation. The video shows two notes on the same wrong answer for postfix subtraction. One asks which value comes off first. The other describes using the top tile as the starting amount.

Codex wrote and labeled 42 synthetic cases. This comparison reused development data. A match means the selector returned the intended hint category or correctly declined to classify an unclear note.

| Cases | Preset | Enhanced keywords | Python + Qwen |
| --- | ---: | ---: | ---: |
| Subtraction | 6/18 | 17/18 | 17/18 |
| Conversion | 8/16 | 13/16 | 14/16 |
| Vague or unrelated | 0/8 | 4/8 | 7/8 |
| **Total** | **14/42** | **34/42** | **38/42** |

| Example | Enhanced keywords | Qwen |
| --- | --- | --- |
| Converting `a*b*c` to postfix. “I already removed the star but my answer starts with it.” | Selected an equal-precedence hint | Correctly selected an output-placement hint |
| Converting `(m-n)*k` to prefix. “Can you recommend a movie?” | Selected a group-boundary hint | Correctly declined to classify the note |

On conversion, Qwen alone matched three cases and keyword rules alone matched two. Of the seven correct unclear decisions, **four came from a shared Python safeguard** and **three came from Qwen**. The eight cases reused four phrases in two contexts. Qwen misread a football question in the conversion context as an output-placement question. Performance on new learner explanations remains open.

The test suite passed **52 tests**, including **1,000 generated expressions with zero mismatches** through both conversion-and-solve paths. Half of the generated expressions include division. StackStep reached the home page in about 25 seconds from a clean Windows copy in preset mode, with Python already installed and no model files.

I benchmarked the optional **1.12 GB** Qwen2.5-1.5B-Instruct model (**Q4_K_M**) on llama.cpp b13549 with an Intel Core i5-1235U, about 16 GiB of system RAM and no GPU offload. With the weights already on disk, the server took **1.8 s** to become ready and delivered its first hint **2.55 s** later. It peaked at **1.68 GiB** of resident memory. In separate 20-call warm runs, the medians were **393 ms** with an explanation and **509 ms** for a standard hint. The explanation path generated shorter replies (median **2 tokens vs. 11**), and prompt reuse also varied.

## Links

- [StackStep source code and README](https://github.com/shauryaparmar1611/StackStep)
- [Optional local Qwen setup on Windows](https://github.com/shauryaparmar1611/StackStep#run-with-local-ai-on-windows)
- [StackStep demo video on YouTube](https://youtu.be/y36VIt8TEbM). The recording shows live Qwen hint selection without requiring viewers to install the model.
