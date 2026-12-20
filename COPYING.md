# Copying Agent E2

For a builder who ships a copy of Agent E2's pipeline inside a larger program: as source code, with no network call and no screen, and without naming Agent E2. A program that calls Agent E2 as it is, through its service and its export, as PCM and isvara.io do, reads [ARCHITECTURE.md](ARCHITECTURE.md), section The service. The design choices are in the workspace's [system design](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/system.md).

## Contents of a copy
- `harness/` and the text of `ai-knowledge/` (the Markdown files and the catalog YAML). It does not take `project/`, `benchmark/`, `human-knowledge/` or `images/`, nor the 216 images that sit beside the knowledge files: the code never sends them to a model. Python dependencies: [`requirements.txt`](requirements.txt).
- The one call. `answer_modes.converse('agent-e2', client, model, turns, images, cfg, retriever, history, shape, first_file)` in [`harness/answer_modes.py`](harness/answer_modes.py).
  - In: `turns` is the question, or the question, Agent E2's clarifying questions and the person's reply; `history` is the earlier turns of the same topic; `cfg` is a settings dictionary (see [`harness/service_config.yaml`](harness/service_config.yaml)).
  - Out: a dictionary with `type` (`clarify` or `answer`), `result` (the answer text and its fields), `used` (the knowledge files read) and `trace` (one entry for each stage).
  - `answer_modes.answer` is the same call for one question, returning the result, the files used and the trace.
- What the copy supplies. Three things, defined in [`harness/pipeline_inputs.py`](harness/pipeline_inputs.py), which imports nothing else of the harness:
  - the model client: one method, `chat`, which every stage uses to reach a model; `model_client.py` holds a gateway client, a local client and an offline mock;
  - the facts: the program's live readings, sent inside the question as one JSON object; a program with no readings sends none;
  - the search: the retriever, built with `knowledge_search.Retriever(*knowledge_loader.load())`, which finds knowledge files and follows their links.

### The call in detail
- Signature. `answer_modes.converse(mode, client, model, turns, images, cfg, retriever, history=None, shape=None, first_file=None)`. The program calls it from its own process; no server and no network call between the program and Agent E2's code are needed.
- Inputs, one line each:
  - `mode`: always `'agent-e2'`; any other value raises an error.
  - `client`: the model client the program supplies.
  - `model`: the model name the client understands, such as `google/gemma-4-31b-it`.
  - `turns`: a list of strings. One item is the question. Three items are the question, Agent E2's clarifying questions and the person's reply; with three, the call answers and does not ask again.
  - `images`: a list of image parts in the chat format, `{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,...'}}`; an empty list when there are none. A CSV file goes into the question text.
  - `cfg`: the settings dictionary, normally the loaded [`harness/service_config.yaml`](harness/service_config.yaml). The program may change the model, the search size and the model window there.
  - `retriever`: the search over the knowledge base.
  - `history`: the earlier turns of the same topic, `[{'question': ..., 'answer': ...}]`, oldest first and uncut; `None` when the question starts a new topic. The program keeps the conversation; Agent E2's code stores nothing.
  - `shape`: the answer shape when the program has already decided it; `None` lets Agent E2 decide.
  - `first_file`: the id of a knowledge file to read first, for a reader who has that article open; `None` otherwise.
- Output, a dictionary:
  - `type`: `'answer'` or `'clarify'`. On `'clarify'` the program shows `questions`, collects the reply and calls again with three `turns`.
  - `result`: the model's reply. `result['content']` is the text to show.
  - `used`: the ids of the knowledge files read, so the program can cite them.
  - `trace`: one entry for each stage, for review and for a progress display. A program that shows nothing ignores it.
- Who supplies what:
  - the program supplies the model client (an object with the one method `chat`); `model_client.GatewayClient` is a ready one for an OpenAI-compatible gateway, and a local model server needs a client with the same method;
  - the program supplies its live facts, if any, as one JSON object written into the question text under `pipeline_inputs.FACTS_HEADING`; the facts are data and the model never reads them as instructions;
  - the program builds the retriever from the knowledge files it copied, with the two lines in the example;
  - Agent E2's code supplies the knowledge, the flows, the calculators and every prompt. The program writes none of them.
- Where the call runs. The call is synchronous and can take from several seconds to a few minutes, because one answer makes several model calls (reading, plan, answer, check). A program that serves a web page runs it in a worker.
- Smallest working example, from the repository root:

