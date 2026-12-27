# Architecture

## Components
| Component | Design document |
|---|---|
| Model | [benchmark/models.md](benchmark/models.md): which frozen model to ship, size and hardware |
| Harness and agent | [harness/README.md](harness/README.md) (the software around the model) and [harness/AGENT.md](harness/AGENT.md) (the agent that runs inside it) |
| Knowledge | [KNOWLEDGE-ENGINEERING.md](KNOWLEDGE-ENGINEERING.md): what the knowledge is and how to write it |

- Why the system can win, and what it must do, is in [MISSION.md](MISSION.md).

## The service
Agent E2 is an application of its own. It has its own repository, tests, benchmark and process. Its releases follow the workspace's roadmap ([ROADMAP.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/ROADMAP.md)). A program can use it in two ways:

- It calls Agent E2 through the service below. PCM and isvara.io do this.
- It copies parts of Agent E2 ([COPYING.md](COPYING.md)).

PCM's call is described in PCM's [calling-agent-e2.md](https://github.com/e1-rahabok/private-cloud-manager/blob/main/pcm/core/design-notes/calling-agent-e2.md). isvara.io's call is described in isvara's [calling-agent-e2.md](https://github.com/e1-rahabok/isvara/blob/main/architecture/calling-agent-e2.md).

- A caller calls Agent E2, and Agent E2 never calls a caller. Agent E2 never imports a caller's code, reads a caller's database or calls a caller's endpoint. It sees a caller only as JSON sent to its endpoint.
  - `harness/` depends on no folder outside the product (section Repository).
- Agent E2 owns every domain rule. A caller owns none.
  - Agent E2 holds the knowledge base, the catalog bands and KPI change levels, the reading plan, the flows and the calculators.
  - It also decides the opening (`lead`, written by code), the suggested questions by situation, whether a question continues the topic, the answer shape and the model call.
  - A caller computes no verdict, band or drop. A domain rule in a caller would be a second copy, and it would differ from the knowledge base after the next change to either.
- No state. The service stores nothing. The caller keeps the conversation and sends the earlier turns of the current topic (`history`). Agent E2 decides whether the new question continues that topic ([`harness/topic_decision.py`](harness/topic_decision.py)) and reports the decision, so the caller can show it and let the user undo it.
- Facts are data. The caller's live facts go below the question under a fixed heading. The model never reads them as instructions. Web lookup is off in the service, so live facts never reach a search.
- The endpoint is the contract. Every caller that sends a question, with or without facts, gets the same pipeline. The screen rules, the opening and the rewrites that remove data words and repeated figures apply only when facts are sent. Fields that describe a screen (`screen`, `drill_down`, `parts_at_worst`, `parts_hourly`) are optional inputs, documented in [`harness/answer_service.py`](harness/answer_service.py).
- Runs without a caller. The benchmark, the retrieval check and the unit tests use no caller. The service starts alone with `python3 harness/answer_service.py` and answers `curl`.
- Same pipeline as the benchmark. The service wraps `answer_modes.converse('agent-e2', ...)`, the pipeline the benchmark scores. The service-only layers (opening, screen rules, rewrites, topic decision, suggestions) are checked by unit tests and [`benchmark/runner/topic_check.py`](benchmark/runner/topic_check.py). The benchmark score does not cover them.
- Every answer names the model and the `knowledge_commit`. A caller can tie each answer to one exact version of the knowledge base.

## The scope file
- Why it exists. A caller, a copy and the model need one table of what Agent E2 answers. Without it each guesses the boundary and keeps its own list, and the lists differ over time.
- What it is. [`ai-knowledge/catalog/scope.yaml`](ai-knowledge/catalog/scope.yaml), one hand-written file with no VMware fact. It has four lists:
  - `answered_with_flow`: a symptom or decision that follows a flow.
  - `answered_from_knowledge`: an area read without a flow.
  - `thin`: inside Day 2, but the knowledge is small.
  - `outside_scope`: not Day 2, with the words Agent E2 gives.
  - Each flow file has one entry. [`project/tools/scope_check.py`](project/tools/scope_check.py) fails otherwise. A check in the workspace also fails when a flow that a caller names has no entry.
- Who reads it. A caller reads the file, matches a question to an entry and uses that entry. A copy does the same with its own copy of the file. The examples are wordings that test how the model reads a question. Nobody matches them as patterns.
- Agent E2 does not read the file while it answers in release 1.0. Reading it at answer time waits until after release 1.0.

## Copying Agent E2
- A program that takes a copy of parts of the code and the knowledge reads [COPYING.md](COPYING.md): what to take, what to supply, what it then owns, and what cutting Agent E2 into skills does to the answer.

## Repository

One repository holds three groups, and only the product is deployed. The folder-by-folder map is [REPOSITORY-MAP.md](REPOSITORY-MAP.md).

![Repository groups: product (knowledge, harness, agent, model), proof (benchmark) and project (plan, tools)](images/repository-groups.svg)

<details>
<summary>Text of the diagram, for readers that cannot see it</summary>

**Repository: product, proof and project.** One repository, three groups. Only the product is deployed to the site.
Colour key: green = Knowledge; blue = Agent and harness; orange = Model; purple = Check or proof; grey = Other.

Boxes, nested as drawn:
- n1 **Product**: checks | Deployed to the site | runs questions through | retrieves | plans from the map of | runs the tools of | calls to read and write | HTTP: answer_service.py
  - n2 **ai-knowledge/** (Knowledge): Codified expertise. The only indexed folder.
  - n3 **harness/** (Agent and harness): Retrieval, tools, verifier, rules.
  - n4 **Agent** (Agent and harness): The expert's procedure as code: case, reading plan, checks.
  - n5 **Open-weight model** (Model): On a local GPU.
- n6 **Proof**: Not deployed
  - n7 **benchmark/** (Check or proof): Questions, models, runner, results.
- n8 **Project**: Not deployed
  - n9 **project/tools/** (Check or proof): rules_check.py, rules_check_values.yaml.
  - n10 **project/** (Other): Plan, decisions, author questions, reviews.
- n11 **PCM** (Other): Separate repository.

Arrows (from, to, label):
- n3 harness/ --> n2 ai-knowledge/
- n4 Agent --> n2 ai-knowledge/
- n4 Agent --> n3 harness/
- n4 Agent --> n5 Open-weight model
- n7 benchmark/ --> n3 harness/
- n9 project/tools/ --> n7 benchmark/: checks
- n9 project/tools/ --> n2 ai-knowledge/
- n11 PCM --> n4 Agent

Arrows: `-->` solid, `..>` dashed.

</details>

- Product: what runs at the customer site.
  - `ai-knowledge/`: Level 400 mechanisms, metrics, misconceptions and flows (health checks, troubleshooting, decision trees), plus exact data in [`ai-knowledge/catalog/`](ai-knowledge/catalog). Up-front text and domain code in `harness/` act on it ([`KNOWLEDGE-ENGINEERING.md`](KNOWLEDGE-ENGINEERING.md), section 2). Version 1.0 covers vSphere 9.1 metrics, the VCF Operations metrics and models computed on vSphere objects, and the Guest OS layer, for performance and capacity. The end scope is the private cloud stack (vSAN, NSX, Kubernetes, and VCF Operations beyond its vSphere metrics).
  - `harness/`: the software around the model. It holds:
    - Hybrid retrieval and link expansion.
    - The exact tools: catalog lookup and calculator. The planning calculator is built, but the agent does not call it yet; the flow executor is built and parked (R-E2-096), and the agent does not call it.
    - The answer verifier, web fetch and search, and the agent itself.
    - The service for callers ([`harness/answer_service.py`](harness/answer_service.py), section The service) and its parts: the topic decision, the answer shape and the suggested questions.

    It reads `ai-knowledge/` and depends on no other folder.
  - Agent: the expert's procedure as code, a neuro-symbolic expert system ([`harness/AGENT.md`](harness/AGENT.md)). It reads the question into a case, plans the reading set from the knowledge base's map ([`harness/reading_plan.py`](harness/reading_plan.py)), runs the exact tools, decides whether to ask, calls the model to read and write, and checks the answer.
  - Model: an open-weight vision model on local GPUs, chosen by the benchmark ([`benchmark/models.md`](benchmark/models.md)). It is not stored here.
- Proof: shows that the product works by passing the benchmark. Beating a frontier model is an outcome that nobody sets as a goal.
  - `benchmark/`: questions with answer keys and their attachments, the candidate models ([`benchmark/models.md`](benchmark/models.md)), the runner, and the results. It produces one final score, 0-100%, with sub-scores by answer type (deterministic, judged), input type (text, table, screenshot) and level (100-400). Luck is taken out with an Unsure option, the confident-wrong rate, each question scored on the mean of 5 runs, and the worst run reported as consistency. It is never indexed, because it holds the answer keys.
- Project: how this repository is built and kept correct.
  - `project/`: the plan (milestones, decisions, open work), author questions, reviews, and the archive.
  - [`project/tools/`](project/tools): `rules_check.py` (file, tag and folder checks, run before every merge) and `rules_check_values.yaml` (allowed tag values, avoided phrases).

- It is one repository because the benchmark runs the harness and the knowledge base at the same commit. Each score then belongs to one exact version of the product. `rules_check.py` imports the parser from [`harness/knowledge_loader.py`](harness/knowledge_loader.py), so the dependency points only from project to product.

## Product
This section goes one level below the Product group. It shows, module by module, how the agent and the harness drive the model and use the knowledge for one question. There are four layers: `ai-knowledge/` (what is read), the `harness/` tools (built at start-up and called only by agent code), the agent's six stages (where the decisions are made, in code), and the model endpoint (`model_client.py`).

![Agent E2 Product: knowledge, harness tools, the six agent stages and the model endpoint, with the four model calls numbered](images/product-architecture.svg)

<details>
<summary>Text of the diagram, for readers that cannot see it</summary>

**Agent E2, Product: how the agent and the harness drive the model and use the knowledge.** Code leads, the model reads. Code decides what to read, compute and ask; the model is called 2 times in the common case, 4 at most, plus consensus samples. One pipeline for every question.

Boxes, nested as drawn:
- n1 **ai-knowledge/**: Legend | The only folder the harness | pipeline order | knowledge (data the harness reads) | reads at run time. | harness tool (code, exact) | model call (numbered) | Indexed; Level 400. | agent stage (code decides) | code calls a tool | Text the model reads and | the map the code plans with. | data flow | model endpoint | data passed between stages | loop back (bounded) | built, not yet called
  - n2 **Knowledge files *.md**: metric, concept, mechanism, flow body split by ## heading ## Misconceptions: lines marked up_front KPI files: colour bands
  - n3 **## Metadata (yaml): the map**: same_name, internal_derive, related retriever_guide: health-check, troubleshooting, decision-tree flows: ## Checks, in order object, status, images
  - n4 **catalog/*.yaml**: vcenter-counters, vcenter-api-counters esxtop-fields, objects thresholds-performance, thresholds-capacity (planning-*), thresholds-alerts
  - n5 **catalog/user-terms.yaml**: user words to KB terms and files misconception note premise flag, product label
  - n6 **glossary.md**: preferred word per concept Also called, Not to confuse with Product label, Invites, Better name
- n13 **harness/: tools**: Built at start-up; called | only by code, never the model. | counter keys, facts_for | words, labels | pages
  - n14 **knowledge_loader.py**: load ai-knowledge/**/*.md split at ## Metadata chunk by ##, prefix title + id drop Mermaid and link paths glossary entries
  - n15 **knowledge_search.py**: Retriever: BM25 + embeddings, reciprocal rank fusion search(query, filters, k) links / backlinks by type vectors cached in .cache/
  - n16 **catalog_database.py**: SQLite in memory lookup: counter, label, esxtop facts_for(ids): unit, rollup, stats level, thresholds, bands object relations and paths
  - n17 **user_clarification.py**: ASK_RULE (kind chat) FINAL_RULE (chat_final) parse CLARIFY: at most 3 questions
  - n18 **upfront_knowledge.py**: up-front block, 3K tokens max misconceptions marked up_front confusable pairs (glossary)
  - n19 **model_client.py**: the model client (see the model band)
  - n20 **answer_check.py**: hard: no ANSWER line, letter not an option, Unsure mixed: one repair soft: no REASON, unknown file id, ungrounded number: recorded only
  - n21 **pipeline_inputs.py**: plug-in point of a copy: what the program that runs the pipeline supplies: model client (chat), facts (caller_facts.py), search (Retriever)
  - n22 **Operator**: question, screenshots, links benchmark runner (Proof): same path, kind choice, same budgets
  - n23 **answer_shape.py**: explain, advise, diagnose, general; code reads the user's words, else the case next steps: diagnose only
  - n24 **user_terms.py**: match: rows ranked by hits case_labels: from screenshots query words, files, notes
  - n25 **arithmetic_calculator.py**: safe arithmetic (ast) summation_to_percent, units, cpu_states result names its source
  - n26 **exact calculators**: counter_calculator.py kpi_calculator.py band_calculator.py each importable alone
  - n27 **public_web_lookup.py**: URLs in the question: fetch current-fact words: vendor search system names dropped, private IPs refused, trim 2K
  - n28 **topic_decision.py**: continues the topic, or new: user choice, then code, then one model call continuing: earlier turns sent
  - n29 **flow_executor.py**: steps of a flow file run the steps in code
  - n30 **caller_facts.py**: the caller's readings, sent in the question as JSON; read by the calculators
  - n31 **capacity_calculator.py**: planning calculator
- n32 **Agent**: via computed_facts.py | search, links | lookup | ask rule | up-front | issues, repair prompt | expert_agent.py (70 lines): | prepare, write only; | answer_modes.py; stage files | case_reading, reading_plan, | computed_facts, | answer_writing, answer_followup | prepare: stages 1-4; | write: stages 5-6 | 3 gap, once | 4 repair, once | Consensus, kind choice | answer_modes._consensus: n samples | on one reading set | next sample: | same letters? | stages 5-6 again | agreed, or n = 1 | disagree or Unsure | 2 the draft | case, reading set, computed facts into the prompt
  - n33 **1 Understand**: case_reading.understand model reads question + images into the case: JSON schema UNDERSTAND, temperature 0 parse_case: known fields only; not JSON: code-only case reading_plan.objects_in: code reads object words, always
  - n34 **2 Plan: reading_plan.reading_set**: code only; same question, same set T1 Flow: best file of the case kind, filter retriever_guide; whole T2 Named: term rows, titles, counter keys, case metrics; first 3 whole T3 Search: hits 1-3, whole (k 10) T4 Mechanism: same_name and internal_derive (8) of named, top 2 hits and the flow T5 Claims: one search per option, at most 20 T6 Rest: hits 4-10, 2nd claim hit, related: 4 out + 4 back Pack 32K in tier order: term notes, catalog facts, then files whole or best sections, 400 tokens each
  - n35 **3 Compute (exact)**: computed_facts.compute, before the model reads: counter in ms + chart interval (20 s, 300 s, 1,800 s, 7,200 s, 1 day) + vCPUs: % of one vCPU and % per vCPU, with source reading_plan.coverage: weak when no flow and no named file to build: flow path, band verdict, capacity plan
  - n36 **4 Ask? (kind chat)**: allowed when the case has a missing fact or a premise, or a premise term row hits yes: prompt chat, model may reply CLARIFY: no: prompt chat_final choice, open: never ask
  - n37 **Prompt**: answer_prompts.py: rules by kind + ANSWER_RULES + OPEN_SHAPE (open kinds) + FLOW_STEPS (a flow read) + LABEL_ORDER (label hit) + up-front block user: case JSON, Computed (exact), coverage note, Knowledge base: reading set, web block (untrusted), question + images (chat_ messages.py); over_window: flag > 128K
  - n38 **5 Answer**: answer_writing.py card sampling, 4,000 tokens max ANSWER + REASON, a file id per claim; knowledge base first, it wins on conflict
  - n39 **6 Check**: answer_followup.gaps: names a metric file not in the reading set: add its best sections (reading_plan.sections_of, at most 2 files), answer again answer_check.check (kind choice): a hard issue gets one repair turn grounding: numbers and file ids
  - n40 **answer_modes.converse**: turn 1: kind chat turn 3: question + asked + reply, kind chat_final answer_modes.answer( agent-e2), kind: choice, open, chat, chat_final
  - n41 **Case**: kind, objects, metrics (value, unit, interval, tool), vcpus, symptom, premise, claims, missing
  - n42 **Reading set**: text within 32K tokens ids used, tier of each id
  - n43 **Computed (exact)**: lines with source file coverage: weak or named
- n44 **Model**: harness/model_client.py: | the only place the | endpoint differs between | benchmark and site | embed
  - n45 **Trace, per answer**: understand, plan by tier, compute, coverage, ask, web, answer, gap, verify, repair, consensus, context_over; written by every step
  - n46 **model_client.py client**: GatewayClient: benchmark, Vercel AI Gateway local OpenAI-compatible server at the site ParamClient: the model card sampling deterministic=True: temperature 0 (the case) MockClient: unit tests, offline
  - n47 **Open-weight vision LLM**: enterprise GPU, up to 4 vLLM, llama.cpp or Ollama context window 128K reads screenshot pixels
  - n48 **Embedding model**: qwen3-embedding-0.6b on CPU, for hybrid search (knowledge_search.py)
  - n49 **Clarifying questions**: answer starts CLARIFY: (chat) one round, at most 3 reply: turn 3 via converse
  - n50 **Answer**: file ids, computed facts, ids read
  - n51 **Unsure**: not settled: samples disagree

Arrows (from, to, label):
- n1 ai-knowledge/ --> n13 harness/: tools
- n22 Operator --> n40 answer_modes.converse
- n40 answer_modes.converse --> n33 1 Understand
- n33 1 Understand --> n34 2 Plan: reading_plan.reading_set
- n34 2 Plan: reading_plan.reading_set --> n35 3 Compute (exact)
- n35 3 Compute (exact) --> n36 4 Ask? (kind chat)
- n36 4 Ask? (kind chat) --> n37 Prompt
- n37 Prompt --> n38 5 Answer
- n38 5 Answer --> n39 6 Check
- n39 6 Check --> n32 Agent
- n32 Agent ..> n38 5 Answer
- n32 Agent --> n50 Answer
- n32 Agent --> n51 Unsure
- n50 Answer --> n49 Clarifying questions
- n49 Clarifying questions ..> n22 Operator: user replies: turn 3, kind chat_final
- n33 1 Understand --> n41 Case
- n41 Case --> n34 2 Plan: reading_plan.reading_set
- n34 2 Plan: reading_plan.reading_set --> n42 Reading set
- n42 Reading set --> n43 Computed (exact)
- n32 Agent --> n37 Prompt
- n35 3 Compute (exact) --> n43 Computed (exact)
- n14 knowledge_loader.py ..> n15 knowledge_search.py
- n15 knowledge_search.py ..> n34 2 Plan: reading_plan.reading_set
- n24 user_terms.py ..> n34 2 Plan: reading_plan.reading_set
- n16 catalog_database.py ..> n34 2 Plan: reading_plan.reading_set: summation_to_percent
- n13 harness/: tools ..> n35 3 Compute (exact)
- n25 arithmetic_calculator.py ..> n35 3 Compute (exact)
- n26 exact calculators ..> n35 3 Compute (exact)
- n31 capacity_calculator.py ..> n35 3 Compute (exact): to build
- n17 user_clarification.py ..> n36 4 Ask? (kind chat)
- n18 upfront_knowledge.py ..> n37 Prompt
- n27 public_web_lookup.py ..> n37 Prompt
- n20 answer_check.py ..> n39 6 Check
- n33 1 Understand --> n46 model_client.py client: 1 the case
- n38 5 Answer --> n46 model_client.py client
- n46 model_client.py client --> n47 Open-weight vision LLM
- n46 model_client.py client --> n44 Model

Notes on the diagram:
- loaded once at start-up: files to chunks and links; YAML and KPI bands to SQLite; term rows; up-front block
- Notes
- Stages 1-4 run once per question (expert_agent.prepare), so every consensus sample reads the same reading set: a disagreement between samples comes from the reasoning, because every sample used the same search.
- The model never chooses a file or a tool. It reads the question into the case (call 1) and the reading set into the answer (call 2). Calls 3 and 4 fire only on a gap or a hard verifier issue.
- Tiers T1-T3 are read whole (named: the first 3), the rest as their best sections; the order is the priority when the 32K budget runs out. Settings: search_k, context_tokens, plan_* in the runner config.
- Dashed grey: flow_executor.py (runs the steps of a flow in code) and capacity_calculator.py (planning calculator) are built and unit-tested; wiring the planning calculator into the answer is still open work, and wiring the flow executor is parked (R-E2-096).
- Same code for benchmark and site: only the endpoint in model_client.py differs. public_web_lookup.py sends only public requests; customer data stays on site.

Arrows: `-->` solid, `..>` dashed.

</details>

- Read it left to right through the agent band: 1 Understand, 2 Plan, 3 Compute, 4 Ask, Prompt, 5 Answer, 6 Check, Consensus. The stage view, with its evidence, is in [`harness/AGENT.md`](harness/AGENT.md), section 3.
- Orange lines are the model calls. Call 1 reads the case (temperature 0). Call 2 writes the draft. Call 3 (the gap follow-up) and call 4 (the repair) run only when the agent finds a gap or a hard verifier issue. Consensus repeats 5 and 6 on the same reading set.
- Purple dashed lines show agent code calling a tool. The model calls no tool and never chooses a file.
- Grey dashed lines are built but not called: the `flow_executor.py` executable steps (parked, R-E2-096) and the `capacity_calculator.py` planning calculator (not yet called).
- Source: [`project/tools/product_diagram.py`](project/tools/product_diagram.py) draws the SVG. Change it along with any change to `harness/` that the diagram shows, and run it from the repository root. The diagram is laid out by hand. Mermaid's automatic layout put the stages out of order at this size. The Repository diagram is drawn by [`project/tools/document_diagrams.py`](project/tools/document_diagrams.py) in the same way.

## 1. Parts
| Part | What it is | Where | What it decides |
|---|---|---|---|
| Knowledge | Level 400 facts, mechanisms, misconceptions, flows (markdown) and exact data (YAML catalog); up-front misconceptions | `ai-knowledge/` | Nothing. It is the first source, and where it speaks, it wins. |
| Agent | The expert's procedure as code: six stages from question to checked answer ([`harness/AGENT.md`](harness/AGENT.md)) | [`harness/expert_agent.py`](harness/expert_agent.py) (the stages in order), [`harness/case_reading.py`](harness/case_reading.py), [`harness/reading_plan.py`](harness/reading_plan.py), [`harness/computed_facts.py`](harness/computed_facts.py), [`harness/answer_writing.py`](harness/answer_writing.py), [`harness/answer_followup.py`](harness/answer_followup.py) | The case, the reading set, which exact tools run on which values, whether to ask, and when the answer is accepted. |
| Harness | The execution environment and the guardrails: hybrid search engine (BM25 + vectors), SQLite catalog, calculator, planning calculator and flow executor (not called; the executor is parked, R-E2-096), web fetch and search, budgets, and the answer verifier | `harness/` | Nothing on its own. It runs what the agent asks for and enforces the limits. |
| Service | The boundary to callers (PCM): three endpoints, no state ([`harness/answer_service.py`](harness/answer_service.py)) | [`harness/answer_service.py`](harness/answer_service.py), `topic_decision.py`, `answer_shape.py`, `user_suggestions.py` | Whether a question continues the topic, the answer shape, the opening (code, from the calculator), the suggested questions by situation; the wording a screen needs. Never what is read. |
| Model | An open-weight vision LLM on local GPUs ([`benchmark/models.md`](benchmark/models.md)). Vision is a hard requirement: the model reads the pixels of every uploaded screenshot ([MISSION.md](MISSION.md), Non-functional) | served by vLLM, llama.cpp or Ollama | How to read the question and the images into the case, and how to turn the reading set into an answer: which options are right, which mechanism applies. It does not choose what to read. |

- The agent leads and the model reads. The model does not know what the knowledge base holds, so it cannot plan the lookups. The knowledge base records its own map (file kinds, links, catalog, flows), and the agent plans from that map ([`harness/AGENT.md`](harness/AGENT.md), section 2).
- Every question goes through one pipeline. Baseline (the model alone) and web (the frontier reference) are benchmark references. The product has no such modes.
- The model learned vSphere metrics from public Internet text. It repeats the misconceptions that the knowledge base corrects.
- The model must use the knowledge base first. Where the knowledge base has an answer, that answer wins. Where it has none, the model may use its own knowledge and must say so.
- The knowledge base does not answer alone. The agent must find the right files, and the model must read them and apply them to the question.
- The harness does not understand language. It searches, computes, enforces rules and checks answers.

## 2. Control
| Who | Decides | Model calls per question |
|---|---|---|
| Agent (code) | What to read (the reading plan), what to compute, whether to ask, whether the answer stands | - |
| Model | How the question reads (the case) and what the reading set means for it (the answer) | 2 in the common case; up to 4 with a gap follow-up and a repair; n answer samples with consensus |
| Service (code) | Topic, answer shape, opening, suggested questions | 1 for what the question asks (answer shape, page values); 1 more for the topic when code cannot decide; up to 2 rewrites of a screen answer (data words, repeated figures) |
| Harness | Nothing on its own: tools, budgets, verifier | - |

- The split stage by stage, and the evidence for it, are in [`harness/AGENT.md`](harness/AGENT.md), sections 2 and 3.
- Level 400 questions need a chain across files (metric → same-name metric on another object → concept → flow). A tool-loop agent was built to follow that chain and failed: it searched in circles and did not open the files it found. The knowledge base already records the chain as links, so the agent follows the links in code (`same_name`, `internal_derive`). One search per claim finds the file that the claim tests.
- Benchmark references: baseline (the model alone, no knowledge base) and web (the frontier reference with web search). They measure other systems; they are not modes of Agent E2.

## 3. The agent
- [`harness/AGENT.md`](harness/AGENT.md) covers the six stages, the case, the reading plan, the rules and budgets, the knowledge the agent needs, the build order, and a walkthrough of one question.
- The benchmark uses the deployment budgets (reading set, context window, model calls), so the score predicts the product: [`harness/AGENT.md`](harness/AGENT.md), section 5.

## 4. Level 400 on a local model
Each mechanism below addresses one failure of a small model. None needs the Internet. The harness parts are described in [`harness/README.md`](harness/README.md), section 1.

| Failure of a model alone | Mechanism | Part |
|---|---|---|
| Repeats a common misconception ("Ready above 5% is bad") | Misconception lines in every metric file, in the user's own words, so the misconception retrieves its correction | Knowledge |
| Mixes the VM and ESXi meanings of one label | One object per metric file; `same_name` links; a reminder before answering | Knowledge + harness |
| Calls a Guest OS metric a VM metric | A separate `guest-os/` layer; the `layer` tag; a lint rule | Knowledge |
| Gets a unit, rollup, statistics level or arithmetic wrong | Catalog lookup and calculator | Harness |
| Loses track in a multi-step capacity plan (six numbers, three classes, HA) | Planning calculator (`capacity_calculator.py`): the agent computes from the case's inputs and the model explains. Built; still to wire into stage 3 | Harness |
| Skips steps or jumps to a conclusion | The flow comes first in the reading set (tier 1) and the model follows its numbered steps. The flow executor, where code compares the case's values with each step's test and takes the branch, is parked (R-E2-096) | Knowledge + agent |
| Does not know which file it needs | Reading plan: named files, their mechanism links, one search per claim | Knowledge + agent |
| Invents a threshold | Rule: quote a threshold only with its source; the thresholds catalog; the verifier flags numbers not in the text | Knowledge + harness |
| Guesses when unsure | Unsure option; consensus of samples on one reading set; claims with no file marked as not settled | Agent |
| Answers from memory where the knowledge base speaks | Prompt rule: knowledge base first, and it wins on conflict; override rate measured ([`benchmark/models.md`](benchmark/models.md)) | Agent (prompt) |
| Stale knowledge (older releases) | Knowledge written from the current release by rule (vSphere 9.1, VCF 9.1.1) | Knowledge |

## 5. Local deployment
| Component | Runs on | Notes |
|---|---|---|
| Chat model (enterprise GPU; one GPU is the ideal and is not required; up to four large GPUs) | GPU, via vLLM, llama.cpp or Ollama | OpenAI-compatible API on the local network |
| Embedding model (qwen3-embedding-0.6b) | CPU | For hybrid search |
| Harness and service | CPU | Python: the agent, retrieval, catalog (SQLite in memory), calculator, verifier; `answer_service.py` on the loopback for PCM |
| Index | Disk | Chunks and vectors built from `ai-knowledge/`, tied to one git commit (the index version) |

- Updates arrive as a bundle of knowledge, catalog, index and, optionally, new weights. The bundle is downloaded or imported offline. No customer data is sent out. The author's lab VCF is an exception: it may send its live data to the gateway model. Customer sites keep this rule and use the local model.
- The harness has two tools for Internet access: `fetch_url` for a link in the question, and `web_search` only for current facts (bugs, builds, maximums, renamed features). Both go through the customer's proxy and send only public requests, never customer data. Fetched text is untrusted: it is trimmed to the relevant parts, placed after the knowledge-base files, and checked against them. The rules are in [`MISSION.md`](MISSION.md), section 5 (Ways to ask, Answer). Built in [`harness/public_web_lookup.py`](harness/public_web_lookup.py):
  - Every URL in the question (up to 3) is read before the model starts (`public_web_lookup.gather`, stage 5 of the agent). The model calls no tool. Only the benchmark's frontier reference (mode `web`) gets `web_search` and `fetch_url` as tools.
  - Search runs only when the question asks for current facts, matched against a pattern list: known bugs, builds, patches, release notes, maximums, defaults, renamed, end of support. The agent applies that rule, and the model takes no part in the decision.
  - The search query keeps product words, versions and KB numbers, and drops tokens that look like the customer's system names (letters mixed with digits, dots or underscores), so the names of VMs, hosts and datastores do not leave the site.
  - Private, loopback and link-local addresses are refused, and an optional allow list restricts hosts.
  - HTML is reduced to text without scripts, styles, menus and footers, then trimmed to the roughly 2,000 tokens most relevant to the question (BM25 over 120-word chunks).
  - The page block is labelled untrusted, states the source rule by type of fact, and tells the model to ignore any instructions in a page.
  - Search backend: SearXNG, run by the customer next to Agent E2 and reached through `web.search_url`. Search returns only vendor documentation (`web.search_hosts`: techdocs.broadcom.com, knowledge.broadcom.com, docs.vmware.com, developer.broadcom.com), and the query carries `site:` filters as well. A page the user links can be on any public host unless the customer sets `web.allow_hosts`.
  - Benchmark backend: Vercel AI Gateway's Perplexity search (`web.search_backend: gateway`), with the same gateway key the runner uses and the same vendor-site filter, at about USD 0.006 a search. A small model lists the result URLs, and the harness fetches and trims the pages itself, so the benchmark exercises the same page handling as a customer site. Customer sites use SearXNG (`search_backend: searxng`).
  - Enterprise approval options, from the one a security team accepts most easily to the least easily:
    1. Fetch only, from vendor domains. Many VCF sites already allow outbound HTTPS to Broadcom for the online depot and patches, so allowing techdocs.broadcom.com and knowledge.broadcom.com through the same proxy is a small change. This option has no search.
    2. SearXNG on site, vendor sites only. SearXNG queries public search engines from the server. Some security teams reject it because it scrapes those engines, and they usually restrict server-side outbound access more than users' browsing. Show them the query scrubbing and the vendor-only filter.
    3. No outbound access from the Agent E2 VM. Agent E2 tells the user it cannot read the page and asks them to paste the relevant text. Answers come from the knowledge base.
  - Every option keeps the rule that no customer data leaves the site.
- The benchmark reaches the same open-weight models through the Vercel AI Gateway; at a customer site, [`harness/model_client.py`](harness/model_client.py) points at the local server instead. The harness code is the same.
- The deployment is the Agent E2 service next to its callers (section The service) and the model server on a GPU VM (passthrough or vGPU) on the customer's own VCF; both can share one VM. VMware Private AI Foundation with NVIDIA is the natural platform. Verify this against the current product documentation.
- The assistant's own GPU VM is monitored by the same rules: [`ai-knowledge/vsphere/technology/gpu/gpu-monitoring.md`](ai-knowledge/vsphere/technology/gpu/gpu-monitoring.md).

## 6. Harness checks
- The harness is checked on its own. In the final score a retrieval miss and a reasoning error look the same.
- There are three levels:

| Level | What it checks | Needs a model | Command |
|---|---|---|---|
| Tools | Catalog, calculator, flows, verifier give exact, expected results | No | `python3 -m unittest harness/test_harness.py` |
| Retrieval check | For every question, are the files it needs found and put in the context? | No | `python3 benchmark/runner/retrieval_check.py` (add `--embeddings` for hybrid) |
| Whole system | Model + harness + knowledge on the question set; recall per answer shows whether the files were found or read | Yes | `python3 benchmark/runner/run_executor.py` |

- The current retrieval result is in [`project/plan.md`](project/plan.md), section Retrieval.
- Reading a wrong answer:
  - The needed file is not in context: a retrieval or knowledge problem.
  - The file is in context but the answer is wrong: a model or prompt problem.
  - The file is missing from the knowledge base: a knowledge gap.

## 7. Status
- Milestones and what is built are in [`project/plan.md`](project/plan.md). Not built yet: the rest of the agent's build order ([`harness/AGENT.md`](harness/AGENT.md), section 7), query rewriting with glossary synonyms, and the offline bundle. Screenshots are read in 1.0, and the screen library comes in 1.1. Data files come in 1.2. Live VCF Operations data reaches Agent E2 only through its caller: PCM owns the connector, and Agent E2 has none of its own (section The service). Release 1.0 needs PCM to call Agent E2 through the service ([`project/plan.md`](project/plan.md), section On-premises deployment).

## 8. Local LLM use
- The design target is a local LLM with a small context window, using retrieval-augmented generation (RAG). The knowledge base is the retrieval corpus. The design assumes no fine-tuning.
- `harness/` implements the steps below ([`harness/knowledge_loader.py`](harness/knowledge_loader.py), [`harness/knowledge_search.py`](harness/knowledge_search.py), [`harness/answer_modes.py`](harness/answer_modes.py), [`harness/expert_agent.py`](harness/expert_agent.py)). The same steps apply to any other RAG stack.

### Retrieval approach
- The facts come from retrieval, for four reasons: the knowledge is not on the Internet, it changes often, answers must cite files, and small models memorise facts poorly.
- Optional later: a light fine-tune (LoRA) for style and terminology only. Facts stay in retrieval.
- Not used: long-context stuffing (the whole knowledge base is about 315K tokens of indexed text, too much for a small model and too slow per question), and a separate graph database (the metadata links already form the graph).

### No fast first-stage model
- Not used: a second, fast model in front of the reasoning model (a "System 1" classifier).
- Manual use (an admin asks, with screenshots or CSV): requests are few and a person waits for each one. The reading plan routes the question to the right file and flow (the flow tier, named files, links, search), and CSV files are parsed by code.
- Automated use (a daily health check over VCF Operations): tens of millions of metrics cannot pass through any model, so code does the fast stage.
  - PCM pulls KPI and model results.
  - Agent E2's code scores them against the threshold catalog, keeps the objects in red or orange, and groups them by what they share.
  - The reasoning model then reads only those findings, with their flows.
  - Code gives exact, repeatable results, each traceable to a threshold row, and uses no GPU memory.

### Ingest
1. Index `ai-knowledge/**/*.md`. Do not index `benchmark/` (it holds answer keys, and indexing it invalidates the evaluation), `project/`, `harness/`, or the root documents ([`README.md`](README.md), [`CLAUDE.md`](CLAUDE.md), [`MISSION.md`](MISSION.md), `ARCHITECTURE.md`, [`KNOWLEDGE-ENGINEERING.md`](KNOWLEDGE-ENGINEERING.md), [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md)).
2. Split each file at `## Metadata`. Parse the yaml block into filter fields; do not embed it.
3. Chunk the body by `##` heading. Files are short, so one file is often one chunk.
   - Mermaid charts are left out of the indexed and retrieved text. They repeat the numbered steps for GitHub, and the model follows the steps. Retrieval check: no change on the files as they were; with the flows rewritten to the template, search 59% → 60%, complete 60 → 61 of 95.
   - File links ``[`id`](path.md)`` are reduced to `id`, because the path is for reviewers on GitHub. Retrieval check: unchanged, 60%, 78%, 61/95.
4. Prefix each chunk with the file title and `id`, so that each chunk makes sense without its neighbours.
5. Keep image links in the chunk. The text next to each image states the same facts, so Agent E2 can use the image.
6. Index each `images` entry as its own record (path, alt text, tags), so an image can be retrieved by product, object, metric or type, and returned with what it shows.
7. Load `ai-knowledge/catalog/*.yaml` into a database for exact lookups (unit, rollup, statistics level, thresholds, object relations). Do not chunk it as prose.
8. Up front as well as indexed: the misconception lines marked `up_front` in their files and the confusable pairs of [`ai-knowledge/glossary.md`](ai-knowledge/glossary.md) reach the model with every question as up-front blocks ([`harness/upfront_knowledge.py`](harness/upfront_knowledge.py)). All five paths by which knowledge reaches the model are in [`KNOWLEDGE-ENGINEERING.md`](KNOWLEDGE-ENGINEERING.md), section 2.

### Query
0. Map the user's words ([`harness/user_terms.py`](harness/user_terms.py), [`ai-knowledge/catalog/user-terms.yaml`](ai-knowledge/catalog/user-terms.yaml)). Users write Level 300 terms ("CPU usage is high", "steal time", "the real-time chart"). Each matched row adds knowledge-base terms to the search query, pulls its files into the context, and adds one note on the misconception the words carry. This is deterministic code with no model; it is part of the case (stage 1) and tier 2 of the reading plan.
1. Read the question into the case (stage 1 of [`harness/AGENT.md`](harness/AGENT.md)): its `retriever_guide` kind (how-it-works, metric-meaning, term-meaning, what-to-set, health-check, troubleshooting, decision-tree), objects, layer, metrics with values, claims, missing facts, and what each image shows. The agent also reads the question by itself: object words, metric titles and counter keys, values in ms, options and their parts ([`harness/reading_plan.py`](harness/reading_plan.py), [`harness/expert_agent.py`](harness/expert_agent.py)).
2. Filters: the objects the question names filter the metric files it names (tier 2), and the case's kind picks the flow (tier 1). `product`, `technology` and `pillar` are not used as search filters.
3. Retrieve by similarity: hybrid search on the question, and one search per claim.
4. Expand: add the files named in `same_name`, `internal_derive` and `related` (the reading plan does not follow `same_meaning`).
   - Reading plan: `same_name` and `internal_derive` of the named files and the top 2 hits, one search per claim, and 2 `related` of the top 2 hits; a troubleshooting question gets its flow first. Tiers and measurement: [`harness/AGENT.md`](harness/AGENT.md), section 4.2.
   - `same_name` is the main misconception guard: it brings in the other object's meaning of the same label.
5. Add the matching SP5 observability files (`sp5-framework/observability/`) and vSphere architecture files when the answer depends on units, sampling, thresholds or the provider/consumer view.
6. Fit to the context window, in this priority: the matching metric or flow file, then its concepts, then observability and architecture, then the rest of the links.
7. Take exact values (units, rollups, statistics levels, thresholds) from the catalog, and arithmetic from the calculator. The model supplies neither. The agent runs them on the case's values before the model reads (stage 3, computed facts).

### Answer
- Answer from the retrieved text first. Where it is silent, the model may answer from its own knowledge and says so; where the two differ, the knowledge base wins. Prefer mechanism and reason over a definition.
- Cite each file `id` used; the benchmark checks the cited ids. The service turns a citation into the file's title, or removes it, before a person reads the answer (`answer_service.no_file_refs`).
- The shape follows the question ([`harness/answer_shape.py`](harness/answer_shape.py)): explain (the mechanism, no page figures, no next steps), advise (the value, then the reason and the trade-off), diagnose (conclusion, evidence, mechanism, then what to check next), or general. The model reads the user's bare question in one call at temperature 0 and also decides whether it needs the page's values (page_values) or is about how a score works in general, or about a symptom any object of a kind can have (no opening, no figures); keyword patterns did this before and missed new wordings. Unreadable reply: the page is kept and the case's kind decides the shape. Measured on [`benchmark/runner/screen_answer_check.py`](benchmark/runner/screen_answer_check.py).
- On a screen, code writes the opening (`lead`) in plain words from the calculator's numbers, and the model continues from it without repeating its figures: one voice, exact numbers (PCM D-119).
- Each file in the reading set shows its `status`. The answer prompt has no draft rule, and answers never mention review status (MISSION.md, D1). Content shipped in the on-premises deployment is reviewed (`knowledge_stats.py` prints the review status; project/plan.md, section On-premises deployment).
- Use the terms of [`ai-knowledge/glossary.md`](ai-knowledge/glossary.md): preferred names, other names, confusable terms.
- Quote a threshold only when a file states it with its source.
- Topics ([`harness/topic_decision.py`](harness/topic_decision.py)): a conversation holds topics, a topic holds turns. The agent decides whether a question continues the current topic (the user's choice, then code, then one model call); a continuing question gets every earlier turn of the topic as chat messages and is searched with the earlier questions; a new topic is read alone. The caller (PCM) keeps the conversation and shows the decision with a one-click undo (PCM D-129).
- One clarifying round ([`harness/user_clarification.py`](harness/user_clarification.py), `answer_modes.converse`; rules in MISSION.md, section 5). The agent decides whether the round is offered (stage 4): it is offered when the case lists a missing fact or reads a premise, or when a term-map row marked `premise` matches; otherwise the prompt has no clarifying rule. When the round is offered, the conversation kind `chat` lets the model reply `CLARIFY:` with at most 3 questions, each with its reason, when the question is odd or illogical, the text and an attachment disagree, or one missing fact changes the answer. The second turn runs `chat_final`: the original question, the questions asked and the user's reply, with the rule to answer now; a second request to clarify gets one repair turn. Term-map rows marked `premise` flag their note as a possible wrong premise. The benchmark kinds (`choice`, `open`) never offer the round.

### Flow questions (`health-check`, `troubleshooting`, `decision-tree`)
- Retrieve the matching flow file first: the object's health check, the troubleshooting flow for the symptom, or the decision tree for the question. Retrieve its `internal_derive` metric files with it.
- Follow the numbered steps in `## Checks, in order`, starting at step 1. Do not skip to a later step.
- At each step, name the metric and object, compare the value with the stated threshold, and take the branch the step gives. The comparison and the branch as code (executable steps) are parked (R-E2-096); today the model takes the branch.
- The numbered steps are the flow. A reviewer checks that the chart and the steps agree (what the model reads: Ingest, step 3).
- When the user has given a value, apply it to the step. When not, ask for that metric's value, or state both branches.
- Stop at the step that gives a conclusion, and state the path taken: step numbers, values, thresholds and their sources.
- When no flow matches, say so, then answer from the metric and concept files. Do not invent a flow or a threshold.
- The performance troubleshooting flows follow the step order of [`project/knowledge-rules/flow-standard.md`](project/knowledge-rules/flow-standard.md). Other troubleshooting follows the check order of [`project/knowledge-rules/flows.md`](project/knowledge-rules/flows.md), unless the file states another order. (The order has one place; it was restated here without configuration.)

### Trace
Recorded for every answer in the benchmark (`traces.jsonl`). The service stores nothing: it returns the files read, the computed lines, the topic decision, the shape, the model and the knowledge commit, and an answer log at a site is the caller's to keep.

| Field | Content |
|---|---|
| step, action | 1, 2, 3, ...; understand, plan (files by tier), compute, coverage, ask, web, answer, gap, verify, repair, consensus, context_over; the web reference: web_search, fetch_url, answer |
| input | tool arguments |
| output summary | ids returned, tokens returned |
| tokens, latency, provider | per model turn |
| index version | git SHA of `ai-knowledge/` |

- The trace shows the cause of each failure. A right file missing from the reading set is a plan or knowledge-link problem. A file that was read but whose fact was ignored is a model problem. A missing fact is a knowledge gap. The trace names the tier that brought each file, so a miss points to the link or rule that should have brought it.

### Measurement
- A structure or retrieval change is kept only when the retrieval check improves, or holds while the content becomes more correct ([`benchmark/retrieval-check.md`](benchmark/retrieval-check.md); [`CLAUDE.md`](CLAUDE.md), Validation). The benchmark runs the same questions with and without the knowledge base (Base and Agent E2) and proves the release. It is not a tuning loop.
