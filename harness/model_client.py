"""OpenAI-compatible client for Vercel AI Gateway, plus a mock for offline runs."""
import json
import os
import random
import re
import time

import requests

GATEWAY = 'https://ai-gateway.vercel.sh/v1'


class LLMError(Exception):
    pass


# The gateway token that Vercel's runtime sends in the header x-vercel-oidc-token of each request (R-E2-038). The service keeps the
# newest one it has seen and uses it when no key is set in the environment, before VERCEL_OIDC_TOKEN, which is read once at start.
_runtime_token = None


def remember_runtime_token(token):
    global _runtime_token
    if token:
        _runtime_token = token


class GatewayClient:
    def __init__(self, base_url=GATEWAY, api_key=None, timeout=180, max_retries=5, retry_seconds=None):
        """retry_seconds: keep retrying a failing call (HTTP 408, 429, 5xx, a dropped connection) for this long, waiting 2 s, 4 s, 8 s ...
        at most 60 s between tries. None: the older rule, max_retries tries with a doubling wait (about 1 minute in all).
        The benchmark sets minutes (runner_config.yaml, gateway_retry_minutes): a gateway outage of 2 minutes on 2026-11-16 failed 54 answers."""
        self.base = base_url.rstrip('/')
        self.key = api_key or os.environ.get('AI_GATEWAY_API_KEY')
        self.env_token = os.environ.get('VERCEL_OIDC_TOKEN')   # read at start: it can be out of date, so the header's token comes first
        self.timeout, self.max_retries, self.retry_seconds = timeout, max_retries, retry_seconds

    def _post(self, path, body):
        key = self.key or _runtime_token or self.env_token
        if not key:
            raise LLMError('AI_GATEWAY_API_KEY is not set')
        delay, first_failure, attempt = 2.0, None, 0
        while True:
            t0 = time.time()
            try:
                r = requests.post(self.base + path, json=body, timeout=self.timeout,
                                  headers={'Authorization': f'Bearer {key}'})
            except requests.RequestException as e:
                err = f'{type(e).__name__}: {e}'
            else:
                if r.status_code == 200:
                    return r.json(), r.headers, time.time() - t0
                err = f'HTTP {r.status_code}: {r.text[:2000]}'   # the body names the provider that failed (it was cut at 300 characters before)
                if r.status_code not in (408, 429, 500, 502, 503, 504):
                    raise LLMError(err)
            first_failure = first_failure or time.time()
            if self.retry_seconds is None:
                if attempt >= self.max_retries:
                    raise LLMError(err)
            elif time.time() - first_failure + delay > self.retry_seconds:
                raise LLMError(err)
            time.sleep(delay + random.random())
            delay = delay * 2 if self.retry_seconds is None else min(delay * 2, 60)
            attempt += 1

    def chat(self, model, messages, tools=None, temperature=0.2, max_tokens=4000, provider_order=None, reasoning=None,
             top_p=None, top_k=None, deterministic=False):
        if deterministic:   # a reading step (expert_agent.py, stage 1): the same input reads the same way every time
            temperature, top_p, top_k = 0, None, None
        body = {'model': model, 'messages': messages, 'max_tokens': max_tokens}
        for k, v in (('temperature', temperature), ('top_p', top_p), ('top_k', top_k)):
            if v is not None:   # None: the provider's default
                body[k] = v
        if reasoning:
            body['reasoning'] = reasoning       # gateway field, e.g. {'effort': 'none'} or {'enabled': False}; per model: models.md, section 5
        if tools:
            body['tools'] = tools
            body['tool_choice'] = 'auto'
        if provider_order:
            body['providerOptions'] = {'gateway': {'order': provider_order}}
        data, headers, latency = self._post('/chat/completions', body)
        msg = data['choices'][0]['message']
        usage = data.get('usage') or {}
        return {
            'content': msg.get('content') or '',
            'finish_reason': data['choices'][0].get('finish_reason') or '',     # 'length': the answer was cut at max_tokens
            'tool_calls': msg.get('tool_calls') or [],
            'prompt_tokens': usage.get('prompt_tokens', 0),
            'completion_tokens': usage.get('completion_tokens', 0),
            'latency': round(latency, 2),
            'served_model': data.get('model', model),
            'provider': _provider(data, headers),
        }

    def embed(self, model, inputs):
        data, _, _ = self._post('/embeddings', {'model': model, 'input': inputs})
        return [d['embedding'] for d in sorted(data['data'], key=lambda d: d['index'])]

    def models(self):
        r = requests.get(self.base + '/models', timeout=60)
        r.raise_for_status()
        return {m['id']: m for m in r.json()['data']}

    def credits(self):
        """Account credit balance in US$ (the key's own budget is a separate limit and is not readable)."""
        key = self.key or self.env_token
        if not key:
            raise LLMError('AI_GATEWAY_API_KEY is not set')
        r = requests.get(self.base + '/credits', timeout=60, headers={'Authorization': f'Bearer {key}'})
        if r.status_code != 200:
            raise LLMError(f'HTTP {r.status_code}: {r.text[:200]}')
        return float(r.json()['balance'])


