# Harness

The software around the model: the tools, guards and model client the agent runs on. Together with the agent it turns a question into a grounded, checked answer: a neuro-symbolic expert system ([AGENT.md](AGENT.md)). Not indexed.
Why the system can win: [MISSION.md](../MISSION.md). How one question flows through it: [ARCHITECTURE.md](../ARCHITECTURE.md). The agent that runs inside it: [AGENT.md](AGENT.md).

## 1. What it is for
A small model alone fails at Level 400 in predictable ways. Each part of the harness takes one of those jobs away from the model, so the model only has to read and reason.

| Failure of a model alone | Harness part | What it does instead |
|---|---|---|
| Does not know the Level 400 fact, nor which file holds it | Reading plan (`reading_plan.py`), retrieval (`knowledge_search.py`, `knowledge_loader.py`) | Code chooses the files: those the question names, search hits, their mechanism links, one search per claim |
| Reads one meaning of a label that has two | Link expansion (`knowledge_search.py`) | Brings the `same_name` file on the other object with the first |
| Gets a unit, rollup, statistics level or threshold wrong | Catalog (`catalog_database.py`) | Returns the exact value from the vSphere 9.1 tables, with its source |
| Slips on arithmetic | Calculator (`arithmetic_calculator.py`) | Computes the conversion and names the rule's source file |
| Slips on a multi-step capacity plan | Planning calculator (`capacity_calculator.py`) | Six numbers per host (3 models × CPU and memory), the binding one, HA hosts on top; class defaults from the catalog |
| Skips troubleshooting steps | Flow file read whole (tier 1 of the plan); flow executor (`flow_decisions.py`, on `flow_executor.py`) | For a request with `"flow_executor": true`, code goes through the phases and the model decides only the steps that code cannot; every other request gets the instruction to go step by step |
| Answers in a broken format or guesses | Verifier (`answer_check.py`) | Rejects letters that are not options, Unsure mixed with others; one repair turn |
| Answers from memory | The agent (`expert_agent.py`, `AGENT.md`) | The model answers only with the reading set and the computed facts in front of it; the knowledge base wins |

## 2. Design rules
- Code does what can be exact: search, lookup, arithmetic, step order, format checks. The model does only what needs language.
- The knowledge base is the source of truth; the harness never adds facts of its own.
- One harness for benchmark and deployment, so the benchmarked system is the shipped system. Only the model endpoint differs (`model_client.py`).
- Every tool returns its source, so the answer can cite it and a reviewer can check it.
- The harness depends on `ai-knowledge/` only. Nothing in `benchmark/` or `project/` is read at run time.

## 3. How it knows the knowledge base
- At start, `knowledge_loader.py` loads every indexed file: the metadata block becomes filter fields and links; the body is chunked by `##` heading, each chunk prefixed with the file title and id. Charts: [`ARCHITECTURE.md`](../ARCHITECTURE.md), section Ingest, step 3.
- `knowledge_search.py` builds a keyword index (BM25) and an embedding index over the chunks, fused by rank, with metadata filters and link expansion.
- `catalog_database.py` compiles `ai-knowledge/catalog/*.yaml` and the colour-band tables of knowledge files (lint rejects them) into an in-memory SQLite database.
- `flow_executor.py` reads the numbered steps of each health-check, troubleshooting and decision-tree file (its `retriever_guide`, wherever it sits) directly; there is no second copy.
- So the harness knows the content by structure: ids, headings, tags, links and catalog rows. How the agent plans with it: `AGENT.md`, section 4.2. How the knowledge is shaped for this: [`KNOWLEDGE-ENGINEERING.md`](../KNOWLEDGE-ENGINEERING.md) and its rule modules in [`project/knowledge-rules/`](../project/knowledge-rules). Full ingest, query and answer contract: [`ARCHITECTURE.md`](../ARCHITECTURE.md), section Local LLM use.

