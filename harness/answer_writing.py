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
import user_terms


STEPS_BLOCK = re.compile(r'<steps>.*?</steps>\s*', re.S | re.I)


def reads_flow(docs, tiers):
    """True when the plan chose a troubleshooting flow for the question. tiers: the tier of each file of the reading set."""
    return any(t == 'flow' and i in docs and docs[i].meta.get('retriever_guide') == 'troubleshooting' for i, t in tiers.items())


def _without_order(msgs):
    """The messages without the order to write the steps, for the second try."""
    def cut(c):
        return c.replace(answer_prompts.FLOW_STEPS, '') if isinstance(c, str) else [{**p, 'text': cut(p['text'])} if 'text' in p else p for p in c]
    return [{**m, 'content': cut(m['content'])} for m in msgs]


def without_steps(res, trace):
    """The reply without the model's work on the steps of a flow (R-E2-085); the trace keeps the work. An answer cut inside
    the block has no text for the reader, so its content is empty."""
    text = res.get('content') or ''
    if not re.search(r'</?steps>', text, re.I):
        return res
    work = re.search(r'<steps>(.*?)(?:</steps>|\Z)', text, re.S | re.I)
    answer_progress.step(trace, 'flow_steps', '', (work.group(1) if work else '').strip().split('\n'))
    text = re.sub(r'<steps>.*\Z', '', STEPS_BLOCK.sub('', text), flags=re.S | re.I)
    return {**res, 'content': re.sub(r'</?steps>', '', text, flags=re.I).strip()}


def earlier_questions(history):
    return 'Earlier questions in this conversation, oldest first:\n' + '\n'.join(f'- {t["question"]}' for t in history)


def history_msgs(history):
    """The earlier turns as the chat messages they were: the person's question, Agent E2's answer."""
    out = []
    for t in history or []:
        out += [{'role': 'user', 'content': t['question']}, {'role': 'assistant', 'content': t['answer']}]
    return out


def prepare_messages(question, asked, images, cfg, trace, retriever, kind, p, case, reading, computed, cover, history, shape, tiers=None):
    """The messages of the answer, from what stages 1 to 4 made. p: the prompts of the answer kind (answer_prompts.PROMPTS[kind]).
    Returns (messages, the shape of an open answer or None, the answer format line)."""
    shape = shape() if callable(shape) else shape   # the service reads the shape beside stage 1 and hands over what it will have by now
    system, fmt = p['kb'], p['format']
    if kind != 'choice':  # an open answer takes the shape the question asks for (answer_shape.py)
        shape = answer_shape.choose(shape, case)
        fmt = p['format'].replace(answer_shape.OPEN_FORMAT, answer_shape.FORMATS[shape])
        system = system.replace(answer_shape.OPEN_FORMAT, answer_shape.FORMATS[shape])
        answer_progress.step(trace, 'shape', '', shape)
    system += answer_prompts.ANSWER_RULES + (answer_prompts.OPEN_SHAPE if kind != 'choice' else '')
    by_step = kind != 'choice' and cfg.get('flow_steps', True) and reads_flow(retriever.docs, tiers or {})
    steps = answer_prompts.FLOW_STEPS if by_step else ''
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
    out = without_steps(res, trace)
    if (res.get('content') or '').strip() and not out['content']:   # only the work, no answer: ask once more, without the work
        res = client.chat(model, _without_order(msgs), temperature=cfg.get('temperature'), max_tokens=cfg['max_tokens'], **kw)
        answer_progress.step(trace, 'answer', '', (res.get('content') or '')[:400], res)
        out = without_steps(res, trace)
    return out
