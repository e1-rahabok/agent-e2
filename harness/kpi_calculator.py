"""KPI calculators: how a KPI moved, how long, how broad and why, from the caller's facts. Exact numbers the model reads
instead of computing.

A calculator module (R-E2-039): it imports no agent, no model client and no service, only caller_facts.py,
arithmetic_calculator.py and the catalog.
Inputs: the question text (which carries the caller's facts) or the parsed facts, and the catalog (catalog_database.get).
Outputs: the `Computed (exact)` lines of stage 3 (kpi_trends, kpi_part_lines, kpi_step_lines, kpi_time_lines,
depth_breadth_lines) and the rows behind them (kpi_trend_rows, kpi_step_row, capacity_check_row), which the opening of an
answer reads too, so a line and its opening never differ.
"""
import re

import arithmetic_calculator
import caller_facts


def kpi_time_lines(question, cat):
    """Stage 3: how long each 0-100% score in the caller's facts spent past its band limits in the window
    (arithmetic_calculator.score_time), and its longest unbroken stretch past the green limit. How long a problem lasted
    is part of whether it is one; a colour alone says nothing about it (performance-kpi-design, section Is a value a
    problem)."""
    facts = caller_facts.facts_in(question)
    if not facts:
        return []
    out = []
    for s in caller_facts.series(facts, []):
        if cat.change_level(s['name']) is None:
            continue  # not a 0-100% score
        mins = caller_facts.point_minutes(s)
        sl = cat.score_line(s['name'])
        better = 'lower' if (sl and sl['direction'] == 'above') or s['better'] == 'lower' else 'higher'
        try:
            t = arithmetic_calculator.score_time(s['values'], better)
        except arithmetic_calculator.CalcError:
            continue
        side = 'below' if better == 'higher' else 'above'

        def span(p):
            return caller_facts.duration(p * mins) if mins else f'{p} points'
        parts = [f"{side} {x['limit']:g}%{' (where green ends)' if i == 0 else ''} {span(x['points']) if x['points'] else 'never'}"
                 for i, x in enumerate(t['past'])]
        line = (f"- {s['name']}, time {side} its band limits in the window ({t['points']} points"
                f"{f' of {mins:g} minutes' if mins else ''}): " + '; '.join(parts) + '.')
        r = t['run']
        if r:
            a, b = caller_facts.time_of(s, r['start']), caller_facts.time_of(s, r['end'])
            line += (f" Longest unbroken stretch {side} {t['past'][0]['limit']:g}%: {span(r['points'])}"
                     + (f', from {a} to {b}' if a and b else '') + '.')
        out.append(line + ' [arithmetic_calculator.py: score_time, points past each band limit of the score]')
    return out


def _resource(name):
    """The resource of a depth or breadth row: 'Worst peak vCPU Ready among all VMs (%)' and '90th percentile peak vCPU
    Ready among VMs (%)' are both 'peak vCPU Ready'. None for a row that is neither."""
    m = re.match(r'(?i)\s*(worst|90th percentile)\s+(.*?)\s+among\b', str(name or ''))
    return (m.group(1).lower().startswith('worst'), m.group(2).strip()) if m else None


