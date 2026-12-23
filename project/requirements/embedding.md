# Requirements: embedding Agent E2 in a larger system

What Agent E2 changes so that a caller, such as PCM or isvara.io, or a larger program that copies it, can take its pipeline, replace one stage of it and read what it answers. The decision is DESIGN-38 in the workspace's [system design](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/system.md); the contract on the scope file (C6) and its check are in the workspace's [agent-e2-scope.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/requirements/agent-e2-scope.md). The author's input is in [2026-12-19-embeddable-agent-e2.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-19-embeddable-agent-e2.md). IDs are explained in the workspace's [glossary](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/glossary.md).

Files involved:

- The agent today: [harness/expert_agent.py](../../harness/expert_agent.py) (912 lines at commit 63913bb), [harness/answer_modes.py](../../harness/answer_modes.py), [harness/reading_plan.py](../../harness/reading_plan.py), [harness/answer_check.py](../../harness/answer_check.py), [harness/test_harness.py](../../harness/test_harness.py).
- The scope file: [`ai-knowledge/catalog/scope.yaml`](../../ai-knowledge/catalog/scope.yaml), new. Its lint is in [project/tools/rules_check.py](../tools/rules_check.py).
- The measuring tool: [`project/tools/flow_closure.py`](../tools/flow_closure.py), new.

Behaviour of the answer does not change in R-E2-039 to R-E2-042. Only R-E2-043 changes answers, and it waits until after release 1.0.

### R-E2-039 The exact computations run without the agent

Why: a program that copies Agent E2 and has its own agent still needs Agent E2's exact computations: the summation conversions, the NVMe wait, the parts of a KPI and its time, depth and breadth, trends, steps and band lines. Today they sit in one 912-line module together with the agent, so a copy must take the agent, the model client and the service to get them.

Source: DESIGN-38; the author, 2026-12-19: "Implement these 2 changes only" (the first: "One problem in the code"); SCOPE-12 (the copy of Agent E2 for a larger program stays after release 1.0).

- Given [harness/expert_agent.py](../../harness/expert_agent.py)
- When the deterministic functions move into calculator modules: the summation conversions, the NVMe wait, the KPI parts, the KPI time, depth and breadth, the trends, the steps, the band lines, and the code that reads the caller's facts
- Then each calculator module imports with no agent, no model client, no answer modes and no service loaded
- And every moved function gives the same output for the same input as before
- And a calculator module names its inputs and outputs in its docstring
- And the agent imports the calculator modules; no function exists twice

Milestone: M4.

Test scenarios:
- T-E2-039a (anywhere, automated by a unit test, to write): import each calculator module in a fresh interpreter; none of `expert_agent`, `answer_modes`, `model_client` and `answer_service` is in the loaded modules afterwards. The test fails if a calculator module imports the agent.
- T-E2-039b (anywhere, the existing tests in [harness/test_harness.py](../../harness/test_harness.py) for each moved function, moved with it and unchanged): the same inputs give the same outputs.

### R-E2-040 One file for each stage, and no benchmark file in the harness

Why: a program that wants its own search, or its own model client, must be able to read one stage, replace it and keep the rest. Today the stages share two large files, and the benchmark-only modes sit inside the harness, so the harness depends on benchmark code.

Source: DESIGN-38; the author, 2026-12-19: "Implement these 2 changes only" (the second: "How to make it easier to understand and customize"); [harness/README.md](../../harness/README.md), section Design rules (the harness depends on `ai-knowledge/` only).

- Given the six stages of [harness/AGENT.md](../../harness/AGENT.md): understand, plan, compute, ask, answer, check
- When the code is cut by stage
- Then each stage is one file, named by what it is (the rule of [project/terms.md](../terms.md), section Code file names), with its inputs and its outputs in the docstring
- And one module names what the program that runs the pipeline supplies: the model client, the facts and the search (the retriever)
- And the benchmark-only modes, `baseline` and `web`, move from [harness/answer_modes.py](../../harness/answer_modes.py) to [`benchmark/runner/`](../../benchmark/runner)
- And no file under `harness/` imports a file under `benchmark/`; a file under `benchmark/` may import the harness
- And [harness/test_harness.py](../../harness/test_harness.py) splits to match the files, with every test kept, none weakened, skipped or removed
- And the behaviour is the same before and after (below)