## 4. Modules
| File | Job |
|---|---|
| `knowledge_loader.py` | Load `ai-knowledge/`: metadata split off, body chunked by `##` heading, chunks prefixed with title and id. |
| `knowledge_search.py` | Hybrid search (BM25 + embeddings, reciprocal rank fusion), metadata filters, links of a file by type. |
| `catalog_database.py` | Metric catalog in SQLite: lookups by counter, chart label, esxtop field or title; chart and API units; thresholds; five limits of every scored line; sizing ranges; object relations and paths. |
| `arithmetic_calculator.py` | Safe arithmetic plus domain functions (summation ms ↔ %, units with vCenter KB/kb rules, CPU capacity, esxtop state sums). Each result names its source. |
| `capacity_calculator.py` | Planning calculator (`capacity_calculator.plan`; not yet wired into the agent, `AGENT.md` section 7): how many VMs of a class fit per host, or how full a host or cluster is for a VM mix. Allocation, reservation and utilization × CPU and memory; defaults are catalog rows `planning-*`. Method: [`sp5-framework/capacity/class-of-service-planning`](../ai-knowledge/sp5-framework/capacity/class-of-service-planning.md), section Planning calculator. |
| `public_web_lookup.py` | Public web knowledge: URLs in the question read before the model starts; search only for current facts (a pattern list); system names dropped from queries; private addresses refused; pages trimmed and labelled untrusted. Config key `web`. |
| `flow_executor.py` | Flow executor: a health check, troubleshooting or decision-tree file as ordered steps, one at a time, with the next step and the steps it refers to. Read by lint (every flow parses) and by `flow_decisions.py`. |
| `flow_decisions.py` | Runs a troubleshooting flow phase by phase (R-E2-096): code decides a step with a catalog limit and a reading in the case; the other steps of one phase go to the model in one call; the results go to the answer. |
| `answer_check.py` | Hard issues (no ANSWER line, letters that are not options, Unsure mixed with others) get one repair turn. Soft issues (no REASON, unknown file id, an ungrounded number) are recorded only. |
| `reading_plan.py` | Stage 2, the reading plan (`AGENT.md`, section 4.2): named files, search, mechanism links, one search per claim, packed by tier with best sections. Also read by the retrieval check. |
| `pipeline_inputs.py` | What the program supplies: model client, facts heading, retriever. Imports no other harness file. |
| `expert_agent.py` | The agent: runs the six stages in order (list below). Design: `AGENT.md`. |
| `case_reading.py` | Stage 1, understand: the model reads the question and images into the case. |
| `computed_facts.py` | Stage 3, compute: runs the calculators; returns the `Computed (exact)` block. |
| `answer_writing.py` | Stage 5, answer: builds the messages, gets the draft, removes the flow steps work. |
| `answer_followup.py` | Stage 6, check: gap follow-up, then the verifier with its repair turn. |
| `answer_prompts.py` | System prompts, answer rules, flow steps prompt and gap prompt. |
| `chat_messages.py` | A user message with its images; prompt size estimate and context window check. |
| `caller_facts.py` | Calculator module: reads series, parts, figures and times out of the caller's facts. |
| `counter_calculator.py` | Calculator module: summation counters in ms as percent; NVMe wait of a VM. |
| `kpi_calculator.py` | Calculator module: KPI trend, step, time, depth and breadth, parts, close for business. |
| `band_calculator.py` | Calculator module: the band of a value from the catalog's five limits. |
| `answer_modes.py` | Entry point `answer` and `converse` for `agent-e2`; consensus on one reading set. |
| `answer_jobs.py` | Answer jobs: stage, heartbeat, time limit, cap. |
| `answer_progress.py` | Stage, seconds and model use of one answer. |
| `answer_attachments.py` | Screenshots and CSV files: type from content, limits. |
| `answer_traces.py` | Traces kept 30 days, unguessable IDs. |
| `answer_service.py` | Agent E2 as a service for PCM: `POST /v1/answer` (question, live facts, role, and the conversation's earlier turns, `history`, all of them) runs `answer_modes.converse('agent-e2', ...)` and returns the opening the person reads first (written by code from the calculator's numbers, in plain words), the answer that continues from it, the files read and the computed facts (for review). Config `service_config.yaml`; web lookup off. |
| `user_suggestions.py`, `user_suggestions.yaml` | The questions a PCM page suggests, by its situation: `POST /v1/suggest` (page kind, pillar, KPI series) returns the level (good, medium, bad), the movement (declining, dip, rising) and 3 questions. Code and calculator, no model call. Release 1.0: Cluster Performance and Capacity, ESXi Performance, VM Performance. |
| `answer_shape.py` | What a question asks, read by the model on the bare question (one call, temperature 0): the answer shape (explain, advise, diagnose or general) and whether it needs the page's values. A question on how a score works in general gets the page named but not its figures or drill-down. Unreadable reply: the page is kept, the case's kind decides the shape. |
| `topic_decision.py` | Whether the user's question continues the current topic or starts a new one: the user's choice, then code (the question points back or is too short to stand alone), then one model call. A continuing question gets the topic's earlier turns, uncut. Measured by [`benchmark/runner/topic_check.py`](../benchmark/runner/topic_check.py). |
| `user_clarification.py` | One clarifying round: the `chat` and `chat_final` prompt rules, `CLARIFY:` parsing; the conversation runs through `answer_modes.converse`. |
| `user_terms.py` | The user's words matched against [`ai-knowledge/catalog/user-terms.yaml`](../ai-knowledge/catalog/user-terms.yaml): knowledge-base terms for the query, files for tier 2, a note per misconception. Switch `term_map`. |
| `upfront_knowledge.py` | Up-front blocks of the answer prompt (misconceptions, confusable pairs), generated from the knowledge base; switch `primer` in the config. |
| `model_client.py` | Model client: Vercel AI Gateway for the benchmark; a local OpenAI-compatible server (vLLM, llama.cpp) at the site. `deterministic` calls (the case) run at temperature 0. `MockClient` runs offline. |
| `test_harness.py`, `test_*.py` | Unit tests, one file for each group of modules; `test_harness.py` runs them all. |