def depth_breadth_lines(question, cat):
    """Stage 3 for a provider KPI's sub-metrics at one point (parts_at_worst): each resource's depth row (the worst VM)
    against its breadth row (the 90th percentile of the VMs), so the answer says whether a few VMs waited or many
    (performance-kpi-design, section Depth and breadth). A breadth row past green means at least 10% of the VMs waited
    that much or more; a depth row past green with its breadth row green means the worst VMs only. A row with no pair
    (bad packets of the highest host) is one host."""
    facts = caller_facts.facts_in(question)
    if not facts:
        return []
    out = []
    for ps in caller_facts.part_sets(facts, [])[:2]:
        pairs, single = {}, []
        for p in ps['parts']:
            lim = cat.kpi_limits(p['name'])
            v = p.get('value')
            if lim is None or not isinstance(v, (int, float)) or isinstance(v, bool):
                continue
            band = arithmetic_calculator.part_score(v, lim['limits'])[1]
            unit = (p.get('unit') or '').strip()
            r = _resource(p['name'])
            if r:
                pairs.setdefault(r[1], {})['depth' if r[0] else 'breadth'] = (v, unit, band)
            elif band != 'green':
                one = 'host' if re.search(r'esxi|host', p['name'], re.I) else 'object'
                single.append(f"{p['name']} {caller_facts.number_text(v)}{unit} ({band}): the highest {one} only; no breadth row")
        if not any(len(x) == 2 for x in pairs.values()):
            continue
        broad, few, quiet, txt = [], [], [], []
        for res, x in pairs.items():
            if len(x) != 2:
                continue
            (dv, du, db), (bv, bu, bb) = x['depth'], x['breadth']
            if bb != 'green':
                broad.append(res)
                how = 'broad: at least 10% of the VMs waited this much or more'
            elif db != 'green':
                few.append(res)
                how = 'not cluster-wide: fewer than 10% of the VMs'
            else:
                quiet.append(res)
                continue
            txt.append(f"{res}: worst VM {caller_facts.number_text(dv)}{du} ({db}), 90th percentile {caller_facts.number_text(bv)}{bu} ({bb}): {how}")
        when = ps.get('time')
        line = f"- Depth and breadth of {ps.get('kpi') or 'the score'}{f' at {when}' if when else ''}: " + ('; '.join(txt + single) or 'every row green')
        if quiet:
            line += f". Green at both: {', '.join(quiet)}"
        summary = []
        if broad:
            summary.append(f"broad on {', '.join(broad)}")
        if few:
            summary.append(f"not cluster-wide on {', '.join(few)}")
        line += (('. In short: ' + '; '.join(summary) if summary else '') + '. With fewer than 10 VMs the 90th percentile is '
                 'the worst VM. The count says how widespread; the cause says whose: a CPU limit or a vCPU count is the VM\'s, '
                 'VMs on one host are that host\'s placement')
        out.append(line + ' [arithmetic_calculator.py: part_score of each depth and breadth row with its five limits]')
    return out


def kpi_trend_rows(facts, cat):
    """How each KPI series in the caller's facts moved across the window, against its KPI change level
    (catalog/thresholds-performance, change): the numbers behind the stage 3 line (kpi_trends) and behind the opening
    sentence the person reads first (answer_service.lead_text). One computation for both, so the two never differ."""
    out = []
    for s in caller_facts.series(facts or {}, []):
        if sum(isinstance(v, (int, float)) for v in s['values']) < 12:
            continue
        row = cat.change_level(s['name'])
        level = row['value'] if row else None
        try:
            t = arithmetic_calculator.trend(s['values'], s['better'], level)
        except arithmetic_calculator.CalcError:
            continue
        out.append({'name': s['name'], 'better': s['better'], 'unit': s.get('unit') or '', 'level': level,
                    'when': caller_facts.time_of(s, t['worst_index']), 'trend': t})
    return out


def kpi_trends(question, cat):
    """Stage 3 for a series the caller sent: how the KPI moved across the window, against its KPI change level
    (catalog/thresholds-performance, change), so the answer never calls a normal movement a drop."""
    out = []
    for r in kpi_trend_rows(caller_facts.facts_in(question), cat):
        t, level, when = r['trend'], r['level'], r['when']
        side = 'below' if r['better'] == 'higher' else 'above'
        line = (f"- {r['name']} across the window ({t['points']} points): median {t['median']:g}, lowest {t['low']:g}, "
                f"highest {t['high']:g}. The worst, {t['worst']:g}{f' at {when}' if when else ''}, is {t['worse_move']:g} points "
                f"{side} the median.")
        if level is None:
            line += f" No change level is set for {r['name']}: give the range and do not call a move a drop."
        elif t['verdict'] == 'steady':
            line += (f" Change level: {level:g} points. Verdict: steady. No drop: the worst point is the score's normal "
                     'movement, not an event.')
        else:
            moved = t['worse_move'] if t['verdict'] == 'worsened' else t['better_move']
            line += f" Change level: {level:g} points. Verdict: {t['verdict']}, by {moved:g} points from the median."
        out.append(line + ' [arithmetic_calculator.py: ' + ' '.join(t['notes']) + ']')
    return out


