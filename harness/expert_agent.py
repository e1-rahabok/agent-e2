"""Agent E2's agent: the neuro-symbolic expert system. Design: harness/AGENT.md.

Code leads; the model reads and writes. One pipeline for every question, six stages, one file each:
  1. understand (case_reading.py): the model reads the question (and its images) into a case, a fixed JSON shape; code keeps
     only what resolves, and the code-only reading of reading_plan.py always runs, so a failed extraction leaves a usable case;
  2. plan (reading_plan.py): code builds the reading set from the knowledge base's map;
  3. compute (computed_facts.py): code runs the exact tools on the case's values (catalog facts, summation conversions and the
     other calculators: counter_calculator.py, kpi_calculator.py, band_calculator.py);
  4. ask (user_clarification.py): in a conversation, code decides whether the model may ask the user once;
  5. answer (answer_writing.py): the model reads the reading set and writes; consensus samples share the one reading set
     (answer_modes.py);
  6. check (answer_followup.py): verifier with one repair turn; one gap follow-up when the draft names a metric whose file
     was not read; a coverage flag (reading_plan.coverage) when nothing the question names is in the knowledge base.
The model makes no tool calls, so no tool-call format can break and no fallback mode exists.

This file runs the stages in order. What the program that runs the pipeline supplies, the model client, the facts and the search, is named in
pipeline_inputs.py. Inputs of `prepare`: client, model, question, images, config, trace, retriever, answer kind, prompts and the
topic's earlier turns. Output: the prepared answer (case, files read, messages, format, shape). `write` takes it and returns
the result and the files read.
"""
import json

import answer_followup
import answer_progress
import answer_writing
import caller_facts
import case_reading
import catalog_database
import computed_facts
import flow_decisions
import reading_plan
import user_clarification


def prepare(client, model, question, images, cfg, trace, retriever, kind, prompts, history=None, shape=None, first_file=None):
    """Stages 1-4: everything before the model writes. The result is shared by every consensus sample, so the
    samples differ only in the model's reasoning, never in what it read. prompts: answer_prompts.PROMPTS.
    history: the current topic's earlier turns, [{question, answer}], oldest first, all of them; given only when the
    question continues the topic (topic_decision.py). Stages 1 and 2 then read it with the earlier questions, so "Explain
    again" is searched on what it refers to. shape: the answer shape the question asks for (answer_shape.decide, read by the model
    on the caller's bare question; a function that returns it, when it is still being read), or None: the case's kind then
    decides (answer_shape.choose)."""
    kw = {'provider_order': cfg.get('provider_order', {}).get(model)}
    asked = caller_facts.without_rules(question)
    read_as = f'{answer_writing.earlier_questions(history)}\n\nQuestion:\n{asked}' if history else asked
    if history:
        answer_progress.step(trace, 'topic', '', f'continues: {len(history)} earlier questions join the search')
    case = case_reading.understand(client, model, read_as, images, cfg, trace, kw)                                    # 1
    reading, used, hits, tiers = reading_plan.reading_set(retriever, read_as, cfg, case=case, first_file=first_file)                  # 2
    answer_progress.step(trace, 'plan', question[:200], {t: [i for i in used if tiers[i] == t] for t in reading_plan.ORDER if t in tiers.values()})
    computed = computed_facts.compute(case, question, retriever, used, cfg.get('question_bands', True))                                # 3
    if computed:
        answer_progress.step(trace, 'compute', '', computed.split('\n')[1:])
    cover = reading_plan.coverage(tiers)
    answer_progress.step(trace, 'coverage', '', cover)
    # The request asks for the executor, and the setting can switch it off for every request (R-E2-096).
    by_code = kind != 'choice' and cfg.get('flow_executor_asked') is True and cfg.get('flow_executor') is not False
    flow = flow_decisions.flow_for(retriever.docs, tiers) if by_code else None
    p = prompts[kind]
    if kind == 'chat':                                                                                   # 4
        reasons = [r for r in user_clarification.reasons(case, asked) if not (flow and r == 'missing fact')]   # the flow asks for its own
        if not reasons:
            p = prompts['chat_final']
        answer_progress.step(trace, 'ask', '', ('allowed: ' + ', '.join(reasons)) if reasons else 'no: nothing missing, no premise')
    decided = ''
    if flow:   # R-E2-096: the steps are decided phase by phase before the answer, once for all samples
        shown = json.dumps({k: v for k, v in case.items() if v}, ensure_ascii=False)
        steps = flow_decisions.run(client, model, flow, read_as, case, shown, retriever, retriever.docs, catalog_database.get(retriever.docs), trace, kw)
        ask = flow_decisions.question_for(flow, steps, retriever.docs) if kind == 'chat' else None
        if ask:
            return {'case': case, 'used': used, 'ask': ask, 'shape': None}
        decided = flow_decisions.block(flow, steps)
    msgs, shape, fmt = answer_writing.prepare_messages(question, asked, images, cfg, trace, retriever, kind, p, case, reading,
                                                       computed, cover, history, shape, tiers, decided)
    return {'case': case, 'used': used, 'seen': reading + '\n' + computed, 'format': fmt, 'shape': shape, 'msgs': msgs, 'kw': kw}


def write(client, model, question, cfg, trace, retriever, kind, prep):
    """Stages 5-6: the model answers from the prepared messages; code checks. Returns (result, ids read).
    When a flow needs one more reading in a conversation, code has written the question to the user, and no model is called."""
    if prep.get('ask'):
        return {'content': prep['ask']}, list(prep['used'])
    kw, msgs, used, seen = prep['kw'], prep['msgs'], list(prep['used']), prep['seen']
    res = answer_writing.write_draft(client, model, msgs, cfg, trace, kw)                                # 5
    msgs, res, used, seen = answer_followup.follow_gap(client, model, question, cfg, trace, retriever, prep, msgs, res, used, seen)  # 6
    if kind == 'choice':
        res = answer_followup.verified(client, model, msgs, res, question, seen, set(retriever.docs), cfg, trace, kw['provider_order'])
    return res, used
