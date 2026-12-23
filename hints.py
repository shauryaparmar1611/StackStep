"""Select approved hint text without giving the model control of grading."""

from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
import json
import re
from contextvars import ContextVar

from conversion import PRECEDENCE, conversion_hint_id
from hint_examples import prompt_examples
from simulator import OPS, ORDER_SENSITIVE


HELP_CHOICES = {
    "decide": "Help me decide",
    "operation": "What should I do?",
    "keep": "What stays on the stack?",
}
MAX_REASONING_LENGTH = 240
# Only the offline benchmark opts into collecting model request metadata.
benchmark_trace = ContextVar("benchmark_trace", default=None)

HINTS = {
    "push": "A number goes on the right. Keep every value already on the stack.",
    "keep_push": "Pushing a number leaves every old entry in place. Which entries will you copy before adding the new one?",
    "subtract": "Pop twice. Subtract the first number you popped from the second.",
    "order": "Check the order. The first number you pop goes on the right of the minus sign. Which number comes off first?",
    "sign": "A subtraction result can be negative. Check which value is on each side of the minus sign before deciding the sign.",
    "add": "Add the top two values, then push their sum. Keep any values below that pair.",
    "multiply": "Multiply the top two values, then push their product. Keep any values below that pair.",
    "keep_operator": "Only the two rightmost entries are popped. Which entries were below them and should stay in the same order?",
    "prefix_order": "Scan from right to left. The first value you pop is the left operand. Which value is on top?",
    "prefix_operation": "Pop the top value for the left operand and the next for the right. Apply the operator and push the result.",
    "prefix_subtract": "Which value comes off the stack first when you read from the right? Place it on the left of the minus sign before you calculate.",
    "pop_top": "The top of this stack is on the right. Which value comes off first if you remove one from that end?",
    "subtract_calculation": "Check the signed difference after placing both operands. What happens if the value being subtracted is larger than the starting value?",
    "divide": "Pop twice. Divide the second value popped by the first, then push the quotient.",
    "division_order": "In postfix division, the first value you pop is the divisor. Put it on the right of the slash. Which value was on top?",
    "prefix_division_order": "In prefix division, the first value you pop is the dividend. Put it on the left of the slash. Which value was on top?",
    "division_calculation": "After placing both operands, write the left operand over the right as a fraction. Can you simplify it?",
    "push_prompt": "Which values are already on the stack? Think about where the new operand goes relative to them.",
    "conversion_finish": "Move the remaining operators from the top of the stack to the output, one at a time.",
    "conversion_prefix_operator": "Move operators with higher precedence to the front of the output, up to a parenthesis. Leave ties on the stack and push the current operator.",
    "conversion_postfix_operator": "Move operators with higher or equal precedence to the output, up to a parenthesis. Then push the current operator.",
    "conversion_group_start": "Push this parenthesis as a boundary on the operator stack. Keep it out of the output.",
    "conversion_group_end": "Move operators to the output until you reach the matching parenthesis. Remove that parenthesis from the stack.",
    "conversion_prepend": "Place this operand at the front of the output. Keep the operator stack as it is.",
    "conversion_append": "Place this operand at the end of the output. Keep the operator stack as it is.",
    "conversion_append_prompt": "In postfix, the output grows to the right. At which end should the next operand go?",
    "conversion_prepend_prompt": "In prefix, the output grows to the left. At which end should the next operand go?",
    "conversion_keep_stack": "An operand joins the output. Which pending operators can stay on the stack until an operator or parenthesis changes it?",
    "conversion_prefix_tie": "When scanning right to left, leave an equal-precedence operator on the stack. Compare the highlighted operator with the one on top.",
    "conversion_postfix_tie": "When scanning left to right, an operator already on the stack goes to the output before a new operator of equal precedence.",
    "conversion_boundary": "Look for the nearest parenthesis on the operator stack. It separates this group from the operators outside it.",
    "conversion_compare": "Before pushing the highlighted operator, check the top of the operator stack. Is there a pending operator in the same group to compare it with?",
    "conversion_parentheses": "Parentheses mark groups during conversion. Use them to decide which operators move and omit them from the output.",
    "conversion_finish_prompt": "When the scan ends, what is still on top of the operator stack? Think about where emitted operators join the output in this notation.",
    "conversion_emit_right": "When an operator is ready to leave the stack, it joins the right end of the postfix output. Which end are you adding it to?",
    "conversion_emit_left": "When an operator is ready to leave the stack, it joins the left end of the prefix output. Which end are you adding it to?",
}

