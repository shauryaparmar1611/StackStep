# StackStep learner check

Run this short session with three or four beginners, one at a time. Set aside 10–15 minutes per person. Start a fresh browser session on the **Postfix** tab each time with the local model running. Ask permission to take anonymous notes and to transcribe messages they choose to enter.

## Moderator script

Before starting, tell testers that the tab tracks attempts, expressions, scores and hints. Ask each person if they want to include typed answers and hint notes. If they agree, open **Session report** and **Save or clear session data**, enter a code such as T1, and enable **Record my next answers and hint notes**. After the session let them review the **Download attempts CSV** file before sharing. Clear the report and restart the lesson before changing testers.

1. Say “Work through the first two expressions. Use any help on the page. Think aloud if you feel comfortable.”
2. Start at `7 2 -`. Let the learner choose their own answers and decide when to request a hint. Record what they try at subtraction and what they do next.
3. If StackStep offers a follow-up, have them finish the current step and offer that fresh problem. Record the actual expression, first subtraction answer and any hints on the follow-up. Otherwise, have them select **Next exercise** and work through `2 7 -`. Let them finish before asking follow-up questions.
4. Ask “Thinking back to `7 2 -`, which value pops first? Where does that value go in the subtraction?” Then show the second expression again and ask “How did you decide the sign of this result?”

## Separate real-note sample

After the walkthrough, invite each participant to try up to five question steps and optionally explain their thinking in their own words. Use two subtraction examples and three conversion steps with a pending operator, such as the plus in `a*b+c`, the tie in `a-b+c`, or the plus in `a*(b+c)`. Give them the exercise and leave the wording to them. Record fewer than five notes if they skip some. Aim for 15–20 total across participants.

Record the activity, expression, highlighted token, prediction, note, and shown hint ID or text. Remove names and personal details. Save these separately from the synthetic benchmark. Before scoring, label each note by the primary difficulty and mark unclear notes as ambiguous. Do not revise prompts or keyword rules using the notes you plan to score. Report the count of real notes and the number scored, with misses and ambiguous notes disclosed separately.

## Observation sheet

Copy this table into `learner-notes.local.md` for private notes. Use anonymous IDs and record what happened. Leave a cell blank if the behavior was never observed.

| ID | First answer for `7 2 -` | Hint count | Learner note and hint shown | Second expression and first answer | Finished second exercise? | Explanation after practice |
| --- | --- | --- | --- | --- | --- | --- |
| L1 | | | | | | |
| L2 | | | | | | |
| L3 | | | | | | |
| L4 | | | | | | |
| L5 | | | | | | |

For the moderator, the right operand pops first because it is on top. In `2 7 -` that value is 7. In `4 11 -` it is 11. Use this key after the learner answers. Report an informal session with the actual participant count, hint counts, completions, and any recurring confusion. Keep the raw notes private, and describe only observations you recorded.

## Second Windows laptop

Copy or download the review branch to a fresh folder on a separate laptop. With Python installed, follow [Windows quick start](README.md#windows-quick-start) and time from opening `Start.cmd` to seeing the home page. Record the laptop model or CPU, Windows and Python versions, and whether preset hints and exercise completion worked. If you also provision Qwen, record that setup separately and test the source label with the server running and after it stops.