Milestone: M4.

Test scenarios:
- T-E2-040a (anywhere, automated by a unit test, to write): the whole pipeline runs on a question with a fake retriever and the mock model client, and returns an answer with its trace. The test fails if the pipeline needs the real search or a network.
- T-E2-040b (anywhere, automated by a unit test, to write): read the imports of every file under `harness/`; none names a module under `benchmark/`. The test fails on a fixture file that does.
- T-E2-040c (anywhere, automated by a unit test, to write, against a record made before the change): one fixed question, the mock client and the same commit of `ai-knowledge/` give the same reading set and the same computed facts as the record. The test fails if the cut changes either.
- T-E2-040d (anywhere, automated by the retrieval check): the retrieval check on the same commit of `ai-knowledge/` prints the same numbers before and after.
- T-E2-040e (anywhere, by the pull request's checks): every test of [harness/test_harness.py](../../harness/test_harness.py) and [benchmark/runner/test_runner.py](../../benchmark/runner/test_runner.py) that passes today passes after, and the count of tests does not fall.

No run of the answer set is needed: no answer changes (DESIGN-31).

### R-E2-041 The scope file lists what Agent E2 answers and what it does not

Why: a caller, a copy and the model itself need one table of the boundary: which questions Agent E2 answers by following a flow, which it answers from knowledge, which are too thin, and which are outside Day 2. Without it, each caller guesses, and PCM, isvara.io and a larger program each keep their own list that drifts.

Source: DESIGN-38; the author, 2026-12-19: "What I meant is the functional knowledge, such VMware or CPU. The scope file seems to be part of ai-knowledge. You decide as you are the architect."; SCOPE-2 (Day 2 only); the author, 2026-12-20: "outside scope. Mark them as future roadmap" (vSAN, NSX and a VM that is down).

- Given [`ai-knowledge/catalog/scope.yaml`](../../ai-knowledge/catalog/scope.yaml), one hand-written file beside the catalog, which holds no VMware fact
- When it is read
- Then it has four lists:
  - `answered_with_flow`: one entry for each flow, with `id`, `question`, `object`, `kind` (troubleshooting, health-check or decision-tree), `flow` (the knowledge id), `entered_from`, `hands_off_to` and `examples`
  - `answered_from_knowledge`: one entry for each area, with `id`, `question`, `folders` or `files`, and `examples`
  - `thin`: one entry for each topic inside Day 2 whose knowledge is too small for a confident answer, with `id`, `what`, `holds` and `source`
  - `outside_scope`: one entry for each kind of question outside Day 2, with `id`, `what`, `examples`, `source` and `answer`, the words Agent E2 gives, and `roadmap` when the author has planned the knowledge for a later release, with the value `after release 1.0`
- And each example is a wording used to test the model's reading of a question, never a pattern that code matches
- And the rules lint, [project/tools/rules_check.py](../tools/rules_check.py), fails when a flow file has no entry or more than one, when a file, folder or entry id that the file names does not exist, and when an entry lacks a field that its list names above
- And the build writes the first version from the draft in the project files (`plans/2026-12-19-agent-e2-scope-draft.yaml`), and keeps the draft's open questions as comments
- And the author reviews the file when the work is done, before M4 goes to review

Milestone: M4. Nothing reads the file while Agent E2 answers in release 1.0 (R-E2-043).

Test scenarios:
- T-E2-041a (anywhere, automated by a unit test of the lint, to write): a fixture flow with no entry fails; a fixture entry that names a missing file fails; a `thin` entry with no `source` fails; an `outside_scope` entry with no `answer` fails; an `outside_scope` entry whose `roadmap` holds any other value fails; the shipped `scope.yaml` passes. The test fails if the lint accepts any of the five fixtures.
- T-E2-041b (anywhere, automated by the same test): a fixture flow with two entries fails.

### R-E2-042 The architecture file covers Agent E2 itself, and a new file covers copying it

Why: a program uses Agent E2 in one of two ways. Calling Agent E2: it takes Agent E2 as it is, through its service and its export, and names it, as PCM and isvara.io do; each caller documents that in its own repository. Copying Agent E2: a larger program takes a copy of parts of the code and the knowledge, owns them and does not name Agent E2. Its builder needs to know what to take, what to supply and what it then owns, and a reader who proposes to cut Agent E2 into skills needs the facts about what that does to the answer.

Source: DESIGN-38; the author, 2026-12-19: "Document with facts why "Why cutting Agent E2 into skills degrades the knowledge quality". Document why we need the mapping file, and how to use it. Add it to the repo. The other repositories should use it. They become the examples of how to use Agent E2."; the author, 2026-12-20: "should be split. There is the Agent E2 architecture itself. It's covering this repository only." and "For other AI system that covers other knowledge, they typically want to white label. This should be a separate file." ([record](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-19-embeddable-agent-e2.md#calling-agent-e2-and-copying-agent-e2))

- Given [ARCHITECTURE.md](../../ARCHITECTURE.md) and a new file, [`COPYING.md`](../../COPYING.md), at the root of the repository
- When a reader opens them
- Then ARCHITECTURE.md covers this repository only: its parts, the service it offers any caller, and a short section on the scope file (why it exists, its four lists, and that callers and copies read it); the PCM parts of the section "Agent E2 in PCM" and the section "Embedding Agent E2 in a larger system" leave it, each with a one-line pointer to where it went
- And COPYING.md, titled "Copying Agent E2", says what a copy takes: `harness/` and the text of `ai-knowledge/`, by stage, with its one library; it does not take `project/`, `benchmark/`, `human-knowledge/`, the images, nor the 216 knowledge images, which the code never sends to a model
- And it gives the one call, its inputs and its outputs, and the three things the program supplies: the model client, the facts and the search ([`harness/pipeline_inputs.py`](../../harness/pipeline_inputs.py), R-E2-045)
- And it says what the copy then owns: the knowledge, the thresholds, the catalog, the scope file, the tests and its own answer quality; the gain measured for Agent E2 does not carry over to a copy
- And it says how to keep the copy fresh: pin an agent-e2 commit, read the diff at each update, run the copied tests and its own answer set, measure a cut with [`project/tools/flow_closure.py`](../tools/flow_closure.py), and keep [THIRD-PARTY-NOTICES.md](../../THIRD-PARTY-NOTICES.md)
- And a section "Cutting Agent E2 into skills and answer quality" holds one table, between the comments `<!-- flow_closure:start -->` and `<!-- flow_closure:end -->`, which is the output of `project/tools/flow_closure.py --table` at the commit the section names (first measured at commit 63913bb of agent-e2), each measure as that tool's docstring defines it: how many knowledge files the links of the flows reach, how many flows reach one block of files through mechanism links, how many core files sit under 10 or more flows, how many benchmark questions have a flow as their main file, and how many flows name a threshold id or a metric key. The prose of the section names the measures and points to the table, and holds no measured number of its own
- And the section says that cutting changes no knowledge: it changes what the model reads, which is why it says "answer quality" in place of the author's "knowledge quality"; the heading is a noun phrase because the workspace's writing rules allow no sentence headings
- And it says that a short SKILL.md that calls Agent E2 is fine
- And a section "Outside agent with Agent E2's tools only" says why that design is rejected: the measured gain over the model alone belongs to the whole pipeline, and [harness/AGENT.md](../../harness/AGENT.md), section 2, holds the points and measured a model that chooses its own reads and found no gain over one search; the section holds no number of its own
- And [`project/tools/flow_closure.py`](../tools/flow_closure.py) prints the numbers above, so they can be measured again

Milestone: M4.

Test scenarios:
- T-E2-042a (anywhere, automated by a unit test of the tool): at the commit the section names, `flow_closure.py --table` prints the table the section holds. The test fails if the table and the tool disagree. A later commit may change both; the section then names that commit.
- T-E2-042b (anywhere, automated by the rules lint): COPYING.md and its section exist; the table equals the tool's output at the commit the section names; and the prose of the section holds no number. The test also runs the table with 113 changed to 290, which fails. ARCHITECTURE.md holds no `flow_closure` table.

### R-E2-045 The program that runs the pipeline is never called a host

Why: agent-e2's [terms rule](../terms.md#code-file-names) keeps a word a VMware administrator uses, such as host, for that meaning only. The file that names what the program supplies, and the text written for this work, used "host" for the program that runs Agent E2.

Source: DESIGN-38; [project/terms.md](../terms.md), section Code file names; the author, 2026-12-20, on the split ([record](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-19-embeddable-agent-e2.md#calling-agent-e2-and-copying-agent-e2)).

- Given the file that names what the program supplies, and the text of ARCHITECTURE.md, COPYING.md, this file outside this requirement, the harness's comments and docstrings, and [`ai-knowledge/catalog/scope.yaml`](../../ai-knowledge/catalog/scope.yaml)
- When the change is made
- Then the file is [`harness/pipeline_inputs.py`](../../harness/pipeline_inputs.py), and every import and link names it
- And "host" in those texts means the ESXi host only; the program is "the caller" when it calls Agent E2, and "the program" or "the copy" when it runs a copy
- And [project/terms.md](../terms.md) lists, as proposals flagged for the author, "caller" (a program that calls Agent E2 as it is, through its service and its export), "calling Agent E2" and "copying Agent E2" (a program that takes a copy of parts of the code and the knowledge and owns them)
- And no answer changes

Milestone: M4.

Test scenarios:
- T-E2-045a (anywhere, automated by the harness tests): the tests that passed before the rename pass after it, unchanged except for the module name, and `git grep host_inputs` finds nothing outside this requirement.
- T-E2-045b (anywhere, QA reads): every "host" left in the texts above, outside this requirement, means an ESXi host; project/terms.md holds the three proposed terms.

### R-E2-043 Agent E2 reads the scope file while it answers

Why: a question outside Day 2 now gets an answer that the knowledge cannot support. With the scope file read at answer time, Agent E2 says that the question is outside its scope and names the closest entry, so a caller and a person know where its boundary is.

Source: DESIGN-38; the author, 2026-12-19: "For the rest, I agree." (Agent E2's use of the scope file while answering, after release 1.0); DESIGN-31 (a paid run stays under its limit).

- Given Agent E2's case for a question (kind, object, symptom) and [`ai-knowledge/catalog/scope.yaml`](../../ai-knowledge/catalog/scope.yaml)
- When the case matches no entry of `answered_with_flow`, `answered_from_knowledge` or `thin`
- Then the answer says that the question is outside Agent E2's scope, names the entry of the scope file closest to it, and gives that entry's `answer` when the case matches an `outside_scope` entry
- And a case that matches a `thin` entry is answered from what the files hold, and the answer says that the knowledge base does not settle the rest
- And a run of the answer set before and after shows the change, with the results in the pull request (test spending, [test-spending.md](test-spending.md))

Milestone: after release 1.0 (the author, 2026-12-19: Agent E2 reading the scope file while it answers changes answers, so it waits).

Test scenarios:
- T-E2-043a (anywhere, automated by a unit test with the mock client, to write): a case that matches no entry gets the outside-scope answer with the closest entry named. The test fails if the answer follows a flow or invents an entry.
- T-E2-043b (anywhere, the answer set before and after, run with the author's go): no question that the scope file marks as answered loses points.
