# StackStep demo

Target runtime 2 minutes 40 seconds. Record the app at a readable desktop width with the local model running. Keep the terminal ready to stop the model near the end.

| Time | On screen | Narration |
| --- | --- | --- |
| 0:00–0:18 | Start on the home page, then choose Postfix. Show the expression, stack, and prediction input. | “Negative five is wrong for seven two minus, and right for three eight minus. StackStep helps learners work out why by asking them to predict the stack after each token.” |
| 0:18–0:58 | For `7 2 -`, submit `7`, then `7 2`, then `-5`. In the optional reasoning field, type “Do I take the left tile or right tile first?” Choose **Help me decide** and select **Get a hint**. Show the AI label, then retry with `5`. | “StackStep keeps me on the same token. My note says I’m unsure which value pops first, so Qwen selects a hint about the top of the stack. Python checks my retry. The correct retry earns half a point.” |
| 0:58–1:21 | Choose **Next exercise**. For `3 8 -`, submit `3`, `3 8`, and `-5` without a hint. | “Now negative five is correct. Eight comes off first and goes on the right of the minus sign. This second example checks whether I can apply the same rule on my own.” |
| 1:21–1:49 | Switch to **Infix to Postfix**. Open the picker and enter `a+b*c`. Show the output and operator stack fields and complete an early step. | “The same practice works for prefix and both infix conversions. Here I entered my own expression. I predict the operator stack and the output together, so I can see how precedence affects the conversion.” |
| 1:49–2:17 | Stop the model server. Ask for a hint on the active conversion step and show **Preset hint (fallback)**. | “The model gets structured context and can pick an approved hint. Python validates the choice and checks every prediction. When I stop the model, the exercise keeps working and the page labels the preset hint.” |
| 2:17–2:40 | Show the learner-explanation comparison in the README, then return to the app. | “We tested explanations where the same wrong stack could come from different mistakes. On eighteen fresh synthetic cases, Qwen matched the intended hint in seventeen, compared with seven for keywords and six for the preset. The app also runs with preset hints alone.” |

Before recording, rehearse the two subtraction exercises and confirm the live AI label appears. At the end, check that both source labels are legible, the audio is clear, and the exported video stays under three minutes.