def capacity_check_row(facts, cat):
    """Close for business on a cluster's Capacity page, in its order (vsphere/object-types/cluster/decision-tree/
    can-cluster-take-more-vms): Consumption first; contention (Cluster Performance (%)) overrides; Risk decides only when
    both are orange. Values: the latest Periodic Cluster Check the caller sent (95th percentile of 24 hours for Consumption
    and Risk, 5th for Performance), else the same percentiles of the series. Limits: catalog/thresholds-capacity,
    decisions. Risk: the production limit for every cluster, as release 1.0 has no data on a cluster's environment
    (Q-WS-138). None when the facts are not a cluster's Capacity page or card."""
    if not isinstance(facts, dict) or str(facts.get('pillar') or '').lower() != 'capacity':
        return None
    lim = {r['id']: r['value'] for r in cat._q("SELECT id, value FROM thresholds WHERE use = 'decision' AND id LIKE 'closure-cluster-%'")}
    if len(lim) < 6:
        return None
    chk = facts.get('check') or {}
    vals = {k: chk.get(k) for k in ('consumption', 'performance', 'risk')}
    if not all(isinstance(v, (int, float)) for v in vals.values()):
        ser = {caller_facts.bare_name(x['name']): x for x in caller_facts.series(facts, [], limit=6)}
        for k, name, p in (('consumption', 'cluster consumption', 95), ('performance', 'cluster performance', 5), ('risk', 'cluster risk', 95)):
            x = ser.get(name)
            if not isinstance(vals[k], (int, float)) and x:
                try:
                    vals[k] = arithmetic_calculator.percentile(x['values'], p)
                except arithmetic_calculator.CalcError:
                    pass
    c, pf, r = vals['consumption'], vals['performance'], vals['risk']
    if not isinstance(c, (int, float)):
        return None
    c_lv = 'red' if c > lim['closure-cluster-consumption-red'] else 'orange' if c > lim['closure-cluster-consumption-orange'] else 'clear'
    p_lv = None if not isinstance(pf, (int, float)) else 'red' if pf < lim['closure-cluster-performance-red'] else \
        'orange' if pf < lim['closure-cluster-performance-orange'] else 'clear'
    r_lim = lim['closure-cluster-risk-prod']
    both = c_lv == 'orange' and p_lv == 'orange'
    closed = 'red' in (c_lv, p_lv) or (both and isinstance(r, (int, float)) and r > r_lim)
    return {'consumption': c, 'performance': pf, 'risk': r, 'c_level': c_lv, 'p_level': p_lv, 'both_orange': both,
            'closed': closed, 'limits': lim, 'risk_limit': r_lim, 'from_check': bool(chk)}


def kpi_step_lines(question, cat):
    """Stage 3 for when a KPI changed level (arithmetic_calculator.step): the step's time and size against the KPI change
    level; how the other KPIs on the page moved in the same two hours; and, with the hourly sub-metrics, which ones moved
    the score across the step, each scored with its catalog limits before and after. Answers "Risk went from green to
    yellow but Performance did not drop: why?" with the moment of the change, not the worst point."""
    facts = caller_facts.facts_in(question)
    if not facts:
        return []
    r = kpi_step_row(facts, cat)
    if not r:
        return []
    s, series, st, row, width, when = r['series'], r['others'], r['step'], r['level'], r['width'], r['when']
    return _step_lines(facts, cat, s, series, st, row, width, when)


STEP_FACTOR = 2  # a change of level: at least twice the KPI change level from one hour to the next; less is a slope


