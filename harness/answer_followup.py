"""Stage 6, check: what code does after the model's first draft.

Inputs: the draft (the model's reply), the case, the reading set's file ids and text, the retriever and the config.
Outputs: the file ids of metrics the draft names that the reading set lacks (gaps); one follow-up turn that gives the model
their sections (follow_gap); the answer verifier's issues, and one repair turn for a hard issue (verified). Soft issues are
recorded in the trace only. The verifier's rules are in answer_check.py.
"""
import answer_check
import answer_prompts
import answer_progress
import answer_writing
import reading_plan


def gaps(docs, case, draft, used, limit=2):
    """Metric files the draft names that are not in the reading set, for the objects of the case."""
    objs = reading_plan.objects_in(' '.join(map(str, case.get('objects') or [])) + ' ' + ' '.join(case.get('code_objects') or []))
    return [i for i in reading_plan.anchors(docs, draft, objs or None, strict=True) if i not in used][:limit]


def follow_gap(client, model, question, cfg, trace, retriever, prep, msgs, res, used, seen):
    """One gap follow-up when the draft names a metric whose file was not read. Returns (messages, result, used, seen)."""
    if cfg.get('gap_followup', True) and res.get('content'):
        missing = gaps(retriever.docs, prep['case'], res['content'], used)
        if missing:
            extra = '\n\n'.join(reading_plan.sections_of(retriever, i, question, cfg.get('plan_section_tokens', 400)) for i in missing)
            names = ', '.join(retriever.docs[i].title for i in missing)
            msgs = msgs + [{'role': 'assistant', 'content': res['content']},
                           {'role': 'user', 'content': answer_prompts.GAP.format(names=names, text=extra) + prep['format']}]
            draft = res
            res = client.chat(model, msgs, temperature=cfg.get('temperature'), max_tokens=cfg['max_tokens'], **prep['kw'])
            answer_progress.step(trace, 'gap', missing, (res.get('content') or '')[:400], res)
            res = answer_writing.without_steps(res, trace, msgs, first=False)
            if not res['content']:   # only the work on the steps, or a malformed block: the draft stays the answer
                res = draft
            used = used + missing
            seen += '\n' + extra
    return msgs, res, used, seen


def verified(client, model, msgs, res, question, context, kb_ids, cfg, trace, po):
    """Run the answer verifier. Hard issues get one repair turn; soft issues are only recorded."""
    if not cfg.get('verify', True):
        return res
    issues = answer_check.check(res.get('content') or '', question, context, kb_ids)
    if not issues:
        return res
    answer_progress.step(trace, 'verify', '', [f"{i['type']}: {i['detail']}" for i in issues])
    if not any(i['hard'] for i in issues):
        return res
    msgs = msgs + [{'role': 'assistant', 'content': res.get('content') or ''},
                   {'role': 'user', 'content': answer_check.repair_prompt(issues, answer_prompts.FORMAT)}]
    res2 = client.chat(model, msgs, temperature=cfg['temperature'], max_tokens=cfg['max_tokens'], provider_order=po)
    answer_progress.step(trace, 'repair', '', (res2.get('content') or '')[:400], res2)
    return res2