class ParamClient:
    """Adds per-model request settings to every chat call: `reasoning` (the gateway's reasoning field), `max_tokens`,
    and the sampling settings of the model's own card (`temperature`, `top_p`, `top_k`: what a local server applies by default).

    One wrapper instead of a parameter threaded through every mode: the same settings reach Agent E2, baseline, web and the
    answer repair. A model without an entry passes through unchanged (the judge, an embedding call). A call marked
    deterministic (the agent's reading of the question) keeps temperature 0 instead of the card's sampling.
    """

    def __init__(self, inner, params, sampling=None):
        self.inner, self.params, self.sampling = inner, params or {}, sampling or {}

    def chat(self, model, messages, **kw):
        if model in self.sampling and not kw.get('deterministic'):
            kw.update({k: self.sampling[model].get(k) for k in ('temperature', 'top_p', 'top_k')})
        p = self.params.get(model) or {}
        if 'max_tokens' in p:
            kw['max_tokens'] = p['max_tokens']
        if p.get('reasoning'):
            kw['reasoning'] = p['reasoning']
        return self.inner.chat(model, messages, **kw)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def _provider(data, headers):
    """Record whichever provider hint the gateway returns; the field name is not fixed."""
    for k in ('provider', 'x-vercel-ai-provider', 'x-provider'):
        if isinstance(data.get(k), str):
            return data[k]
        if headers.get(k):
            return headers[k]
    msg = ((data.get('choices') or [{}])[0].get('message')) or {}   # the gateway puts the routing in the message (2026-11-16)
    meta = data.get('providerMetadata') or data.get('provider_metadata') or msg.get('provider_metadata') or {}
    gw = meta.get('gateway') if isinstance(meta, dict) else None
    if isinstance(gw, dict):
        routing = gw.get('routing') or {}
        return routing.get('finalProvider') or routing.get('resolvedProvider') or json.dumps(gw)[:80]
    return ''


class MockClient:
    """Offline stand-in. Picks answers at random (seeded); reads a question into a minimal case; serves the web
    reference's tool calls (web_search, then an answer)."""

    def __init__(self, seed=0):
        self.rng = random.Random(seed)

    def chat(self, model, messages, tools=None, temperature=0.2, max_tokens=4000, provider_order=None, reasoning=None, top_p=None, top_k=None,
             deterministic=False):
        tool_turns = sum(1 for m in messages if m['role'] == 'tool')
        if deterministic:   # the agent's reading of the question (expert_agent.py, stage 1)
            return {'content': json.dumps({'kind': 'metric-meaning', 'objects': ['VM'], 'claims': [],
                                           'metrics': [{'name': 'CPU Ready', 'object': 'VM', 'value': None, 'unit': None}]}),
                    'tool_calls': [], 'finish_reason': 'stop', 'prompt_tokens': 300, 'completion_tokens': 60, 'latency': 0.01,
                    'served_model': model, 'provider': (provider_order[0] if provider_order else 'mock')}
        if tools and tool_turns == 0:
            q = next(m['content'] for m in messages if m['role'] == 'user')
            q = q if isinstance(q, str) else q[0]['text']
            return self._tool(tools[0]['function']['name'], {'query': q[:200]})
        text = json.dumps([m['content'] if isinstance(m['content'], str) else m['content'][0]['text'] for m in messages if m['role'] == 'user'])
        letters = sorted(set(re.findall(r'\\n([A-H])\. ', text)))
        pick = sorted(self.rng.sample(letters, k=1 if letters else 0)) or ['A']
        return {'content': f'ANSWER: {", ".join(pick)}\nREASON: mock', 'tool_calls': [], 'finish_reason': 'stop',
                'prompt_tokens': 500, 'completion_tokens': 20, 'latency': 0.01,
                'served_model': model, 'provider': (provider_order[0] if provider_order else 'mock')}

    def _tool(self, name, args):
        return {'content': '', 'finish_reason': 'tool_calls', 'tool_calls': [{'id': f'call_{self.rng.randint(0, 10**9)}', 'type': 'function',
                                               'function': {'name': name, 'arguments': json.dumps(args)}}],
                'prompt_tokens': 400, 'completion_tokens': 30, 'latency': 0.01, 'served_model': 'mock', 'provider': 'mock'}

    def embed(self, model, inputs):
        raise LLMError('mock client has no embeddings')
