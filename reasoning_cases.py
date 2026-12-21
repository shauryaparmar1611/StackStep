"""Frozen synthetic cases. Each group shares an expression and a wrong stack.

The three labels identify the most useful first hint: operand placement,
stack pop order, or calculating a signed difference. Holdout expressions
are separate from development expressions.
"""

# split, prefix, expression, wrong value, (expected focus, learner sentence)
GROUPS = (
    ("development", False, "7 2 -", -5, (
        ("placement", "I popped two first and put it on the left."),
        ("pop", "Do I take the left tile or right tile first?"),
        ("calculation", "I put seven before two, then gave it a minus because it's subtraction."),
        ("pop", "I'm stuck choosing where to grab the first number from."),
    )),
    ("development", True, "- 8 3", -5, (
        ("placement", "I know which one pops. I always write that one second."),
        ("pop", "Can't tell which way the stack comes out."),
        ("calculation", "I arranged the terms as eight minus three. Does subtracting always make a negative?"),
        ("placement", "Used the first pop aftre the minus."),
    )),
    ("development", False, "4 9 -", 5, (
        ("calculation", "I did four minus nine but reported the size without the minus."),
        ("placement", "I assumed the popped one is the number I'm subtracting from."),
        ("pop", "Not sure if the bottom is the end I remove from."),
    )),
    ("development", True, "- 6 12", 6, (
        ("calculation", "My setup was six minus twelve. I took the gap and made it positive."),
        ("placement", "Whichever comes off first is what I subtract from the other value."),
        ("pop", "I don't know whether to start pulling from the newest entry."),
    )),
    ("holdout", False, "13 6 -", -7, (
        ("placement", "The one I took out ahead of the other became the starting amount."),
        ("pop", "Which end of this pile opens? I picked the older tile."),
        ("calculation", "My equation is thirteen take away six. I made the result negative because of the symbol."),
        ("calculation", "I can read the pile; it's the +/- on my final number that tripped me."),
    )),
    ("holdout", True, "- 15 4", -11, (
        ("placement", "I treated the piece that came out immediately as the amount to take away."),
        ("pop", "I thought I had to pull out the one that went in longest ago."),
        ("calculation", "The two terms are in the order fifteen then four. Somehow I turned the difference into a loss."),
        ("placement", "first one out on rite side, that's wot i did"),
    )),
    ("holdout", False, "12 19 -", 7, (
        ("calculation", "Twelve take away nineteen, then I just kept the magnitude."),
        ("placement", "I handled the top item first but made it the minuend."),
        ("pop", "stak side confuses me. do i pull the older one b4 the newer one"),
    )),
    ("holdout", True, "- 9 16", 7, (
        ("calculation", "I knew it was nine take away sixteen. I ignored the sign when copying my result."),
        ("placement", "I can find the top just fine. I wrote that value after the operator."),
        ("pop", "I know how minus works. I can't tell which tile is released when I pull once."),
    )),
)