The six stages of `expert_agent.py`, one file each: 1 understand, `case_reading.py`; 2 plan, `reading_plan.py`; 3 compute, `computed_facts.py`; 4 ask, `user_clarification.py`; 5 answer, `answer_writing.py`; 6 check, `answer_followup.py`.
- The calculator modules (`caller_facts.py`, `counter_calculator.py`, `kpi_calculator.py`, `band_calculator.py`, `arithmetic_calculator.py`, `capacity_calculator.py`) import no agent, no model client and no service: a program with its own agent takes them alone.
- The benchmark references `baseline` (the model alone) and `web` (the model alone with web search) are in [`benchmark/runner/reference_modes.py`](../benchmark/runner/reference_modes.py): no file in `harness/` imports a benchmark file.
- Tests: `python3 -m unittest harness/test_harness.py` runs `test_catalog_database.py`, `test_calculators.py`, `test_flow_executor.py`, `test_model_client.py`, `test_expert_agent.py` and `test_answer_service.py`; `test_support.py` holds what they share. Each file runs alone.

## 5. Tools
The agent's code calls them; the model calls none (`AGENT.md`, section 1).

| Tool | Returns | Called in |
|---|---|---|
| `knowledge_search.search`, `knowledge_search.links` | File ids and best chunks; linked files by type | Stage 2, the reading plan |
| `catalog_database.lookup`, `catalog_database.facts_for` | Counter unit, rollup, statistics level, esxtop field, thresholds with source, limits, object relations | Stage 1 (names of the case), stage 2 (counter keys), the reading set's catalog facts |
| `arithmetic_calculator.evaluate` | Result plus source notes | Stage 3, summation conversions |
| `arithmetic_calculator.trend`, `arithmetic_calculator.kpi_parts` (with `catalog_database.kpi_limits`) | A KPI series against its change level; a KPI's parts at one point scored with their catalog limits, the KPI rebuilt and the points it lost split among the parts | Stage 3, from a caller's facts (`kpi_calculator.kpi_trends`, `kpi_calculator.kpi_part_lines`) |
| `arithmetic_calculator.score_time`, `arithmetic_calculator.part_score` | How long a score spent past each band limit and its longest stretch; each depth row (worst VM) against its breadth row (90th percentile): the worst VMs only, or broad | Stage 3, from a caller's facts (`kpi_calculator.kpi_time_lines`, `kpi_calculator.depth_breadth_lines`): how long and how broad, the reason a value is a problem, not its colour |
| `capacity_calculator.plan` | VMs per host, or how full a host or cluster is for a planned VM mix | To wire into stage 3 |
| `flow_executor.run` | Steps of a flow file, or one step with next and references | Lint and unit tests |
| `flow_decisions.run` | Every step of a flow: known, to read, open or left out, with its reading and the next flow | Between stages 4 and 5, for a request that asks for it |
| `public_web_lookup.gather`, `public_web_lookup.block` | Pages the question links, and vendor search results for current facts, trimmed and labelled untrusted | Stage 5, after the knowledge base text |

