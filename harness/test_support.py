"""What the test files of harness/ share: the loaded knowledge base, its catalog, and a KPI series for the facts of a question.
Holds no test. Used by the test_*.py files of this folder."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import catalog_database  # noqa: E402
import knowledge_loader  # noqa: E402

DOCS, CHUNKS = knowledge_loader.load()
CAT = catalog_database.get(DOCS)


def kpi_series(label, values, better='higher', minutes=5, start='2026-10-18T10:05:00+08:00'):
    from datetime import datetime, timedelta
    t0 = datetime.fromisoformat(start)
    return {'label': label, 'better': better, 'unit': '%',
            'points': [[(t0 + timedelta(minutes=minutes * i)).isoformat(), v] for i, v in enumerate(values)]}
