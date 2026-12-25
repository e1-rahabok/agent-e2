"""Tests of the calculators (arithmetic_calculator.py, capacity_calculator.py, counter_calculator.py, kpi_calculator.py, band_calculator.py). Run: python3 -m unittest harness/test_calculators.py (from the repository root)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import arithmetic_calculator  # noqa: E402
import answer_service  # noqa: E402
import pipeline_inputs  # noqa: E402
import kpi_calculator  # noqa: E402
import band_calculator  # noqa: E402
import counter_calculator  # noqa: E402
import capacity_calculator  # noqa: E402
from test_support import CAT, kpi_series  # noqa: E402


class CalcTest(unittest.TestCase):
    def r(self, e):
        return arithmetic_calculator.evaluate(e)['result']

    def test_summation(self):
        self.assertEqual(self.r('summation_to_percent(2000, 20, 1)'), 10)
        self.assertAlmostEqual(self.r('summation_to_percent(2000, 300)'), 0.666667)
        self.assertEqual(self.r('percent_to_summation(100, 20, 4)'), 80000)

    def test_units(self):
        self.assertEqual(self.r('convert(1, "GB", "MB")'), 1024)
        self.assertEqual(self.r('convert(1, "Gbps", "Mbps")'), 1000)
        self.assertEqual(self.r('convert(8, "Mb", "MBd")'), 1)
        self.assertEqual(self.r('convert(3, "GHz", "MHz")'), 3000)
        self.assertIn('ambiguous', ' '.join(arithmetic_calculator.evaluate('convert(1, "Kbps", "KBps")')['notes']))

    def test_rejects_unsafe_and_bad_input(self):
        self.assertIn('error', arithmetic_calculator.evaluate('__import__("os")'))
        self.assertIn('error', arithmetic_calculator.evaluate('2 ** 1000'))
        self.assertIn('thousands', arithmetic_calculator.evaluate('13,856 * 300')['error'])
        self.assertIn('error', arithmetic_calculator.evaluate('convert(1, "GB", "ms")'))
        self.assertAlmostEqual(self.r('convert(290, "µs", "s")'), 0.00029)
        self.assertAlmostEqual(self.r('nvme_wait_pct(6, 0.00029, 8)'), 5.568)


class CapacityPlanTest(unittest.TestCase):
    """Reproduces project/sources/Capacity Planning Stage.xlsx (64 cores, 2.5 GHz, 768 GB, HT on)."""
    import capacity_calculator as C  # noqa: E402
    HOST = dict(cores=64, ghz=2.5, ram_gb=768)

    def test_defaults_from_catalog(self):
        d = self.C.defaults()
        self.assertEqual([d[c]['cpu-overcommit'] for c in ('gold', 'silver', 'bronze')], [1, 2, 3])
        self.assertEqual([d[c]['memory-overcommit'] for c in ('gold', 'silver', 'bronze')], [1, 1.2, 1.4])

    def test_supply(self):
        s = self.C.supply(**self.HOST)
        self.assertEqual((s['threads'], s['cpu_threads'], s['cpu_reservable_ghz'], s['memory_gb']), (128, 114, 150, 704))

    def test_silver_vms_per_host(self):
        r = self.C.vms_per_host('silver', **self.HOST)
        self.assertEqual(r['vms']['allocation cpu'], 28.5)
        self.assertEqual(r['vms']['allocation memory'], 26.4)
        self.assertEqual(r['vms']['reservation memory'], 44.0)
        self.assertEqual((r['fit'], r['exact'], r['binding']), (25, 25.88, 'utilization memory'))

    def test_three_scenarios(self):
        want = {('gold', 6, 4, 2): (100.6, 72.9, 95.0, 64.8, 48.1, 65.7),
                ('silver', 2, 20, 4): (102.9, 100.4, 96.7, 65.9, 89.1, 100.5),
                ('bronze', 1, 5, 34): (71.3, 83.2, 58.3, 39.8, 100.0, 92.7)}
        for (_, g, s_, b), pct in want.items():
            r = self.C.consumption({'gold': g, 'silver': s_, 'bronze': b}, **self.HOST)
            self.assertEqual(tuple(r['consumption_pct'].values()), pct)

    def test_cluster_counts_only_hosts_that_carry_load(self):
        one = self.C.consumption({'silver': 25}, **self.HOST)['consumption_pct']['utilization memory']
        four = self.C.consumption({'silver': 100}, hosts=5, ha_hosts=1, **self.HOST)['consumption_pct']['utilization memory']
        self.assertEqual(one, four)

    def test_host_spec(self):
        want = {'gold': (7.12, 'allocation cpu', 64.0, 520), 'silver': (28.5, 'allocation cpu', 27.2, 839),
                'bronze': (43.85, 'utilization cpu', 13.6, 660)}
        for c, (fit, binding, need, ram) in want.items():
            r = self.C.host_spec(c, cores=64, ghz=2.5)
            self.assertEqual((r['fit'], r['cpu_binding'], max(r['memory_per_vm_gb'].values()), r['ram_gb']), (fit, binding, need, ram))
        self.assertEqual(self.C.plan({'cores': 64, 'ghz': 2.5, 'vm_class': 'silver'})['ram_gb'], 839)
        # the matching RAM makes memory bind together with CPU
        self.assertAlmostEqual(self.C.vms_per_host('silver', cores=64, ghz=2.5, ram_gb=839.2)['exact'], 28.5, places=1)

    def test_tool_entry_and_errors(self):
        self.assertEqual(self.C.plan({'cores': 64, 'ghz': 2.5, 'ram_gb': 768, 'vm_class': 'silver'})['fit'], 25)
        self.assertIn('error', self.C.plan({'cores': 64, 'ghz': 2.5}))
        self.assertIn('error', self.C.plan({'cores': 64, 'ghz': 2.5, 'ram_gb': 768, 'vms': {'platinum': 1}}))
        r = self.C.plan({'cores': 64, 'ghz': 2.5, 'ram_gb': 768, 'vm_class': 'silver', 'classes': {'silver': {'vcpu': 4}}})
        self.assertEqual(r['vm'], {'vcpu': 4, 'memory_gb': 16})


class CounterCalculatorTest(unittest.TestCase):
    """The NVMe wait of a VM (counter_calculator.nvme_wait)."""

    def test_nvme_wait_from_case(self):
        # NVMe wait by Little's law (cluster-performance, NVMe wait formula): 6 MBps x 256 x 290 µs / 8 vCPUs = 5.6%.
        case = {'vcpus': 8, 'metrics': [
            {'name': 'NVMe read bandwidth', 'object': 'pay-api-07', 'value': 6, 'unit': 'MBps'},
            {'name': 'NVMe read latency', 'object': 'esxi-pay-05', 'value': 290, 'unit': 'µs'},
            {'name': 'NVMe read bandwidth', 'object': 'esxi-pay-05', 'value': 380, 'unit': 'MBps'}]}
        out = counter_calculator.nvme_wait(case, 'pay-api-07, 8 vCPU')
        self.assertEqual(len(out), 1)
        self.assertIn('NVMe wait of pay-api-07 = 6 MBps x 256 pages per MB x 290 µs / 8 vCPUs = 5.6% of its vCPU time', out[0])
        self.assertIn('cluster-performance', out[0])
        self.assertEqual(counter_calculator.nvme_wait({'metrics': case['metrics'][1:]}, 'esxi-pay-05'), [])  # host bandwidth only


class KpiStepTest(unittest.TestCase):
    """When a KPI changed level (arithmetic_calculator.step, kpi_calculator.kpi_step_row), and which parts moved it."""

    def facts(self, risk, perf, hourly=None):
        k = {**kpi_series('Cluster Risk', risk, 'lower'), **({'parts_hourly': hourly} if hourly else {})}
        return {'asked_about_kpi': k, 'other_kpis': [kpi_series('Cluster Performance', perf)]}

    def test_a_step_is_found_and_the_other_kpi_held(self):
        r = kpi_calculator.kpi_step_row(self.facts([11] * 80 + [40] * 208, [91] * 288), CAT)
        self.assertEqual((r['step']['before'], r['step']['after']), (11, 40))
        self.assertEqual(r['others'][0][3], False)
        self.assertIn('Cluster Performance held: 91% the hour before, 91% the hour after.', answer_service.step_text(r))

    def test_a_slope_is_not_a_step(self):
        self.assertIsNone(kpi_calculator.kpi_step_row(self.facts([10 + i * 0.1 for i in range(288)], [91] * 288), CAT))

    def test_the_parts_that_moved_are_scored(self):
        times = [f'2026-10-18T{10 + h // 1:02d}:00:00+08:00' for h in range(14)]
        rows = [{'name': 'Highest ESXi memory reservation', 'unit': '%', 'hourly': [9] * 7 + [47] * 7},
                {'name': 'Worst ESXi memory ballooned', 'unit': '%', 'hourly': [0] * 14}]
        f = self.facts([11] * 80 + [40] * 88, [91] * 168, {'times': times, 'rows': rows})
        q = 'Why?\n\n' + pipeline_inputs.FACTS_HEADING + '\n' + json.dumps(f)
        lines = kpi_calculator.kpi_step_lines(q, CAT)
        self.assertEqual(len(lines), 2)
        self.assertIn('Highest ESXi memory reservation 9% to 47%', lines[1])
        self.assertIn('Unchanged: Worst ESXi memory ballooned', lines[1])


class MetricBandTest(unittest.TestCase):
    def test_bands_come_from_the_catalog_limits(self):
        f = {'asked_about_metric': {'name': 'Peak CPU Co-stop among any vCPU', 'unit': '%', 'now': 4.5, 'worst': {'v': 7.7, 't': 'x'},
                                    'percentile_95': 0.5},
             'other_metrics': {'VM': {'metrics': [{'name': 'VM Performance', 'unit': '%', 'now': 31.5, 'worst': {'v': 17}, 'percentile_95': 80}]}}}
        q = 'q\n\n' + pipeline_inputs.FACTS_HEADING + '\n' + json.dumps(f)
        line = band_calculator.metric_band_lines(q, CAT)[0]
        self.assertIn('Peak CPU Co-stop among any vCPU: now 4.5% red, worst 7.7% red, 95th percentile 0.5% green', line)
        self.assertIn('VM Performance: now 31.5% orange, worst 17% red, 5th percentile 80% green', line)  # PCM D-131


class ScoreEdgeTest(unittest.TestCase):
    """A score on a band limit is in the worse band, as in part_score and the adapter's kpi_score."""

    def test_score_band_on_each_limit(self):
        self.assertEqual([arithmetic_calculator.score_band(x) for x in (100, 75.01, 75, 50.01, 50, 25.01, 25, 0)],
                         ['green', 'green', 'yellow', 'yellow', 'orange', 'orange', 'red', 'red'])

    def test_part_score_agrees_on_each_limit(self):
        for v in (25, 50, 75):
            score, band = arithmetic_calculator.part_score(v, (0, 25, 50, 75, 100)[::-1])
            self.assertEqual((score, band), (v, arithmetic_calculator.score_band(v)))

    def now_band(self, name, now):
        f = {'asked_about_metric': {'name': 'Peak CPU Co-stop among any vCPU', 'unit': '%', 'now': 0, 'worst': {'v': 0}},
             'other_metrics': {'Cluster': {'metrics': [{'name': name, 'unit': '%', 'now': now, 'worst': {'v': now}}]}}}
        q = 'q\n\n' + pipeline_inputs.FACTS_HEADING + '\n' + json.dumps(f)
        return band_calculator.metric_band_lines(q, CAT)[0]

    def test_performance_on_each_limit(self):
        for v, band in ((75, 'yellow'), (50, 'orange'), (25, 'red')):
            self.assertIn(f'Cluster Performance: now {v}% {band}', self.now_band('Cluster Performance', v))

    def test_risk_and_consumption_on_each_limit(self):
        for name in ('Cluster Risk', 'Cluster Consumption'):
            for v, band in ((25, 'yellow'), (50, 'orange'), (75, 'red')):
                self.assertIn(f'{name}: now {v}% {band}', self.now_band(name, v))