## 6. Settings and checks
- Settings live in [`benchmark/runner/runner_config.yaml`](../benchmark/runner/runner_config.yaml): `verify` and `catalog_facts` (not in the file: their defaults in code are true; `catalog_facts` puts catalog facts at the top of the reading set), `search_k`, `context_tokens`, `plan_section_tokens`, `plan_derive_n`, `plan_claims_max`, `term_map`, `term_map_files`, `case_model`, `case_max_tokens`, `gap_followup`, `query_expansion`, `consensus_samples`, `context_window`, `image_tokens`, `primer` (one switch per up-front block).
- `.cache/` holds embedding vectors (not in git). The catalog is rebuilt in memory at each start (under a second).
- Tools: `python3 -m unittest harness/test_harness.py`. Retrieval without a model: `python3 benchmark/runner/retrieval_check.py`. Topic decision: `python3 benchmark/runner/topic_check.py`. Whole system: [`benchmark/runner/README.md`](../benchmark/runner/README.md).
- The runner records `tools_used`, `verify_flags` and `repaired` per answer. A soft verifier issue becomes a repair trigger only when results show it predicts wrong answers.

## 6a. Consensus
- Setting `consensus_samples` (n). Multiple-choice questions of Agent E2: the harness asks up to n answer samples on one reading set (stages 1-4 run once). The letters stand only when every sample gives the same set. A disagreement, an Unsure or an unreadable reply makes the answer Unsure, with the reason "not settled". It stops at the first disagreement, so a split costs 2 samples, not n.
- Code: `answer` and `_consensus` in [`answer_modes.py`](answer_modes.py). Baseline and web stay one sample: they measure the model alone. Open answers stay one sample: free text has no letters to compare.
- Why (round of 2026-11-16: [`benchmark/results/README.md`](../benchmark/results/README.md) and the report.md of each run):
  - Agent E2's confident-wrong rate was 15-32% on the three local models, against a gate of 3%.
  - Unsure was chosen in 0-1% of the answers to text questions. The prompt rule "a wrong answer is worse than Unsure" does not make a 30B model abstain: it does not know what it does not know.
  - The credit of 26-61% of the text questions differed between runs (luck). Disagreement between samples is the signal the model cannot give about itself.
- Projected on the same round (n = 3, from its 5 recorded runs; section Consensus of 3, projected): confident-wrong fell from 15-32% to 2-7%, at 9 to 24 points of final score (Muse-Glimmer-30B 84% to 75%, Gemma 4 31B 79% to 66%, Qwen3.8-27B 67% to 43%). The gate puts confident-wrong first ([`benchmark/design.md`](../benchmark/design.md), section 7.5). With one reading set shared by the samples, a disagreement comes from the reasoning alone.
- Free-text answers have no letters to compare, so consensus does not cover them. Every benchmark question is multiple choice (Q-E2-199, resolved), so consensus covers the whole set; the free-text answers of release 1.0 are scored by the grader of the answer set ([R-E2-005](../project/requirements/answer-service.md)). History: Q-E2-199 in [`project/author-questions-resolved.md`](../project/author-questions-resolved.md).
- Cost: up to n model passes per answer. On a local vLLM server the samples share the prompt cache and run as one batch, so latency rises little.
- Benchmark: keeps `consensus_samples: 1` and reads the projection in `report.md` (section Consensus of 3, projected). The projection is the exact mean over all draws of 3 of the 5 runs, so it costs no model call. The deployed profile sets 3.

## 7. Planned
- `draw_mermaid` tool: render a flow or layer diagram that no stored image shows.
- Verifier: every metric name in an answer exists as a metric file title or is a quoted user term.
- The rest of the agent's build order: [`AGENT.md`](AGENT.md), section 7.
