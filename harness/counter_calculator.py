"""Counter calculators: a summation counter in milliseconds as a percent, and the NVMe wait of a VM.

A calculator module (R-E2-039): it imports no agent, no model client and no service.
Inputs: the case (the metrics the question names, with value, unit and interval), the question text and the catalog.
Outputs: `Computed (exact)` lines: summation_lines (cpu.ready.summation in ms to % of one vCPU and per vCPU, by the chart
interval) and nvme_wait (a VM's NVMe wait on a tiered host).
"""
import re

import arithmetic_calculator
import catalog_database

COUNTER_MS = re.compile(r'\b([a-z]+\.[a-zA-Z]+(?:\.[a-z]+)?)\s*(?:=|:|of|at|is)?\s*([\d][\d,]*(?:\.\d+)?)\s*ms\b')
VCPUS = re.compile(r'\b(\d+)[- ]?vCPU', re.I)
INTERVAL_SECONDS = (  # the vSphere Client chart intervals: vsphere/tools/vsphere-client/vcenter-statistics
    (re.compile(r'real[- ]?time|20[- ]?s(ec(ond)?s?)?\b', re.I), 20),
    (re.compile(r'past day|1 day|one day|5[- ]?min(ute)?s?\b|300 ?s', re.I), 300),
    (re.compile(r'past week|1 week|30[- ]?min(ute)?s?\b', re.I), 1800),
    (re.compile(r'past month|1 month|2[- ]?hours?\b', re.I), 7200),
    (re.compile(r'past year|1 year', re.I), 86400),
)


def chart_interval(text):
    for pat, sec in INTERVAL_SECONDS:
        if pat.search(str(text or '')):
            return sec
    return None


HOST_OBJECT = re.compile(r'esxi|host', re.I)


def _nvme_read(m, word):
    n = str(m.get('name') or '').lower()
    return 'nvme' in n and 'read' in n and word in n and isinstance(m.get('value'), (int, float))


def nvme_wait(case, question):
    """NVMe wait of a VM on a tiered host (cluster-performance, section NVMe wait formula), from the case: the VM's NVMe
    read bandwidth (a reading whose object is not a host), the host's NVMe read latency and the VM's vCPU count. Nothing
    when one is missing or the case is unreadable: the model then reads the formula from the knowledge base."""
    ms = case.get('metrics') or []
    bw = [m for m in ms if _nvme_read(m, 'bandwidth') and m.get('object') and not HOST_OBJECT.search(str(m['object']))]
    lat = [m for m in ms if _nvme_read(m, 'latency') and not (m.get('object') and not HOST_OBJECT.search(str(m['object'])))]
    v = VCPUS.search(question)
    vcpus = case.get('vcpus') or (int(v.group(1)) if v else None)
    if not (bw and lat and vcpus):
        return []
    out = []
    for b in bw[:2]:
        for l in list({m['value']: m for m in lat}.values())[:2]:
            unit = str(l.get('unit') or 'us').strip().lower().replace('microseconds', 'us').replace('milliseconds', 'ms')
            sec = arithmetic_calculator.evaluate(f'convert({l["value"]}, "{unit}", "s")')
            if 'result' not in sec:
                continue
            r = arithmetic_calculator.evaluate(f"nvme_wait_pct({b['value']}, {sec['result']}, {vcpus})")
            if 'result' in r:
                out.append(f"- NVMe wait of {b['object']} = {b['value']:g} MBps x 256 pages per MB x {l['value']:g} {l.get('unit') or 'µs'} "
                           f"/ {vcpus:g} vCPUs = {r['result']:.1f}% of its vCPU time. [arithmetic_calculator.py: {' '.join(r['notes'])}]")
    return out


def summation_lines(case, question, cat):
    """Summation counters given in ms, turned into % of one vCPU and per vCPU by arithmetic_calculator.py: the counters the
    case names and the code-only reading of the question ('cpu.ready.summation = 8,000 ms'). The interval comes from the
    metric or the question; a counter with none is left out."""
    lines = []
    found = list(case.get('metrics') or [])
    for key, num in COUNTER_MS.findall(question):  # the code-only reading: 'cpu.ready.summation = 8,000 ms'
        found.append({'name': key, 'value': float(num.replace(',', '')), 'unit': 'ms'})
    if not case.get('vcpus'):
        v = VCPUS.search(question)
        case = dict(case, vcpus=int(v.group(1)) if v else None)
    for m in found:
        unit = str(m.get('unit') or '').lower()
        value = m.get('value')
        if not isinstance(value, (int, float)) or unit not in ('ms', 'millisecond', 'milliseconds'):
            continue
        rows = cat.lookup(str(m['name']), catalog_database.norm_object(m.get('object')) if m.get('object') else None).get('counters', [])
        if not any(r.get('rollup') == 'summation' for r in rows[:2]) and 'summation' not in str(m['name']).lower():
            continue
        sec = chart_interval(m.get('interval')) or chart_interval(question)
        if not sec:
            continue
        one = arithmetic_calculator.evaluate(f'summation_to_percent({value}, {sec}, 1)')
        line = f"- {m['name']} = {value:g} ms in a {sec}-second sample: {one.get('result'):g}% of one vCPU"
        if case.get('vcpus'):
            per = arithmetic_calculator.evaluate(f"summation_to_percent({value}, {sec}, {case['vcpus']})")
            line += f"; {per.get('result'):g}% per vCPU of {case['vcpus']:g} vCPUs (the counter sums every vCPU)"
        lines.append(line + '. [arithmetic_calculator.py: ' + '; '.join(one.get('notes') or []) + ']')
    return lines
