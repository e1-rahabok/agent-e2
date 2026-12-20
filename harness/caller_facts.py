"""The caller's facts, read by code: where they sit in the question and what series, parts and figures they hold.

A calculator module (R-E2-039): it imports no agent, no model client and no service. Inputs: a question string that may carry
the caller's facts as one JSON object below pipeline_inputs.FACTS_HEADING (PCM sends them with each question). Outputs: the
question without the caller's answer rules (without_rules), the facts as a dict (facts_in), and the pieces of them that the
calculators read: KPI series (series), parts at one point (part_sets), figures (figure_rows), hourly sub-metrics
(hourly_rows), times and spans (time_of, point_minutes, duration, parse_time, nearest_index).
"""
import json
import re
from datetime import datetime, timedelta

from pipeline_inputs import FACTS_HEADING, RULES_HEADING


def without_rules(question):
    """The question as stages 1 and 2 read it: the caller's answer rules removed, its facts kept."""
    q = question or ''
    i = q.find(RULES_HEADING)
    if i < 0:
        return q
    j = q.find(FACTS_HEADING, i)
    return q[:i].rstrip() + ('\n\n' + q[j:] if j >= 0 else '')


def facts_in(question):
    """The caller's facts below FACTS_HEADING, as a dict; None when the question carries none or they do not parse."""
    i = (question or '').find(FACTS_HEADING)
    if i < 0:
        return None
    try:
        facts, _ = json.JSONDecoder().raw_decode(question[i + len(FACTS_HEADING):].lstrip())
    except json.JSONDecodeError:
        return None
    return facts if isinstance(facts, dict) else None


def series(node, out, limit=3):
    """KPI series in the facts: an object with a name (label or name) and its points ([time, value] pairs or {t, v}) or
    values (with first_point and point_minutes). The series asked about comes first: PCM names it asked_about_*."""
    if len(out) >= limit:
        return out
    if isinstance(node, dict):
        name = node.get('label') or node.get('name')
        pts, vals = node.get('points'), node.get('values')
        if name and isinstance(pts, list) and pts:
            ts = [p[0] if isinstance(p, (list, tuple)) else (p or {}).get('t') for p in pts]
            vs = [p[1] if isinstance(p, (list, tuple)) else (p or {}).get('v') for p in pts]
            out.append({'name': name, 'better': node.get('better') or 'higher', 'unit': node.get('unit'), 'times': ts, 'values': vs})
        elif name and isinstance(vals, list) and vals:
            out.append({'name': name, 'better': node.get('better') or 'higher', 'unit': node.get('unit'), 'values': vals,
                        'first': node.get('first_point'), 'minutes': node.get('point_minutes')})
        keys = sorted(node, key=lambda k: not str(k).startswith('asked_about'))
        for k in keys:
            if isinstance(node[k], (dict, list)):
                series(node[k], out, limit)
    elif isinstance(node, list):
        for v in node:
            series(v, out, limit)
    return out


def time_of(s, i):
    if s.get('times'):
        return s['times'][i]
    if s.get('first') and s.get('minutes'):
        try:
            return (datetime.fromisoformat(str(s['first'])) + timedelta(minutes=s['minutes'] * i)).isoformat()
        except ValueError:
            return None
    return None


def point_minutes(s):
    """The length of one point of a series from _series, in minutes: given (point_minutes), or the gap of its first two
    times. None when neither is known."""
    if s.get('minutes'):
        return s['minutes']
    if s.get('times') and len(s['times']) > 1:
        a, b = parse_time(s['times'][0]), parse_time(s['times'][1])
        return (b - a).total_seconds() / 60 if a and b else None
    return None


def duration(minutes):
    """Minutes as a person reads a time span: 72 -> "1 h 12 min", 45 -> "45 min"."""
    m = int(round(minutes))
    return f'{m // 60} h {m % 60} min' if m >= 60 and m % 60 else f'{m // 60} h' if m >= 60 else f'{m} min'


def bare_name(n):
    return re.sub(r'\s*\(.*?\)\s*$', '', str(n or '')).strip().lower()


def figure_rows(node, out):
    """Metrics with their figures in the facts: an object with a name, now, worst and 95th percentile (a VM's layers)."""
    if isinstance(node, dict):
        if (node.get('name') or node.get('label')) and 'now' in node and 'worst' in node:
            out.append(node if node.get('name') else {**node, 'name': node['label']})
        for v in node.values():
            if isinstance(v, (dict, list)):
                figure_rows(v, out)
    elif isinstance(node, list):
        for v in node:
            figure_rows(v, out)
    return out


def hourly_rows(node, out):
    """Sub-metrics over the window, one value an hour: an object with "times" and "rows" of {name, unit, hourly}. PCM sends
    them with a KPI question (D-125) so a step can be explained, not only the worst point."""
    if isinstance(node, dict):
        if isinstance(node.get('times'), list) and isinstance(node.get('rows'), list) and \
                all(isinstance(r, dict) and isinstance(r.get('hourly'), list) for r in node['rows']):
            out.append(node)
        for v in node.values():
            if isinstance(v, (dict, list)):
                hourly_rows(v, out)
    elif isinstance(node, list):
        for v in node:
            hourly_rows(v, out)
    return out


def parse_time(t):
    try:
        return datetime.fromisoformat(str(t))
    except ValueError:
        return None


def nearest_index(times, when):
    ds = [(abs((d - when).total_seconds()), i) for i, d in enumerate(parse_time(t) for t in times) if d is not None]
    return min(ds)[1] if ds else None


def part_sets(node, out):
    """KPI parts at one point in the facts: an object with a list "parts" of {name, value}, and the KPI's name (kpi),
    time and value (kpi_value). PCM sends them for the KPI's worst point of the window (parts_at_worst)."""
    if isinstance(node, dict):
        ps = node.get('parts')
        if isinstance(ps, list) and ps and all(isinstance(p, dict) and p.get('name') for p in ps):
            out.append(node)
        for v in node.values():
            if isinstance(v, (dict, list)):
                part_sets(v, out)
    elif isinstance(node, list):
        for v in node:
            part_sets(v, out)
    return out


def number_text(v):
    return f'{v:g}' if isinstance(v, (int, float)) else str(v)
