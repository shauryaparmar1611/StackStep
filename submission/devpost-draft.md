# StackStep

**Track** · AI + Education

**Short description** · A local tutor for learning stacks and expression notation. Predict each stack state, get hints that leave the answer to you, and see your first-try accuracy.

## The problem

When beginners evaluate an expression by hand, an incorrect final answer can hide where they went wrong. With postfix subtraction, a common mistake is using the first value popped as the left operand. A negative result can still be correct, so checking the sign alone cannot tell you whether you used the operands in the right order.

## What it does

StackStep lets you practice postfix evaluation, prefix evaluation, infix-to-postfix conversion, and infix-to-prefix conversion. It highlights one token at a time and asks you to predict the full stack. During conversion, you predict both the operator stack and the output. You can use a built-in exercise or enter your own expression. A first try without a hint earns one point. A correct step with a hint by the second try earns 0.75, and an unaided second try earns 0.5. Every three hints cost half a point.

Try `7 2 -` followed by `2 7 -`. Swapping the same two operands changes the result from `5` to `-5`. In both cases, the first pop is the right operand.

## How we built it

A Python simulator computes each expected state. Flask checks predictions and advances only when they match. When you request a hint, local Qwen2.5 selects from approved hints. You can add a short explanation on subtraction or conversion operator steps. That lets the model distinguish issues such as precedence from confusion about which end of the output receives a popped operator. When a live hint identifies a pop-order mistake, the app offers a fresh follow-up expression and checks whether the learner solves its subtraction unaided. Flask validates the hint choice and uses a labeled preset if the local model is unavailable or its output is unusable.

## What we verified

The local model and preset fallback both selected relevant hints in **17 of 17 scripted cases**, with zero tracked answers revealed. In a separate test of written explanations, the first Qwen prompt got stuck on operand placement. I changed the prompt to classify the learner's difficulty first and let Flask map the label to a hint. Codex wrote and labeled **18 fresh synthetic notes** before testing. The revised Qwen matched the intended focus **17/18** times, compared with **7/18** for keyword rules and **6/18** for the preset. The case-level results include the miss. Independent learner outcomes remain unmeasured.

Both live demo notes used the same `[-5]` prediction for `7 2 -`. Qwen chose a pop-order hint for a note about which tile came off first and an operand-placement hint for a note about using the top value as the starting amount. The keyword rules missed both.

On 16 synthetic conversion notes written and labeled by Codex, narrowing the choices to the current stack and adding examples improved Qwen from **9/16 to 14/16** live matches. The revised preset scored **8/16**, its ceiling here because each wrong answer comes with two different explanations requiring different hints. Qwen still confused when to pop with where to write a popped operator. These tests measure hint relevance. Learner outcomes remain unverified.

The test suite passed **38 tests**, including **500 generated expressions with zero mismatches** through both conversion-and-solve paths. StackStep reached the home page in about 25 seconds from a clean Windows copy in preset mode, with Python already installed and no model files. That run tested the setup offered to anyone who wants to practice immediately. In a separate local AI run, Qwen2.5-1.5B-Instruct Q4_K_M on llama.cpp b13549 became ready in **1.8 s**, returned its first hint in **2.55 s** after readiness, and peaked at **1.68 GiB** of resident memory. The model was already on disk. The laptop used an Intel Core i5-1235U with about 16 GiB RAM and no GPU offload.

## Links

- Source for review · [StackStep review branch](https://github.com/shauryaparmar1611/StackStep/tree/review/stackstep). Replace with the final repository link once the submission branch is ready and the organizers have access.
- Demo video · Add the final video link after recording.
