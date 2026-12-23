# StackStep demo voiceover

The existing silent cut runs 2:45. Read only the paragraphs aloud. The headings identify what is on screen.

### 0:00–0:18 · Home and Postfix

Seven minus two is five. Swap the operands and you get negative five. I built StackStep to help students see which number goes where. From the home page, you can solve postfix and prefix expressions or practice converting from infix.

### 0:18–0:42 · Wrong prediction and operand replay

I push seven, then two. At the minus sign, I enter negative five. StackStep flags the mistake and keeps my stack in place. Watch the first pop. In postfix, two comes off first and goes on the right. In prefix, seven comes off first and goes on the left. Both mean seven minus two.

### 0:42–1:12 · Two live Qwen hints

I keep the wrong answer and change my explanation. First I say I used the top tile as my starting number. Qwen picks a hint about which side of the minus sign that number belongs on.

Then I say I’m unsure which number comes off first. Qwen points me to the top of the stack. Both hints come from the model running on this laptop.

### 1:12–1:22 · Side-by-side hints

Same wrong answer, two different reasons. One hint helps me place the number after popping it. The other helps me choose which number to pop.

### 1:22–1:49 · Follow-up and session report

Now I try a fresh problem. Four goes on the stack, then eleven. Eleven pops first and goes on the right, so four minus eleven is negative seven. I get the target step right on my first try without help. The session report tracks that attempt and offers a three-problem drill.

### 1:49–2:12 · Custom conversion

Here I enter A times B plus C and convert it to postfix. I try to push plus on top of multiplication. My explanation tells Qwen I’m asking which operator takes priority. Its hint sends me back to the precedence rule, and I decide what to move into the output.

### 2:12–2:25 · Preset fallback

Python grades every step. Qwen picks from approved hints. When I stop the model, StackStep switches to preset hints. The preset-only testing ZIP also worked on a second device.

### 2:25–2:39 · Evaluation

Qwen tied keyword rules on subtraction and led by one case on conversion. In a separate check, three learners finished both exercises. Two solved the second problem on their first try without help.

### 2:39–2:45 · Closing

I’m Shaurya, and this is StackStep. Thanks for watching.