OPERATOR_HINTS = {"-": "subtract", "+": "add", "*": "multiply", "/": "divide"}
MISTAKE_HINTS = {
    "operands_reversed": "order",
    "valid_negative_prediction": "sign",
    "dropped_lower_entries": "keep_operator",
    "dropped_preexisting_entries": "keep_push",
}


@dataclass(frozen=True)
class HintContext:
    tokens: tuple[str, ...]
    step: int
    stack: list[int]
    help_choice: str
    observation: str
    prefix: bool = False
    custom: bool = False
    prediction_status: str = "no_prediction"
    reasoning: str = ""

    @property
    def token(self):
        return self.tokens[self.step]

    @property
    def order_hint(self):
        if self.token == "/":
            return "prefix_division_order" if self.prefix else "division_order"
        return "prefix_order" if self.prefix else "order"

    @property
    def reasoning_hints(self):
        if self.reasoning and self.token in ORDER_SENSITIVE and self.help_choice == "decide":
            return {
                "A": "pop_top",
                "B": self.order_hint,
                "C": "division_calculation" if self.token == "/" else "subtract_calculation",
            }
        return {}

    @property
    def allowed_ids(self):
        if self.reasoning_hints:
            return tuple(self.reasoning_hints.values())
        choices = [fixed_hint(self)]
        if self.help_choice == "keep":
            return (self.fallback_id,)
        if self.token == "-":
            choices.append("prefix_subtract" if self.prefix else "order")
            if self.help_choice == "decide":
                choices.append("sign")
        elif self.prefix and self.token in ("+", "*"):
            choices.append(OPERATOR_HINTS[self.token])
        if (self.prefix or self.custom) and self.token not in OPERATOR_HINTS:
            choices.append("push_prompt")
        popped = 2 if self.token in OPERATOR_HINTS else 0
        if len(self.stack) > popped and self.help_choice == "decide":
            choices.append(menu_hint(self, "keep"))
        if self.help_choice == "decide":
            if self.observation == "operands_reversed":
                if self.token == "/":
                    return (self.order_hint,)
                alternate = "prefix_subtract" if self.prefix else "order"
                return (choices[0], alternate)
            if self.observation == "valid_negative_prediction":
                return ("sign", choices[0])
            if self.observation in ("dropped_lower_entries", "dropped_preexisting_entries"):
                return (self.fallback_id, choices[0])
        return tuple(choices)

    def model_state(self):
        if not self.custom and not self.prefix:
            return {
                "expression": self.tokens,
                "highlighted_token": self.token,
                "position": self.step + 1,
                "current_stack_top_on_right": self.stack,
            }
        return {
            "activity": "prefix" if self.prefix else "postfix",
            "highlighted_operation": self.token if self.token in OPERATOR_HINTS else "operand",
            "current_stack_depth": len(self.stack),
        }

    @property
    def fallback_id(self):
        return preset_hint_id(self)


@dataclass(frozen=True)
class ConversionHintContext:
    prefix: bool
    step_kind: str
    stack_depth: int
    output_length: int
    precedence_relation: str
    observation: str
    help_choice: str
    allowed_ids: tuple[str, ...]
    fallback_id: str
    prediction_status: str
    reasoning_options: tuple[tuple[str, str], ...] = ()
    reasoning: str = ""

    @property
    def reasoning_hints(self):
        return dict(self.reasoning_options) if self.reasoning and self.help_choice == "decide" else {}

    def model_state(self):
        return {
            "activity": "infix-to-prefix" if self.prefix else "infix-to-postfix",
            "step_kind": self.step_kind,
            "operator_stack_depth": self.stack_depth,
            "current_output_length": self.output_length,
            "top_operator_precedence_relative_to_current": self.precedence_relation,
        }


@dataclass(frozen=True)
class HintSelection:
    hint_id: str
    source: str
    reason: str | None = None
    raw_response: str | None = None
    model: str | None = None

    @property
    def text(self):
        return HINTS[self.hint_id]


def prediction_status(guess, expected):
    if guess is None:
        return "no_prediction"
    return "matches" if guess == expected else "needs_retry"


