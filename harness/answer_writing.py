"""Stage 5, answer: the model reads the reading set and writes.

Inputs: the case, the reading set, the computed facts, the earlier turns of the topic, the answer kind and its shape, the
config. Outputs: the messages of the answer (system prompt, earlier turns, one user message with the case, the computed facts,
the knowledge base text and the question) as `prepare_messages` returns them; the model's draft for those messages
(`write_draft`). Consensus samples share the one prepared message list (answer_modes.py).
"""
import json
import re

import answer_progress
import answer_prompts
import answer_shape
import chat_messages
import public_web_lookup
import upfront_knowledge
import user_clarification
import user_terms


STEPS_BLOCK = re.compile(r'\s*<steps>(.*?)</steps>', re.S | re.I)
STEPS_TAG = re.compile(r'\W*?(?:<|&lt;)\s*/?\s*steps?\b', re.I)
WORK = re.compile(r'\babove\W{1,4}(?:done|open|left out)\b'                                                                # "above: done"
                  r'|^\W*(?:step )?\d+(?:\.\d+)+\b[^\n]*[;:] *(?:do|done|open|leave out)(?:, known)?\W*$', re.M | re.I)   # "2.2 Load: do, known"


def reads_flow(docs, tiers):
    """True when the plan chose a troubleshooting flow for the question. tiers: the tier of each file of the reading set."""
    return any(t == 'flow' and i in docs and docs[i].meta.get('retriever_guide') == 'troubleshooting' for i, t in tiers.items())


def _told(msgs, order=answer_prompts.FLOW_STEPS):
    """True when the messages hold the order to write the steps, or another order."""
    parts = [p.get('text', '') for m in msgs for p in ([{'text': m['content']}] if isinstance(m['content'], str) else m['content'])]
    return any(order in p for p in parts)


def _without_order(msgs):
    """The messages without the order to write the steps, for the second try."""
    def cut(c):
        return c.replace(answer_prompts.FLOW_STEPS, '') if isinstance(c, str) else [{**p, 'text': cut(p['text'])} if 'text' in p else p for p in c]
    return [{**m, 'content': cut(m['content'])} for m in msgs]


def _holds_work(text):
    """True when the text for the reader holds work: it starts with a tag, closes a block that it did not open, or has a form of WORK."""
    return bool(STEPS_TAG.match(text) or WORK.search(text)
                or len(re.findall('</steps>', text, re.I)) > len(re.findall('<steps>', text, re.I)))


DECIDED_LINE = re.compile(r'^[^\S\n]*(?:[-*]\s*)?\[(?:phase \d+|\d+(?:\.\d+)+)\][^\n]*(?:\n|$)|^[^\n]*Decided steps of the flow[^\n]*(?:\n|$)', re.M)   # "[2.1] Load: known; 3 ms"


def without_decisions(text):
    """The reply without lines copied from the list of decided steps (flow_decisions.lines): the reader sees no step work (R-E2-096)."""
    return DECIDED_LINE.sub('', text).strip()


def without_steps(res, trace, msgs, first=True):
    """The reply without the model's work on the steps of a flow (R-E2-085); the trace keeps the work. msgs: the messages of the
    call. Without the order in them the reply stays as it is, so a <steps> of the user's own text stays too. Only a well-formed
    block at the start is the work. A reply with a malformed block has no answer for the reader: its content is empty. The same
    holds for a first reply with no block, except a clarifying question to the user. In the follow-up turn (first=False) many
    good answers have no block, so they stay."""
    text = res.get('content') or ''
    if _told(msgs, answer_prompts.FLOW_DECIDED) and DECIDED_LINE.search(text):
        return {**res, 'content': without_decisions(text)}
    if not text.strip() or not _told(msgs):
        return res
    block = STEPS_BLOCK.match(text)
    work, answer = (block.group(1), text[block.end():]) if block else ('', text)
    needed = first and not user_clarification.CLARIFY.match(text)
    broken = (needed and not block) or _holds_work(answer) or '<steps' in work.lower()
    if not block and not broken:
        return res
    answer_progress.step(trace, 'flow_steps', 'malformed' if broken else '', (text if broken else work).strip().split('\n'))
    return {**res, 'content': '' if broken else answer.strip()}


def earlier_questions(history):
    return 'Earlier questions in this conversation, oldest first:\n' + '\n'.join(f'- {t["question"]}' for t in history)


