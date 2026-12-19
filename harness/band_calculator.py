"""Band calculators: the colour band of a value, from the catalog's five limits.

A calculator module (R-E2-039): it imports no agent, no model client and no service.
Inputs: the question text (with the caller's facts) or the case (the metrics a question or its screenshots state), and the
catalog. Outputs: the `Computed (exact)` lines that give each value its band (metric_band_lines, case_band_lines), and the
words for a percentile figure (percentile_name, percentile_words). The model gives these bands and never its own reading of
the limits.
"""
import arithmetic_calculator
import caller_facts


def case_band_lines(case, cat):
    """Stage 3: the band of each value the question states or a screenshot shows (the case's metrics), from the catalog's five
    limits for a metric that has them (R-E2-025). The model gives this band and no other. Figures from a caller's facts are
    banded by metric_band_lines."""
    parts, seen = [], set()
    for m in case.get('metrics') or []:
        if not isinstance(m, dict) or not m.get('name'):
            continue
        v = m.get('value')
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            continue
        lim = cat.kpi_limits(str(m['name']))
        if lim is None or (m['name'], v) in seen:
            continue
        seen.add((m['name'], v))
        unit = str(m.get('unit') or '').strip()
        unit = unit if unit in ('%', '') else ' ' + unit
        parts.append(f"{m['name']} {caller_facts.number_text(v)}{unit}: {arithmetic_calculator.part_score(v, lim['limits'])[1]}")
    if not parts:
        return []
    return ['- Bands of the values in the question or its screenshots, from the catalog limits. Give these bands, never your own '
            'reading of the limits; a band is the label of a value, never the reason it is a problem: ' + '; '.join(parts[:24])
            + '. [arithmetic_calculator.py: part_score with the five limits]']


def metric_band_lines(question, cat):
    """Stage 3: the band of each metric's figures on the screen (Now, Worst, and the 5th or 95th percentile by direction), from its five catalog limits
    (arithmetic_calculator.part_score), or for a 0-100% score from the score bands. The model gives these bands and never
    its own reading of the limits: it once called Co-stop 7.7% "orange (red beyond 4%)"; the limits 0, 1, 2, 4, 8 make it red."""
    facts = caller_facts.facts_in(question)
    if not facts:
        return []
    parts, seen = [], set()
    for m in caller_facts.figure_rows(facts, []):
        name = m['name']
        if name in seen:
            continue
        lim = cat.kpi_limits(name)
        score = lim is None and cat.change_level(name) is not None
        if lim is None and not score:
            continue
        seen.add(name)
        unit = (m.get('unit') or '').strip()
        unit = unit if unit in ('%', '') else ' ' + unit

        def band(v):
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                return None
            if not score:
                return arithmetic_calculator.part_score(v, lim['limits'])[1]
            b = arithmetic_calculator.score_band(v)
            return arithmetic_calculator.BANDS[3 - arithmetic_calculator.BANDS.index(b)] if worse_up else b
        sl = cat.score_line(name) if score else None
        worse_up = bool(sl and sl['direction'] == 'above') or m.get('better') == 'lower' or \
            (not score and lim['limits'][-1] > lim['limits'][0])
        figs = []
        pname = percentile_name(worse_up)
        for label, v in (('now', m.get('now')), ('worst', (m.get('worst') or {}).get('v') if isinstance(m.get('worst'), dict) else m.get('worst')),
                         (pname, m.get('percentile_95'))):
            b = band(v)
            if b:
                fig = f'{label} {caller_facts.number_text(v)}{unit} {b}'
                if label == pname:
                    fig += f" ({percentile_words(v, unit, worse_up, m)})"
                figs.append(fig)
        if figs:
            note = ' (left out of the score while green)' if lim and lim.get('excluded_when_green') else ''
            parts.append(f"{name}: {', '.join(figs)}{note}")
    if not parts:
        return []
    return ['- Bands of the figures on the screen, from the catalog limits. Give these bands, never your own reading of the '
            'limits; a band is the label of a value, never the reason it is a problem: ' + '; '.join(parts[:24])
            + '. [arithmetic_calculator.py: part_score with the five limits; score_band for a score]']


def percentile_name(worse_up):
    """The name PCM gives the percentile figure beside a chart (PCM D-131): the value 95% of the points were better than
    is the 5th percentile where higher is better, the 95th where higher is worse. PCM's field is percentile_95 for both."""
    return '95th percentile' if worse_up else '5th percentile'


def percentile_words(v, unit, worse_up, m):
    """What the screen's percentile figure means, in words: the value 95% of the points were better than, near the worst
    end of the window. With the window's points, the worst 5% as a time span."""
    n, mins = 0, None
    for s in caller_facts.series(m, [], limit=1):
        n, mins = sum(isinstance(x, (int, float)) for x in s['values']), caller_facts.point_minutes(s)
    worst5 = f', about {caller_facts.duration(0.05 * n * mins)}' if n and mins else ''
    return (f"95% of the window at {caller_facts.number_text(v)}{unit} or {'lower' if worse_up else 'better'}; the worst 5%{worst5}, "
            f"{'above' if worse_up else 'below'} it")