def hint_context(tokens, step, stack, guess, expected, help_choice, *, prefix=False, custom=False):
    token = tokens[step]
    observation = "unknown"
    reversed_prediction = False
    if token in ORDER_SENSITIVE and len(stack) >= 2 and guess is not None and guess != expected:
        left, right = stack[-2:] if prefix else stack[-2:][::-1]
        if token != "/" or right != 0:
            reversed_prediction = guess == stack[:-2] + [OPS[token](left, right)]
    if reversed_prediction:
        observation = "operands_reversed"
    elif token == "-" and guess == expected and expected[-1] < 0:
        observation = "valid_negative_prediction"
    elif token in OPERATOR_HINTS and len(stack) > 2 and guess == expected[-1:]:
        observation = "dropped_lower_entries"
    elif token not in OPERATOR_HINTS and stack and guess == expected[-1:]:
        observation = "dropped_preexisting_entries"
    return HintContext(tuple(tokens), step, stack, help_choice, observation, prefix, custom,
                       prediction_status(guess, expected))


def conversion_hint_context(token, current, guess, expected, help_choice, *, prefix=False):
    general = conversion_hint_id(token, prefix=prefix)
    observation = "unknown"
    relation = "none"
    focused = None
    reasoning_options = []
    if token is None:
        kind = "end of scan"
        stack_hint = "conversion_finish_prompt"
        if guess and guess.operators:
            observation = "operators_left_at_end"
    elif token in PRECEDENCE:
        kind = "binary operator"
        grouped = any(x in ("(", ")") for x in current.operators)
        stack_hint = "conversion_boundary" if grouped else "conversion_compare"
        if current.operators:
            top = current.operators[-1]
            if top in PRECEDENCE:
                difference = PRECEDENCE[top] - PRECEDENCE[token]
                relation = "higher" if difference > 0 else "lower" if difference < 0 else "equal"
            else:
                relation = "parenthesis"
        if relation == "equal":
            tie = "conversion_prefix_tie" if prefix else "conversion_postfix_tie"
            stack_hint = tie
            if guess and guess.operators != expected.operators:
                observation, focused = "equal_precedence_mishandled", tie
        elif guess and guess.operators != expected.operators:
            observation = "operator_stack_mismatch"
        if current.operators:
            emit = "conversion_emit_left" if prefix else "conversion_emit_right"
            # Compare only within the current group. A marker on top blocks
            # precedence comparisons, and an equal pair uses the tie rule.
            if relation == "equal":
                reasoning_options.append(("B", tie))
            elif relation != "parenthesis":
                reasoning_options.append(("A", general))
            if grouped:
                reasoning_options.append(("C", "conversion_boundary"))
            reasoning_options.append(("D", emit))
            if relation == "parenthesis" and guess and guess.operators != expected.operators:
                observation, focused = "group_boundary_mismatch", "conversion_boundary"
            if guess and guess.operators == expected.operators and guess.output != expected.output:
                added = len(expected.output) - len(current.output)
                if added > 0 and current.output:
                    opposite = (current.output + expected.output[:added] if prefix
                                else expected.output[-added:] + current.output)
                    if guess.output == opposite:
                        observation, focused = "operator_added_at_wrong_end", emit
    elif token in ("(", ")"):
        kind = "group boundary"
        stack_hint = "conversion_parentheses"
        if guess and any(x in ("(", ")") for x in guess.output):
            observation, focused = "parenthesis_in_output", "conversion_parentheses"
    else:
        kind = "operand"
        direction = "conversion_prepend_prompt" if prefix else "conversion_append_prompt"
        stack_hint = "conversion_keep_stack" if current.operators else direction
        if guess and guess.operators != current.operators:
            observation, focused = "operator_stack_changed_on_operand", "conversion_keep_stack"
        elif guess and current.output and guess.output != expected.output:
            other_end = current.output + (token,) if prefix else (token,) + current.output
            if guess.output == other_end:
                observation, focused = "operand_added_at_wrong_end", direction

    choices = [general, stack_hint]
    if kind == "operand":
        choices.append(direction)
    if focused:
        choices.append(focused)
    fallback = stack_hint if help_choice == "keep" else general
    if help_choice == "keep":
        choices = [stack_hint]
    elif help_choice == "decide" and focused:
        fallback = focused
        choices = [focused, general]
    return ConversionHintContext(prefix, kind, len(current.operators), len(current.output),
                                 relation, observation, help_choice,
                                 tuple(dict.fromkeys(choices)), fallback,
                                 prediction_status(guess, expected), tuple(reasoning_options))