def history_msgs(history):
    """The earlier turns as the chat messages they were: the person's question, Agent E2's answer."""
    out = []
    for t in history or []:
        out += [{'role': 'user', 'content': t['question']}, {'role': 'assistant', 'content': t['answer']}]
    return out


def prepare_messages(question, asked, images, cfg, trace, retriever, kind, p, case, reading, computed, cover, history, shape, tiers=None, decided=''):
    """The messages of the answer, from what stages 1 to 4 made. p: the prompts of the answer kind (answer_prompts.PROMPTS[kind]).
    decided: the decided steps of the flow, when code ran them (flow_decisions.block); the order to write the steps then stays out.
    Returns (messages, the shape of an open answer or None, the answer format line)."""
    shape = shape() if callable(shape) else shape   # the service reads the shape beside stage 1 and hands over what it will have by now
    system, fmt = p['kb'], p['format']
    if kind != 'choice':  # an open answer takes the shape the question asks for (answer_shape.py)
        shape = answer_shape.choose(shape, case)
        fmt = p['format'].replace(answer_shape.OPEN_FORMAT, answer_shape.FORMATS[shape])
        system = system.replace(answer_shape.OPEN_FORMAT, answer_shape.FORMATS[shape])
        answer_progress.step(trace, 'shape', '', shape)
    system += answer_prompts.ANSWER_RULES + (answer_prompts.OPEN_SHAPE if kind != 'choice' else '')
    by_step = kind != 'choice' and not decided and cfg.get('flow_steps', True) and reads_flow(retriever.docs, tiers or {})
    steps = answer_prompts.FLOW_DECIDED if decided else answer_prompts.FLOW_STEPS if by_step else ''
    system += steps
    if kind != 'choice' and cfg.get('term_map', True) and user_terms.label_hits(asked, case):
        system += user_terms.LABEL_ORDER   # the teaching order of a product label, inside the answer shape (Q-E2-208)
    up_front = upfront_knowledge.build(retriever.docs, cfg.get('primer') or {})
    if up_front:
        system += '\n\n' + up_front
    pages = public_web_lookup.gather(question, cfg['web']) if (cfg.get('web') or {}).get('enabled') else []
    if pages:
        answer_progress.step(trace, 'web', [p_['url'] for p_ in pages],
                             [p_.get('error') or f"{chat_messages.tokens(p_['text'])} tokens" for p_ in pages])
    shown = {k: v for k, v in case.items() if v}
    text = (f'Case (how the question was read):\n{json.dumps(shown, ensure_ascii=False)}\n\n'
            + (f'{computed}\n\n' if computed else '')
            + (f'{decided}\n\n' if decided else '')
            + ('Coverage: the question names nothing the knowledge base holds; if the text below does not settle it, '
               'say the question is outside the knowledge base.\n\n' if cover == 'weak' else '')
            + f'Knowledge base:\n{reading}'
            + ('\n\n' + public_web_lookup.block(pages) if pages else '')
            + (f'\n\n{answer_prompts.CONTINUES}' if history else '')
            + f'\n\nQuestion:\n{question}'
            + steps)
    msgs = [{'role': 'system', 'content': system}] + history_msgs(history) + [chat_messages.user_message(text, images)]
    return msgs, shape, fmt


def write_draft(client, model, msgs, cfg, trace, kw):
    """The model's draft: one call on the prepared messages. A prompt above the deployed window is flagged in the trace."""
    if chat_messages.over_window(msgs, cfg):
        answer_progress.step(trace, 'context_over', cfg.get('context_window'), 'prompt larger than the deployed window')
    res = client.chat(model, msgs, temperature=cfg.get('temperature'), max_tokens=cfg['max_tokens'], **kw)
    answer_progress.step(trace, 'answer', '', (res.get('content') or '')[:400], res)
    out = without_steps(res, trace, msgs)
    if (res.get('content') or '').strip() and not out['content']:   # only the work, a malformed block or none: ask once more, without the order
        msgs = _without_order(msgs)
        res = client.chat(model, msgs, temperature=cfg.get('temperature'), max_tokens=cfg['max_tokens'], **kw)
        answer_progress.step(trace, 'answer', '', (res.get('content') or '')[:400], res)
        out = res
    return out
