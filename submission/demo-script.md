# StackStep demo

Target runtime 2 minutes 40 seconds. Record the app at a readable desktop width with the local model running. Keep the terminal ready to stop the model near the end.

| Time | On screen | Narration |
| --- | --- | --- |
| 0:00–0:18 | Start on the home page, then choose Postfix. Show the expression, stack, and prediction input. | “Seven minus two is five. Swap the same numbers and it becomes negative five. StackStep makes learners predict the stack at every token so they can see how that happens.” |
| 0:18–1:04 | For `7 2 -`, submit `7`, then `7 2`, then `-5`. Keep `-5` in the answer field. Use **Help me decide** and request a hint with each of the two notes below. Show both live AI labels. Retry with `5`. | “Python knows this stack is wrong. The number alone leaves two possible mistakes. The first note says I don’t know which value comes off, so the model gives a hint about the top of the stack. The second note says I took the top value correctly but used it as the starting amount, so I get a hint about where to put it.” |
| 1:04–1:24 | Choose **Next exercise**. For `2 7 -`, submit `2`, `2 7`, and `-5` without a hint. | “Now the values have swapped. Seven pops first and goes on the right of the minus sign. The same answer, negative five, is correct here.” |
| 1:24–1:50 | Switch to **Infix to Postfix**. Open the picker and enter `a+b*c`. Show the output and operator stack fields and complete an early step. | “Prefix and both conversions use the same practice flow. For conversions like this one, I predict what stays on the operator stack and what gets emitted to the output.” |
| 1:50–2:12 | Stop the model server. Ask for a hint on the active conversion step and show **Preset hint (fallback)**. | “Qwen can choose an approved hint. Python still validates the choice and checks each answer. When I stop the model, the lesson keeps working with a labeled preset hint.” |
| 2:12–2:40 | Show the learner-explanation comparison in the README. Return to the app to close. | “On eighteen synthetic explanations that Codex wrote and labeled in advance, Qwen matched the intended hint in seventeen, compared with seven for keywords and six for the preset. The examples test hint choice. We still need to observe how beginners learn with it.” |

### Two notes to use on the same wrong stack

| Learner note | Live Qwen hint | Keyword baseline |
| --- | --- | --- |
| I got the subtraction part but i can never tell which comes off first. | Look at the top of the stack on the right. | Operand placement |
| My arithmetic is fine. I treated the top tile as the amount I start with. | The first pop goes on the right of the minus sign. | Arithmetic |

Both notes were verified live on `7 2 -` with the wrong prediction `[-5]`. They illustrate two different mistakes. The 18-case score comes from the separate benchmark in the README.

Before recording, rehearse the two subtraction exercises and confirm the live AI label appears. At the end, check that both source labels are legible, the audio is clear, and the exported video stays under three minutes.