def fixed_hint(context):
    if context.prefix and context.token == "/":
        return context.order_hint
    if context.prefix and context.token in OPERATOR_HINTS:
        return "prefix_order" if context.token == "-" else "prefix_operation"
    return OPERATOR_HINTS.get(context.token, "push")


def menu_hint(context, choice=None):
    if (choice or context.help_choice) == "keep":
        return "keep_operator" if context.token in OPERATOR_HINTS else "keep_push"
    return fixed_hint(context)


def reasoning_prompt(note, token="-"):
    instructions = """A student has made a mistake in a stack-based subtraction exercise.
Choose which part the student needs help with, using the words in the note.
A: Finding which end of the stack to remove a value from.
B: Deciding whether a removed value goes before or after the minus.
C: Computing the number or sign once the subtraction is set up.
Look for what the student is unsure about or believes incorrectly. Ignore parts they say they understand.
If the student is asking which value comes off first, choose A.
If the student already removed a value and describes where they put it, choose B.
If they already wrote the subtraction and describe a mistake with the result, choose C.
'Where do I pull the first tile from?' A
'The first popped number is my starting amount.' B
'I wrote fifty minus eight but put a minus on the answer.' C
'Is the item I remove first the newest or oldest one?' A
'I removed the rightmost item first and wrote it second.' B
'My terms are in the right order, but I made the result positive.' C
Reply with only A, B, or C."""
    if token == "/":
        instructions = """A student needs help with stack-based division. Classify only their stated difficulty.
A: Which value comes off the stack first.
B: Where a popped value goes, including mixing up dividend and divisor.
C: Computing the quotient after the two operands are placed, including sign or fraction mistakes.
If they ask which tile comes out first, choose A. If they use the first value as the wrong operand, choose B.
If they placed both values and ask how to calculate, choose C. For vague or unrelated notes choose U.
Reply with only A, B, C, or U."""
    return [
        {"role": "system", "content": instructions},
        {"role": "user", "content": "Student note: " + json.dumps(note)},
    ]


def request_hint(context, model, port, timeout):
    if context.reasoning_hints:
        messages = (reasoning_prompt(context.reasoning, context.token) if isinstance(context, HintContext)
                    else conversion_reasoning_prompt(context))
        # Keep the focused prompt for clear subject terminology. For less
        # specific language, explicitly allow the model to abstain.
        if not re.search(r"\b(stack|pop\w*|tile\w*|minus|subtract\w*|operand\w*|sign|"
                         r"operator\w*|bracket\w*|output|rank|priority|tie|symbol\w*)\b",
                         context.reasoning, re.I):
            messages[0]["content"] += (
                "\nFirst check relevance. If this is off topic or gives no specific "
                "difficulty with the exercise, reply U instead."
            )
        return post_chat({
            "model": model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": 8,
        }, port, timeout)
    model_state = context.model_state()
    allowed_ids = context.allowed_ids
    state = {
        **model_state,
        "observation": context.observation,
        "prediction_status": context.prediction_status,
        "requested_help": HELP_CHOICES[context.help_choice],
        "allowed_hints": {hint_id: HINTS[hint_id] for hint_id in allowed_ids},
    }
    if isinstance(context, HintContext) and not (context.prefix or context.custom):
        instructions = (
            'Choose one approved hint for a postfix student. Return JSON with one "id". '
            "For 'What should I do?', focus on the highlighted operation. "
            "For 'What stays on the stack?', focus on entries that are kept. "
            "For 'Help me decide', reversed operands call for a hint about operand order, "
            "a valid negative prediction calls for a hint about sign, and dropped entries call "
            "for a hint about preserving those entries. With an unknown observation, "
            "focus on how to process the highlighted token."
        )
    else:
        instructions = (
            'Choose one of the supplied hints for a stack or expression lesson. Return JSON with one "id". '
            "Match the requested help. For 'What should I do?', focus on the current step. "
            "For 'What stays on the stack?', focus on which entries stay or move. "
            "For 'Help me decide', target the observation if one is present. "
            "Operand reversal calls for operand order, equal precedence calls for the tie rule, "
            "a wrong output end calls for output direction, and dropped entries call for preserving them. "
            "Choose a clue that helps the learner work through the current step."
        )
    examples = prompt_examples(model_state.get("activity", "postfix"), allowed_ids)
    instructions += (
        " The lesson checker already computed prediction_status. Trust it and choose a teaching hint "
        "without confirming the prediction or giving the answer."
    )
    if examples:
        instructions += " Checked examples of situation-to-hint matches: " + json.dumps(examples)
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": instructions,
            },
            {"role": "user", "content": json.dumps(state)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "hint",
                "schema": {
                    "type": "object",
                    "properties": {"id": {"type": "string", "enum": allowed_ids}},
                    "required": ["id"],
                    "additionalProperties": False,
                },
            },
        },
        "temperature": 0,
        "max_tokens": 32,
    }
    return post_chat(payload, port, timeout)


