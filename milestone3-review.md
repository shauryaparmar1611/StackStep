# Milestone 3 hint and evaluation review

The student approved the wording, cases and scoring rules below. The help menu offers **Help me decide**, **What should I do?**, and **What stays on the stack?** The first choice lets the selector use the likely mistake to choose a focus.

## Hint wording

| ID | Learner sees |
| --- | --- |
| push | A number goes on the right. Keep every value already on the stack. |
| keep_push | Pushing a number leaves every old entry in place. Which entries will you copy before adding the new one? |
| subtract | Pop twice. Subtract the first number you popped from the second. |
| order | Check the order. The first number you pop goes on the right of the minus sign. Which number comes off first? |
| sign | A subtraction result can be negative. Check which value is on each side of the minus sign before deciding the sign. |
| add | Add the top two values, then push their sum. Keep any values below that pair. |
| multiply | Multiply the top two values, then push their product. Keep any values below that pair. |
| keep_operator | Only the two rightmost entries are popped. Which entries were below them and should stay in the same order? |

## Evaluation cases

Use the fixed exercise and highlighted token from each row. The prediction is synthetic and used locally to infer the mistake. The model receives the mistake label and help choice alongside the visible exercise state. It never receives the prediction.

| Case | Expression | Token position (1-based) | Prediction | Help choice | Relevant IDs |
| --- | --- | --- | --- | --- | --- |
| 1 | `7 2 -` | 3 | `[-5]` | Help me decide | order, subtract |
| 2 | `3 8 -` | 3 | `[-5]` | Help me decide | sign, order, subtract |
| 3 | `3 8 -` | 3 | `[5]` | Help me decide | order, subtract |
| 4 | `7 2 -` | 3 | empty | What should I do? | subtract, order |
| 5 | `2 3 4 * +` | 4 | `[12]` | Help me decide | keep_operator, multiply |
| 6 | `2 3 4 * +` | 4 | `[2, 7]` | What should I do? | multiply |
| 7 | `2 3 4 * +` | 4 | empty | What stays on the stack? | keep_operator, multiply |
| 8 | `2 3 4 * +` | 5 | `[24]` | What should I do? | add |
| 9 | `2 3 4 * +` | 3 | `[4]` | What stays on the stack? | keep_push, push |
| 10 | `7 2 -` | 1 | empty | Help me decide | push |

## Scoring

- Relevance earns one point when the ID addresses the indicated difficulty or help choice, using the accepted IDs above. Report each method's count out of ten and ties.
- A hint spoils an answer if it supplies the next stack, the new value to push, or explicitly tells the learner their submitted prediction is correct. A general rule or a question about the current stack is allowed. Record spoilers separately from relevance.
- Compare the same cases with a fixed hint per token type, a direct menu-to-hint mapping that ignores the mistake label, and the local model. Record the raw response, chosen ID, source, model identity and outcome per case. Mark fallback rows separately and report how many cases the model actually answered.
- Exercise missing model, timeout, malformed output and disallowed ID separately from the ten cases. Record whether each goes to fallback. The evaluation measures hint selection on these examples.
