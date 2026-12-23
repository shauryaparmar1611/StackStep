# StackStep

**Track** · AI + Education

**Short description** · A local tutor for learning stacks and expression notation. Predict each stack state, get hints that leave the answer to you, and see your first-try accuracy.

## The problem

When beginners evaluate an expression by hand, an incorrect final answer can hide where they went wrong. With postfix subtraction, a common mistake is using the first value popped as the left operand. A negative result can still be correct, so checking the sign alone cannot tell you whether you used the operands in the right order.

## What it does

StackStep lets you practice postfix evaluation, prefix evaluation, infix-to-postfix conversion, and infix-to-prefix conversion. It highlights one token at a time and asks you to predict the full stack. During conversion, you predict both the operator stack and the output. You can use a built-in exercise or enter your own expression. A first try without a hint earns one point. A correct step with a hint by the second try earns 0.75, and an unaided second try earns 0.5. Every three hints cost half a point. I deliberately reward guided retries to encourage students to ask for help when stuck. The follow-up measures independent success separately.

Try `7 2 -` followed by `2 7 -`. Swapping the same two operands changes the result from `5` to `-5`. In both cases, the first pop is the right operand. After an incorrect prediction you can replay the pops in both notations. The app offers a follow-up with a different sign and magnitude, then checks whether you solve the target step independently. A session report groups retries and AI suggestions by topic and recommends a three-problem drill.

## How we built it

A Python simulator computes each expected state. All four modes support division. In the solving modes, Python grades exact quotients, identifies reversed operands and offers a fresh division problem. When you request a hint, local Qwen2.5 selects from approved hints. You can add a short explanation on subtraction, division or conversion operator steps. That lets the model distinguish issues such as precedence from confusion about which end of the output receives a popped operator. The app checks whether the learner solves the target step of a follow-up unaided. Flask validates the hint choice and uses a labeled preset if the local model is unavailable or its output is unusable.

The interface uses Flask templates, compiled Tailwind CSS and plain JavaScript. The operand replay uses the DOM API from `framer-motion/dom`. All styles, scripts, icons and fonts are served locally. After setup, I disconnected Wi-Fi and verified that Edge could reload all four modes, animate the stack and complete exercises with preset hints.

## What learners tried

Three people tried StackStep informally and all finished both exercises. Two initially answered `-5` for `7 2 -`. On the follow-up `4 11 -`, one got `-7` immediately without help. The other reversed the operands again and finished after one hint. All three could later explain that `2` pops first and goes on the right in `7 2 -`. That gap between explaining the rule and applying it is why StackStep checks a fresh problem.

I replayed the two typed explanations locally after the sessions. Both accompanied the same wrong answer, but one described operand placement and the other asked about pop order. Qwen and keyword rules each matched both expected hints. The preset matched one. We didn't record which hints the learners actually saw, so these sessions can't establish an AI learning effect.

## What we verified

I confirmed that StackStep worked on a second device using the preset-only testing ZIP.

Ten simulated division walkthroughs passed across all four modes. They cover reversed operands, exact fractions, division by zero and `*` / `/` precedence ties. The scripts tested preset behavior through the same routes the app uses. The three learner sessions are reported separately.

On 17 scripted cases, the preset and Qwen each selected 17 relevant hints with zero tracked answers revealed. To test whether a learner's explanation could change the hint, I kept the incorrect prediction fixed and varied the explanation. The video shows two notes on the same wrong answer for postfix subtraction. One asks which value comes off first. The other describes using the top tile as the starting amount.

Codex wrote and labeled 42 synthetic cases. StackStep's Python and Qwen selector matched **38/42**, enhanced keyword rules **34/42**, and presets **14/42**. On specific explanations, Qwen and keywords tied on subtraction (17/18 each). Qwen led by one case on conversion (14/16 versus 13/16).

The optional 1.12 GB download lets students describe their reasoning to a model running locally. Its biggest observed advantage was recognizing unrelated questions. We tried four phrases in two contexts each. A shared Python rule caught four vague cases. Qwen declined three of the remaining four, while keyword rules declined none. Qwen mistook a football question for a question about output placement. These small, reused tests leave performance on new learner explanations open.

The test suite passed **52 tests**, including **1,000 generated expressions with zero mismatches** through both conversion-and-solve paths. Half of the generated expressions include division. StackStep reached the home page in about 25 seconds from a clean Windows copy in preset mode, with Python already installed and no model files. That run tested the setup offered to anyone who wants to practice immediately. In a separate local AI run, Qwen2.5-1.5B-Instruct Q4_K_M on llama.cpp b13549 became ready in **1.8 s**, returned its first hint in **2.55 s** after readiness, and peaked at **1.68 GiB** of resident memory. The model was already on disk. The laptop used an Intel Core i5-1235U with about 16 GiB RAM and no GPU offload.

In separate 20-call warm runs, the median was 393 ms with a note and 509 ms for a standard hint. (The note classifier produced a median of 2 tokens versus 11 for standard JSON replies. Prompt reuse also varied.)

## Links

- Source for review · [StackStep review branch](https://github.com/shauryaparmar1611/StackStep/tree/review/stackstep). Replace with the final repository link once the submission branch is ready and the organizers have access.
- Demo video · Add the final video link after recording.