def kpi_step_row(facts, cat):
    """The step of the KPI asked about (the first series in the facts), or None: {series, others, step, level, width, when,
    others_moved: [(name, before, after, moved)]}. One computation for the stage 3 line and the opening the person reads."""
    series = caller_facts.series(facts or {}, [], limit=4)
    if not series:
        return None
    s = series[0]
    row = cat.change_level(s['name'])
    minutes = caller_facts.point_minutes(s)
    if not row or not minutes:
        return None
    width = max(2, int(round(60 / minutes)))
    try:
        st = arithmetic_calculator.step(s['values'], s['better'], row['value'], width)
    except arithmetic_calculator.CalcError:
        return None
    if st['move'] < STEP_FACTOR * row['value']:
        return None  # the steepest hour of a slope, not a change of level
    others = []
    for o in series[1:]:
        r = cat.change_level(o['name'])
        lo, hi = st['index'] - width, st['index'] + width
        if r is None or hi > len(o['values']) or lo < 0:
            continue
        b = sorted(v for v in o['values'][lo:st['index']] if isinstance(v, (int, float)))
        a = sorted(v for v in o['values'][st['index']:hi] if isinstance(v, (int, float)))
        if a and b:
            mb, ma = b[len(b) // 2], a[len(a) // 2]
            others.append((o['name'], mb, ma, abs(ma - mb) >= r['value'], r['value']))
    return {'series': s, 'others': others, 'step': st, 'level': row, 'width': width, 'when': caller_facts.time_of(s, st['index'])}


def _step_lines(facts, cat, s, others, st, row, width, when):
    u = '%' if (s.get('unit') or '%') == '%' else ''
    way = 'up' if s['better'] == 'lower' else 'down'
    line = (f"- {s['name']} stepped {way} at {when}: median {st['before']:g}{u} the hour before, {st['after']:g}{u} the hour "
            f"after, {st['move']:g} points (change level {row['value']:g}). This is the moment the score changed level; its "
            'worst point may be later.')
    for name, mb, ma, moved, lv in others:
        line += (f" {name} in the same two hours: median {mb:g}% the hour before, {ma:g}% the hour after: "
                 + ('it moved too.' if moved else f"no move (change level {lv:g}): it did not follow."))
    out = [line + ' [arithmetic_calculator.py: step, median of an hour before against an hour after]']
    hs = caller_facts.hourly_rows(facts, [])
    at = caller_facts.parse_time(when) if when else None
    if not hs or at is None:
        return out
    from datetime import timedelta
    h = hs[0]
    i0, i1 = caller_facts.nearest_index(h['times'], at - timedelta(hours=1)), caller_facts.nearest_index(h['times'], at + timedelta(hours=1))
    if i0 is None or i1 is None or i0 == i1:
        return out
    sl = cat.score_line(s['name'])
    flipped = bool(sl and sl['direction'] == 'above')
    rows0, rows1, units = [], [], {}
    for r in h['rows']:
        lim = cat.kpi_limits(r['name'])
        if lim is None or len(r['hourly']) <= max(i0, i1):
            continue
        units[r['name']] = (r.get('unit') or '').strip()
        base = {'name': r['name'], 'limits': lim['limits'], 'excluded_when_green': lim['excluded_when_green']}
        rows0.append({**base, 'value': r['hourly'][i0]})
        rows1.append({**base, 'value': r['hourly'][i1]})
    try:
        k0, k1 = arithmetic_calculator.kpi_parts(rows0), arithmetic_calculator.kpi_parts(rows1)
    except arithmetic_calculator.CalcError:
        return out
    p0 = {x['name']: x for x in k0['rows']}
    p1 = {x['name']: x for x in k1['rows']}
    v0 = {r['name']: r['value'] for r in rows0}
    v1 = {r['name']: r['value'] for r in rows1}
    moved = []
    for n in v0:
        d = p1.get(n, {}).get('points_lost', 0) - p0.get(n, {}).get('points_lost', 0)
        b0 = p0[n]['band'] if n in p0 else 'green'
        b1 = p1[n]['band'] if n in p1 else 'green'
        moved.append((d, n, b0, b1))
    moved.sort(reverse=True)
    pts = 'points added' if flipped else 'points lost'
    parts = [f"{n} {caller_facts.number_text(v0[n])}{units[n]} to {caller_facts.number_text(v1[n])}{units[n]} ({b0} to {b1}, {d:+.1f} {pts})"
             for d, n, b0, b1 in moved if d >= 0.5][:6]
    held = [n for d, n, b0, b1 in moved if abs(d) < 0.5 and b0 == b1]
    if parts:
        out.append(f"- Across the step, sub-metrics at {h['times'][i0]} against {h['times'][i1]}, the ones that moved "
                   f"{s['name']} most first: " + '; '.join(parts) + '.'
                   + (f" Unchanged: {', '.join(held)}." if held else '')
                   + ' [arithmetic_calculator.py: kpi_parts at both times, the difference in points per sub-metric]')
    return out


def kpi_part_lines(question, cat):
    """Stage 3 for the sub-metrics of a score the caller sent at one point: each scored with its five catalog limits, the
    score rebuilt, and the points the score moved split among them (arithmetic_calculator.kpi_parts), so the answer names
    the sub-metric that moved the score instead of guessing. One method for every score: a KPI (100 best) and a model whose
    score line says higher is worse (Cluster Risk, Cluster Consumption: 100 minus the weighted average, as the
    VCF vCommunity Adapter publishes them). No breakdown when a sub-metric has no catalog line."""
    facts = caller_facts.facts_in(question)
    if not facts:
        return []
    out = []
    for ps in caller_facts.part_sets(facts, [])[:2]:
        name, when, shown = ps.get('kpi') or 'The score', ps.get('time'), ps.get('kpi_value')
        sl = cat.score_line(name)
        flipped = bool(sl and sl['direction'] == 'above')
        rows, unknown, by_name = [], [], {}
        for p in ps['parts']:
            lim = cat.kpi_limits(p['name'])
            if lim is None:
                unknown.append(p['name'])
                continue
            rows.append({'name': p['name'], 'value': p.get('value'), 'limits': lim['limits'],
                         'excluded_when_green': lim['excluded_when_green']})
            by_name[p['name']] = p
        head = f"- {name}{f' at {when}' if when else ''}"
        if unknown:
            vals = '; '.join(f"{p['name']} {caller_facts.number_text(p.get('value'))}{(p.get('unit') or '').strip()}" for p in ps['parts'])
            out.append(f"{head}: sub-metrics {vals}. No breakdown: no catalog limits for {', '.join(unknown)}.")
            continue
        try:
            r = arithmetic_calculator.kpi_parts(rows)
        except arithmetic_calculator.CalcError:
            continue
        value = round(100.0 - r['kpi'], 2) if flipped else r['kpi']
        how = ' (100 minus the weighted average: higher is worse)' if flipped else ''
        off = isinstance(shown, (int, float)) and abs(value - shown) > 1
        line = f"{head}: rebuilt from its {len(ps['parts'])} sub-metrics with the catalog limits, {value:g}{how}"
        if isinstance(shown, (int, float)):
            line += f" (the chart shows {shown:g})"
        if off:
            # Not the sub-metrics the score was computed from (or a limit differs): no points, no order.
            band = {x['name']: x['band'] for x in r['rows']}
            vals = '; '.join(f"{p['name']} {caller_facts.number_text(p.get('value'))}{(p.get('unit') or '').strip()}"
                             f"{', ' + band[p['name']] if p['name'] in band else ', left out while green'}" for p in ps['parts'])
            out.append(line + '. The rebuild differs from the chart by more than 1 point: the sub-metrics or a limit differ from '
                       f'what the score was computed from, so no sub-metric can be named as the cause. Sub-metrics, in no order: {vals}.')
            continue
        verb, pts = ('pushed', 'points added') if flipped else ('pulled', 'points lost')
        line += (f". The sub-metrics add {r['lost']:g} points of {name}." if flipped else f". It lost {r['lost']:g} points.")
        parts = []
        for x in r['rows']:
            p = by_name[x['name']]
            unit = (p.get('unit') or '').strip()
            txt = f"{x['name']} {x['value']:g}{unit}: score {x['score']:g}, {x['band']}, {x['points_lost']:g} {pts} ({x['share']:.0f}%)"
            if isinstance(p.get('median'), (int, float)):
                txt += f", window median {p['median']:g}{unit}"
            parts.append(txt)
        line += f' Sub-metrics, most {pts} first: ' + '; '.join(parts) + '.'
        if r['left_out']:
            line += f" Left out while green: {', '.join(r['left_out'])}."
        top = [x for x in r['rows'] if x['points_lost'] > 0 and r['rows'][0]['points_lost'] - x['points_lost'] <= 0.5]
        way = 'up' if flipped else 'down'
        if len(top) == 1:
            line += f" The sub-metric that {verb} {name} {way} most: {top[0]['name']} ({top[0]['share']:.0f}% of the {pts})."
        elif top:
            line += (f" The sub-metrics that {verb} {name} {way} most, level within half a point: "
                     + '; '.join(f"{x['name']} ({x['share']:.0f}%)" for x in top) + '.')
        out.append(line + ' [arithmetic_calculator.py: ' + ' '.join(r['notes']) + ']')
    return out