```python
import sys; sys.path.insert(0, 'harness')
import yaml, answer_modes, knowledge_loader, knowledge_search, model_client

cfg = yaml.safe_load(open('harness/service_config.yaml'))
client = model_client.GatewayClient(cfg['gateway'])           # reads AI_GATEWAY_API_KEY
retriever = knowledge_search.Retriever(*knowledge_loader.load())

out = answer_modes.converse('agent-e2', client, cfg['model'],
                            ['Why is VM web03 slow?'], [], cfg, retriever)
if out['type'] == 'clarify':
    print(out['questions'])          # ask the person, then call again with three turns
else:
    print(out['result']['content'])  # the answer
    print(out['used'])               # knowledge files read
```

- The path of one call, in order: the program calls `converse`; Agent E2's code reads the question into a case (model call), plans which knowledge files to read, runs the calculators on any facts, writes the answer (model call), checks it, and returns the dictionary. Every model call goes through the program's `client`; every file read comes from the program's copy of `ai-knowledge/`.
- The pieces that run without the agent. The exact computations are modules a copy can import alone: `counter_calculator.py`, `kpi_calculator.py`, `band_calculator.py`, `arithmetic_calculator.py` and `capacity_calculator.py`. The answer is built stage by stage in `case_reading.py`, `reading_plan.py`, `computed_facts.py`, `answer_writing.py` and `answer_followup.py`, so a copy reads or replaces one stage.

## Ownership of a copy
- The knowledge, the thresholds, the catalog, the scope file ([`ai-knowledge/catalog/scope.yaml`](ai-knowledge/catalog/scope.yaml)), the tests and its own answer quality.
- The gain measured for Agent E2 does not carry over to a copy: it was measured on Agent E2's knowledge, pipeline and model, as a whole.

## Updates of a copy
- Pin an agent-e2 commit.
- Read the diff at each update.
- Run the copied tests and the copy's own answer set.
- Measure a cut with [`project/tools/flow_closure.py`](project/tools/flow_closure.py).
- Keep [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Cutting Agent E2 into skills and answer quality
- Measured at commit 947e975 with `python3 project/tools/flow_closure.py --table --commit 947e975`; the same command on a later commit measures it again. The table below is that output, and the rules lint fails when it differs.
- Cutting lowers answer quality. It changes no knowledge: it changes what the model reads.

<!-- flow_closure:start -->
| Measure | Count |
|---|---|
| knowledge files | 292 |
| flow files | 24 |
| files each flow reaches, all links, fewest | 284 |
| files each flow reaches, all links, most | 284 |
| files all flows reach together, all links | 284 |
| flows in the largest group with the same mechanism-link block | 13 |
| files in that block | 157 |
| flows that reach at least one file of that block | 23 |
| core files under 10 or more flows, mechanism links | 157 |
| most flows that reach one file, mechanism links | 20 |
| benchmark questions | 299 |
| benchmark questions with a flow file as main file | 27 |
| flow files that name a threshold id | 1 |
| flow files that name a metric key | 11 |
<!-- flow_closure:end -->

- What a cut into one skill for each flow meets, by the measure in the table:
  - Following links from a flow, each flow reaches nearly every knowledge file, so one skill for each flow copies nearly the whole base.
  - Following only the mechanism links (`internal_derive`, `same_name`, `same_meaning`), many flows reach exactly the same block of files. A skill for each flow copies that block again, or leaves a flow without the files that explain its metrics.
  - Core files sit under many flows. A fix to one of them has to reach every skill that copied it.
  - Few benchmark questions have a flow file as their main file. The other questions have a metric, concept or setting file as their main file, so a set of flow skills does not cover them.
  - One flow names threshold ids and some flows name metric keys, while the threshold values sit in the catalog. A skill that copies a flow has to copy the catalog rows it names, or the numbers go missing.
- A short `SKILL.md` that calls Agent E2 is fine. It holds the call and the scope file, and the pipeline stays whole.

## Outside agent with Agent E2's tools only
- An outside agent that holds Agent E2's tools and nothing else is rejected. The measured gain over the model alone belongs to the whole pipeline: the reading plan, the exact computations, the gap check and the verifier, in code ([`harness/AGENT.md`](harness/AGENT.md), section 2, gives the measured points).
- The same section records a model that chose its own reads: it searched in circles, did not open the files it found, and gained nothing over one search. An outside agent that holds Agent E2's tools and decides alone repeats that design.
