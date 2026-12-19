"""Stage 3, compute: code runs the exact tools on the case's values and the caller's facts.

Inputs: the case (stage 1), the question text with the caller's facts, the retriever (for the catalog) and the config switch
question_bands. Output: one text block, `Computed (exact):` and one line for each exact result, or an empty string. The model
uses these lines and never computes again. The calculators are the modules counter_calculator.py, kpi_calculator.py and
band_calculator.py, which a host may call alone.
"""
import band_calculator
import catalog_database
import counter_calculator
import kpi_calculator


def compute(case, question, retriever, used, question_bands=True):
    """Stage 3: exact values the model reads instead of computing. Catalog facts of the files read come with the
    reading set (catalog_database.facts_for); here: summation counters given in ms turned into %, the NVMe wait, the
    KPI lines (trend, parts, step, time, depth and breadth) and the bands of the figures."""
    cat = catalog_database.get(retriever.docs)
    lines = counter_calculator.summation_lines(case, question, cat)
    lines += counter_calculator.nvme_wait(case, question)
    lines += kpi_calculator.kpi_trends(question, cat)
    lines += kpi_calculator.kpi_part_lines(question, cat)
    lines += kpi_calculator.kpi_step_lines(question, cat)
    lines += kpi_calculator.kpi_time_lines(question, cat)
    lines += kpi_calculator.depth_breadth_lines(question, cat)
    lines += band_calculator.metric_band_lines(question, cat)
    if question_bands:   # R-E2-025: shipped on (setting question_bands)
        lines += band_calculator.case_band_lines(case, cat)
    return ('Computed (exact):\n' + '\n'.join(dict.fromkeys(lines))) if lines else ''
