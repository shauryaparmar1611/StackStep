# StackStep

**Track** · AI + Education

**Short description** · A local tutor for learning stacks and expression notation. Predict each stack state, get hints that leave the answer to you, and see your first-try accuracy.

## The problem

When beginners evaluate an expression by hand, an incorrect final answer can hide where they went wrong. With postfix subtraction, a common mistake is using the first value popped as the left operand. A negative result can still be correct, so checking the sign alone cannot tell you whether you used the operands in the right order.

## What it does

StackStep lets you practice postfix evaluation, prefix evaluation, infix-to-postfix conversion, and infix-to-prefix conversion. It highlights one token at a time and asks you to predict the full stack. During conversion, you predict both the operator stack and the output. You can use a built-in exercise or enter your own expression. Solving a step on the first try without a hint earns one point. A correct second try or a correct answer after a hint earns half a point. Every three hints cost half a point.

Try `7 2 -` followed by `3 8 -`. In both cases, the first pop is the right operand. The correct results are `5` and `-5`. The pair helps learners separate operand order from the sign of the result.

## How we built it

A Python simulator computes each expected state. Flask checks predictions and advances only when they match. When you request a hint, local Qwen2.5 receives structured lesson context and selects a hint ID from an allowed set. On subtraction steps, you can add a short explanation for the local model. Flask validates the ID before displaying the approved text. If the model is unavailable or returns an unusable response, the app uses a labeled preset hint.

## What we verified

The local model and preset fallback both selected relevant hints in **17 of 17 scripted cases**, with zero tracked answers revealed. In a separate test of written explanations, the first Qwen prompt got stuck on operand placement. I changed the prompt to classify the learner's difficulty first and let Flask map the label to a hint. On **18 fresh synthetic notes** labeled in advance, the revised Qwen matched the intended hint focus **17/18** times, compared with **7/18** for the unchanged keyword rules and **6/18** for the preset. The case-level results include the remaining mistake. Independent learner outcomes remain unmeasured.

The test suite passed **35 tests**, including **500 generated expressions with zero mismatches** through both conversion-and-solve paths. StackStep also launched from a clean Windows copy with no model installed. It reached the home page in about 25 seconds with Python already installed, and Edge completed an exercise using a preset hint. A separate run verified that the app falls back when the local model stops. On the development laptop, warm Qwen hint responses took a median of **505 ms** for standard hints and **363 ms** for hints with a learner explanation, measured through Flask.

## Links

- Source for review · [StackStep review branch](https://github.com/shauryaparmar1611/StackStep/tree/review/stackstep). Replace with the final repository link once the submission branch is ready and the organizers have access.
- Demo video · Add the final video link after recording.
