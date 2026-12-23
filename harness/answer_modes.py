"""Answer modes: the entry point of Agent E2 (the neuro-symbolic expert system, expert_agent.py). Agent E2 replies pass the
answer verifier (answer_check.py); a hard issue gets one repair turn. Two answer kinds: choice (multiple-choice letters,
verified) and open (free text); chat and chat_final are the conversation kinds of the shipped assistant
(user_clarification.py).

The benchmark references baseline (the model alone, no knowledge base) and web (the frontier reference: the model alone with
web search, as a user meets it) are in benchmark/runner/reference_modes.py: the harness depends on no benchmark file.

The one call a caller or a copy makes is `answer` (one question) or `converse` (the question, one clarifying round, the reply).
Inputs: the mode (AGENT), the model client, the model name, the question, its images, the config, the retriever (pipeline_inputs.py
names the three things the program that runs the pipeline supplies), the answer kind, the topic's earlier turns. Output of `answer`: (the reply, the
file ids read, the trace).
"""
import answer_check
import answer_progress
import answer_prompts
import expert_agent
import user_clarification

AGENT = 'agent-e2'                # the shipped system
MODES = (AGENT,)
CONSENSUS_MODES = (AGENT,)


def answer(mode, client, model, question, images, cfg, retriever, kind='choice', history=None, shape=None, first_file=None):
    """Run one question in one mode. kind: choice (letters), open (free text), chat or chat_final (conversation).
    history: the current topic's earlier turns; shape: the answer shape by code (expert_agent.prepare).
    With cfg consensus_samples n > 1 (choice questions): n samples of the answer on one reading set; the letters
    stand only when every sample gives the same set, otherwise the answer is Unsure (harness/README.md, section Consensus).
    Returns (result, ids used, trace)."""
    if mode not in MODES:
        raise ValueError(f'unknown mode {mode!r}: {", ".join(MODES)}')
    trace = []
    prep = expert_agent.prepare(client, model, question, images, cfg, trace, retriever, kind, answer_prompts.PROMPTS, history, shape, first_file)
    n = cfg.get('consensus_samples') or 1
    if n > 1 and kind == 'choice':
        res, used = _consensus(n, client, model, question, cfg, trace, retriever, prep)
    else:
        res, used = expert_agent.write(client, model, question, cfg, trace, retriever, kind, prep)
    if prep.get('shape'):
        res = {**res, 'shape': prep['shape']}
    return res, used, trace


def _consensus(n, client, model, question, cfg, trace, retriever, prep):
    """Up to n samples of the answer on the one prepared reading set, stopped at the first disagreement or Unsure:
    unanimous letters stand, anything else is Unsure.

    Why: on the 2026-11-13 round, 55-75% of the confident-wrong multiple-choice answers were partly right, and the same
    question got different letters in different runs. Disagreement between samples marks the questions the model does not
    know; the Unsure rule in the prompt alone did not (Unsure 1-6% of answers). The reading set is shared, so a
    disagreement is doubt in the reasoning, not a different search.
    """
    _, unsure, _ = answer_check.options(question)
    used, first, first_letters, letters = [], None, None, None
    for i in range(n):
        tr = []
        res, ids = expert_agent.write(client, model, question, cfg, tr, retriever, 'choice', prep)
        for s in tr:
            s['sample'] = i + 1
        trace += tr
        used += [x for x in ids if x not in used]
        letters = sorted(set(answer_check.answer_letters(res.get('content') or '') or []))
        if first is None:
            first, first_letters = res, letters
        if not letters or letters != first_letters or (unsure and letters == [unsure]):
            break
    else:
        answer_progress.step(trace, 'consensus', n, f'agreed: {",".join(first_letters)}')
        return first, used
    if not unsure:  # no Unsure option to fall back to: keep the first answer, flag it
        answer_progress.step(trace, 'consensus', n, 'disagreed; no Unsure option, first answer kept')
        return first, used
    seen = f'{",".join(first_letters) or "none"} then {",".join(letters) or "none"}'
    if not letters:
        why = 'a sample gave no readable letters'
    elif letters == [unsure] or first_letters == [unsure]:
        why = 'a sample chose Unsure'
    else:
        why = f'the samples disagreed ({seen})'
    answer_progress.step(trace, 'consensus', n, f'Unsure: {why}')
    first_reason = next((ln.split(':', 1)[1].strip() for ln in (first.get('content') or '').split('\n')
                         if ln.strip().upper().startswith('REASON:')), '')
    out = dict(first)
    # One ANSWER line only: the parser reads the last one, so the first sample's own ANSWER line is not repeated.
    out['content'] = (f'ANSWER: {unsure}\nREASON: Not settled: {why}, so the knowledge read does not decide every option.'
                      + (f' First sample\'s reason: {first_reason[:400]}' if first_reason else ''))
    return out, used


def converse(mode, client, model, turns, images, cfg, retriever, history=None, shape=None, first_file=None):
    """The shipped assistant: one question, or the question, Agent E2's clarifying questions and the user's reply.

    turns: [question] or [question, clarifying reply, user's reply].
    history: the current topic's earlier turns, [{question, answer}], oldest first, all of them; empty when the question
    starts a new topic (topic_decision.py).
    Returns a dict: type 'clarify' (questions) or 'answer' (result), plus ids used and trace.
    """
    if len(turns) >= 3:
        question, kind = user_clarification.joined(turns[0], turns[1], turns[2]), 'chat_final'
    else:
        question, kind = turns[0], 'chat'
    res, used, trace = answer(mode, client, model, question, images, cfg, retriever, kind, history, shape, first_file)
    asked = user_clarification.parse(res.get('content') or '')
    if asked and kind == 'chat':
        answer_progress.step(trace, 'clarify', '', asked)
        return {'type': 'clarify', 'questions': asked, 'result': res, 'used': used, 'trace': trace}
    if asked:  # asked a second time: the rule allows one round; one repair turn to answer
        answer_progress.step(trace, 'clarify_again', '', asked)
        res, used, trace2 = answer(mode, client, model, question + '\n\nAnswer now. Do not ask the user again.',
                                   images, cfg, retriever, 'chat_final', history, shape, first_file)
        trace += trace2
    return {'type': 'answer', 'result': res, 'used': used, 'trace': trace}


# Reference mode `web` (benchmark): what a chat product gives a frontier model when web search is on. The descriptions say
