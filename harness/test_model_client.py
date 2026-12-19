"""Tests of the model client and the embedding cache (model_client.py, knowledge_search.py). Run: python3 -m unittest harness/test_model_client.py (from the repository root)."""
import json
import os
import sys
import time
import unittest
import unittest.mock

sys.path.insert(0, os.path.dirname(__file__))
from model_client import LLMError  # noqa: E402
from knowledge_search import Retriever  # noqa: E402
from test_support import DOCS, CHUNKS  # noqa: E402


class GatewayRetryTest(unittest.TestCase):
    """GatewayClient keeps retrying a failing call for retry_seconds; the error keeps the provider text; the reply names the provider."""

    class Resp:
        def __init__(self, status, body=None, text=''):
            self.status_code, self._body, self.text, self.headers = status, body, text, {}

        def json(self):
            return self._body

    def client(self, answers, **kw):
        import unittest.mock as mock
        import model_client
        c = model_client.GatewayClient('http://x', 'k', **kw)
        it = iter(answers)
        patch = [mock.patch('model_client.requests.post', side_effect=lambda *a, **k: next(it)), mock.patch('model_client.time.sleep', lambda s: None)]
        for p_ in patch:
            p_.start()
            self.addCleanup(p_.stop)
        return c

    OK = {'choices': [{'message': {'content': 'OK'}}], 'usage': {}}

    def test_a_short_outage_is_ridden_out_with_retry_seconds(self):
        c = self.client([self.Resp(503, text='down')] * 6 + [self.Resp(200, self.OK)], retry_seconds=300)
        data, _, _ = c._post('/chat/completions', {})
        self.assertEqual(data['choices'][0]['message']['content'], 'OK')     # 6 failures: the older rule (5 retries) would have given up

    def test_the_older_rule_gives_up_after_its_retries(self):
        import model_client
        c = self.client([self.Resp(503, text='down')] * 6 + [self.Resp(200, self.OK)])
        with self.assertRaises(model_client.LLMError):
            c._post('/chat/completions', {})

    def test_an_outage_longer_than_retry_seconds_raises_with_the_full_error_text(self):
        import model_client
        c = self.client([self.Resp(503, text='x' * 1500 + 'PROVIDER')] * 50, retry_seconds=60)
        with self.assertRaises(model_client.LLMError) as cm:
            c._post('/chat/completions', {})
        self.assertIn('HTTP 503', str(cm.exception))
        self.assertIn('PROVIDER', str(cm.exception))                          # was cut at 300 characters

    def test_a_request_error_is_not_retried(self):
        import model_client
        c = self.client([self.Resp(400, text='bad')] + [self.Resp(200, self.OK)], retry_seconds=300)
        with self.assertRaises(model_client.LLMError):
            c._post('/chat/completions', {})

    def test_the_provider_is_read_from_the_message(self):
        import model_client
        d = {'choices': [{'message': {'content': 'OK', 'provider_metadata': {'gateway': {'routing': {'finalProvider': 'friendli'}}}}}]}
        self.assertEqual(model_client._provider(d, {}), 'friendli')


def _embed_worker(cache_dir, n):
    """Child process of EmbeddingCacheTest: build the cache through the real Retriever."""
    class Fake:
        def embed(self, model, texts):
            return [[float(len(x) % 7 + 1), 1.0, float(i + 1)] for i, x in enumerate(texts)]
    Retriever(DOCS, CHUNKS[:n], Fake(), 'fake/embed', cache_dir=cache_dir)


class EmbeddingCacheTest(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, 'embeddings-fake_embed.json')

    def tearDown(self):
        import shutil
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_parallel_processes_leave_a_valid_cache(self):
        import multiprocessing
        if 'fork' not in multiprocessing.get_all_start_methods():
            self.skipTest('no fork start method on this platform (Windows)')
        ctx = multiprocessing.get_context('fork')
        procs = [ctx.Process(target=_embed_worker, args=(self.dir, 300)) for _ in range(6)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(120)
        self.assertEqual([p.exitcode for p in procs], [0] * 6)
        with open(self.path) as f:
            cache = json.load(f)  # raises on two documents in one file
        self.assertGreater(len(cache), 0)
        self.assertEqual([n for n in os.listdir(self.dir) if n.endswith('.tmp')], [])

    def test_damaged_cache_is_rebuilt(self):
        with open(self.path, 'w') as f:
            f.write('{"a": [1]}{"b": [2]}')
        _embed_worker(self.dir, 20)
        with open(self.path) as f:
            self.assertGreater(len(json.load(f)), 0)
