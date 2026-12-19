"""Benchmark reference modes: the two systems that Agent E2 is measured against, and the one call that runs any of the three.

- baseline: the model alone, no knowledge base;
- web: the frontier reference, the model alone with web search, as a user meets it;
- agent-e2: the shipped system, run by harness/answer_modes.py.

They live here, not in harness/, because the shipped harness depends on no benchmark file (R-E2-040); this file imports the
harness. `answer` has the signature of harness/answer_modes.answer, with the two references added.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'harness'))
import answer_modes  # noqa: E402
import answer_progress  # noqa: E402
import answer_prompts  # noqa: E402
import chat_messages  # noqa: E402
import public_web_lookup  # noqa: E402

AGENT = answer_modes.AGENT        # the shipped system
MODES = ('baseline', AGENT, 'web')  # baseline and web are benchmark references: the model alone, without and with web search
CONSENSUS_MODES = (AGENT,)        # baseline and web stay one sample: they measure the model alone


def baseline(client, model, question, images, cfg, trace, kind='choice'):
    res = client.chat(model, [{'role': 'system', 'content': answer_prompts.PROMPTS[kind]['base']}, chat_messages.user_message(question, images)],
                      temperature=cfg['temperature'], max_tokens=cfg['max_tokens'], provider_order=cfg.get('provider_order', {}).get(model))
    answer_progress.step(trace, 'answer', '', res['content'][:400], res)
    return res, []


# Reference mode `web` (benchmark): what a chat product gives a frontier model when web search is on. The descriptions say
# nothing about when to search: the model decides, as it does for an administrator who types a question.
REF_WEB_TOOLS = [
    {'type': 'function', 'function': {
        'name': 'web_search', 'description': 'Search the web.',
        'parameters': {'type': 'object', 'properties': {'query': {'type': 'string'}}, 'required': ['query']}}},
    {'type': 'function', 'function': {
        'name': 'fetch_url', 'description': 'Fetch a web page.',
        'parameters': {'type': 'object', 'properties': {'url': {'type': 'string'}}, 'required': ['url']}}},
]
TOOL_NAMES = [t['function']['name'] for t in REF_WEB_TOOLS]   # the only tool calls left: the web reference's


def web_search_on(client, model, question, images, cfg, trace, kind='choice'):
    """Reference mode `web`: the baseline prompt plus web search and page fetch that the model may use or ignore
    (tool_choice auto: the model decides whether to search; it may answer with no search at all).
    No knowledge base, no instruction to search, the open web (no host list), no answer verifier. Returns (result, [])."""
    wcfg = dict(cfg.get('web') or {})
    wcfg.update({'enabled': True, 'search_hosts': [], 'allow_hosts': []})
    if not public_web_lookup.search_configured(wcfg):
        raise ValueError('mode web needs web.search_backend or web.search_url in the config')
    max_calls = cfg.get('web_max_calls', 5)
    msgs = [{'role': 'system', 'content': answer_prompts.PROMPTS[kind]['base']}, chat_messages.user_message(question, images)]
    po = cfg.get('provider_order', {}).get(model)
    calls = 0
    while True:
        tools = REF_WEB_TOOLS if calls < max_calls else None
        if tools is None:
            msgs.append({'role': 'user', 'content': 'Answer now.\n' + answer_prompts.PROMPTS[kind]['format']})
        res = client.chat(model, msgs, tools=tools, temperature=cfg['temperature'], max_tokens=cfg['max_tokens'], provider_order=po)
        tcs = res['tool_calls'] if tools else []
        if not tcs:
            answer_progress.step(trace, 'answer', '', (res['content'] or '')[:400], res)
            return res, []
        msgs.append({'role': 'assistant', 'content': res['content'] or None, 'tool_calls': tcs})
        for n, tc in enumerate(tcs):
            calls += 1
            name = tc.get('function', {}).get('name', '')
            raw = tc.get('function', {}).get('arguments') or '{}'
            try:
                args = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                args = {}
            if name == 'web_search':
                out = json.dumps(public_web_lookup.search(str(args.get('query', '')), wcfg), ensure_ascii=False, indent=0)
            elif name == 'fetch_url':
                out = public_web_lookup.block([public_web_lookup.fetch(str(args.get('url', '')), question, wcfg)])
            else:
                out = json.dumps({'error': f'unknown tool {name}'})
            answer_progress.step(trace, name, args, f'{chat_messages.tokens(out)} tokens', res if n == 0 else None)
            msgs.append({'role': 'tool', 'tool_call_id': tc.get('id', ''), 'content': out})



def answer(mode, client, model, question, images, cfg, retriever, kind='choice', history=None, shape=None, first_file=None):
    """Run one question in one mode: baseline, web or agent-e2. Returns (result, ids used, trace), as answer_modes.answer does."""
    if mode not in MODES:
        raise ValueError(f'unknown mode {mode!r}: {", ".join(MODES)}')
    trace = []
    if mode == 'baseline':
        res, used = baseline(client, model, question, images, cfg, trace, kind)
        return res, used, trace
    if mode == 'web':
        res, used = web_search_on(client, model, question, images, cfg, trace, kind)
        return res, used, trace
    return answer_modes.answer(mode, client, model, question, images, cfg, retriever, kind, history, shape, first_file)