class ProblemValueTest(unittest.TestCase):
    """"Is 48% a problem?" (SG-S-01, 2026-11-24): the live answer said "a problem because it is orange". A colour is the label
    the limits give a value; the reason is what the VMs waited for, how broad, how long (performance-kpi-design, section Is
    a value a problem). The figures that carry that reason, and the guard on a colour given as a reason."""

    PARTS = [('Worst peak vCPU Ready among all VMs', '%', 14.7), ('90th percentile peak vCPU Ready among VMs', '%', 0.8),
             ('Worst peak vCPU Co-stop among all VMs', '%', 6.1), ('90th percentile peak vCPU Co-stop among VMs', '%', 1.2),
             ('Worst peak memory wait among all VMs', '%', 0.0), ('90th percentile peak memory wait among VMs', '%', 0.0),
             ('Highest ESXi (error + dropped) network packets', '%', 0.43)]

    def card(self):
        vals = [86.0] * 200 + [60.0] * 40 + [40.0] * 8 + [86.0] * 40
        return {'label': 'Cluster Performance', 'better': 'higher', 'unit': '%', 'values': vals,
                'first_point': '2026-10-18T08:35:00+08:00', 'point_minutes': 5, 'now': 86, 'worst': {'v': 40, 't': 'x'},
                'percentile_95': 48.2,
                'parts_at_worst': {'kpi': 'Cluster Performance', 'time': '2026-10-19T08:30:00+08:00', 'kpi_value': 40,
                                   'parts': [{'name': n, 'unit': u, 'value': v} for n, u, v in self.PARTS]}}

    def q(self, facts):
        return 'q\n\n' + pipeline_inputs.FACTS_HEADING + '\n' + json.dumps(facts)

    def test_score_time_counts_points_past_each_limit(self):
        t = arithmetic_calculator.score_time([90, 70, 70, 40, 90, 70, 20], 'higher')
        self.assertEqual([x['points'] for x in t['past']], [5, 2, 1])
        self.assertEqual(t['run'], {'start': 1, 'end': 3, 'points': 3})
        t = arithmetic_calculator.score_time([10, 30, 80, 10], 'lower')  # Cluster Risk: worse above 25, 50, 75
        self.assertEqual([x['points'] for x in t['past']], [2, 1, 1])

    def test_time_line_gives_how_long(self):
        line = kpi_calculator.kpi_time_lines(self.q({'window': 'Last 24 hours', 'asked_about_kpi': self.card()}), CAT)[0]
        self.assertIn('below 75% (where green ends) 4 h; below 50% 40 min; below 25% never', line)
        self.assertIn('Longest unbroken stretch below 75%: 4 h, from 2026-10-19T01:15:00+08:00', line)

    def test_depth_and_breadth_say_few_or_many(self):
        line = kpi_calculator.depth_breadth_lines(self.q({'asked_about_kpi': self.card()}), CAT)[0]
        self.assertIn('peak vCPU Ready: worst VM 14.7% (orange), 90th percentile 0.8% (green): not cluster-wide: fewer than 10% of the VMs', line)
        self.assertIn('peak vCPU Co-stop: worst VM 6.1% (orange), 90th percentile 1.2% (orange): broad', line)
        self.assertIn('Highest ESXi (error + dropped) network packets 0.43% (red): the highest host only; no breadth row', line)
        self.assertIn('Green at both: peak memory wait', line)
        self.assertIn('In short: broad on peak vCPU Co-stop; not cluster-wide on peak vCPU Ready', line)
        self.assertIn('the cause says whose', line)

    def test_percentile_in_words_and_mirrored_bands(self):
        line = band_calculator.metric_band_lines(self.q({'asked_about_kpi': self.card()}), CAT)[0]
        self.assertIn('5th percentile 48.2% orange (95% of the window at 48.2% or better; the worst 5%, about 1 h 12 min, below it)', line)
        self.assertIn('never the reason it is a problem', line)
        risk = {'name': 'Cluster Risk', 'unit': '%', 'better': 'lower', 'now': 30, 'worst': {'v': 80}, 'percentile_95': 60}
        line = band_calculator.metric_band_lines(self.q({'asked_about_kpi': risk}), CAT)[0]
        self.assertIn('Cluster Risk: now 30% yellow, worst 80% red, 95th percentile 60% orange (95% of the window at 60% or lower', line)

    def test_opening_starts_with_the_figure_asked_about(self):
        facts = {'window': 'Last 24 hours', 'asked_about_kpi': self.card()}
        svc = answer_service.Service.__new__(answer_service.Service)
        svc.cat = CAT
        lead = svc.lead(facts, 'Is 48% a problem for this cluster?')
        self.assertTrue(lead.startswith('48% is the 5th percentile of Cluster Performance in the last 24 hours: 95% of the '
                                        'window at 48% or better; the worst 5%, about 1 h 12 min, below it. Cluster Performance fell'), lead)
        self.assertEqual(answer_service.figure_text('Is 33% a problem?', facts, CAT), '')
        self.assertTrue(answer_service.figure_text('Why 86%?', facts, CAT).startswith('86% is the latest value'))

    def test_percentile_name_is_no_repeated_figure(self):
        self.assertNotIn('95', answer_service.headline_figures(['48% is the 5th percentile: 95% of the window at 48% or better']))
        self.assertNotIn('5', answer_service.headline_figures(['48% is the 5th percentile']))

    def test_colour_as_a_reason_is_found(self):
        for t in ('Yes, 48.2% (the 95th percentile) is a problem because it is orange.',
                  'It is fine since the score is still in the green band.',
                  'Co-stop is red, so act on it today.',
                  'Orange means it is a problem.'):
            self.assertTrue(answer_service.colour_reasons(t), t)
        for t in ('Ready 14.7% on the worst VM (orange): in its worst 20 seconds a vCPU waited about 3 seconds for a core.',
                  'The worst VM is orange because it waited 14.7% of its time for a core.',
                  'Impact is red from 400 µs.'):
            self.assertEqual(answer_service.colour_reasons(t), [], t)

    def test_colour_as_a_reason_gets_one_rewrite(self):
        class Rewriter:
            calls = 0

            def __init__(self, reply):
                self.reply = reply

            def chat(self, model, messages, **kw):
                Rewriter.calls += 1
                return {'content': self.reply}
        svc = answer_service.Service.__new__(answer_service.Service)
        svc.model, svc.cfg = 'mock', {}
        good = 'Yes: for about 72 minutes the worst VM waited up to 14.7% of its time for a core.'
        svc.client = Rewriter(good)
        self.assertEqual(svc.no_colour_reason('Yes, it is a problem because it is orange.'), good)
        svc.client = Rewriter('Still a problem because it is orange.')
        self.assertEqual(svc.no_colour_reason('A problem because it is orange.'), 'A problem because it is orange.')
        self.assertEqual(svc.no_colour_reason(good), good)
        self.assertEqual(Rewriter.calls, 2)

    def test_screen_rules_forbid_a_colour_as_reason(self):
        self.assertIn('never write that a value is a problem, or fine, because of its colour', answer_service.SCREEN_RULES)
        self.assertIn('how broad (the depth and breadth line', answer_service.SCREEN_RULES)


