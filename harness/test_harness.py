"""All the tests of the harness, one command: python3 -m unittest harness/test_harness.py (from the repository root).

The tests are split to match the modules, one file for each group: test_catalog_database.py, test_calculators.py,
test_flow_executor.py, test_reading_plan_checks.py, test_model_client.py, test_expert_agent.py, test_answer_service.py. The tests of the benchmark's
reference modes are in benchmark/runner/test_runner.py. This file holds no test: it loads the other files, so the command of the
pull request checks and of CI stays the same. Each file also runs alone."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load_tests(loader, tests, pattern):
    import unittest
    suite = unittest.TestSuite()
    for name in sorted(os.listdir(os.path.dirname(os.path.abspath(__file__)))):
        if name.startswith('test_') and name.endswith('.py') and name not in ('test_harness.py', 'test_support.py'):
            suite.addTests(loader.loadTestsFromName(name[:-3]))
    return suite
