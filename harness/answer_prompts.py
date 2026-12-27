"""The prompts of an answer: the system prompts by answer kind, and the rules the answer prompt adds.

Inputs: none (text only). Outputs: PROMPTS[kind] with `base` (the model alone, a benchmark reference), `kb` (the model with the
knowledge base: the shipped system prompt) and `format` (the reply shape), for the kinds choice (letters, verified), open (free
text), chat and chat_final (the conversation of the shipped assistant, user_clarification.py); ANSWER_RULES and OPEN_SHAPE
(added to the system prompt of stage 5); FLOW_STEPS (in the system prompt and after the question, when a troubleshooting flow is read); FLOW_DECIDED (in the same places instead, when code ran the steps of the flow); GAP (the follow-up turn of stage 6); CONTINUES (the note on a question that continues
a topic).
"""
import answer_shape
import user_clarification

FORMAT = ('Reply with exactly two lines and nothing else:\n'
          'ANSWER: <letter or letters, comma separated>\n'
          'REASON: <one sentence>')

UNSURE_RULE = ('A wrong answer is worse than Unsure: an operator would act on it. Do not guess. '
               'If you cannot decide every option with certainty, choose only the Unsure option.\n')

SYSTEM_BASE = ('You are an expert on VMware vSphere and VCF metrics. Answer the multiple-choice question.\n'
               + UNSURE_RULE + FORMAT)

SYSTEM_KB = (
    'You answer questions about VMware vSphere and VCF metrics. Use the knowledge base text provided to you first.\n'
    'Rules:\n'
    '- Treat the knowledge base as the source of truth, even when it contradicts what you believe about IT in general.\n'
    '- Where the knowledge base and your own knowledge differ, the knowledge base wins.\n'
    '- Where the knowledge base is silent, use your own knowledge, and say in the reason which part comes from it.\n'
    '- Prefer mechanism and reason over definitions. Watch for metrics with the same name on different objects.\n'
    '- Quote a threshold only when the knowledge base states it.\n'
    '- If neither the knowledge base nor your own knowledge settles every option, choose only the Unsure option.\n'
    + UNSURE_RULE + FORMAT)

OPEN_FORMAT = answer_shape.OPEN_FORMAT   # replaced per question by the shape it asks for (answer_shape.py, answer_writing.py)

OPEN_RULE = 'A wrong answer is worse than saying the question is not settled: an operator would act on it. Do not guess.\n'


def _open(system):
    """Turn a multiple-choice system prompt into the open-answer one: same rules, no options."""
    return (system.replace('Answer the multiple-choice question.\n', 'Answer the question.\n')
            .replace('settles every option, choose only the Unsure option.', 'settles the question, say so.')
            .replace('say in the reason which part', 'say which part')
            .replace(UNSURE_RULE, OPEN_RULE).replace(FORMAT, OPEN_FORMAT))


PROMPTS = {
    'choice': {'base': SYSTEM_BASE, 'kb': SYSTEM_KB, 'format': FORMAT},
    'open': {'base': _open(SYSTEM_BASE), 'kb': _open(SYSTEM_KB), 'format': OPEN_FORMAT},
}
# Conversation kinds (the shipped assistant, harness/user_clarification.py): 'chat' may ask once; 'chat_final' must answer.
PROMPTS['chat'] = {k: v + user_clarification.ASK_RULE for k, v in PROMPTS['open'].items()}
PROMPTS['chat_final'] = {k: v + user_clarification.FINAL_RULE for k, v in PROMPTS['open'].items()}


ANSWER_RULES = (
    '\nHow to use what you are given:\n'
    '- The case is how the question was read; check it against the question.\n'
    '- Computed facts are exact: use them, do not compute again.\n'
    '- Base each claim on a knowledge base file and name its id. The knowledge base wins over what you believe.\n')
OPEN_SHAPE = ('- If a claim rests on no file, put it under a last line "Not settled by the knowledge base:" '
              'instead of stating it as fact.\n')
# R-E2-085: added to the system prompt and again after the question, when the plan chose a troubleshooting flow. The model writes the
# work before the answer, and code removes it (answer_writing.without_steps). It stands in both places: with it in the system prompt
# alone 213 of 240 made-up flows were right, after the question alone 211, and in both 239 (benchmark/runner/flow_steps_check.py).
FLOW_STEPS = (
    '\n\nBefore the answer, go through the steps of the troubleshooting flow that fits this question, one by one, in the order of their '
    'numbers. Write this work first, between <steps> and </steps>, one short line for each step: the number; "above: done", "above: open" '
    'or "above: left out" for the step above it; its condition ("Do this step only when"); what the question shows for that condition; '
    'then "do", "open" or "leave out". Leave a step out when the step above it was left out, or when its condition does not hold. A step '
    'whose condition needs a reading that the question does not give is open: the reader does it only when the condition holds. A step '
    'with no condition is done. If the question already gives the reading of a step, write "do, known". Then write </steps>, and after it '
    'the answer in the format you were given. The reader does not see the work: do not refer to it.')
# R-E2-096: in place of FLOW_STEPS when code ran the steps (flow_decisions.py).
FLOW_DECIDED = (
    '\n\nThe steps of the troubleshooting flow that fits this question are already decided: see "Decided steps of the flow". Write the answer '
    'from them and do not decide them again. "known": the question gives this reading, so use its result. "to read": it does not, so the '
    'reader still has to read it. "open": it depends on a reading that is not given. "left out": do not tell the reader to do it. "next '
    'flow": name that flow as the next one to open, and what it checks.\n'
    'When there are known results: they are the evidence. Say for each one its value against its limit, whose value it is, and the reason '
    'the flow gives for what it means. Results can show more than one problem: then name each problem with its own evidence and action, and '
    'call one the cause of another only when the flow says so. Where a step weighs several readings, its result stands above what one '
    'reading means alone. Say what the results rule out. Give the whole action of the flow, with its limits and side effects. Then name the '
    'checks that can still find or change a cause, each with what to read and what each outcome means. When a known result names a next '
    'flow, say what that flow checks. Never end with a bare list of names: leave out a check that you have no room to explain.\n'
    'When there is no known result: name no cause. Give the checks phase by phase, also the open ones: the metrics and settings by '
    'name, on which object, with every outcome in the flow and what to do for it.\n'
    'Never state a reading that is not there. The reader does not see this list: do not refer to it, to the numbers of the steps or to '
    'the words known, to read, open and left out. Write only the answer, in the format you were given.')
GAP = ('Your draft relies on these metrics, and their files were not in what you read: {names}. '
       'Their text is below. Check your answer against it and answer again, in the same format.\n\n{text}\n\n')

CONTINUES = ('This question continues the topic above. Read it in that context: words such as "it", "this", '
             '"again" or "explain" refer to what was asked and answered before. Answer the question now asked.')