def conversion_reasoning_prompt(context):
    topics = {
        "A": "A: STACK decision. Which operator has priority? Should I push or pop?",
        "B": "B: STACK decision. Two operators tie in priority. Which stays on the stack?",
        "C": "C: STACK decision. Can I cross a bracket to reach an operator below it?",
        "D": "D: OUTPUT position. Where to write a removed symbol relative to other symbols, left or right, before or after.",
    }
    examples = {
        "A": "I put the new sign above the old one because I thought it ranked higher. => A\n"
             "I just stack plus directly on top of times. => A",
        "B": "If both are equal I think the older one always leaves first. => B\n"
             "Does scanning backwards change what happens on a tie? => B",
        "C": "I took a sign from under the curved mark outside the group. => C",
        "D": "Popping is fine but I wrote the sign on the wrong side of my letters. => D\n"
             "After popping, do I write the operator before or after the operands? => D",
    }
    labels = context.reasoning_hints
    instructions = (
        "Classify the student's difficulty in expression conversion. Focus on their doubt, "
        "ignore anything they already understand.\n"
        + "\n".join(topics[key] for key in labels)
        + "\nExamples:\n" + "\n".join(examples[key] for key in labels)
        + "\nReply with one letter only: " + " or ".join(labels)
    )
    return [
        {"role": "system", "content": instructions},
        {"role": "user", "content": "Student note: " + json.dumps(context.reasoning)},
    ]


def post_chat(payload, port, timeout):
    connection = HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("POST", "/v1/chat/completions", json.dumps(payload),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise HTTPException(f"HTTP {response.status}")
        body = response.read(16_385)
        if len(body) > 16_384:
            raise ValueError("Model response too large")
        document = json.loads(body)
        trace = benchmark_trace.get()
        if trace is not None:
            trace.update(request=payload, usage=document.get("usage"), timings=document.get("timings"))
        content = document["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise ValueError("Expected model content to be text")
        return content
    finally:
        connection.close()


def preset_hint_id(context):
    fallback = menu_hint(context)
    if context.help_choice == "decide":
        if context.observation == "operands_reversed":
            return context.order_hint
        fallback = MISTAKE_HINTS.get(context.observation, fallback)
    return fallback


def vague_note(note):
    words = re.sub(r"[^a-z0-9]+", " ", note.lower()).strip()
    return words in {"", "idk", "i guessed", "i just guessed", "i don t know", "no idea",
                     "everything is confusing", "help", "what am i supposed to do", "i am lost"}


def select_hint(context, model=None, port=8080, timeout=6):
    fallback = context.fallback_id
    if context.reasoning_hints and vague_note(context.reasoning):
        return HintSelection(fallback, "fallback", "unclear")
    if not model:
        return HintSelection(fallback, "fallback", "disabled")

    raw = None
    try:
        raw = request_hint(context, model, port, timeout)
        if context.reasoning_hints:
            label = raw.strip().upper().rstrip(".)")
            if label == "U":
                return HintSelection(fallback, "fallback", "unclear", raw, model)
            hint_id = context.reasoning_hints.get(label)
        else:
            response = json.loads(raw)
            if not isinstance(response, dict) or response.keys() != {"id"}:
                raise ValueError("Expected one hint ID")
            hint_id = response["id"]
        allowed = context.reasoning_hints.values() if context.reasoning_hints else context.allowed_ids
        if hint_id in allowed:
            return HintSelection(hint_id, "model", raw_response=raw, model=model)
        reason = "invalid_id"
    except TimeoutError:
        reason = "timeout"
    except (OSError, HTTPException):
        reason = "unavailable"
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        reason = "malformed"
    return HintSelection(fallback, "fallback", reason, raw, model)
