"""Fresh synthetic subtraction cases, labeled before the revised model run."""

FRESH_GROUPS = (
    ("fresh", False, "18 7 -", -11, (
        ("pop", "I understand how to place the values once removed. What does the top of a horizontal stack mean?"),
        ("placement", "I removed the rightmost tile. I made that my starting number."),
        ("calculation", "I wrote eighteen minus seven, but wrote a minus sign in front of the number I got."),
    )),
    ("fresh", True, "- 21 13", -8, (
        ("placement", "I know which tile is on top, but I put the one I removed first after the minus."),
        ("calculation", "The order was twenty-one take away thirteen. I somehow wrote the opposite of what I calculated."),
        ("pop", "I see the right-to-left arrow for reading the expression. Does that also tell me where to pull from the pile?"),
    )),
    ("fresh", False, "11 24 -", 13, (
        ("calculation", "I subtracted twenty-four from eleven and copied just the distance between those numbers."),
        ("pop", "The sign is fine once I have the two tiles. I don't know which end of the stack to grab."),
        ("placement", "I pulled from the right. I wrote that value before the minus."),
    )),
    ("fresh", True, "- 14 25", 11, (
        ("pop", "Do i unstack from where i added the last tile or from the other side"),
        ("placement", "The order off the stack makes sense. I made the first pop the subtrahend."),
        ("calculation", "I kept fourteen before twenty-five. I thought the answer was the positive gap between them."),
    )),
    ("fresh", False, "20 3 -", -17, (
        ("placement", "My arithmetic is fine. I treated the top tile as the amount I start with."),
        ("pop", "I got the subtraction part but i can never tell which comes off first."),
        ("calculation", "I wrote twenty minus three. I thought the operation meant the result needed a dash."),
    )),
    ("fresh", True, "- 17 28", 11, (
        ("calculation", "I arranged it as seventeen minus twenty-eight. Lost the negative when I typed the result."),
        ("pop", "Before I write either operand, do I remove the oldest item first?"),
        ("placement", "I took the last added item correctly but wrote the other one to the left of the sign."),
    )),
)
