"""Tests of the catalog database (catalog_database.py). Run: python3 -m unittest harness/test_catalog_database.py (from the repository root)."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
import catalog_database  # noqa: E402
import reading_plan  # noqa: E402
from knowledge_search import Retriever  # noqa: E402
from test_support import DOCS, CHUNKS, CAT  # noqa: E402
import test_expert_agent  # noqa: E402


class CatalogTest(unittest.TestCase):
    def test_counter_by_full_name(self):
        r = CAT.lookup('cpu.ready.summation')
        top = r['counters'][0]
        self.assertEqual((top['counter'], top['object'], top['rollup'], top['level']), ('cpu.ready', 'VirtualMachine', 'Summation', 1))
        self.assertEqual(top['kb'], 'vsphere/technology/cpu/metrics/virtual-motherboard/ready')

    def test_gpu_is_level_4(self):
        r = CAT.lookup('GPU utilization')
        self.assertTrue(r['counters'])
        self.assertTrue(all(c['level'] == 4 for c in r['counters']))

    def test_api_units(self):
        r = CAT.lookup('mem.vmmemctl', object='vm')
        self.assertEqual((r['api'][0]['unit'], r['api'][0]['level']), ('kiloBytes', 1))
        self.assertEqual(r['counters'][0]['unit'], 'Megabytes (MB)')

    def test_esxtop_field(self):
        self.assertEqual(CAT.lookup('%RDY')['esxtop'][0]['field'], '%RDY')
        self.assertTrue(CAT.lookup('DAVG')['esxtop'][0]['field'].startswith('DAVG'))

    def test_object_filter(self):
        r = CAT.lookup('balloon', object='vm')
        self.assertTrue(r['counters'])
        self.assertTrue(all(c['object'] == 'VirtualMachine' for c in r['counters']))

    def test_thresholds_have_source(self):
        r = CAT.lookup('VM CPU Ready')
        self.assertTrue(any('VM CPU Ready > 8 %' in a['rule'] and a['source'] == 'knowledge-base' for a in r['alerts']))

    def test_risk_limits_from_catalog(self):
        # One five-limit format for every scored line (2026-11-22): Cluster Risk in thresholds-risk.yaml, section model.
        lim = CAT.thresholds(name='Worst ESXi memory ballooned')['limits']
        self.assertEqual((lim[0]['5m'], lim[0]['section']), ('green 0-1, yellow 1-2, orange 2-4, red 4-8, score 0 beyond 8', 'model'))
        self.assertEqual(CAT.kpi_limits('Highest ESXi CPU thread utilization')['limits'], [0, 60, 80, 90, 95])
        self.assertTrue(CAT.kpi_limits('Worst ESXi active memory, tiered hosts')['excluded_when_green'])  # cluster-risk: excluded while green
        self.assertEqual(CAT.kpi_limits('Worst ESXi CPU imbalance')['limits'], [1, 1, 1.3, 1.6, 2])  # best is 1, green one value
        self.assertEqual(CAT.score_line('Cluster Risk')['direction'], 'above')
        self.assertIsNone(CAT.score_line('Cluster Performance'))

    def test_object_path(self):
        p = CAT.path('vm', 'cluster')['path']
        self.assertIsNotNone(p)
        self.assertLessEqual(len(p), 3)
        self.assertIn('many-to-many', ' '.join(CAT.path('VirtualMachine', 'Datastore')['path']))

    def test_facts_for_context(self):
        f = CAT.facts_for(['vsphere/technology/cpu/metrics/virtual-motherboard/ready'])
        self.assertIn('cpu.ready', f)
        self.assertIn('statistics level 1', f)
        self.assertIn('Limits:', CAT.facts_for(['vsphere/object-types/cluster/models/cluster-risk']))

    def test_facts_for_named_metric_first(self):
        # H1: the cap of 20 rows dropped the bands of the file the question was about. A row whose metric the
        # question names comes first, whatever its kind or file.
        ids = ['vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms', 'vsphere/object-types/vm/vm-performance',
               'vsphere/object-types/cluster/models/cluster-risk']
        q = 'Highest ESXi memory reservation (%): 0, 25, 25. Worst ESXi NVMe read latency (µs): 70, 230. What do the rows tell me?'
        lines = CAT.facts_for(ids, question=q).splitlines()[1:]
        first = ' '.join(lines[:2])
        self.assertTrue(all(x.startswith('- Limits:') for x in lines[:2]))
        self.assertIn('Highest ESXi memory reservation (%)', first)
        self.assertIn('Worst ESXi NVMe read latency (µs)', first)
        self.assertLessEqual(len(lines), 20)

    def test_facts_for_file_order_without_a_named_metric(self):
        # No metric named: rows follow the reading-set order of the files, sizing ranges and limits first within a file.
        risk, vmp = 'vsphere/object-types/cluster/models/cluster-risk', 'vsphere/object-types/vm/vm-performance'
        lines = CAT.facts_for([risk, vmp], max_rows=1000).splitlines()[1:]
        last_risk = max(n for n, x in enumerate(lines) if x.endswith(f'[{risk}]'))
        first_vmp = min(n for n, x in enumerate(lines) if x.endswith(f'[{vmp}]'))
        self.assertLess(last_risk, first_vmp)
        self.assertTrue(lines[0].startswith('- Limits:'))

    def test_facts_for_kpi_levels(self):
        f = CAT.facts_for(['vsphere/object-types/vm/vm-performance'])
        self.assertIn('Limits:', f)
        self.assertIn('Peak CPU Ready among any vCPU (%) (VM contention), higher is worse: 20s green 0-2, yellow 2-4, orange 4-8, red 8-16, score 0 beyond 16. [', f)  # an interval without limits is not shown

    def test_reading_set_shows_catalog_values(self):
        ret = Retriever(DOCS, CHUNKS)
        vmp = 'vsphere/object-types/vm/vm-performance'
        ret.search = lambda q, k=8, filters=None, min_hits=3: [{'id': vmp, 'title': DOCS[vmp].title, 'score': 1.0}]
        ctx = reading_plan.reading_set(ret, 'VM Performance', dict(test_expert_agent.ModesTest.CFG, context_tokens=50000))[0]
        self.assertIn('Limits:', ctx)
        self.assertIn('red 8-16, score 0 beyond 16', ctx)

    def test_lookup_returns_kpi(self):
        r = CAT.thresholds(name='Peak CPU Ready among any vCPU')
        self.assertEqual(r['limits'][0]['20s'], 'green 0-2, yellow 2-4, orange 4-8, red 8-16, score 0 beyond 16')
        self.assertEqual(r['limits'][0]['kb'], 'vsphere/object-types/vm/vm-performance')

    def test_alert_comes_with_all_its_symptoms(self):
        # An alert is a set of symptoms, not one metric with a free-text condition (2026-11-12).
        al = {a['id']: a for a in CAT.thresholds(name='VM CPU Ready', limit=20)['alerts']}
        red, orange = al['alert-vm-cpu-contention-red'], al['alert-vm-cpu-contention-orange']
        self.assertEqual(red['rule'], 'all of: VM Peak vCPU Ready (20s) > 32 %; VM CPU Ready > 8 %; VM CPU Usage > 1 GHz (gate)')
        self.assertEqual(orange['rule'], 'all of: VM Peak vCPU Ready (20s) > 16 %; VM CPU Ready > 4 %; VM CPU Usage > 1 GHz (gate)')  # red is 2x orange (Q-E2-144)
        self.assertNotIn('thresholds', [k for k, v in CAT.thresholds(name='VM CPU Ready').items() if any(r.get('use') == 'alert' for r in v)])

    def test_alert_on_children_and_any(self):
        al = {a['id']: a for a in CAT.thresholds(name='ESXi CPU Thread Utilization', limit=20)['alerts']}
        self.assertTrue(al['alert-cluster-cpu-consumption-red']['rule'].startswith('on its HostSystem children, > 25% of them: all of:'))
        self.assertEqual(al['alert-cluster-cpu-consumption-red']['wait'], 'for 2 cycles (10 minutes)')
        net = {a['name'] for a in CAT.thresholds(name='ESXi Network Transmitted Packets Dropped', limit=20)['alerts']}
        self.assertEqual(net, {'ESXi virtual network dropped packets', 'ESXi physical network dropped packets'})  # 2 alerts, as the count table had

    def test_alert_file_brings_its_own_alerts_only(self):
        # Alerts fire on one object type; the object's alert file brings its alerts, a metric file brings none (2026-11-12).
        f = CAT.facts_for(['vsphere/object-types/cluster/cluster-alerts'])
        self.assertIn('- Alert, red: Cluster CPU contention (ClusterComputeResource), on its VirtualMachine children, > 25% of them: all of: '
                      'VM Peak vCPU Ready (20s) > 24 %; VM CPU Contention > 6 %', f)
        self.assertNotIn('(HostSystem)', f)
        self.assertNotIn('Alert,', CAT.facts_for(['vsphere/technology/cpu/metrics/virtual-motherboard/usage']))
        objs = [r['object'] for r in CAT._q('SELECT object FROM alerts')]
        self.assertTrue(all(', ' not in o for o in objs))

    def test_one_symptom_many_alerts(self):
        n = CAT._q("SELECT COUNT(*) AS n FROM alert_symptoms WHERE symptom = 'sym-vm-cpu-usage-above-1ghz'")[0]['n']
        self.assertEqual(n, 11)  # disk queue 2, CPU contention 2, memory contention 2, disk latency 4, dropped packets 1 (Q-E2-147)

    def test_facts_label_the_use(self):
        f = CAT.facts_for(['vsphere/object-types/vm/vm-alerts'])
        self.assertIn('- Alert, red: VM CPU contention (VirtualMachine), all of: VM Peak vCPU Ready (20s) > 32 %', f)
        self.assertIn('- Alert, orange: VM CPU contention (VirtualMachine)', f)
        self.assertIn('- Capacity decision: Cluster Consumption', CAT.facts_for(['vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms']))

    def test_flow_tests_come_with_their_flow(self):
        # A flow row is shown with its flow file, labelled with the step that compares it (thresholds-performance.yaml, flow).
        f = CAT.facts_for(['vsphere/technology/storage/troubleshooting/esxi-storage-slow'])
        self.assertIn('- Flow test, step 1.1: ESXi Disk Kernel Latency (KAVG) > 0.5 ms', f)
        self.assertIn('- Flow test, step 1.1: ESXi Disk Device Latency (DAVG) > 5 ms', f)
        self.assertNotIn('Flow test', CAT.facts_for(['vsphere/object-types/vm/vm-alerts']))
        r = CAT.thresholds(name='ESXi Disk Kernel Latency (KAVG)')['thresholds'][0]
        self.assertEqual((r['use'], r['step'], r['source']), ('flow', '1.1', 'knowledge-base'))

    def test_dotted_step_is_kept_whole(self):  # T-E2-083c: a whole-number column turns 2.10 into 2.1
        def rows(name):
            data = real(name)
            if name == 'thresholds-performance.yaml':
                data = {**data, 'flow': [{**r, 'step': '2.10'} for r in data['flow'][:1]]}
            return data
        real = catalog_database.load_yaml
        with mock.patch.object(catalog_database, 'load_yaml', rows):
            c = catalog_database.Catalog(DOCS)
        r = c._q("SELECT step FROM thresholds WHERE use = 'flow'")
        self.assertEqual([x['step'] for x in r], ['2.10'])

    def test_every_threshold_section_loaded(self):
        uses = {r['use'] for r in CAT._q('SELECT DISTINCT use FROM thresholds')}
        self.assertEqual(uses, {'decision', 'rule', 'change', 'flow'})
        self.assertEqual(CAT.stats()['thresholds'], 57)  # 1 flow row for the datastore of the Secondary VM in VM slow (R-E2-101); 1 flow row for Other Wait in VM CPU slow (R-E2-079); 1 flow row for the stun time of a disk extension (R-E2-071); 2 flow rows for the host levels of VM CPU slow (2026-12-23); 2 flow rows for the vMotion downtime and stun time (2026-12-21); 4 cost and price rows (R-E2-037, 2026-12-06); 13 + 25 planning defaults (capacity calculator, 2026-11-11); 3 class minimum rows archived (Q-E2-162); 2 flow tests (Q-E2-195); 6 score change (2026-11-22, Q-E2-258, Q-E2-259)
        self.assertEqual(CAT.stats()['symptoms'], 40)
        self.assertEqual(CAT.stats()['alerts'], 33)  # one alert per object type: ESXi, resource pool, cluster contention split; ESXi drops virtual and physical (2026-11-12)
        self.assertEqual(CAT.stats()['sizing'], 1)  # Guest OS memory utilization for sizing: two-sided, with grey
        self.assertEqual(CAT.stats()['limits'], 51)  # 31 performance + 6 Consumption + 12 Risk sub-metrics + 2 scores (2026-11-22)


class KpiLookupTest(unittest.TestCase):
    def test_model_found_by_title_with_limits(self):
        r = CAT.lookup('Cluster Risk')
        self.assertTrue(r['metric_files'])
        self.assertTrue(r['limits'])