HARNESS = os.path.dirname(os.path.abspath(__file__))
AGENT_SIDE = ('expert_agent', 'answer_modes', 'model_client', 'answer_service')


def loaded_after_import(module, folder=HARNESS):
    """The agent-side modules that are loaded once `module` is imported in a fresh interpreter (R-E2-039, T-E2-039a)."""
    code = ('import sys; sys.path.insert(0, %r); import %s; print(" ".join(m for m in %r if m in sys.modules))'
            % (HARNESS, module, AGENT_SIDE))
    out = subprocess.run([sys.executable, '-I', '-c', code], cwd=folder, capture_output=True, text=True, check=True)
    return out.stdout.split()


class CalculatorImportTest(unittest.TestCase):
    """A copy takes the exact computations without the agent, the model client and the service (R-E2-039)."""
    CALCULATORS = ('arithmetic_calculator', 'capacity_calculator', 'caller_facts', 'counter_calculator', 'kpi_calculator',
                   'band_calculator', 'pipeline_inputs')

    def test_no_calculator_module_loads_the_agent_side(self):
        for module in self.CALCULATORS:
            self.assertEqual(loaded_after_import(module), [], module)

    def test_the_check_fails_a_module_that_imports_the_agent(self):
        with tempfile.TemporaryDirectory() as folder:
            open(os.path.join(folder, 'bad_calculator.py'), 'w').write('import sys\nsys.path.insert(0, %r)\nimport expert_agent\n' % HARNESS)
            code = ('import sys; sys.path.insert(0, %r); import bad_calculator; print(" ".join(m for m in %r if m in sys.modules))'
                    % (folder, AGENT_SIDE))
            out = subprocess.run([sys.executable, '-I', '-c', code], cwd=folder, capture_output=True, text=True, check=True)
            self.assertIn('expert_agent', out.stdout.split())

    def test_a_function_exists_once(self):
        import expert_agent
        import answer_modes

        def defined(module):
            return {n for n, f in vars(module).items() if callable(f) and getattr(f, '__module__', None) == module.__name__}
        calculators = set()
        for name in ('caller_facts', 'counter_calculator', 'kpi_calculator', 'band_calculator'):
            calculators |= defined(__import__(name))
        for module in (expert_agent, answer_modes):
            self.assertEqual(defined(module) & calculators, set(), module.__name__)
