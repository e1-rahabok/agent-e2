# Requirements: one master for each flow, and the pillar map

Specification only. Nothing is built until these are reviewed by a thread other than the one that wrote them. These requirements belong to milestone M4.5 in the workspace's [ROADMAP.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/ROADMAP.md).

## Opinion

The author's shape holds, with three changes.
- Pillars, then objects, then one "slow" file for each object, then detail flows: the shape matches what exists ([`performance-level-1`](../../ai-knowledge/sp5-framework/performance/performance-level-1.md), [R-E2-051](flow-naming.md)). The detail flows sit in the technology folders and are linked by id, so one CPU flow serves the VM, the host and the resource pool. A folder under each object would copy them.
- Two files for one flow, a YAML file for code and a Markdown file for review, drift. The Markdown file stays the one master and carries its YAML as a block in its Metadata, the way [Q-E2-166](../author-questions.md) already plans. The author reviews the chart, as today; the lint checks that chart, steps and YAML agree.
- The relations between objects are the same questions as the hand-offs between flows. Kept in a separate file without a link, an edge and a hand-off say the same thing twice and one of them goes stale when a flow is renamed. So an edge has an id, and a hand-off names it.

## Requirements

### R-E2-055 One master for each flow: Markdown with its steps as data

Milestone: M4.5.

Why: code needs fields, the expert needs a chart, and two files for one flow drift.

Source: DESIGN-2; Q-E2-166; the author, 2026-12-21; [flows.md](../knowledge-rules/flows.md); Q-E2-166.

- Given a troubleshooting flow
- When the harness runs it
- Then it reads the `steps` list of the flow's Metadata, and the numbered text is what the model reads
- And no flow has a second file of the same content
- And the rules check fails when the chart, the numbered steps and the `steps` list differ: a numbered step with no entry, an entry with no numbered step, an outcome (`then`) that has no arrow in the chart or no "→ step N" in the text, and the reverse
- And a flow with no `steps` block is not checked yet; the check starts for each flow when its block is added
- And in a flow in the dotted form (R-E2-081) `step` is a quoted text such as '2.10', and an outcome in `then` names a follow-up or the number of a phase, which stands in the text as "→ phase N"

Test scenarios:
- T-E2-055a (anywhere, automated, written in project/tools/test_flow_steps.py): a `steps` entry whose `then` target is not an arrow of the chart fails the check.

### R-E2-056 Each step names what it checks, by kind

Milestone: M4.5.

Why: a step that reads a metric, a setting, a log, an alarm or a known bug needs different data for code to run it.

Source: DESIGN-2; the author, 2026-12-21: "Within each file, there is check on actual settings, metrics, logs, alarms, etc."

- Given a `steps` entry
- When code runs it
- Then it has a `kind` and the fields of that kind:
  - `metric`: the metric file title and a catalog row id for the test
  - `setting`: the object, the property path and the expected value or the comparison among peers
  - `event`: the event type or the search text, the object and the window
  - `log`: the log file, the object whose log it is, the keywords, and the note that a hit is unlikely
  - `alarm`: the alarm definition and the object
  - `known-bug`: the search terms and the source, such as a Broadcom KB article
  - `handoff`: the id of the next flow and the id of the Level 1 relationship it follows
  - `siblings`, from the first batch of R-E2-103: the counters, the siblings to read, and the hand-offs
- And a step that code cannot run has `kind` and no test; the model reads it
- And every value a step compares comes from a catalog row, never typed in the flow
- And a `metric` step names its metric in its numbered step, the name is a metric file title, and `test` is the `id` of a catalog row, or `<object>/<key>` for a KPI row, which has no `id`
- And a hand-off may also sit on a step of another kind, as an entry of its `handoffs` list; the hand-offs of the entries and the "→ `flow id`" of the numbered steps are the same set

Test scenarios:
- T-E2-056a (anywhere, automated, written in project/tools/test_flow_steps.py): a `metric` step without a catalog row id fails the check.

### R-E2-057 The pillar map: each relationship has an id and a flow behind it

Milestone: M4.5.

Why: the harness needs to know that Performance is one pillar and which object to look at next; a relationship with no flow behind it is a gap to show, not to hide.

Source: DESIGN-2; the author, 2026-12-21: "The code or harness or agent should know that there are different pillars of operations."

- Given the Level 1 file of a pillar
- When the harness or the lint reads it
- Then the file holds the relationships as a list with an id, a from object, a to object and the question
- And the id of a relationship is the id of its from box, a hyphen and the id of its to box (`vm-esxi`), so the same pair twice is not possible and a renamed box renames its ids
- And the file lists its boxes as `nodes` (id, name, object type) beside the `relationships`, and the Relationships table shows each id
- And the lint fails when the chart, the Relationships table and the list differ: an arrow with no entry, an entry with no arrow, another question, a red arrow not marked `host_only`, a box with no entry
- And each `handoff` step of a flow between two objects names the id of its relationship, which the Level 1 file of the flow's pillar lists and which runs from the object of this flow to the object of the next flow; a hand-off between two flows of the same object names none. The object of a flow is the one in its name: VM Storage slow is about the VM, also when it reads metrics of the datastore
- And each object with a score has a "slow" flow ([R-E2-051](flow-naming.md)); an object with no score yet is listed as a gap
- And a rename of a flow updates the Level 1 file in the same pull request

Test scenarios:
- T-E2-057a (anywhere, automated, written in project/tools/test_flow_steps.py): a `handoff` that names no relationship id fails the check.
- T-E2-057c (anywhere, automated, written in project/tools/test_pillar_map.py): an arrow of the chart with no entry in the list, an entry with no arrow, a changed question, a repeated id and an id that does not follow the boxes each fail the check.
- T-E2-057b (anywhere, manual review): the author reads the chart of each pillar's Level 1 file and the question on each arrow.

### R-E2-058 A Level 2 flow is for one instance of its object

Milestone: M4.5.

Why: a flow that mixes one object with a group of them has two entry points and two answers, and the parent's flow already holds the group.

Source: DESIGN-2; the author, 2026-12-21: "The Level 2 is for 1 instance of the object. So VM slow means 1 VM. Cluster slow means 1 cluster. It's never about population. Things like "Many children slow" is part of the parent flow."

- Given a Level 2 flow of an object, such as VM slow, ESXi host is slow or Cluster is slow
- When its symptom, steps and chart are written
- Then it is about one instance of that object: one VM, one host, one cluster
- And a symptom, an entry point or a step that asks how many children are slow (many VMs on one host, many members of one pool, many port groups of one switch) is not in it
- And the question about many children is answered in the flow of the parent object
- And one step is the exception: the check "Am I alone?" of R-E2-103 reads the siblings of this one object. It asks only whether this object is alone. How many children are affected, and what they share, stays with the parent's flow

The author's ruling on breadth and depth (2026-12-21): "a parent always check for breadth versus depth problem. This is covered in Agent E2 knowledge. Breadth means population issue, many children are affected. It points to something common among them. Depth means narrow, it points to 1 or specific narrow set of children. Breadth problems have lower threshold than depth problems."
- The author's third ruling (same day, same file): breadth and depth are "either or, not sequential. They are not binary. They are 2 ends of the same spectrum." So a parent flow reads where the affected children fall between a population and a narrow set. It does not check one first and the other second, and it does not sort the case into two bins.
- Breadth points to something the children share, and the parent's flow looks for it. Depth points to one child or a narrow set, and the parent's flow hands off to the flow of that child.
- The author's second ruling (same day, same file): asked whether a parent flow reads its children's counters and then hands off to one child, the author answered: "yes. If a cluster finds slowness on some of its VMs, an expert will try to find something common among them." So a parent flow that finds some of its children slow looks for what they share (a host, a datastore, a pool, a port group, a setting) before it hands off. A step for that look is part of the parent flow.
- The breadth limit is lower than the depth limit. The knowledge already states it: [aggregation.md](../../ai-knowledge/sp5-framework/observability/aggregation.md) lines 53 to 57, and the Breadth and Depth rows of [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml) lines 38 to 54 (the 90th percentile of the VMs against the worst VM).

Claude's reading, pending the author's word. It is not the author's rule until the author confirms it:
- An event or a log whose impact is known and documented is a cause step. A catch-all event or log, read by an expert, is a closing step before the knowledge base search. This is Claude's reading of the author's two classes.
- An object with no log of its own still ends with a log step, as the author answered yes. Claude reads the author's "vCenter server should have log entries for cluster" as: a cluster's log step reads the vCenter Server log.
- The Level 1 file reads the same way: a relationship from a child to its parent is a hand-off for one instance up.
- A flow that has a step about a group of children is listed in a review report, and the author decides whether the step moves to the parent flow. The report is [2026-12-21-one-instance-audit.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/reports/2026-12-21-one-instance-audit.md) in the project files.

Test scenarios:
- T-E2-058b (anywhere, manual review): the author reads each parent flow (cluster, host, pool, datastore, switch) and finds a step that looks for what the affected children share, before the hand-off to a child, and finds no step order that checks depth first or breadth first.
- T-E2-058a (anywhere, manual review): the author reads each Level 2 flow and finds no symptom, entry point or step that asks about a group of children, other than the check of R-E2-103.

### R-E2-059 The steps of a Level 2 flow run in one order: the alerts, the problem, the cause, then logs and the knowledge base

Milestone: M4.5.

Why: an alert is event based and already analyzed, so it is the easy way to check the past. A cause looked for before the problem is measured has nothing to explain, and a flow whose last steps differ by object cannot be read or run the same way.

Source: DESIGN-2; the author, 2026-12-22. The author, 2026-12-24, on the VM folder slow chart, whose alerts stood at step 3: "shouldn't it start with alert?"

The author's ruling (2026-12-22): "For the level 2 drawing, where it is per object, standardize the flow. First steps, determine the problem, the what. This is typically matrix, a set of matrix. It is never an event because the matrix quantifies the problems. 1 step per metric. It can be parallel as the metrics are independent. Once we know the problems, then we can look for the cause. This is where step 2 onwards are. The cause can be settings, can be events, can be property. The last steps are always always the same regardless of object types. We're checking for logs and known bugs, the knowledge base. Obviously the log entries and queries are different for each type, and obviously the KB article query search are different per object." (The author wrote "matrix" where the flow files say metric.)

- Given a Level 2 flow of an object
- When its steps are written
- Then its steps follow the order that [flow-standard.md](../knowledge-rules/flow-standard.md) states, the only page that does
- And the first step of every Level 2 flow, step 1.1, reads the active alerts. The phases after it run in every case, whatever the alerts show (R-E2-081)
- And the log files, the keywords and the search terms differ by object type

The author's answers (2026-12-22): "We classify events into 2: The first one is we know exactly what to search and know their impact. The impact is known and documented. Put these as part of the flow. The second one is a catch all. VMware VCF product changes, and they may add or update events. Human expert is needed to interpret if their impact on performance is real. Put these at the last. Same thing with logs. Make sense?" On the log step of an object with no log: "Yes. Also, vCenter server should have log entries for cluster. I think Folder has no log, only event and task? I'm unsure." On the parallel marker: "You decide as you know better what the LLM needs and what the code/harness will do. Recommend to me." And: "Other than events, logs, there is also vCenter Tasks and Alerts (vCenter Alarm, VCF Operations Alerts)."
- A folder has tasks and no event type of its own: the vSphere event base type has no folder field, and a folder's creation or deletion leaves a task, which can surface as a generic task event of the datacenter, and no event of the folder ([API](https://developer.broadcom.com/xapis/vsphere-web-services-api/8.0U3/vim.event.GeneralEvent.html), [William Lam, 2019-02-11](https://williamlam.com/tag/task)). Now in the Agent E2 file [`vsphere/architecture/tasks-and-events`](../../ai-knowledge/vsphere/architecture/tasks-and-events.md), which also records that no Broadcom page lists the tasks of a folder.

Claude's reading, pending the author's word. It is not the author's rule until the author confirms it:
- The problem steps can be several, so the cause steps start after the last of them. "Step 2 onwards" is read as the first step after the problem steps.
- A vCenter task follows the same split as an event: known impact in the flow, catch-all at the end.
- The closing order and the order of the cause steps are in [flow-standard.md](../knowledge-rules/flow-standard.md).
- The rebuilt order of the eight flows is the proposal `proposals/2026-12-22-level-2-rebuilt-step-order.md` in the project files, built on the author's go-ahead (see below).
- The audit of the eight slow flows is `reports/2026-12-22-level-2-step-order-audit.md` in the project files.

The author's answers (2026-12-22): asked whether an alert is the first cause step, "Yes". Asked whether to keep the 15 problem steps of VM slow, "no limit. Can be 100 if needed." And: "Go ahead and build".
- So the number of problem steps has no limit. The place of the alerts, the first cause step in this answer, is replaced by the 2026-12-24 input above: the alerts are step 1.

The author's answer (2026-12-22): asked whether to add the expandable reservation step to the resource pool flow, "Yes. Expandable reservation is a setting".
- So resource pool slow has one setting step for the Fixed or Expandable setting of the pool and its parents, after the reservations step.

Test scenarios:
- T-E2-059b (anywhere, automated, written in project/tools/test_flow_steps.py): a flow whose steps carry `phase` fails the check when step 1 is not an alarm, a problem step is neither a metric nor a technology flow, the phases are out of order, or the closing steps do not end with a log search and a known-bug search.
- T-E2-059a (anywhere, manual review): the author reads each Level 2 flow and finds the active alerts at step 1.1, then the metric steps, one metric in each, no event among them, then the cause steps, then a log step and a knowledge base step.

### R-E2-060 The parallel metric steps of a flow are marked as one group

Milestone: M4.5.

Why: the model reads numbered steps as a chain unless told that the metric steps are independent, and the harness can read them in one call only if the group is data.

Source: DESIGN-2; the author, 2026-12-22: "It can be parallel as the metrics are independent." and "You decide as you know better what the LLM needs and what the code/harness will do. Recommend to me." Recommended by Claude and built on the author's "Go ahead and build".

- Given a Level 2 flow with several problem steps
- When the chart, the numbered steps and the `steps` list are written
- Then the chart draws an arrow from step 1, the active alerts, to each problem step, holds the problem steps in the Mermaid subgraphs of the Performance (%) and Metrics sections (R-E2-105), and one arrow leaves the group: every problem step is drawn with `&` to the first cause step
- And a line before step 1 says that step 1 comes first, that steps 2 to N are independent and are read in any order, and that every result is read before step N+1
- And each entry of `steps` has a `phase`: `entry`, `problem`, `cause` or `closing`
- And the lint fails when step 1 is not an alarm in the entry phase, the entry phase of a flow other than VM slow holds another step, step 1 does not lead to every problem step, the phases are out of order, a problem step is neither a metric nor a hand-off to a technology flow (R-E2-061), the problem steps lead to different next steps, or the closing steps do not end with the log search and the known-bug search
- And the chart's limit of about 15 nodes counts the Problem group as one node
- And a flow in the dotted form (R-E2-081) draws no arrow from the alerts to the problem steps and none from the problem steps to the first cause step: the box of the phase shows what runs together, and its text says when the phase runs. The kinds of step in each phase and the order of the phases stay the same

Test scenarios:
- T-E2-060a (anywhere, automated, written in project/tools/test_flow_steps.py): each fault in the list above fails the check.

### R-E2-061 The standard of a Level 2 flow is written in one place

Milestone: M4.5.

Why: the rules of a flow's order sit in four requirements and a review list; a new author or a model that builds the flow of a ninth object needs one page that says what to write, in what order, and shows an example.

Source: DESIGN-2; the author, 2026-12-22: "Document this standard or approach. Add to Agent E2 and Isvara.io." (the Isvara.io part is a requirement of isvara's, written after the author confirms its placement).

The author's ruling on levels (2026-12-22): "Level 2 is mixing with "Level 3". A VM Slow is level 2. It then call the 4 tech slow: VM CPU Slow, VM Memory Slow, VM Storage Slow, and VM Network Slow."
- So the standard states the three levels and that a Level 2 flow calls the Level 3 flows without repeating their metrics.
- The author's answers: a Level 3 flow is named "Object Technology slow" ("Agree"); on flows that point to each other, "Both. Level 3 will be interconnected. So it can get messy as there are many more diagrams at Level 3."; Windows and Linux slow are Level 2 ("Level 2"); the technology files are renamed ("BTW, go ahead rename them"), by another change.
- The author's ruling on the shape: "Level 2: VM slow. 1 file. Level 3: VM CPU slow, VM Memory slow, VM Storage slow, VM Network slow. 4 files. Level 2 file has links to the level 3 files. So in VM slow, there is 1 step called (CPU Slow). If I click it, it opens VM CPU slow. If you do that, you logically will not have 15 technology metrics right?"
- Claude's reading, open to the author's correction: a Level 2 flow has one problem step for each technology of its object, and each opens a Level 3 flow; the technology metrics are read in the first step or steps of the Level 3 flow. flow-standard.md states it. VM slow, ESXi host, cluster and resource pool are rebuilt this way.
- Claude's reading, pending the author's word: the datastore, port group, distributed switch and VM folder have no technology of their own, so their Level 2 flows keep their metrics. The point is open.

- Given the rules of R-E2-058 to R-E2-060
- When a writer or a model builds or reviews a Level 2 flow
- Then [flow-standard.md](../knowledge-rules/flow-standard.md) states the rules once, with the steps to build a flow of an object and a worked example drawn from a real flow
- And it states the definition of Level 0 to Level 3 (overall, pillar, object type, technology) and that a Level 2 flow has one step for each technology, which opens the Level 3 flow, where the technology metrics are read
- And it states each rule as a rule in force, with no date, no name of who ruled it and no quote, and links to these requirements, which hold the sources
- And the rules check fails a rule file, a template, the plan or the body of a knowledge file that says who ruled something or gives the date of a ruling; any date fails in a rule file or a template, and other dates pass in the plan
- And [flows.md](../knowledge-rules/flows.md), [KNOWLEDGE-ENGINEERING.md](../../KNOWLEDGE-ENGINEERING.md) and the troubleshooting template point to it
- And it is the only page that states the order of the steps; the other rule files, the template and the plan link to it, and a reviewer checks that
- And the rules check fails a knowledge file that cites a step of a flow, by a link to the flow followed by "step N", when the flow has no step N, or, on a line that says "Entered from" or "Started from", when step N does not open the citing file

Test scenarios:
- T-E2-061a (anywhere, automated by the rules check, link check): each link of flow-standard.md and each pointer above resolves.
- T-E2-061b (anywhere, manual review): a reader who has read only flow-standard.md can say the four phases, what step 1 is and what the closing steps are, and can name the file that holds the requirements and their sources.
- T-E2-061c (anywhere, automated, written in project/tools/test_rules_check.py): a dated ruling, "Author correction" and "Claude's reading" each fail the check in a rule file, and a ruling with its date also fails in the plan; a line on what the author edits, or a step that waits until the author has answered, passes.
- T-E2-061d (anywhere, automated, written in project/tools/test_rules_check.py): a cited step that does not exist fails the check, and so does an "Entered from" or "Started from" line that cites a step that does not open the citing flow, including a step that opens no flow; a flow with no `steps` data and a citation with no step number pass.
- T-E2-061e (anywhere, manual review): QA searches the rule files, the template, the plan and the maps for a second statement of the step order and finds none.

### R-E2-062 A Level 3 flow is named by its object, its technology and "slow"

Milestone: M4.5.

Why: Level 2 is one object type (VM slow); Level 3 is one technology of that object (VM CPU slow). A name built the same way lets a reader, the retriever and the Level 2 drawing find the flow without a lookup table. ESXi CPU slow and VM CPU slow are different flows.

Source: DESIGN-2; the author, 2026-12-22: "Gap 1: Level 3 is object plus technology, not technology alone. ESXi CPU slow and VM CPU slow are different flows. Name each \"Object Technology slow\". Agree" and "BTW, go ahead rename them".

- Given a troubleshooting flow of one technology (CPU, Memory, Storage, Network) of one object
- When it is named
- Then its title is "<Object> <Technology> slow" and its file is `<object>-<technology>-slow.md`, in the folder it already sits in
- And the nine flows are: `vm-cpu-slow`, `esxi-cpu-slow`, `cluster-cpu-slow`, `resource-pool-cpu-slow`, `vm-memory-slow`, `esxi-memory-slow`, `vm-storage-slow`, `esxi-storage-slow`, `vm-network-slow`
- And each old id has a line in [moved_ids.yaml](../tools/moved_ids.yaml), and every link, chart box, click line, `internal_derive` entry, scope entry, benchmark needed-files line, test and the REPOSITORY-MAP use the new id and title
- And the text of a flow changes only in its title: a flow that covers part of its technology (`vm-network-slow` covers receive drops only) is not merged or split, and says so in `review_notes`
- And the Level 2 flows, Windows and Linux slow and the Guest OS flows keep their names
- And Level 3 flows may link to each other

Test scenarios:
- T-E2-062a (anywhere, automated by the rules check): no active file uses an old id.
- T-E2-062b (anywhere, automated by `retrieval_check.py`): complete reading sets are not lower than before the rename.

### R-E2-063 The technology flows are complete, and one source document supports them

Milestone: M4.5.

Why: a Level 2 flow opens one technology flow for each technology of its object. Five of those flows did not exist, and five stopped after a few metric checks, with no causes, events, logs or known bugs. The author reviews the facts in one document before reading the charts.

Source: DESIGN-2; the author, 2026-12-22: "Write a document from the sources. [...] This enables me to review the accuracy and source." and "Using the document you created, complete the Level 3 diagrams." The author, 2026-12-24: "So Level 3 goes back up to Level 2 and check the logs, event, task? I agree."

- Given the objects VM, ESXi host, cluster and resource pool, and the technologies CPU, memory, storage and network
- When the technology flows are complete
- Then 14 flows exist: the nine of R-E2-062, and `esxi-network-slow`, `cluster-memory-slow`, `cluster-storage-slow`, `cluster-network-slow` and `resource-pool-memory-slow`
- And a resource pool has no storage flow and no network flow, because a pool controls CPU and memory only
- And one note in [project/sources/](../sources) holds the facts from the Internet and the vendor documents: written in Claude's own words, each claim tagged to an entry of its Evidence section with a link, and an article that was read only as a search summary marked as such
- And each fact that a flow takes from outside the knowledge base is in that note, and the flow names the note in `source.path`
- And each flow reads the metrics of its technology first, then asks whether the object is alone (R-E2-103), then the causes with one cause for each step, then returns to its Level 2 flow. It has no events, tasks, log or knowledge base step: the Level 2 flow reads them once for all of its technologies (flow-standard.md). The event step and the log step of the Level 2 flow say that the chance of a hit is low. Its knowledge base step says that it may or may not yield a result, because the author gave it better odds (2026-12-20)
- And the Level 2 flow of a cluster or a resource pool, which writes no log of its own, has a log step that reads the vCenter Server log and the logs of its hosts (R-E2-059)
- And a flow takes a threshold only from the catalog; a different number in a source is reported in the note, and the flow does not use it
- And each Level 2 flow of the ESXi host, cluster and resource pool opens the technology flow of each of its technologies
- And the four CPU flows keep their steps and their order, except for the check of R-E2-103 and the renumbering it needs, and none has an events, tasks, log or knowledge base step

Test scenarios:
- T-E2-063a (anywhere, automated by the rules check): every flow, its chart, its links and its evidence tags pass.
- T-E2-063b (anywhere, automated by `retrieval_check.py`): complete reading sets are not lower than before the change.
- T-E2-063c (anywhere, manual review): for each step taken from the note, the reviewer finds the claim in the note and opens its link.

### R-E2-064 The Resource pool box of the Performance Level 1 file names its metric

Milestone: M4.5.

Why: the Resource pool box said it has a score and named none, so a reader and the retriever could not find the number. The pool's contention is the contention of its VMs, so its score is the average of theirs, as the Business Application tier score is the average of its members.

Source: DESIGN-2; the author, 2026-12-22: "No metric yet. We need to build. Use the average performance of VMs. Update PCM Adapter accordingly."; R-ADP-029 in PCM-Adapter's [adapter.md](https://github.com/e1-rahabok/PCM-Adapter/blob/main/spec/requirements/adapter.md).

- Given the Level 1 file of the performance pillar ([`sp5-framework/performance/performance-level-1`](../../ai-knowledge/sp5-framework/performance/performance-level-1.md))
- When a reader looks at the Resource pool box
- Then the Score table names Resource Pool Performance (%), and the file says it is the average of the VM Performance (%) of the VMs in the pool, with the VMs of its child pools
- And the Definition lists it with Cluster Performance (%) and ESXi Performance (%) as a score read from the VMs

Test scenarios:
- T-E2-064a (anywhere, automated by the rules check): the Resource pool row of the Score table holds no "Yes" and names a score.
- T-E2-064b (anywhere, manual review): the author reads the box and the Definition line.

### R-E2-065 The steps of the performance troubleshooting flows are written as a technical procedure

Milestone: M4.

Why: the steps were notes. One line held the metric, the reason, two or three outcomes and a side fact, with the verb or the object left out. The author marked this style as generated text about ten times. A person could not follow a step on a first read, and the model had to guess what a fragment refers to.

Source: DESIGN-2; the author, 2026-12-23: "The flow flies should not be a conversation. It's closer to a step by step technical guide." and "Performance troubleshooting flow for Voice B"; R-WS-050 in the workspace's [workspace.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/requirements/workspace.md).

- Given the 24 performance troubleshooting flows (the files named `*-slow` in `ai-knowledge/`)
- When a person or the model reads the section `Checks, in order`
- Then each step follows Voice B, section Procedure, of the workspace's [voices.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/writing/voices.md): its name and object type, then one bullet for each instruction, result or reason
- And each outcome has its own bullet with its next step, the flow it opens, or the word stop
- And a bullet names the object and the metric in full, so that it makes sense when the model reads it alone
- And the steps that all flows share (alerts, events, logs, knowledge base articles) use the same sentences in every flow
- And the rewrite changes no fact, threshold, link, branch, step number or chart

Test scenarios:
- T-E2-065a (anywhere, automated by the rules check): every flow parses, and its steps agree with its chart and its `steps` data.
- T-E2-065b (anywhere, manual by QA): for each step, QA compares the old text with the new text. No fact or condition is lost, added or made stronger.
- T-E2-065c (anywhere, a fresh reader): the reader follows each step without a guess (T-WS-050a).
- T-E2-065d (anywhere, automated by `retrieval_check.py`): the numbers before and after are reported, and context recall is not lower.

### R-E2-066 VM slow has six sections: alerts, Guest OS, VM Performance (%), metrics, configuration, events, logs and known bugs

Milestone: M4.

Why: the author reviewed the order of VM slow and ruled that the issue is checked from the top: alerts first, then the Guest OS and the VM counters in parallel. The Guest OS is a separate realm from the VM: a result inside Windows or Linux does not choose or start a check of the VM. The flow holds the Guest OS step only because one VM runs one Guest OS.

Source: DESIGN-2; the author, 2026-12-31, on the order of VM slow (and, the same day, "do for all objects", which R-E2-105 states): "The sections don't seem logical", with six sections (Alerts, Guest OS, VM Performance (%), VM Metrics, VM Configuration, Known findings), then "agree" to dropping "symptoms" and naming section 6 "Events, logs and known bugs", and "do it" for VM slow only. The author, 2026-12-23: "Guest OS Flows should be at the top as the issue should be checked from the top.", "It should be alert first.", "Step 3 checks 5 things in parallel", and "There are known and unknown. Known log entries, events, tasks means the remediation action must be supplied so the Agent E2 knows what to do. Unknown means Agent E2 presents back some results to VMware Admin to manually interpret." The author, 2026-12-24: "Step 2 should be 2 parallel steps: Guest OS and VM." The author, 2026-12-24: "Step 2 Guest OS, ONLY connects or links to Windows and Linux. Delete all other arrows as Guest OS is a separate realm. The only reason why we include them in VM object is the 1:1 mapping".

- Given the flow `vm-slow`
- When a person or the model reads its steps
- Then its steps follow the VM slow order that [flow-standard.md](../knowledge-rules/flow-standard.md) states, 18 steps in all, in the dotted form (R-E2-081), in six sections: 1 Alerts (1.1), 2 Guest OS (2.1), 3 VM Performance (%) (3.1), 4 Metrics by technology (4.1 to 4.4: CPU, memory, storage, network slow), 5 Configuration (5.1 to 5.5: VMware Tools, virtual hardware version, NUMA with its follow-ups 5.3.1 NUMA migration and 5.3.2 virtual NUMA layout, virtualization-based security, Fault Tolerance) and 6 Events, logs and known bugs (6.1 known events and tasks, 6.2 known bugs with 6.2.1 known logs, 6.3 unknown)
- And sections 1 to 3 are drawn as three boxes, with no arrow between them, and the section headings of the text are the same six
- And section 6 holds no step for symptoms: the Symptom section and the complaint words of the bug search cover them
- And step 2.1 opens only the Windows and the Linux flow, and leads to no other step: not in the chart, the numbered steps or the `steps` data
- And the checks of sections 4 and 5 run in every case, whatever VM Performance (%) shows, so no arrow leads to them. A Level 3 flow of VM returns to step 5.1 (R-E2-068)
- And the known steps come before the unknown step, and the known logs are the follow-up of the known bugs, because the log search uses the log entries that the known bugs name
- And the result of the Guest OS flow is read beside the result of the VM checks at the end of the flow, and no check of the VM waits for it
- And when VM slow opened the Windows or the Linux flow, that flow does not open VM slow again: its verdict step says so, beside the condition that opens VM slow for a reader who started in the Guest OS
- And each of the four technology steps is clickable and opens its Level 3 flow, with no separate box
- And each known closing step has a documented remediation, and the unknown step presents its results to the VMware admin to interpret
- And the flow has no Guest OS version step and no Stop box
- And the chart has no box for a Level 3 flow: the step itself opens the flow
- And the steps data uses the phase `entry` for steps 1.1 and 2.1, `problem` for 3.1 and 4.1 to 4.4, `cause` for 5.1 to 5.5 and 6.1, and `closing` for 6.2 to 6.3, and the kinds of section 6 run event, known-bug, log, unknown
- And the section names and the rule for omitted sections are those of R-E2-105
- And NUMA is read once, in step 5.3 of VM slow, because it spans the CPU and the memory: size against the node, placement (NHN, N%L, NRMEM), migration, and the layout that the Guest OS sees. VM CPU slow and VM Memory slow hold no NUMA step and name step 5.3
- And VM CPU slow keeps the size check against the L3 domain (step 3.3) and reads the world migrations, MIG/s, in a step of its own (step 3.5)

Test scenarios:
- T-E2-066a (anywhere, automated by the rules check): the steps agree with the chart, and a setting or an event is allowed in the problem phase only in VM slow.
- T-E2-066b (anywhere, manual by QA): QA reads the flow against the author's words.
- T-E2-066c (anywhere, automated, written in project/tools/test_flow_steps.py): VM slow fails the check when its Guest OS step leads to any step, when it opens a flow other than the Windows and the Linux flow, when it opens only one of the two, when it is missing, when its box in the chart lacks the arrow to the Windows box or to the Linux box or has any other arrow, or, in the numbered form, when VM Performance (%) does not lead to every check of sections 4 and 5. The Windows and the Linux flow fail when a step opens VM slow without the line that says not to open it again.
- T-E2-066e (anywhere, automated, written in project/tools/test_flow_steps.py): the check of the real files fails when VM slow has no NUMA step in section 5 or lacks one of its two follow-ups, when VM CPU slow or VM Memory slow has a step named for NUMA, or when one of the two does not name step 5.3 of VM slow.
- T-E2-066d (anywhere, manual by QA): on GitHub, the Guest OS box of the chart has two arrows out, to Windows is slow and Linux is slow, and each of these boxes opens its flow.


### R-E2-067 Every arrow in a flow chart is solid

Milestone: M4.5.

Why: a box that opens another flow already shows the link, so a dotted line and a legend add nothing.

Source: DESIGN-2; the author, 2026-12-23: "No need. It's obvious there is a link, so having dotted is unnecessary. Make the lines same. Solid line."

- Given any Level 2 or Level 3 flow file
- When its Mermaid chart is read
- Then every arrow is `-->`, with no `-.->` arrow and no legend

Test scenarios:
- T-E2-067a (anywhere, manual by QA): search `ai-knowledge/` for `-.->`; it finds no flow chart.
- T-E2-067b (anywhere, automated by test_flow_steps.py): a hand-off arrow drawn solid is read like a dotted one.


### R-E2-068 A Level 3 flow ends with a line that returns to its parent flow

Milestone: M4.5.

Why: Agent E2 reads a flow file whole and keeps no record of which flow opened it, so a Level 3 flow that ends without a way back leaves the model at the end of a technology with no place to continue. The line names the parent and the step to resume. The harness does not do it by itself: the flow executor serves one step at a time and holds no parent (harness/flow_executor.py), and the reading plan reads one flow and its linked files.

Source: DESIGN-2; the author, 2026-12-23: "Level 3 flow should end with a step that goes back to Level 2. This enables Agent E2 to follow back up." and, after the first wording was unclear: "Your earlier suggestion of going back to parent makes sense. Use that instead."

- Given any Level 3 flow, a technology flow of an object such as VM CPU slow
- When its text is read
- Then its last lines hold one line "Return to the parent flow:" that links the Level 2 flow of its object and names the step to continue with, which is the step after the parallel checks
- And the line tells the reader that a Level 3 flow that opened this flow comes first
- And the chart has no box for it, no Stop box, and every arrow stays solid

Test scenarios:
- T-E2-068a (anywhere, automated by test_rules_check.py): the rules check fails a Level 3 flow with no return line, with two, or with a line that names another Level 3 flow.
- T-E2-068c (anywhere, automated by test_rules_check.py): the rules check fails a return line that names another step than the one after the parent's parallel group.
- T-E2-068b (anywhere, manual by QA): read the 14 Level 3 flows; each line names its own object's Level 2 flow and the step that follows that flow's parallel group.


### R-E2-069 Each Level 1 box opens its Level 2 flow

Milestone: M4.5.

Why: the reader of the Level 1 chart picks an object and goes to its flow from the box, the way a Level 2 box opens its Level 3 flow. The list under the chart names the flows, and a reader of the chart does not see it.

Source: DESIGN-2; the author, 2026-12-24: "Shouldn't the box on Level 1 links to the corresponding files in Level 2. The box on Level 2 already connects to Level 3."

- Given the Level 1 file of a pillar
- When its Mermaid chart is read on GitHub
- Then each box with one Level 2 flow has a click line that opens that flow's file on GitHub, in the form that a Level 2 chart uses for its Level 3 flows
- And a box with several Level 2 flows opens the section Next flow of each box, which links each of them, because a Mermaid box holds one link
- And a box with no Level 2 flow has no click line
- And the boxes, arrows and labels of the chart do not change
- And the lint fails when the click lines and the section Next flow of each box differ

Test scenarios:
- T-E2-069a (anywhere, automated, written in project/tools/test_pillar_map.py): nine boxes of the performance chart have a click line, four have none, and every file a click line names exists.
- T-E2-069b (anywhere, automated, written in project/tools/test_pillar_map.py): a missing click line, a click line to another flow, a click line on a box with no flow, two click lines on one box and a click line in another form each fail the check.
- T-E2-069c (anywhere, manual by QA): open the Level 1 file on GitHub, click each of the nine boxes, and read the title of the page that opens.


### R-E2-070 VM slow checks Windows virtualization-based security

Milestone: M4.

Why: Windows virtualization-based security (VBS) runs a small hypervisor inside the VM. Broadcom calls this nested virtualization and says that it can impact performance. The flows read only waits, so an administrator could finish them and never learn that VBS was on. vSphere has a setting for VBS on each VM, so the check stands with the other settings of the VM. VBS has two sides, Windows and the VM setting in vSphere, and turning it off on the vSphere side alone can also cause performance issues.

Source: DESIGN-2; the author, 2026-12-24: "Add to Windows slow."; and "I agree", to a list whose third item adds VBS to the Windows configuration review; the author, 2026-12-25: "add to VM slow then not Guest OS. Part of setting or config check".

- Given the flow VM slow
- When its chart, numbered steps and `steps` data are read
- Then one step checks VBS, in section 5, Configuration, beside VMware Tools, the virtual hardware version and Fault Tolerance, and it applies to a Windows VM only
- And Windows slow has no VBS step, and its verdict names no VBS
- And the step reads the VBS state in Windows and the Virtualization Based Security setting of the VM in vSphere, and gives each combination its result
- And the step reads the CPU generation of the ESXi host, with Broadcom's recommendation for Intel and for AMD
- And the step says that VBS that is on is a possible cause and no proof, says how to prove it, and gives no figure for the slowdown
- And the step gives the order to turn VBS off: in Windows first, then in vSphere, with the security team's decision
- And, for a host with memory tiering, the step says that VBS VMs stay out of memory tiering by default, that the vSphere 9.1 documentation names an opt-in setting, that Performance Best Practices for vSphere 9.1 states that VBS with memory tiering is not supported, and that the knowledge base treats the opt-in as unsupported
- And each fact names its Broadcom or Microsoft document in the metadata of the file
- And the Guest OS configuration review lists VBS as a setting to check and links the flow for the steps
- And Linux slow does not change

Test scenarios:
- T-E2-070a (anywhere, automated, written in project/tools/test_vbs_step.py): the check fails when VM slow has no VBS step among its parallel checks, when Windows slow has one, when one of the two readings is missing, or when vSphere comes before Windows in the order to turn VBS off.
- T-E2-070b (anywhere, manual by QA): QA compares each fact of the step with the Broadcom and Microsoft documents, and finds no figure for the slowdown.
- T-E2-070c (anywhere, a fresh reader): the reader follows the step for each combination of the two readings without a guess.
- T-E2-070d (anywhere, automated by `retrieval_check.py`): the numbers before and after are reported, and context recall is not lower.


### R-E2-072 Windows slow finds a delay in a file filter driver

Milestone: M4.

Why: an antivirus or backup product puts a file filter driver above the point where Windows collects its disk counters. The disk step said that a high Avg. Disk sec/Transfer points to a filter driver, which is wrong: that counter cannot see the delay. A reader who followed the step blamed the wrong part, or found nothing.

Source: DESIGN-2; the author, 2026-12-24: "Add to Windows slow. Fix the wrong place." and "Fix Agent E2".

- Given the flow Windows is slow
- When its disk step finds a high Avg. Disk sec/Transfer and a low virtual disk latency of the VM
- Then the step places the wait between the partition manager and the virtual disk, and names no filter driver, antivirus or application as the cause
- And one later step, before the verdict, checks file filter drivers: the sign is that the application reports slow IO while the Windows disk counters look normal
- And that step lists the filter drivers with `fltmc instances`, and says how to prove which one is the cause
- And it does not tell the reader to turn the antivirus off in production
- And the file on the Windows storage path shows the filter drivers above the partition manager

Test scenarios:
- T-E2-072a (anywhere, automated, written in project/tools/test_windows_slow.py): the check fails when the disk step names a filter driver or the antivirus as the reason for a high Avg. Disk sec/Transfer, when the filter driver step is missing or on no path to the verdict, or when it lacks the command.
- T-E2-072b (anywhere, manual by QA): QA compares each fact with the Microsoft documents that the files name.
- T-E2-072c (anywhere, manual by QA): QA searches the knowledge files and the benchmark questions for the old sign, and finds none.


### R-E2-073 Windows slow checks a large cache flush on a file server

Milestone: M4.

Why: Microsoft states that a file server can slow down while it receives heavy writes from remote clients, because Windows then writes a large amount of cached data to disk at once. The flow had no step for it. No source was found for the same claim on standby pages, so the flow does not make that claim.

Source: DESIGN-2; the author, 2026-12-24: "Add only the large cache flush."

- Given the flow Windows is slow
- When its steps are read
- Then one step, before the verdict, checks the large cache flush, and says that it applies to a file server that receives writes from remote clients
- And the step separates Windows Server 2016 and later from earlier versions
- And the limit and the registry value stand once, in the file on Windows memory, with the Microsoft document as source
- And no file says that a flush of standby pages slows Windows

Test scenarios:
- T-E2-073a (anywhere, automated, written in project/tools/test_windows_slow.py): the check fails when the step is missing, when it is on no path to the verdict, or when it does not name the file server.
- T-E2-073b (anywhere, manual by QA): QA compares each fact and number with the Microsoft document.


### R-E2-074 The Guest OS CPU flow gives Microsoft's limits for driver work

Milestone: M4.

Why: driver work in Windows (deferred procedure calls, DPC) stops every thread on its processor while it runs. The flow told the reader to read % DPC Time and % Interrupt Time and gave no limit, so the reader could not tell a high value from a normal one.

Source: DESIGN-2; the author, 2026-12-24: "Add as extra reference in Windows CPU slow."

- Given the flow Guest OS CPU queue is high
- When a reader follows its in-guest cause step on Windows
- Then the step says that a DPC blocks the threads of its processor, and links the file that holds Microsoft's limits
- And the limits for % DPC Time and % Interrupt Time and the guideline for the length of one DPC stand once, in the file on the processor counters, each with its Microsoft document
- And the steps, their order and the Linux text of the flow do not change

Test scenarios:
- T-E2-074a (anywhere, manual by QA): QA compares each limit with the Microsoft documents.
- T-E2-074b (anywhere, automated by the rules check): the chart, the steps and the links of the flow agree.


### R-E2-071 VM slow checks Fault Tolerance and a disk extension, and Cluster slow checks EVC

Milestone: M4.

Why: three causes of a slow VM were in no flow, and no counter of the VM names them. An old EVC mode (Enhanced vMotion Compatibility) hides CPU features, so software that needs one of them runs slower with no CPU Ready. EVC is a setting of the cluster and reaches all its VMs, so its check belongs to the cluster, once. A VM with Fault Tolerance slows down to wait for its secondary VM, while its own host looks idle. A disk extension pauses the VM.

Source: DESIGN-2; the author, 2026-12-24: "EVC. Ensure EVC setting is not behind the actual CPU. EVC can slow software that uses a CPU feature it hides.", "Disk extension. If there was a disk extension task at the time of slowness, check the stun time was below threshold." and "Fault Tolerant. Check the performance impact."; the author, 2026-12-25: "make it part of Cluster Slow flow, not VM. Config check." and "It is normally microbursts and random, so it may be slow for just 5 seconds, and then it is normal for the next 55 seconds."

- Given the flows VM slow and Cluster is slow
- When their chart, numbered steps and `steps` data are read
- Then VM slow has a step for Fault Tolerance in its parallel group, beside VMware Tools and the virtual hardware version
- And VM slow has no step for the EVC mode
- And Cluster is slow has a step for the EVC mode of the cluster among its settings, after the DRS settings
- And the EVC step compares the EVC mode with the actual CPU, says that only software that uses a hidden CPU feature is slower, and says that a running VM keeps its old mode until it is powered off and on
- And the EVC step of the cluster separates a mode that can be raised from a mode that the oldest host holds down
- And the EVC step of the cluster finds the VMs whose mode is behind the mode of the cluster: a VM with an EVC mode of its own, and a VM that kept an old mode since its last power-on
- And the Fault Tolerance step reads the host, the network and the datastore of the Secondary VM, because the Primary VM waits for it
- And the known events step of VM slow searches for a disk extension in the slow period and compares its stun time with a row of the threshold catalog
- And that row says that no vendor document gives a limit for this stun, and that it takes the limit of the vMotion stun time
- And the known events step does not contrast a stun with a VM that is slow all day: it says that slowness normally comes in short bursts, which a 1-minute average hides
- And each vendor fact is in one source note in [project/sources/](../sources), with its document and page, and a fact read only in a search summary is marked as such
- And neither flow gains a check that the author did not name

Test scenarios:
- T-E2-071a (anywhere, automated, written in project/tools/test_flow_steps.py): the check of the real files fails when VM slow has no Fault Tolerance step in its parallel group, when VM slow has an EVC step, when its known events step does not search for a disk extension, or when Cluster is slow has no EVC step.
- T-E2-071b (anywhere, manual by QA): QA finds each vendor fact of the new steps in the source note and on the page that the note names.
- T-E2-071c (anywhere, a fresh reader): the reader follows each new step for each of its outcomes without a guess.
- T-E2-071d (anywhere, automated by `retrieval_check.py`): the numbers before and after are reported, and context recall is not lower.


### R-E2-075 Linux slow finds a memory stall that has no swap, and huge page compaction

Milestone: M4.

Why: Linux can hold an application back on memory while it does not swap. The kernel compacts memory to build a huge page, frees page cache, or reads back a page that it dropped too early. The Guest OS memory flow stopped when it saw no swap, so it missed these stalls.

Source: DESIGN-2; the author, 2026-12-24: "add to Linux slow" and "I agree".

- Given the flow Linux is slow and the flow Guest OS memory is under pressure
- When the slow Guest OS is Linux
- Then step 1 of the memory flow reads the memory pressure of Linux before the flow can stop, and a memory pressure above 0 continues the flow with no swap
- And the memory flow says what to read when the kernel gives no pressure stall information
- And Linux slow has one step for huge page compaction, directly after the memory step, on every path
- And the step reads a counter that shows that processes stalled for compaction, at two times in the slow period, and the huge page setting that decides which applications stall
- And the Windows part of the memory flow does not change

Test scenarios:
- T-E2-075a (anywhere, automated, written in project/tools/test_linux_slow.py): the check fails when the compaction step is missing, when it does not follow the memory step, when a path goes round it, when its counter or its setting is missing, or when step 1 of the memory flow does not read the Linux memory pressure.
- T-E2-075b (anywhere, manual by QA): QA compares each fact with the Linux kernel documentation and the kernel source.
- T-E2-075c (anywhere, a fresh reader): the reader follows both flows for a Linux VM with memory pressure and no swap, and reaches the compaction step without a guess.
- T-E2-075d (anywhere, automated by `retrieval_check.py`): the numbers before and after are reported, and context recall is not lower. This scenario covers R-E2-075 to R-E2-078.


### R-E2-076 Linux slow checks the network interrupt work of each vCPU

Milestone: M4.

Why: Linux processes received packets in software interrupts, on the vCPU that took the interrupt of the receive queue. One vCPU can be full with this work while the others are idle. The run queue can then stay below the vCPU count, so the CPU step does not open the CPU flow, and no step named this cause.

Source: DESIGN-2; the author, 2026-12-24: "Add to Linux slowness".

- Given the flow Linux is slow
- When its chart and numbered steps are read
- Then one step checks the network interrupt work, directly after the step on receive drops, on every path, whatever the run queue shows
- And the step reads the software interrupt time of each vCPU and never only the average of all vCPUs
- And the step tells network work from other software interrupt work before it names the network
- And the step gives no limit that no source states
- And the flow does not name io_uring, because no source links it to this slowness

Test scenarios:
- T-E2-076a (anywhere, automated, written in project/tools/test_linux_slow.py): the check fails when the step is missing, when it does not follow the receive drops, when a path goes round it, when the reading for each vCPU is missing, or when the flow names io_uring.
- T-E2-076b (anywhere, manual by QA): QA compares each fact with the Linux kernel documentation, the kernel source and the manual page of mpstat.


### R-E2-077 Linux slow checks the audit rules when the system time is high

Milestone: M4.

Why: Linux evaluates each system call rule of the audit system for each system call of every program. Many rules add kernel time to every application, and no wait counter shows it.

Source: DESIGN-2; the author, 2026-12-24: "I agree".

- Given the flow Linux is slow
- When its chart and numbered steps are read
- Then one step reads the system time and, if the system time is higher than in a normal period, lists the audit rules
- And the step says that audit rules are a possible cause and no proof, says how to prove it, and leaves the decision to change a rule to the security team
- And the step stands after the measured waits, on every path

Test scenarios:
- T-E2-077a (anywhere, automated, written in project/tools/test_linux_slow.py): the check fails when the step is missing, when it does not follow the step on network interrupt work, the last of the measured waits, when a path goes round it, when the system time or the list of rules is missing, or when the security team is missing.
- T-E2-077b (anywhere, manual by QA): QA compares each fact with the manual pages of auditctl and mpstat.


### R-E2-078 Linux slow checks the clock source, and ESXi slow searches for a disabled time stamp counter

Milestone: M4.

Why: an application that reads the time often becomes slow when Linux uses another clock source than the time stamp counter (TSC) of the CPU. The same symptom comes from the host when ESXi stops using its TSC as the reference timer. The two checks belong to two objects, so they stand in two flows.

Source: DESIGN-2; the author, 2026-12-24: "I agree".

- Given the flow Linux is slow and the flow ESXi host is slow
- When their chart and numbered steps are read
- Then Linux slow has one step that reads the clock source of Linux, compares it with `tsc`, and says where Linux writes why it left the TSC
- And the step is the last one before the verdict, because it reads a setting and the steps before it measure
- And the log step of ESXi slow searches the vmkernel log for "TSC disabled as reference timer"
- And Linux slow does not read the ESXi log, because the ESXi host is another object
- And the metadata of ESXi slow says that the Broadcom article was read only as a search summary, and which ESXi releases it names

Test scenarios:
- T-E2-078a (anywhere, automated, written in project/tools/test_linux_slow.py): the check fails when the clock step is missing, when a path goes round it, when it is not the last step before the verdict, or when the log step of ESXi slow does not hold the search text.
- T-E2-078b (anywhere, manual by QA): QA compares each Linux fact with the kernel source and the manual page of the vDSO, and confirms that the unread Broadcom article is marked in the metadata.


### R-E2-079 VM CPU slow reads Other Wait in its contention step

Milestone: M4.

Why: a vCPU can be blocked by a snapshot, a vMotion, disk IO or network IO while Ready, Co-stop and Overlap are green. The contention step read only these three, so it cleared the VM and sent the reader to the Guest OS. The two metrics that open the flow do not show this wait either: VM CPU Contention counts Other Wait only below 1%, and CPU Latency never counts it.

Source: DESIGN-2; the author, 2026-12-24: "Step 2: you miss Other Wait. See Agent E2 documentation."

- Given the flow VM CPU slow
- When its chart and numbered steps are read
- Then step 1.2 reads the 20-second peak of four waits: Ready, Co-stop, Overlap and Other Wait
- And the limit of Other Wait is a flow row of the performance catalog, 1% on the 20-second peak, and the step names the row and not the number
- And the step clears the VM, and opens the flow of the Guest OS, only when all four waits are clear
- And Other Wait above its row opens the flow `vm-other-wait-high`, and does not lead to phase 2 by itself, because the causes in phase 2 are not causes of Other Wait
- And Ready, Co-stop or Overlap that is not green leads to phase 2, whatever Other Wait shows. When the CPU batch of R-E2-103 is built, the check "Am I alone?" stands between step 1.2 and phases 2 and 3
- And VM Performance (%) still leaves Other Wait out, because the score runs on idle VMs too

Test scenarios:
- T-E2-079a (anywhere, automated, written in project/tools/test_other_wait.py): the check fails when step 1.2 does not read Other Wait, when it does not name the catalog row, when the row is missing, when the chart has no arrow from step 1.2 to the Other Wait flow, or when the step clears the VM on three waits.
- T-E2-079b (anywhere, manual by QA): QA finds each fact of step 1.2 in the knowledge files on Other Wait, Contention and Latency, and the 1% in the author's dashboard.
- T-E2-079c (anywhere, manual by QA): QA follows the flow for four VMs: only Other Wait high, only Ready high, both high, and none high. Each ends where this requirement says.


### R-E2-080 The Other Wait flow tells a blocked VM from an idle VM, and returns to VM CPU slow

Milestone: M4.

Why: the flow stopped when Run was low and called the VM idle. The states of a vCPU always add up to 100%, so a VM that is truly blocked also has a low Run. Only some ESXi builds count idle time as Other Wait. The flow also ended with a bare stop, so a reader who came from VM CPU slow had no place to continue. A later review found that the build check, asked only at a low Run, misses a VM that runs half of the time: on an affected build the halted half is booked as Other Wait too, whatever Run shows. The build can matter at any Run, so the check runs every time the phase runs.

Source: DESIGN-2; the author, 2026-12-24: "Step 2: you miss Other Wait. See Agent E2 documentation."

- Given the flow `vm-other-wait-high`
- When its chart and numbered steps are read
- Then step 1 reads Run, Idle and Other Wait as 5-minute averages, because the 20-second peaks of different metrics can come from different moments
- And the check of the ESXi build runs every time the flow runs, at any Run, and a low Run does not end the flow
- And the affected builds are ESXi 7.0 Update 2 up to, and not including, ESXi 8.0 Update 3j, and no other range. ESXi 9 has no documented affected build, so the check does not clear the VM on it
- And on a build that is not affected, the wait is real, whatever Run shows
- And on an affected build with a low Run, the Other Wait is idle time counted wrongly. The flow says to read Other Wait as clear and to return to step 1.2 of VM CPU slow
- And on an affected build with a Run that is not low, the flow says that the size of the real wait is unknown, because the value mixes a real wait with idle time counted wrongly. It says to look for a snapshot or a vMotion in the period, and it does not say that the VM is blocked. This outcome is a judgement: the knowledge base describes idle VMs on an affected build, and the case has not been seen in the field
- And every other result leads to the checks of a real wait: what the affected VMs share, then snapshots, then the actions. When the CPU batch of R-E2-103 is built, what the affected VMs share is asked once for all four contention counters, before this phase
- And the flow names VM CPU slow as the flow to return to

Test scenarios:
- T-E2-080a (anywhere, automated, written in project/tools/test_other_wait.py): the check fails when step 1 can end the flow, when the build check is missing, or when the return to VM CPU slow is missing.
- T-E2-080c (anywhere, automated, written in project/tools/test_other_wait.py): the check fails when the build check is reached only for a low Run, when an affected build with a Run that is not low reads Other Wait as clear or the VM as blocked, when the affected range differs from the one above, or when ESXi 9 clears the VM.
- T-E2-080b (anywhere, manual by QA): QA follows the flow for the two VMs of benchmark question [L4-045](../../benchmark/questions/L4-045-other-wait-after-backup.md) and gets the answers of its key.


### R-E2-081 An arrow in a flow means that a result leads somewhere

Milestone: M4.

Why: an arrow reads as "it causes", and in most flows many arrows carried only the order of the steps. VM CPU slow had an arrow from Limit to Host Thread Utilization, and neither depends on the other. An AI reads the values at the same time, so an order that no result needs misleads the model and the reviewer about what depends on what.

Source: DESIGN-2; the author, 2026-12-24: "It gives the impression of "it causes", when in reality some of them are merely sequence." and "Obviously, when AI checks, it can check in parallel."

- Given a flow in the dotted form (a flow whose steps have dotted numbers, R-E2-082)
- When its chart and its text are read
- Then steps that do not depend on each other stand in one box, the box of their phase, with no arrow between them
- And an arrow goes from a step to its own follow-up, to a later phase or to the box of another flow, and to nothing else
- And each arrow is solid and carries the result that leads there
- And an arrow goes to another flow only when the Level 1 chart draws a relationship between the two objects, in either direction, or when both flows are about one object. Without a relationship the step names the flow in words
- And the text of the step names the same places as its arrows: "→ step 2.2.1", "→ phase 2" or "→" and the id of the flow
- And each phase after the first says when it runs: only for a result, which names the step that finds it, or in every case
- And the chart shows the phases from top to bottom, and the steps of a phase in the order of their numbers, one below the other. Links that draw no line (`~~~`) do this, because GitHub otherwise puts boxes with no arrow between them in any order. Code writes the links
- And a flow in the numbered form (1, 2, 3) keeps its rules until it is rewritten, and no flow mixes the two forms

Test scenarios:
- T-E2-081a (anywhere, automated, written in project/tools/test_flow_numbers.py): the check fails an arrow with no result on it, a dotted arrow, an arrow between two steps of one level, an arrow back to an earlier phase, an arrow from a box that is no step, a place in the text with no arrow, an arrow with no place in the text, a step outside the box of its phase, a phase after the first that does not say when it runs, and an arrow to the flow of an object with no relationship.
- T-E2-081b (anywhere, manual by QA): for each arrow of a rewritten flow, QA reads the result on it and finds the same result in the text of the step.
- T-E2-081c (anywhere, automated, written in project/tools/test_flow_numbers.py): the check fails a chart without the links that put its boxes in order, and a chart with other links; the links add no arrow.
- T-E2-081d (anywhere, manual by QA): QA opens each changed flow on GitHub and reads the phases, and the steps inside each phase, from top to bottom in the order of their numbers. A drawing with another version of Mermaid does not prove this: versions 11 and 12 place the boxes differently.


### R-E2-082 The steps of a flow have dotted numbers, with no limit on their length

Milestone: M4.

Why: with next letters or next numbers, a reader cannot see which step a follow-up belongs to. A dotted number names it: 2.4.1 follows 2.4 and nothing else. A long number does no harm by itself. A deep chain of follow-ups does: with the number alone, Gemma 4 31B named the right steps of made-up flows in 9 of 24 runs at three parts and in 3 of 24 at seven parts. With the condition written out it named them in 21 and in 14.

Source: DESIGN-2; the author, 2026-12-24: "using dotted seems logical. Capping is not." and "Obviously we should flag it and prevent it. I am asking as I want the method to be foolproof."

- Given a flow in the dotted form
- When its steps are numbered
- Then the first number is the phase, the steps of a phase are 2.1, 2.2, 2.3, and a follow-up adds one part to the number of the step that opens it
- And the numbers of one level start at 1 and have no gap, each follow-up has its parent, and the text holds the steps in the order of their numbers
- And another flow keeps its name and has no number
- And an empty line stands before each step, because GitHub otherwise joins it to the line above
- And the title of each phase box in the chart starts with the heading of the phase, and a number stands once in the chart, for a step and for a phase
- And a step box may use its own words, and does not start with the name of another step
- And the text of each follow-up starts with its condition, which names the step that opens it: "Do this step only when Host Thread Utilization is busy."
- And a follow-up that needs a second result names the other step in the same line
- And a number has no limit on its length
- And the rules check prints a flag for each number of four or more parts, shows it on the pull request, and does not fail. The writer then removes an order that was numbered as a follow-up, or moves the branch to its own flow. QA reads each flag

Test scenarios:
- T-E2-082a (anywhere, automated, written in project/tools/test_flow_numbers.py): the check fails a gap, a missing parent, a step out of order, a phase with no heading, a follow-up with no arrow from its parent, a follow-up whose text has no condition or names another step, a line that starts with a wrong number such as 2.3a, a step with no empty line before it, two boxes with one number, a phase box with another name than its phase, a step box with the name of another step, and first lines of Checks that name a step which does not exist, also after "steps such as".
- T-E2-082b (anywhere, automated, written in project/tools/test_flow_numbers.py): a flow with a number of three parts gets no flag, one with four parts and one with seven parts get a flag, and none of the three fails.


### R-E2-083 The code reads a step number of any length

Milestone: M4.

Why: the code read "step 2.4.1" as "step 2" and gave no error, so a wrong step number passed every check. YAML reads an unquoted 2.10 as the number 2.1, and a database column for whole numbers does the same.

Source: DESIGN-2; the author, 2026-12-24: "Any issue with Agent 2 if it ends up long, for whatever reason?"

- Given a step number of any length, in a flow, in another file that names the step, in the `steps` data or in a catalog row
- When the flow executor, the rules check or the catalog database reads it
- Then it reads the whole number, and 2.1 and 2.10 stay two steps
- And a number that names no step fails the rules check, also when its first part names one, in a list of steps, with a letter behind it, and beside a word that is no flow
- And a step number belongs to another flow only when the id or the title of a known flow stands beside it
- And the rules check fails a dotted number in YAML that has no quotes
- And for a step of a flow in the dotted form the flow executor gives the step that opens it, the steps that run beside it and its follow-ups, and does not name a next step
- And a flow in the numbered or lettered form reads as before
- And the search by words leaves the step numbers of the knowledge files out, so a number in a question, such as 5 VMs, finds no step 5

Test scenarios:
- T-E2-083a (anywhere, automated, written in harness/test_flow_executor.py): a flow with a number of seven parts gives every step with its whole number, and "step 2.4.1" in a text is read as 2.4.1.
- T-E2-083b (anywhere, automated, written in project/tools/test_flow_numbers.py): a citation, an arrow, a `steps` entry and a catalog row that name 2.9.1 fail when the flow has only 2.1 to 2.4, and so does an unquoted 2.10.
- T-E2-083d (anywhere, automated, written in harness/test_flow_executor.py): a step number in a knowledge file is no word of the search, and a value such as 5%, 4x or the 6 of "6 months retention" is.
- T-E2-083c (anywhere, automated, written in harness/test_catalog_database.py): the step 2.10 of a catalog row comes back from the database as 2.10.


### R-E2-084 Every troubleshooting flow takes the dotted form, in batches

Milestone: M4.

Why: a reader and the model meet several flows in one case, so two meanings of an arrow confuse both. The flows change in batches, so that QA compares every line of a batch with the old text.

Source: DESIGN-2; the author, 2026-12-24: "For example, Limit has nothing to do with Host Utilization." and "I'm good. Go fix all levels".

- Given the 14 Level 3 flows, the eight Level 2 flows, Windows is slow and Linux is slow
- When a batch takes the dotted form
- Then no fact, limit, link or hand-off is lost, added or made stronger, and a mistake found on the way is corrected and listed in the pull request
- And each old arrow is read against the text of its step before it goes: an arrow whose condition only the text states becomes an arrow with that result, or its condition is corrected
- And every file, catalog row and requirement that names a step of the flow names its new number
- And after a change of a flow's name or step numbers has merged here, whoever made it corrects the steps that Private Cloud Manager names, as R-REPO-015 in its [clean-up.md](https://github.com/e1-rahabok/private-cloud-manager/blob/main/spec/requirements/clean-up.md) asks
- And VM CPU slow is the first flow: phase 1 holds Consumption and Contention, phase 2 holds Limit, Host Thread Utilization, VM size, and CPU affinity. Phase 2 runs only when Ready, Co-stop or Overlap is not green. Share is step 2.2.1, because shares act only on a busy host
- And in VM CPU slow, a VM that has its own limit and sits in a pool gets both limits read
- And the Level 0 and the Level 1 charts are read against the meaning of an arrow (R-E2-081). They show questions and relationships, so their boxes get no step numbers
- And isvara.io does not change

Test scenarios:
- T-E2-084a (anywhere, automated by the rules check): each rewritten flow passes the checks of R-E2-081 to R-E2-083.
- T-E2-084b (anywhere, manual by QA): QA compares each line of the old and the new text, and finds each fact and each hand-off.
- T-E2-084c (anywhere, a fresh reader): the reader follows VM CPU slow for a VM with a limit on a busy host, a VM on a free host, a VM with only Other Wait high and a VM with green waits, without a guess.
- T-E2-084d (anywhere, automated by `retrieval_check.py`): for each batch the numbers before and after are reported, and context recall is not lower.
- T-E2-084e (anywhere, manual by QA): QA lists each old arrow of a flow with what became of it.
- T-E2-084f (anywhere, automated, written in project/tools/test_flow_numbers.py): a file that cites a step which a flow in the numbered form does not have fails the check, also when that flow has no `steps` data.


### R-E2-085 Agent E2 goes through the steps of a flow one by one before it answers

Milestone: M4.

Why: a follow-up of a follow-up is where the model loses track. On 240 made-up flows of 16 steps, with numbers of up to three, five or seven parts, Agent E2 names exactly the right steps in 133 without this instruction and in 239 with it. The model writes the work before the answer, and code removes it. It becomes certain only when code runs the steps, which is not built (Q-E2-166).

Source: DESIGN-2; the author, 2026-12-24: "I want the method to be foolproof."

- Given a question for which the plan chose a troubleshooting flow
- When Agent E2 writes the answer
- Then its instructions tell it to decide for each step, in the order of the numbers, whether the condition holds, and to leave out a step whose condition does not hold and every step under it
- And it writes this work first, in a block of its own. The instruction stands in the system prompt and again after the question, because in one place only the model took more wrong steps: 213 and 211 of 240 right, against 239 in both
- And code removes the block at the start of the reply, so the reader never sees it, and the trace of the answer keeps it
- And a first reply that does not start with a well-formed block, or that holds only the block, is asked for once more without the instruction. A clarifying question to the user needs no block
- And in two places the text can be good without a block, so code looks there for these forms of the work: a steps tag at the start, `</steps>` without its opening tag, "above: done", "above: open" or "above: left out" anywhere, and a line that starts with a dotted number and ends with "; do", "; open" or "; leave out" (also with a colon or "known"). The places are the text after a well-formed block, and the reply of the follow-up turn for a missing metric. With such a form after the block of a first reply, Agent E2 asks once more; in the follow-up turn, the draft stays the answer
- And code changes a reply only when the instruction was sent. A `<steps>` that stands in the user's question and in the answer stays
- And the messages for a question without a troubleshooting flow, and for a multiple choice question, do not change
- And `flow_steps: false` in `service_config.yaml` turns it off

Test scenarios:
- T-E2-085a (anywhere, automated, with the gateway key): the answer set runs with the instruction off and on, with a spending limit under US$10, and the two results are reported. The instruction stays only if the result is not lower. A question that got worse is asked ten times each way, because three answers change by chance.
- T-E2-085b (anywhere, automated by [flow_steps_check.py](../../benchmark/runner/flow_steps_check.py), with the gateway key): made-up flows of three, five and seven parts run with the instruction off and on, and the right answers are not fewer.
- T-E2-085c (anywhere, automated by [test_expert_agent.py](../../harness/test_expert_agent.py)): with a flow the instruction stands in both places, without a flow the messages are the same as before, no part of the work reaches the reader when the first reply has a malformed block or none, or when a form named above stands in the two other places; a `<steps>` of the user's own text stays, and a reply that holds only the work still gives an answer.

Result on 2026-12-24:

| Test | Off | On |
|---|---|---|
| Made-up flows, right of 240 | 133 | 239 |
| Made-up flows, second run by QA | 144 | 239 |
| Answer set, 14 questions three times: mean credit | 0.64 | 0.71 |
| Answer set: confidently wrong | 11.9% | 4.8% |
| The three questions of the set that read a flow, points of 69 | 37 | 34 |

The instruction reaches only three questions of the answer set, and on these the result is equal within chance. So the higher mean credit is no proof of a gain. The gain is proven on the made-up flows only.


### R-E2-086 An object has two performance flows: troubleshooting and health check

Milestone: M4.

Why: troubleshooting starts from a problem and looks for the one cause that explains it. A health check starts with no problem and looks for what could become one. In one flow, a reader with a slow VM works through checks that explain nothing, and a reader with a healthy VM looks for a cause that does not exist. The health check of an object had one performance step, the score, and no preventive check.

Source: DESIGN-2; the author, 2026-12-25: "Every objects should have 2 separate flows. The health check starts with troubleshooting to rule out problem then perform the preventive check." and, to Claude's proposal: "Makes sense. Build and merge". On the last phase, the same day: "going forward for completeness, we have to add vCenter tasks, vCenter events, and logs." and "For all objects".

- Given an object that has a performance troubleshooting flow, its slow flow
- When its performance health check is written
- Then it is one file, `<object>-performance-health-check`, in the folder of the object, with the kind `health-check` and the pillar performance only
- And it has the dotted form (R-E2-081) and four phases in this order: rule out a problem, early signs, settings, then tasks, events, logs and known bugs
- And the first phase reads the active alerts, the score of the object when it has one, and the first phase of each technology flow that the slow flow opens. It names that phase and does not repeat its metrics or its limits
- And the first phase leads to one flow only, the slow flow of the object, when a reading is not green. It looks for no cause itself
- And phases 2 to 4 run in every case, also when the first phase found a problem. Their findings are reported after the problem
- And an early sign compares a reading with a longer period of the same object. A limit comes from the threshold catalog; where the catalog has none, the step reports the trend and gives no number
- And a settings step says what makes the setting a finding when nothing is slow, and links the file that explains the setting. It does not repeat the explanation
- And a step in the health check can read the same setting as a step of the slow flow. The slow flow asks if the setting explains the slowness, and the health check asks if it can cause slowness later
- And the last phase reads the vCenter tasks, the vCenter events, the logs and the known bugs, one step each, in this order. The first three read the time since the last check, not a slow period. Only what failed, repeats, is new or was not planned is a finding, because a harmless event and almost every log line say nothing
- And until the author adds the specific tasks, events and log lines of an object, its steps name only what a knowledge file supports, and the phase says that the list is not complete
- And an object with no log of its own reads the log of the components that act for it, by [log-files.md](../../ai-knowledge/vsphere/architecture/log-files.md)
- And the Guest OS has a health check of its own, so the health check of the VM has no Guest OS step
- And the health check of the object still has its five checks, availability, performance, security and compliance, capacity, configuration. Its performance check opens the performance health check, and its configuration check keeps the items that do not affect performance
- And a technology, such as CPU, has no health check of its own
- And [flow-standard.md](../knowledge-rules/flow-standard.md) states this shape once, with a template in [`project/templates/`](../templates)
- And the slow flow and the performance health check name each other in `related`

Test scenarios:
- T-E2-086a (anywhere, automated, written in project/tools/test_flow_steps.py): the rules check fails a performance health check whose phases are missing or out of order, whose first step is not the active alerts, whose first phase leads to another flow than the slow flow of its object or has a step that does not lead to it, whose first phase leaves out a technology flow that the slow flow opens, or whose later phases hold a step of a wrong kind, or whose last phase lacks the step for the tasks, the step for the events or the step for the logs, or has two steps for the one and none for the other, or has no known-bug search at the end.
- T-E2-086b (anywhere, automated, written in project/tools/test_flow_steps.py): a step that names a phase of another flow fails when that flow or that phase does not exist.
- T-E2-086c (anywhere, manual by QA): for each settings step and each early sign, QA finds the fact in the file that the step links, and finds no limit that the catalog does not hold.
- T-E2-086d (anywhere, a fresh reader): the reader follows the VM performance health check for a green VM with a CPU limit and an old snapshot, and for a VM with high CPU Ready, without a guess.


### R-E2-087 A question about health opens the health check, and a question about a problem opens the slow flow

Milestone: M4.

Why: two flows for one object help only when Agent E2 opens the right one. "Is this VM healthy?" named no health check, so the choice of flow did not see it.

Source: DESIGN-2; R-E2-086; the author, 2026-12-25.

- Given a question with no case, or a case without a kind
- When the reading plan chooses the flow
- Then a question that asks if an object is healthy, or how to prevent a performance problem, gets a flow of the kind health check
- And a question that asks why an object is slow gets a troubleshooting flow, as before
- And a question about the performance health of an object gets its performance health check, and a question about its health check in general gets the health check with the five checks
- And a question that tells of a problem and holds the word healthy gets the troubleshooting flow, such as "The host is healthy, so why is the VM slow?"

Test scenarios:
- T-E2-087a (anywhere, automated, written in harness/test_expert_agent.py): at least 20 wordings for a VM, of both kinds and with neighbours that must not change, get the right flow.
- T-E2-087b (anywhere, automated by `retrieval_check.py`): the numbers before and after are reported, and context recall is not lower.


### R-E2-088 The other nine objects get their performance health check

Milestone: M4.

Why: the author reads the VM flow first, so a correction to its shape is made once and not ten times.

Source: DESIGN-2; the author, 2026-12-25: "Every objects should have 2 separate flows."

- Given the VM performance health check, read by the author
- When the ESXi host, cluster, resource pool, datastore, port group, distributed switch, VM folder, Windows and Linux are built
- Then each has a performance health check of the shape of R-E2-086
- And each step of its slow flow is read with one question: can it explain a slowness that exists? A step that cannot moves to the health check, and the pull request lists it. The steps are Unused port groups, Version of the switch and Security policy of Distributed switch is slow, and Security policy of Port group is slow
- And a VM folder, which has no setting of its own that affects performance, reads its members and names their flows
- And the Level 1 chart keeps opening the slow flows, because a box holds one link
- And the rules check fails an object that has a slow flow and no performance health check.

Test scenarios:
- T-E2-088a (anywhere, automated by the rules check): each of the ten objects has both flows.
- T-E2-088c (anywhere, automated, written in harness/test_expert_agent.py): a question about the health of each of the nine objects opens its performance health check, or its health check with five checks where it has one, and a question about its slowness does not.
- T-E2-088b (anywhere, manual by QA): QA reads each step of the slow flows with the question above, and finds none that explains no slowness.


### R-E2-089 An ESXi host and a cluster perform when none of their VMs faces contention

Milestone: M4.

Why: the flows gave the host, the cluster and each technology a wording of their own. A host serves its VMs and a cluster is a set of hosts, so one definition serves both, and the score (the what) stays apart from the cause (the why), which may lie outside the host.

Source: DESIGN-2; the author, 2026-12-27.

- Given the knowledge file [`vsphere/architecture/provider-consumer`](../../ai-knowledge/vsphere/architecture/provider-consumer.md)
- When a model or a person asks if an ESXi host or a cluster is performing
- Then the file's section ESXi and cluster performing states the definition once: the object performs when none of its powered-on VMs faces contention (CPU Ready and Co-stop, Memory Wait, disk latency), and the host's own bad network packets are the one provider reading
- And a cluster has the same definition over the VMs of all its hosts, with the same sub-metrics and limits as an ESXi host. Cluster Performance (%) differs in the span of the VMs and in taking the host with the most bad packets
- And a score that is not green says what: VMs face contention. The cause can be a VM, a resource pool, a datastore, a port group, a setting, another host or the host itself, and the flow looks for it after the score
- And a host or cluster held at a low frequency runs its VMs slower with no contention. The score does not show it, so the CPU flows keep it as a cause of its own
- And the ESXi and cluster pages of Levels 1 to 3 link the section instead of stating a second wording: the Level 1 file, the slow flow and the performance health check of each object, the two score files, and the CPU, memory, storage and network flows of each.

Test scenarios:
- T-E2-089a (anywhere, automated by the rules check): the knowledge files pass the rules check after the change.
- T-E2-089b (anywhere, manual by QA): QA opens each file named above and finds the link to the section, and no second definition.
- T-E2-089c (anywhere, manual by QA): QA reads each term of the section against the sub-metric rows of ESXi Performance (%) and Cluster Performance (%) and the packets row, and finds no row the definition omits.

### R-E2-090 Other Wait is a phase of VM CPU slow

Milestone: M4.5.

Why: the author reads one Level 3 picture and sees the whole VM CPU problem. No rule or requirement gave a reason for a separate Other Wait file. Its only parent is VM CPU slow, which hands off to it and takes the reader back. Agent E2 reading a smaller file is not a reason. The merge stands only if the picture stays readable and the retrieval check does not fall.

Source: DESIGN-2; the author, 2026-12-27.

- Given the flows [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md) and `vm-other-wait-high`
- When the merge is built
- Then VM CPU slow has a third phase for Other Wait, done when Other Wait is above its row, in parallel with phase 2 when Ready, Co-stop or Overlap is not green too
- And the phase keeps the facts and the order of the old flow: Run, Idle and Other Wait first; the ESXi build, checked every time the phase runs at any Run (R-E2-080), as a step that follows it; breadth; the actions. When the CPU batch of R-E2-103 is built, breadth leaves this phase and becomes the check of all four contention counters
- And the snapshot step becomes a hand-off to VM Storage slow, whose step 3.4 already reads snapshots, because a snapshot is read in the storage flow; the old text on what a snapshot does to Other Wait moves into the hand-off line
- And the loop of the old flow is gone: an idle VM reads Other Wait as clear inside step 1.2, and the file's return line is the one VM CPU slow already has
- And the file `vm-other-wait-high` is retired, with a line in [moved_ids.yaml](../tools/moved_ids.yaml) that sends its id to `vm-cpu-slow`. Every link, chart box, click line, `internal_derive` entry, scope entry (`catalog/scope.yaml`), benchmark `knowledge` and `knowledge_main` line, test and the REPOSITORY-MAP use the new place
- And the chart of VM CPU slow gains at most four boxes and is shown to the author as a picture in the pull request
- And the tests of the old flow ([test_other_wait.py](../tools/test_other_wait.py), [test_flow_executor.py](../../harness/test_flow_executor.py)) test the same behaviours in the new place, with no check weaker
- And the merge is kept only when the retrieval check, run before and after on the same method (BM25 only), shows 255 of 291 questions complete or more, a count of needed files found not lower than the before run's (1,000 of 1,044 on 2026-12-27, which prints as 96%; the count is the figure, not the rounded percentage), and no question with its main file missing. Questions whose needed files name the old id are changed to the new id before the second run, and both numbers are reported
- And when the picture is not readable or a number falls, the builder stops, keeps both files and reports to the architect; the author decides

Test scenarios:
- T-E2-090a (anywhere, automated by the rules check): the knowledge files pass the rules check, and no active file uses the old id.
- T-E2-090b (anywhere, automated by `retrieval_check.py`): the numbers above, before and after, in the pull request.
- T-E2-090c (anywhere, manual by QA): QA renders the chart and reads the picture as a person, and reports if it is not readable in one view.
- T-E2-090d (anywhere, manual by QA): QA compares each claim of the old flow, from git history, with the new phase, and finds each one kept, or moved with a link, or named as dropped with its reason.
- T-E2-090e (anywhere, automated): the unit tests of the two files named above pass, with the same number of checks or more.

### R-E2-091 The vCPU question belongs to VM Capacity, and the Run and Used reading is a comparison

Milestone: M4.5.

Why: "someone asks whether the VM needs more vCPUs" is a capacity question. The Run and Used flow answered it, and its host checks (power management, Hyper-Threading) repeat the ESXi CPU slow flow. Three flows link it, so the reading itself stays, as a file that a flow links, not as a flow.

Source: DESIGN-2; the author, 2026-12-27.

- Given the flow `run-vs-used-gap`, in the folder `vsphere/technology/cpu/troubleshooting`
- When the change is built
- Then a decision tree [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md) answers "should this VM get more vCPUs", next to [`oversized-vm-downsizing`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md): Run against Usage first, then contention, then the Guest OS run queue, ending in add or keep, with the reason
- And [`vsphere/object-types/vm/vm-capacity`](../../ai-knowledge/vsphere/object-types/vm/vm-capacity.md), section Sizing, links the new tree, as it links the downsizing tree
- And the interpretation table, the worked example and the misconceptions of the old flow become the file [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../../ai-knowledge/vsphere/technology/cpu/metrics/comparisons/run-vs-used.md), titled "VM CPU Run and Used differ", with no flow chart. The host steps are not copied: it links ESXi CPU slow, step 1.2 on the host speed
- And the file `run-vs-used-gap` is retired, with a line in moved_ids.yaml that sends its id to the comparison file
- And VM CPU slow step 1.1, ESXi CPU slow, Cluster CPU slow, ESXi slow, Cluster slow, the glossary entry of VM CPU Used, the performance README row, the scope entry and the benchmark question L4-043 name the new files. The question's main file is the new tree, and the comparison file is a needed file
- And R-E2-062's line that symptom sub-flows keep their names no longer names `run-vs-used-gap` or `vm-other-wait-high`
- And the change goes in its own pull request, before the Other Wait merge, because both change VM CPU slow. The second pull request merges after the first

Test scenarios:
- T-E2-091a (anywhere, automated by the rules check): the knowledge files pass the rules check, and no active file uses the old id.
- T-E2-091b (anywhere, automated by `retrieval_check.py`): the numbers of R-E2-090, before and after, in the pull request; the question bank change is named.
- T-E2-091c (anywhere, manual by QA): QA compares each claim of the old flow, from git history, with the tree and the comparison file, and finds each one kept, moved with a link, or dropped with its reason.
- T-E2-091d (anywhere, manual by QA): QA reads the tree against the answers of L4-043 and finds the same answer.

### R-E2-092 A metric fact stands once, in its metric file

Milestone: M4.

Why: the Run and Net Run naming stood in VM CPU slow, while the metric files for Run and Net Run lacked it. A flow reads metrics and relies on their definitions, so a fact kept in the flow is missing for every other flow, and two copies drift apart.

Source: DESIGN-2; the author, 2026-12-27.

- Given the flow [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md)
- When the change is built
- Then the name of Run in vSphere and of Net Run in VCF Operations stands in `run.md` and `net-run.md`, and step 1.1 only says to compare Usage with Run and links both files
- And the text of the flow that defines a metric or a concept (the Contention and Latency counts in the Symptom, the thread and core reasoning and the CCD and compute tile sentence of step 2.3) is checked against `contention.md`, `latency.md`, `numa.md` and `hyper-threading.md`: a claim they hold is replaced by a link, and a claim they lack moves there first
- And no claim is dropped: each one is kept, moved with a link, or dropped with its reason in the pull request
- And this change waits for the pull request of R-E2-091, which also edits VM CPU slow

Test scenarios:
- T-E2-092a (anywhere, automated by the rules check): the knowledge files pass the rules check.
- T-E2-092b (anywhere, manual by QA): QA compares each claim removed from VM CPU slow, from git history, with the metric or concept file and finds each one kept, moved with a link, or dropped with its reason.

### R-E2-093 A flow file has Symptom, Flow, Checks and Misconceptions

Milestone: M4.

Why: the model reads the whole file above Metadata, not only Checks. Interpretation restated the Checks lines, and Order rationale mostly served the writer. A second statement of a rule can go stale and the model may follow the stale one. A metric-level misconception belongs to its metric file.

Source: DESIGN-2; the author, 2026-12-27.

- Given the templates for a troubleshooting flow, a performance health check, a health check and a decision tree, and [`writing.md`](../knowledge-rules/writing.md) and [`flows.md`](../knowledge-rules/flows.md)
- When the change is built
- Then a flow has Symptom (or Question), Flow, Checks and Misconceptions, then Metadata (a troubleshooting flow has no Misconceptions: R-E2-102)
- And a step holds what to do and what to compare, with no `Reason:` line (R-E2-101 replaces the rule that put the reason in the step)
- And a decision tree keeps one section named Verdicts, in place of Interpretation, where the section holds the choice that the tree ends in and no line repeats a step. A comparison file (the file that R-E2-091 makes from `run-vs-used-gap`) is not a flow and keeps its interpretation table under its own heading
- And Misconceptions keep the lines about the choice of steps. A line about one metric moves to that metric's file. When that line carries an `up_front` marker, the marker moves with it in the same change, and the old file loses the `up_front` key; a line that stays keeps its marker
- And an Interpretation that holds actions (the list in `vm-memory-slow`) moves its actions into the step that they follow, as lines of that step
- And the tests that use `## Order rationale` as an anchor (`test_vbs_step`, `test_windows_slow`, `test_linux_slow`) use the next section, and `rules_check.py` fails no flow for lacking the removed sections
- And `rules_check.py` fails a performance flow file that still has `## Order rationale`, or a `## Interpretation` that is not one of the exceptions above
- And the change merges before any batch of R-E2-094

Test scenarios:
- T-E2-093a (anywhere, automated): the rules check and the unit tests pass.
- T-E2-093b (anywhere, automated by the rules check): a planted performance flow with `## Order rationale` fails, and a planted decision tree with `## Verdicts` passes.
- T-E2-093c (anywhere, manual by QA): QA reads the templates and the rules and finds no mention of the removed sections.

### R-E2-094 The performance flow files follow the flow sections, in measured batches

Milestone: M4.

Why: removing text changes what the model reads, so each batch is measured on the files it changes. `flow_steps_check.py` uses made-up flows and cannot show this.

Source: DESIGN-2; the author, 2026-12-27.

- Given R-E2-092 and R-E2-093 merged, and the reading plan requirement R-E2-097 built and merged before batch 2. Batch 1 took the count of needed files found from 1,000 to 999 of 1,044. From the fix on, every batch shows at least 1,000
- When the performance flow files are converted, in batches: CPU, memory, storage, network, objects
- Then the files are those of `ai-knowledge/` with `retriever_guide` troubleshooting, health-check or decision-tree and `pillar` performance, listed by [`project/tools/flow_files.py`](../tools/flow_files.py) from the metadata (46 on 2026-12-27, before R-E2-090 and R-E2-091 change the count). Each batch is a named subset of that list, and the last batch leaves no file out
- And each batch has its own pull request, and the pull request lists, per file, each removed line as kept in Checks, moved with a link, or dropped with its reason
- And a file-reading check runs before and after each batch on the same set: for every file of the batch, at least 3 questions that need that file (the answer-set questions that name it, then new ones in [`screen_answer_check.yaml`](../../benchmark/runner/screen_answer_check.yaml) for the rest, with neighbours that must not change), answered by the real model through `screen_answer_check.py`. A question that was right before and wrong after stops the batch, and the answers are read and quoted in the pull request
- And `retrieval_check.py`, BM25 only, run before and after on the same method, shows at least the numbers of the before run, and not below 255 of 291 questions complete, and no question with its main file missing. The count of needed files found, not its rounded percentage, is the figure: it is not lower than the before run's (1,000 of 1,044 on 2026-12-27, which prints as 96%)
- And when a ruling of the author changes a question's needed files, the change is made before the before run and the after run alike, and the pull request names it and prints both counts on the changed list. Question 0353 no longer lists `can-cluster-take-more-vms`, since that tree does not cover capacity after a host failure (the author, 2026-12-27)
- And the size of each converted file in tokens is not higher after than before
- And before the first batch, the isvara export is read for any use of Interpretation, Order rationale or Misconceptions of a flow, and the result stands in the pull request
- And the Misconceptions lines of the files with `up_front` follow R-E2-093

Test scenarios:
- T-E2-094a (anywhere, automated by the rules check): after the last batch, no file of the list has `## Order rationale` or a non-exempt `## Interpretation`; a planted file fails.
- T-E2-094b (anywhere, automated by `retrieval_check.py`): the numbers above, before and after, per batch.
- T-E2-094c (anywhere, manual by QA, real model): QA runs the file-reading check of one batch itself, before and after, and reads each answer that changed.
- T-E2-094d (anywhere, manual by QA): QA samples three files of each batch against git history and finds each removed line accounted for.

### R-E2-095 Benchmark question 0107 states its readings, and the add-vCPUs term map row reads the vCPU tree

Milestone: M4.5.

Why: the question gave Ready and Co-stop "per vCPU at the 20-second peak" over a week, and left open whether that is the highest 20-second reading or an average. It said the guest was busy "at the busiest times", with no number, and a guest console reads at a finer resolution than a chart. The reading plan also drops the third file of a term map row, and the row for adding vCPUs does not name the decision tree that answers it.

Source: DESIGN-2; the author, 2026-12-27.

- Given the question [`L3-031-oversized-vm-ready-and-co-stop`](../../benchmark/questions/L3-031-oversized-vm-ready-and-co-stop.md) (id 0107), the row `add-vcpu` of [`user-terms.yaml`](../../ai-knowledge/catalog/user-terms.yaml) and the reading plan's setting `term_map_files: 2`
- When the change is built
- Then the question's prompt says, for each figure, what it is: Ready and Co-stop are the highest 20-second readings of the last week, Net Run is the average of the last week, and the guest line gives the number of busy CPUs in the busiest 20-second reading, read in the guest. The numbers stay, and the answer key stays A, D
- And the explanation of option F, which compares Ready with Net Run, is reworded so that it compares a peak with an average honestly, or compares two figures of the same kind, and still reaches the same verdict
- And the question names no Other Wait value, and its `knowledge` list names the files the answer needs: the vCPU decision tree, Co-stop and Ready, and VM CPU slow only if QA finds a claim of the answer that only it holds
- And the row `add-vcpu` lists at most two files, because only two are read: the vCPU decision tree [`vm-needs-more-vcpus`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md) first, then the file that the row's note most needs. `rules_check.py` fails a term map row with more files than `term_map_files`
- And the retrieval check, BM25 only, run before and after on the same method, shows at least the numbers of the before run, and not below 255 of 291 questions complete, and no question with its main file missing. The count of needed files found, not its rounded percentage, is the figure: it is not lower than the before run's (1,000 of 1,044 on 2026-12-27, which prints as 96%). The file list of 0107 and of L4-043 is read in both runs
- And the Other Wait content reaches the reading set of 0107 only through the fold of R-E2-090, and the pull request says which file brought it before and after

Test scenarios:
- T-E2-095a (anywhere, automated by the rules check): a term map row with three files fails; the shipped rows pass.
- T-E2-095b (anywhere, automated by `retrieval_check.py`): the numbers above, before and after.
- T-E2-095c (anywhere, manual by QA): QA reads the prompt of 0107 and finds each figure named as a peak or an average, and the guest line as a number of CPUs in a 20-second reading.
- T-E2-095d (anywhere, manual by QA, real model): QA runs question 0107 before and after through the answer runner on the same model and finds the same answer, A and D.

### R-E2-097 A flow that is not read whole gives its matching steps, not all of Checks

Milestone: M4.

Why: the reading plan reads the flow the question is about whole. For a flow it reached only through a link from another file it gives the best sections within 400 tokens (`plan_section_tokens`), and always at least one whole section. The clean-up of the flow sections removed Order rationale and Interpretation, so the best section is often all of Checks. On the first batch of that clean-up, ESXi Memory slow went from 259 to 1,307 tokens in a reading set, and one needed file fell out of the 32,000-token budget: 998 of 1,044 needed files found, against 999 before. Checks holds many steps, and a question matches only some of them. The first build cut every flow of a tier but `flow`, and QA found that the plan puts the flow a question is about into the tiers claims and search_rest for some questions (VM Memory Latency causes, actions that end the memory wait, a slow host in the Soft state). The cut then took it from 9 or 10 steps to 3, and 78 of 78 answers on the real model fell to 70 of 78. The retrieval check cannot see this: it counts a file as found when three of its steps arrive.

Source: DESIGN-2; the builder's measurement on batch 1 of R-E2-094 (agent-e2 pull request 733); QA's report on pull request 738.

- Given a flow file that the reading plan gives by sections, and that the plan reached only through a link from another file it read (the tier mechanism, and the tier more for a file that no search of the question's own words found): cap `plan_section_tokens`, 400 tokens
- And a flow that the question's own words found is given as on main before this requirement, with its Checks section never cut to matching steps. The question's own words found it when any tier that holds it is a search of those words: flow, named, search, claims, search_rest, and the second hits of the claim searches that the tier more holds. A flow in several tiers counts as found by the question when one of them is such a search
- When the best section is Checks and it is longer than `plan_section_tokens`
- Then the reading plan gives the first line of Checks, and the steps of Checks that match the question best, in file order, within the cap
- And a kept step keeps its phase heading and its whole text, with the number of its parent step when it is a follow-up (2.2.1 keeps the line of 2.2)
- And the steps are read by [flow_executor.py](../../harness/flow_executor.py) (`steps_of`, `phases_of`), so the dotted form and the numbered form both work; a flow it cannot split is given as before
- And at least one step is always kept, as at least one section is today
- And the line below a phase heading, such as "Do this phase only when...", stays with the kept steps of its phase, and a parent's line is printed once, however many of its follow-ups are kept
- And a section other than Checks, a flow read whole, and a Checks section within the cap are unchanged
- And the same question gives the same steps every time
- And the glossary, when it is not read whole, gives only the entries whose term, or a name in Also called, stands in the question as a whole word, each under its area heading, within the cap; with no such entry it is left out. Its one section holds every entry (6,651 tokens), which put it into the reading sets of 45 of 291 questions, none of which needs it, and pushed VM CPU slow out of question 0059
- And the count of tokens of a reading set that holds ESXi Memory slow as a non-main flow is back near its size before R-E2-093: at most 400 tokens for Checks, plus the heading lines

Test scenarios:
- T-E2-097a (anywhere, automated by [test_harness.py](../../harness/test_harness.py) or a new test file): a planted flow with 20 steps and a question that matches two of them gives those two with their phase headings, within the cap; a short Checks section is unchanged; a flow read whole is unchanged, a flow found by the question's words in claims, search_rest or a second hit of a claim search keeps its Checks section whole, the "Do this phase only when..." line stays with its phase, and two follow-ups kept without their parent print the parent's line once.
- T-E2-097f (anywhere, automated by [test_harness.py](../../harness/test_harness.py)): a planted glossary and a question give the entries named by term or by Also called, within the cap, and nothing when no entry is named.
- T-E2-097b (anywhere, automated by `retrieval_check.py`, BM25 only): run on main before and after, on the same method. Before: main, with batch 1, gives 999 of 1,044 needed files. After: at least 1,000 of 1,044, the count before batch 1, so the floor does not accept that loss; at least 255 of 291 questions complete; and no main file missing. The builder reports the tier in which the file lost on batch 1 sat.
- T-E2-097c (anywhere, automated): the tokens of Checks given for ESXi Memory slow as a non-main flow, before and after.
- T-E2-097d (anywhere, manual by QA): QA reads the output for three questions and finds the right steps with their phase headings.
- T-E2-097e (anywhere, automated, with the gateway key, by [screen_answer_check.py](../../benchmark/runner/screen_answer_check.py) or the memory question set): the 26 memory questions MEM01 to MEM26 on the shipped model, 3 runs each, on main and with the change, run at the same time. With the change the passes are not fewer than on main (78 of 78 on 2026-12-27). Any question that fails is run 8 times each way. Spending limit US$2.

### R-E2-096 Code runs a flow phase by phase, and the model decides what code cannot

Milestone: after release 1.0 (parked by the author, 2026-12-27: "park. Remind me as outstanding item"). The executor is not built into the shipped answer path and nothing says it is coming. Finding that parked it: the steps come out right (208 of 208 with it, 206 of 208 without), but the final answer loses detail (0.86 to 0.89 with it, 0.93 without, on 16 new questions). Three wordings of the answer step did not close the gap. Untested idea: write today's answer first, then check it against the decided steps (about US$5, a requirement change). Revisit if a smaller local model is chosen. When it returns, the Ask screen reads the job every 4 seconds and the job report also lists the phases already finished (the author, 2026-12-27: "How about A but every 4 seconds?"). The text below is the specification as it stood when it was parked.

Why: the instruction to go through the steps asks the model to do it and checks its work. It becomes certain only when code runs the steps (Q-E2-166). A model that reads a long flow whole can skip a step, and a small local model more often. The author asked for it on 2026-12-27. It is generic code: it reads any flow in the dotted form from its text, so it waits for no flow clean-up and no `steps` data. 8 of the 24 dotted flows have `steps` data on 2026-12-27, and VM CPU slow has none. Each phase is a model call, so the executor costs time, and the requirement measures it. The author accepts up to 5 minutes for a correct answer, and asks that the reader sees Agent E2 working, not stopped.

Source: DESIGN-2; Q-E2-166; the author, 2026-12-27: "build it. It's a generic code that does not need to wait until every flow is defined right?" and "5 minute total to have correct answer is fine as waiting for human expert can easily be >10 minutes."

- Given a question for which the plan chose a troubleshooting flow in the dotted form
- When Agent E2 answers
- Then code goes through the phases of the flow in order, reading them from the text of the flow with [flow_executor.py](../../harness/flow_executor.py) (`phases_of`, `steps_of`). A flow with no `steps` data runs the same way, and the model decides every step
- And a step that has a `steps` entry with a catalog row, and whose value the case holds, is decided by code with the harness calculators and no model call. The `steps` data only adds steps that code decides
- And a phase that starts with a condition ("Do this phase only when...") is skipped, with every step in it left out, when the condition does not hold. Code decides the condition when code decided every step the condition reads. Otherwise the model decides it in the call that holds the step the condition reads, or, when no call holds it, in the last call that ran, which then ends with the question whether the condition holds. Each call carries the condition line of its own phase. A phase with no condition always runs
- And the steps of one phase go to the model in one call, with the results of the code steps of that phase as facts. A follow-up step (2.2.1) whose parent the model decides goes in the same call, and the model judges only that step's own condition. Code leaves the follow-up out when its parent is left out or does not hold. A follow-up whose parent code decides is added only when the parent holds
- And a hand-off in a step ("open the flow → X") is written in the trace and named in the answer as the next flow. The executor does not open it, so one answer never runs two flows
- And a step whose value the case lacks is decided by neither. In a conversation the agent asks once, and only when the user gave some readings and one missing reading decides a branch. Otherwise it answers with both branches: "My datastore is slow. What do I check?" gets the full answer, not a question. In a single answer the model states both branches for that step. Later phases still run, unless their condition depends on that step. A condition that depends on it is stated as unknown, with both branches
- And a reading the user gave is never lost: code takes every value of the case, in the user's words and units, and a value that the case holds is not asked for again
- And a catalog row that compares a series, such as a score change row (change-vm-performance), is never compared with one value by code: that step is for the model
- And the model's last call writes the answer from the trace of the decided steps. The trace names each step, who decided it (code or model), the value and the result, and it is kept with the answer
- And the number of model calls for a flow is the number of phases that run and hold a model step, plus one for the answer. It is never one call for each step
- And an answer uses the executor only when the request holds `"flow_executor": true` and `flow_executor` in `service_config.yaml` is not `false`. Any other request, and the setting at `false`, leave the instruction of R-E2-085 in force. The two are never used on one answer. The answer shows no step work to the reader, and a multiple choice question does not change
- And while the executor runs, the job report of R-E2-007 has the stage `steps` and a `phase` with its `number` and `of` (the flow's own number of the phase and its count of phases, so the total is known while phase 1 runs, and a skipped phase is passed over) and its `name`, taken from the heading of the phase, and `updated_at` changes at each phase and at least every 10 seconds, so the reader never sees a pause with no sign
- And at least 9 of 10 answers with the executor take at most 5 minutes in total, and every answer stays within the job limit of 10 minutes (R-E2-008), as T-E2-096e measures. The caller asks for the executor with `"flow_executor": true` in the body of `POST /v1/answer`, because only a caller that shows progress and waits for a job can take a 5-minute answer. The Ask screen of isvara.io sends it (R-ASK-014 in isvara's ask.md). The tool `ask_isvara` sends nothing until its handle and `get_answer` are built in M7 (R-MCP-007), because it gives up at 280 seconds today. PCM sends nothing until it moves to jobs with R-E2-020 in M8, because it asks in one request that gives up at 180 seconds and the public demo stops at 60 seconds
- And the code does not edit a flow, a catalog row or generated code, and weakens no test

Test scenarios:
- T-E2-096a (anywhere, automated by [test_flow_executor.py](../../harness/test_flow_executor.py)): with a fake model, a flow of three phases with no `steps` data runs in order, a skipped phase leaves out its steps, the condition of phase 3 that reads a step of phase 1 is decided in phase 1's call when phase 2 is skipped (VM CPU slow), and in no model call when code decided every step it reads, a code step makes no model call, the steps of one phase go in one call, a follow-up of a model-decided parent goes in the parent's call, and a follow-up of a code-decided parent is skipped when the parent does not hold.
- T-E2-096b (anywhere, automated): a missing value gives one question in a conversation and the two branches in a single answer, a later phase still runs, a condition on the missing step is stated as unknown, and a hand-off is traced and not opened, a reading the user gave (KAVG 3 ms, DAVG 2 ms) is not asked for again, a question with no readings gets both branches, and a series row is left to the model.
- T-E2-096c (anywhere, automated): a request with `"flow_executor": true` uses the executor; a request without the field, one with `false`, and a request with `true` while the setting is `false` give the messages of R-E2-085; the two never run together.
- T-E2-096d (anywhere, automated by [flow_steps_check.py](../../benchmark/runner/flow_steps_check.py), with the gateway key): the made-up flows are rebuilt with three or more phases, a condition on two of them, a hand-off, and `steps` data on some steps and none on the others. The check gets a spending limit option and stops at it. The runs with the executor on and with R-E2-085 alone are compared, and the right answers are not fewer. Spending limit US$1.
- T-E2-096e (anywhere, automated, with the gateway key): a set of at least 12 questions that read a flow, in a file of the benchmark folder: at least 4 for VM CPU slow, at least 4 for flows with `steps` data, and at least 4 with values that code can compare to a catalog row. Three runs each, executor on and off, on the shipped model. The report holds the median time of an answer, the median number of model calls, and the credit. A question that scores lower with the executor is run ten times each way before it counts. The executor stays on only when the credit is not lower and at least 9 of 10 answers with it on take at most 300 seconds (5 minutes) in total, and none passes 600 seconds. The report holds the median, the 90th percentile and the slowest. When the time is above the limit, the builder stops and reports the numbers to the architect, and the author decides. Spending limit US$5.
- T-E2-096g (anywhere, automated by [test_flow_executor.py](../../harness/test_flow_executor.py)): with a fake model that sleeps 25 seconds in each call, a job of three phases that all run is polled every 2 seconds; the stage is `steps` and `phase` names each phase in order with its number and the total (1 of 3, 2 of 3, 3 of 3), `phase` is absent in every other stage; in a second flow phase 2 is skipped, and the reader sees 1 of 3 then 3 of 3; in a third flow the last phase is skipped, and the reader sees 1 of 3 then 2 of 3 with the total unchanged; and `updated_at` is never older than 10 seconds. The caller's screen is isvara's R-ASK-014.
- T-E2-096f (anywhere, manual by QA): QA reads the trace of three answers and finds each step with who decided it and its value, and finds no typed number.

Spending: the two runs together stay below US$6, under the US$10 that needs the author's go.


### R-E2-100 A flow chart names a thing once, and its link boxes are not steps

Milestone: M4.

Why: the VM health check drew an arrow labelled "performance" from step 2 to a box "VM: performance health check", so the word stood twice. The box sat beside steps 3 to 5 and read as a sixth step.

Source: DESIGN-2; the author, 2026-12-27: "Does it make sense? You duplicate performance 2x" and "fix it. Also review all other object types".

- Given the five-step health check chart of an object (VM, ESXi host, cluster)
- When its Mermaid chart is read
- Then no arrow carries a label, and every arrow is solid (R-E2-067)
- And a box that opens another flow is in the class `detail` (dashed border, grey fill), starts with "Details:" or, for a hand-over to another object, "Next object:", and has no arrow out
- And the five steps are the only boxes in the sequence
- And the performance health charts of the other seven objects keep the condition on the arrow that opens the slow flow: the label is a condition there, and the box has another name
- And the same two rules hold for the chart of every flow file that [`project/tools/flow_files.py`](../tools/flow_files.py) lists (the performance flows: troubleshooting, health check and decision tree; 46 on 2026-12-27), as the author asked to review all other object types ("fix it. Also review all other object types") and QA found the pattern in VM CPU slow
  - a box that opens another flow is in the class `detail`, starts with "Details:" or "Next object:", has no arrow out and carries no step number, so it never reads as a step of this flow
  - a numbered step whose text always opens another flow (such as "3.1 CPU slow" in cluster and ESXi host, "2.1 CPU slow" in resource pool and "4.1 CPU slow" in VM slow) stays a step box with its number, and its text says what to do, not the flow's name alone. The flow it opens is drawn as a separate link box ("Details: ..."), reached by one arrow from the step with the label "always". The label "always" may repeat on arrows of different steps, since each leaves a different step; two arrows out of one step never share a label. The arrow check accepts this pair and no other: an unlabelled arrow, or an invisible link, from a step to a link box fails
  - two arrows that leave one step never carry the same label: each names its own outcome
  - an arrow label never equals the text of a box of the same chart
  - a hit the check cannot settle (a label that repeats on purpose) goes to the architect with the chart; the builder decides nothing
- And the charts are fixed in the batches of R-E2-094 (CPU, memory, storage, network, objects), each with the retrieval check before and after on the same method, at least the numbers of the before run, and each changed chart rendered and read by QA (the box labels listed, as the QA rule for diagrams asks)

Test scenarios:
- T-E2-100a (anywhere, automated, written in project/tools/test_health_chart.py and run by the rules check): the check fails a label, a dotted arrow, an arrow out of a link box, a link box outside the class and one without the prefix.
- T-E2-100b (anywhere, manual by QA): QA opens the three charts on GitHub and finds each link box apart from the steps.
- T-E2-100c (anywhere, automated, in project/tools/test_health_chart.py and run by the rules check): over every flow file listed by `flow_files.py`, the check fails a link box outside the class `detail`, one without the prefix, one with an arrow out or a step number, two arrows of one step with the same label, and an arrow label equal to a box text. It fails on main for the VM CPU slow chart before the fix.
- T-E2-100d (anywhere, manual by QA): for each batch, QA opens every changed chart rendered, lists its box labels and finds no repeated label and every link box apart from the steps.

### R-E2-101 A flow says what to do; theory lives in the knowledge files

Milestone: M4.

Why: the flow is read by Agent E2 to run the steps. A Reason line or an example inside a step is theory, and theory belongs in the knowledge file the step links: a second statement can go stale, and the flow grows. An instruction such as "Find why", or an order to change a host setting, has no meaning for a model that only reads and writes: it guesses, or it writes as if it had acted.

Source: DESIGN-2; the author, 2026-12-27: "Why do we need an explanation in a flow? Shouldn't the flow document be about "do this", and not explaining the theory or knowledge? The document is for Agent E2, not human. Explanation also belongs in the knowledge, not tasks." and "No need. Build it. This is a simple fix."

- Given the performance flow files listed by [`project/tools/flow_files.py`](../tools/flow_files.py)
- When the change is built
- Then no flow holds a theory line, as defined below (`Reason:`, `Example:` and the forms listed there)
- And each removed line is kept in the knowledge file the step links (the metric or concept file) when that file does not say it, moved with the line's link, or dropped with its reason, as in R-E2-092; the pull request lists each
- And the conditions, comparisons, actions and links of every step stay as they are
- And the lines that say a thing is not a step here, such as the Latency Sensitivity line of VM CPU slow, become one line of Misconceptions each: what is not a step and the flow that checks it, with no theory and no `Reason:`. No new section holds them (the author, 2026-12-27: one section, not two; then "Plan --> Build --> QA --> Merge. No need my approval for simple items like this."). A batch moves each such line
- And a theory line is any line of a flow that starts, after its list marker, with `Reason`, `Reasons`, `Reason to`, `Example`, `Examples`, `For example`, `Why` or `Because`, in any letter case, with a colon or a space after. The check reads every section of a performance flow except Misconceptions and the chart, so a heading such as `## Example: busy host` and an Interpretation section are read too; the flows that have no `## Checks` heading (`is-overcommit-affecting-vm`, with `## Step a` to `## Step d`) are read the same way
- And a performance flow with none of `## Checks`, `## Step` headings or `## Verdicts` fails, so renaming `## Checks` hides no flow
- And an id of the pending list that matches no flow file fails the check, so a typo is reported
- And the changes are made in the batches of R-E2-094 (CPU, memory, storage, network, objects), each with the retrieval check before and after on the same method, at least the numbers of the before run, and the file-reading check that R-E2-094 already asks for; the author waived any further test of the rule (2026-12-27: "No need. Build it.")
- And `rules_check.py` fails a performance flow with a `Reason:` or `Example:` line in Checks, except the flows of a pending list that each batch shortens
- And each instruction of a troubleshooting flow is one that the model can carry out. The model reads the text it is given and writes an answer. It opens no vCenter, runs no command, changes nothing, and has no web search in the service. So a line of a step is one of five kinds, in this order within one reading. A step with several readings finishes one before it starts the next:
  - collect: a person must run or look up something first. The line names the person and the command or the screen
  - read: it names the value to read and what the value is compared with, and each result says what it means (a possible cause, ruled out, or the next step). Every cause is listed in the step or in the file it links. Where no source gives a limit, the line says so
  - route: it opens another flow or step
  - advise: a person makes the change. The line starts with "Advise the VMware admin to", or names the other person who acts.
  - limit: what the answer must not say, such as "Do not recommend"
- And background, which tells the model nothing to do, stands in the knowledge file the step links
- And every troubleshooting flow follows the five kinds in full, with `vm-slow` as the model: the slow flow of every object type, Windows and Linux included, the 14 technology flows, `guest-os-cpu-queue-high` and `guest-os-memory-pressure`
- And a value that the question and the caller do not give is no finding: the answer names the value and where a person reads it
- And a step that searches the Broadcom or the Microsoft knowledge base says what to do with no search result: name the search terms for a person, and name no bug from memory
- And the same holds for every health check and decision tree, with two differences. A health check ends in healthy or in its findings. Each of its settings steps says when the setting is a finding, and advises a named person what to change. A reading that meets no condition of its step is no finding, and the first lines of the Checks section say this once. A decision tree ends in a decision, and a verdict that needs a change is advice to a named person
- And an answer calls an object healthy for performance only when every value of phase 1 is given, and there is no problem and no finding
- And a value that is not given never makes an object healthy, and never decides a tree: the answer names the value, where a person reads it, and what it would decide
- And `rules_check.py` fails a troubleshooting flow, a health check or a decision tree whose steps or verdicts hold a vague instruction (`vague_instructions` in [rules_check_values.yaml](../tools/rules_check_values.yaml), such as "find why", "look for", "suspect") or an order to change something (`change_verbs` in the same file). The name of a step, such as "8. Balance (ClusterComputeResource).", is no order

Test scenarios:
- T-E2-101a (anywhere, automated by the rules check, with a unit test in project/tools): a planted flow with a `Reason:` line fails, and so does one with `Reason to start here:`, `Examples:`, `For example:`, `Why:`, `Because`, an `## Example:` heading, or a line in a `## Step a` section; a flow with none passes; a flow with no Checks, Step or Verdicts heading fails; a pending id with no file fails. Flows not yet converted are named in a pending list, as `flow_sections_pending` does, and the list loses the flows of each batch; a flow outside the list with such a line fails.
- T-E2-101b (anywhere, automated by `retrieval_check.py`, BM25 only): before and after each batch, at least 255 of 291 questions complete, a count of needed files found not lower than before, and no question with its main file missing.
- T-E2-101c (anywhere, manual by QA): QA reads each changed flow, finds each removed line in the pull request's list with its place or reason, and finds no step that lost a condition or an action.
- T-E2-101d (anywhere, automated by the rules check, with a unit test in project/tools): a planted troubleshooting flow with "Find why.", "look for a limit", "suspect a limit", "Check these causes:", "Action: raise the limit", "Remove the load." or "If it is not 0, set it to 0." fails; one that reads a value, compares it and advises a named person passes. The same lines give the same results in a planted health check and a planted decision tree, and in the verdicts of the tree. A step with the name "Balance" passes, and an order after that name fails. A file of another kind is not read.
- T-E2-101e (anywhere, manual by QA): QA reads each changed step. For each instruction it names who acts, what is read and what each result means, and finds no fact that the linked knowledge file does not hold.

### R-E2-102 A troubleshooting flow has no Misconceptions section

Milestone: M4.

Why: a troubleshooting flow is read to run its steps. A wrong belief with its correction is knowledge: it belongs in the file that owns the fact, where a question that carries the belief finds it, and where the `up_front` marker is read. Two of the lines were pointers to other flows. The model does not browse flows, and a pointer can send it to look for a check that is not missing.

Source: DESIGN-2; the author, 2026-12-28: "Why does a troubleshooting flow need a section called misconception? A troubleshooting flow is an instructions for an LLM to follow step by step. While misconception is for knowledge." and "My question was, why does troubleshooting flow needs "wrong belief" and "misconceptions". The LLM just need to follow the steps." and, after the plan: "I approved."

- Given the 27 files of `ai-knowledge/` with `retriever_guide` troubleshooting
- When the change is built
- Then none has a `## Misconceptions` section, and the template [`troubleshooting.md`](../templates/troubleshooting.md) has none
- And each wrong belief that the flows held is a line of `## Misconceptions` in a knowledge file that owns the fact (a metric, concept or object file), with its links rewritten; a belief that the file already held is not repeated
- And an `up_front` marker of a flow moves with its line in the same change, and the flow loses the key
- And the two lines that only said a check is not in this flow are dropped, since the flow of the object checks it once for every technology; a line whose substance its file already states, or that the flow's own step states, is dropped with its reason in the pull request
- And the health check and the decision tree keep their section, since a line of it corrects a reading of a verdict or a score, which a question can carry
- And `rules_check.py` fails a troubleshooting flow that has `## Misconceptions`

Test scenarios:
- T-E2-102a (anywhere, automated by the rules check, with a unit test in project/tools): a planted troubleshooting flow with `## Misconceptions` fails; the same section in a decision tree passes.
- T-E2-102b (anywhere, automated by `retrieval_check.py`, BM25 only): before and after, at least 255 of 291 questions complete, a count of needed files found not lower than before, and no question with its main file missing.
- T-E2-102c (anywhere, manual by QA): QA finds each of the 69 removed lines in the pull request's list: 58 moved, 7 already in the file, 4 dropped with the reason.

### R-E2-103 The flow of a child object asks once whether the object is alone

Milestone: M4.5.

Why: when the siblings of an object show the same problem, the cause is most likely in something they share, and the search inside one object wastes time. The check is a standard step of troubleshooting and holds for every child object and every counter. In VM CPU slow it stands under Other Wait only, so a high Ready, Co-stop or Overlap is never compared with the other VMs. ESXi Storage slow has the same gap: it compares one of its latency counters with the other hosts. The problem of an object does not depend on its siblings, so the check is a branch of the troubleshooting that follows a confirmed problem, and the phase that measures the problem does not hold it. Whether siblings share a problem is a matter of degree, so the step reads a spread and weighs it against the background, with no single threshold.

Source: DESIGN-2; the author's review of VM CPU slow; the breadth and depth rule of R-E2-058.

Terms: a parent is an object that the [Level 1 file](../../ai-knowledge/sp5-framework/performance/performance-level-1.md) calls a parent, with an engine or with rules, or a group. A sibling is another child of the same parent, of the same object type.

| Child | Parents |
|---|---|
| VM | ESXi host, resource pool, datastore, port group |
| ESXi host | Cluster |
| Resource pool | ESXi host, cluster |
| Port group | Distributed switch |
| Guest OS | Business application, VM folder |
| Datastore | Datastore cluster, which has no flow |

- Given a troubleshooting flow about one object of that table
- When the flow is written or changed
- Then it has one step named "Am I alone?", with the object type, after the problem is confirmed and before the cause
- And a counter belongs to the check when it measures a problem that siblings can share: a wait, a latency, a drop, an error, a balloon, or the speed of a host. These readings do not belong to it:
  - consumption, such as VM CPU Run or the time of each guest vCPU, because it shows the demand of this object. A parent changes the contention of its children and never their consumption, so a consumption reading is not compared with siblings to find a parent cause
  - the size or the placement of this object, such as remote memory
  - a reading that already opens the parent's flow, such as a VM CPU Usage below VM CPU Run. That reading is a speed effect of the host, so it leads to the check like a counter, and the host's flow stays open whatever the check finds
- And the check is the only step of a phase of its own, "Am I alone?", between the problem and the cause, in every Level 3 flow and in the two Guest OS flows that start from a counter (Guest OS CPU queue high and Guest OS memory pressure). The cause phase follows it and runs by its result:
  - every step of the problem phase that finds a contention or speed effect that a parent can cause leads to that phase with an arrow. A consumption, size or placement finding has no such arrow and keeps its own hand-off, such as the arrow of a full vCPU to the tree on more vCPUs
  - the condition of the phase names each step that leads in, and the condition of each phase that the check opens names the check
  - a Level 2 flow keeps the check as the first step of its Scope section (R-E2-105). That section still runs in every case, and the check chooses only the hand-off
  - Windows slow and Linux slow start from a complaint, not from a counter: the check is a follow-up of the step that measures the complaint, and they stay on the list `sibling_follow_up` for good
- And the check runs when a step of the problem phase finds a contention or speed effect, such as a counter that is not green, and in Windows slow and Linux slow when the slow period is known. It reads each counter that is not green on the siblings, over the same period
- And the step serves every counter of the check. No flow keeps a sibling check for one counter, or a second one in a later phase
- And the step leaves out an idle sibling, because it proves nothing. A sibling is idle when its counter is green and its consumption is low. Low consumption alone does not show it: a blocked sibling consumes little too
- And a sibling whose counter is not green counts, unless a knowledge file says that its value is a known fault of the counter
- And the check reads the siblings as a spread, in five moves:
  - take the same counter, with the same row and the same period, for every sibling that counts
  - place each sibling and this object on the levels of the row: green, first level, second level or worse
  - decide whether the affected siblings are a group, by the test below
  - look for what the affected siblings share and the others do not: first a parent, then a setting that a step of the cause phase reads (limit, shares, size, affinity, policy, version), then the time of the start
  - give one reading of the list below
- And the window is the last 2 hours up to now, or the last 2 hours of a finished slow period, at the 5-minute points of the row. A sibling is affected at a point when its counter is above the first level of the row. The siblings that take turns count: 12 different VMs, one above the first level at each point of an hour, are 12 affected siblings, and the parent is their cause. No background rate, baseline or control group is read: many siblings with a high counter is never normal
- And the step and the file name the counter and the object in every sentence, such as VM CPU Ready of the VMs of one ESXi host, never "high" alone
- And the siblings are weighed on three things together, with no cut value and no fixed count or share:
  - persistence: at how many points of the window at least one other sibling is affected
  - spread: how many different siblings were affected, and what share of that parent's siblings
  - depth: how far above the first level, the second level or worse counting more
- And the model places the case among the worked cases of the file and gives the reading of the nearest. The worked cases are the calibration, in place of a threshold: a flow or a rule that states a number for "a group" is wrong. A case that fits none is weak
- And a counter with no row uses the test that the flow already has for it, such as receive drops above 0. The step gives no count and no percentage: the parent's flow measures how many are affected
- And a small set gives a weak reading when it is not the whole set: the worked cases give 3 of 5 as a weak group and 4 of 5 for the whole window as strong
- And the step gives one of six readings, and no reading ends the search in the parent or in the object alone:
  - alone: no sibling above the first level, or no group by the test. No hand-off. The own cause runs
  - weak group: persistence, spread or depth is thin, or the set is small, and the siblings share a parent. The parent's flow opens, and the own cause runs too. Siblings with a shared setting and no shared parent are the group with a shared setting
  - outlier in a group: a group, and this object is clearly worse, at a higher level or far above the median of the group. The parent's flow opens, and the own cause runs too, because two causes can be true
  - group with a shared parent: the parent's flow opens. The own cause runs when that flow finds no cause, or one that does not explain the level of this object
  - group with a shared setting and no shared parent: no hand-off. The own cause runs, and the cause step that reads the setting reads it on the affected siblings too
  - most siblings: the affected siblings are persistent and cover most of the siblings of the parent. The parent's flow opens. The own cause runs only when that flow finds no cause
- And when the object is alone, the step does not say that the parent is healthy, because a limit, a share or a placement rule of the parent can hit one child
- And when the object has more than one parent of the technology, the step reads the siblings of each parent apart. Affected siblings on one ESXi host and in many pools point to the host. Affected siblings in one pool and on many hosts point to the pool
- And a datastore asks too. Its siblings are the other datastores of the same ESXi host, because a datastore cluster has no flow. The step follows the relationship `ds-esxi` of the Level 1 file
- And the check is asked once in a case. When the parent's flow opened this flow, the step uses that result and does not open the parent's flow again. The step says so in one line
- And the flow of the parent reads each counter that sends a reader there. A parent's flow that does not read it gains the reading in the same batch. When the parent has no part in a counter, the step does not open its flow for that counter
- And the step gives no cause for a counter unless a knowledge file or a vendor document supports it, and it links that file (R-E2-101)
- And the reading is written once, for every flow, in the file [am-i-alone.md](../../ai-knowledge/sp5-framework/performance/am-i-alone.md) ([`sp5-framework/performance/am-i-alone`](../../ai-knowledge/sp5-framework/performance/am-i-alone.md)). It holds the first moves of the reading (same counter, row and period; idle and blocked siblings; the levels of the row; several parents), the window, the three weights (persistence, spread, depth), the worked cases, the six readings with what each opens, the loop line, and "alone does not clear the parent". It holds no counter, object, flow id or setting of one flow. It is the model's form of this requirement and says the same: a change to the test or the readings changes both in one pull request, and QA compares them. It is at most 2,400 characters before its Metadata, because every flow that is read with its check carries it
- And the step "Am I alone?" of a flow holds only what differs in its object, and links that file by its id:
  - the counters of the problem phase that lead to it, and the siblings to read: the other objects of which parent, and in which order
  - the hand-offs: each parent's flow with the reading that opens it, and each hand-off that skips a parent's flow, such as Overlap and Other Wait, which the cluster has no part in
  - the settings that its cause steps read, so a group with a shared setting reads that setting on the affected siblings
  - where the own cause goes: phase 3, or phase 4 for a counter with its own phase
  - it states none of the window, the weights, the worked cases or the six readings with their conditions. A flow that restates them can go stale beside the file
- And the reading plan reads the file whenever it gives the text of a step "Am I alone?" of a flow (R-E2-097 gives a flow whole or by matching steps, and the step counts in both):
  - the file follows the block of the first flow whose step is in the reading set, whole, never cut by `plan_section_tokens`, and once however many flows it follows
  - it counts against the context budget, which has no slack: `retrieval_check.py` shows a reading set at 31,800 to 33,000 of 33,000 tokens for the CPU questions
  - it is never reached by search, claims, search_rest, the related tier or the best flow search: its words (group, siblings, share, setting) match many questions that have no flow, and it would take a place of the top hits. It enters a reading set only as the companion of a step
  - a flow whose step is not in the reading set does not bring it, so a question about a metric alone pays nothing
  - [harness/AGENT.md](../../harness/AGENT.md), section 4.2, states it with the plan
- And the budget holds on the build of each batch: a batch passes only with the floor of T-E2-103b. A batch that falls below it shortens its step text (never a fact of a cause step or a hand-off) and changes no floor. The measure of the first prototype, with the four CPU flows built this way and the file at 2,200 characters, is in [sibling-check-place-proposal.md](../sibling-check-place-proposal.md), Question 5
- And in the `steps` data the entry has a kind of its own, `siblings`, with the counters, the siblings and the hand-offs. The first batch adds the kind to [flow_steps.py](../tools/flow_steps.py)
- And these flows have no step of their own:
  - the flow of an object with no parent, such as a cluster or a distributed switch
  - the flow of a group, such as a VM folder
  - a Level 2 flow that reads its counters through its technology flows, because each of those asks (R-E2-061)
  - a health check and a decision tree, because they start with no problem
- And a flow written later for a new child object, such as a Kubernetes pod or a Kubernetes node, has the step from its first version
- And the template [`troubleshooting.md`](../templates/troubleshooting.md) shows the step, and [flow-standard.md](../knowledge-rules/flow-standard.md) states the rule
- And the flows move to the own phase in batches, the CPU flows first (VM CPU slow, ESXi CPU slow, Resource pool CPU slow, Guest OS CPU queue high), then storage, network, Guest OS memory pressure and memory last. The objects (datastore slow, port group slow, VM starved in a DRS cluster) and Windows slow and Linux slow change step text only: they have no entry to remove from the list, so QA reads them by hand. Each batch has the retrieval check before and after. [sibling-check-place-proposal.md](../sibling-check-place-proposal.md) holds the reasons
- And `rules_check.py` fails a troubleshooting flow without the step, except the exempt flows and the flows of a pending list that each batch shortens. It fails a flow that is not on the list `sibling_text_pending` and whose step links no [`sp5-framework/performance/am-i-alone`](../../ai-knowledge/sp5-framework/performance/am-i-alone.md) or holds a phrase of `sibling_reading_phrases` (background, more than half, share alone, small set, concentration, one window), a listed flow whose step already links the file, and a file that lacks its two sections or the name of one of the six readings, or that is over 2,700 characters. The list holds the 17 flows that have the step today and each batch removes its flows. It also fails a flow whose check is not in a phase of its own, except a Level 2 flow, Windows slow, Linux slow and the flows of the list `sibling_follow_up`, which each batch shortens

What it changes in earlier requirements:
- R-E2-056 lists the kinds of a step. The kind `siblings` is added.
- R-E2-058 keeps a flow to one instance. The check is its one exception.
- R-E2-059 puts the flows of other objects first in the cause phase of a Level 2 flow. The check stands there, so the order holds.
- R-E2-060 and R-E2-081 keep the steps of one phase independent. They hold: no other step of the same phase waits for the check. It is the only step of its phase, the first step of a phase that runs in every case, or a follow-up until its flow has moved.
- R-E2-063 kept the steps and the order of the four CPU flows. The check is added to them.
- R-E2-079 sends Ready, Co-stop and Overlap from step 1.2 to phase 2, and Other Wait to phase 3. The check now stands between them.
- R-E2-080 and R-E2-090 place the look at the other VMs in the Other Wait phase. It moves up to the check. All else in the two stays, with the text of steps 3.1 and 3.1.1. The condition of step 3.1.1 is the one R-E2-080 now gives: the build is checked at any Run.
- [test_other_wait.py](../tools/test_other_wait.py) asserts the arrows of R-E2-079 and the step numbers of R-E2-090. The first batch writes new assertions for the path through the check. Each fault that the test catches today still fails.
- R-E2-066 and R-E2-091 do not conflict: VM slow asks through its four technology flows, and the tree on more vCPUs is a decision tree.

Test scenarios:
- T-E2-103a (anywhere, automated by the rules check, with a unit test in project/tools): a planted child flow without the step fails. So does one with two such steps, one whose step stands in none of the three places, one whose step opens no parent's flow, and a Level 3 flow whose check is a follow-up while it is not on the list `sibling_follow_up`. An exempt flow passes. A pending id, or an id of the follow-up list, that matches no flow fails, and so does an id of the follow-up list whose flow has the check in its own phase.
- T-E2-103b (anywhere, automated by `retrieval_check.py`, BM25 only): before and after each batch, at least 255 of 291 questions complete, a count of needed files found not lower than before, and no question with its main file missing.
- T-E2-103c (anywhere, manual by QA): for each changed flow, QA follows these cases and writes the step that each one reaches: siblings affected in one parent; siblings affected in another parent, when the object has two; object alone; siblings all idle; a sibling with low consumption and a counter that is not green; object much worse than affected siblings; each worked case of the shared file (1 of 60 at one point; 12 of 60 taking turns; 4 of 5 and 3 of 5; 3 of 60 apart at the first and at the second level; 30 of 60 together; 2 of 1,000 on one cluster) with the reading the file gives; a shared setting with no shared parent; the parent's flow finds no cause; flow opened by the parent's flow. The last case does not return to the parent's flow.
- T-E2-103d (anywhere, manual by QA): for each counter and each hand-off to a parent, QA finds the step of the parent's flow that reads the same counter.
- T-E2-103e (anywhere, manual by QA): QA finds each fact and condition of a sibling step that moved, such as step 3.2 of VM CPU slow, in its new place, or named in the pull request as dropped with its reason.
- T-E2-103f (anywhere, automated by the rules check, with a unit test in project/tools): a planted step that links no shared file, one that holds a phrase of the reading, a listed flow whose step links the file, a missing shared file, one without its two sections, one that lacks the name of a reading, and one over the length fail. A short step with the link passes, and so does a listed flow with its own reading.
- T-E2-103g (anywhere, automated by [test_harness.py](../../harness/test_harness.py)): a planted reading set with two flows that both have the step gives the file once, after the first of them, whole; a flow read by matching steps without its step does not bring the file; a question that names no flow never reads it; the file is in no search result, claim result or related list; the file is counted in the budget.
- T-E2-103h (anywhere, automated by `retrieval_check.py`, BM25 only): the floor of T-E2-103b with the shared file and the companion rule on main before any flow moves (255 of 291 and 1,001 of 1,044, as on main), and the same after the CPU batch is built with its steps cut to what differs. The builder reports both tables. On a scratch build of the CPU batch with a draft of the file, the check gave 255 of 291 and 1,000 of 1,044 with the file at 651 tokens (question 0377 lost one file), and 254 of 291 and 999 of 1,044 at 512 and at 429 tokens (questions 0261 and 0377 lost one file each). A smaller file did not help, because the order of the files that the plan reads changed with the wording of the flows. The builder shortens and rewords the steps and reruns until the floor holds.

### R-E2-104 A score file points to the slow flows and holds no flow of its own

Milestone: M4.

Why: the VM, ESXi and cluster Performance (%) files explain a score. The slow flows run the checks. A diagram and a numbered reading order in a score file repeat the route that the slow flow already holds, in a file that the executor never runs, so a change to the flow can leave a second, older route in the score file. The metric files hold the facts that the repeated lines carried.

Source: DESIGN-2; the author, in the project thread of 2026-12-30: review each of the three files in depth, then build and merge.

- Given the three files [`vsphere/object-types/vm/vm-performance`](../../ai-knowledge/vsphere/object-types/vm/vm-performance.md), [`vsphere/object-types/esxi/esxi-performance`](../../ai-knowledge/vsphere/object-types/esxi/esxi-performance.md) and [`vsphere/object-types/cluster/cluster-performance`](../../ai-knowledge/vsphere/object-types/cluster/cluster-performance.md)
- When the change is built
- Then none has a mermaid chart or a `## Reading order when the score is not green` section
- And each has a `## Routes to the slow flows` section: one line for each failing sub-metric, with the slow flow of the object or technology that reads it, and one line to the files of the consumption counters
- And each fact of the removed lines stands in the knowledge file that owns it, or is named in the pull request as dropped with its reason
- And `rules_check.py` fails a file with `retriever_guide` metric-meaning that has a mermaid chart or a `## Reading order` section

Test scenarios:
- T-E2-104a (anywhere, automated by the rules check, with a unit test in project/tools): a planted metric file with a mermaid chart fails; one with `## Reading order when the score is not green` fails; a troubleshooting flow with a chart passes; a metric file with neither passes.
- T-E2-104b (anywhere, automated by `retrieval_check.py`, BM25 only): before and after, at least 255 of 291 questions complete, a count of needed files found not lower than before, and no question with its main file missing.
- T-E2-104c (anywhere, manual by QA): QA finds each line of the three removed sections in its new place, or in the pull request's list of dropped lines with the reason.
- T-E2-104d (anywhere, manual by QA): QA opens each link of the three new sections and finds the slow flow or file that it names.

### R-E2-105 Every Level 2 flow has the same sections, in the same order

Milestone: M4.5.

Why: a reader, a model and the rules check should find the same part under the same heading in every object. The four phases of the earlier order mixed the metrics of an object with its score, its settings with its known events, and, in VM slow, the Guest OS with the score. Sections with fixed names fix that. The run order does not change: every section runs in every case.

Source: DESIGN-2; the author, 2026-12-31: the six sections of VM slow, then "do for all objects".

- Given the eight Level 2 flows: VM, ESXi host, cluster, resource pool, datastore, distributed port group, distributed switch and VM folder
- When their charts, headings, numbered steps and `steps` data are read
- Then each flow has the sections below, with these names and in this order, and omits a section that has no step for its object
  1. Alerts: the active alerts (every object)
  2. Guest OS: the hand-off to the Windows and the Linux flow (VM only; R-E2-066)
  3. Performance (%): the score of the object, or, for a VM folder, the score of each member (VM, ESXi host, cluster, VM folder). A resource pool, a datastore, a port group and a distributed switch have no score, so their flows omit the section
  4. Metrics: one step for each metric, and one step for each technology flow, also the technology flows of the datastore, the port group and the distributed switch, which are the last step of their Metrics section and moved here from the cause phase. Every object except VM folder, whose member sub-metrics are the follow-up 2.1.1 of its Performance (%) step and keep their number under it
  5. Scope: am I alone, and what the affected children share (R-E2-103). Every object except VM, whose technology flows ask it, and the distributed switch, which is no child in the table of R-E2-103. The VM folder has it: its step for the shared object
  6. Configuration: settings and properties, one for each step (every object except VM folder, which has no setting)
  7. Events, logs and known bugs: the known events and tasks, then the closing steps of R-E2-059: the catch-all events and tasks, the log and the known bugs. VM slow keeps the order of R-E2-066 (known events, known bugs with the known logs, unknown)
- And the numbers run on with no gap: a flow that omits a section gives its number to the next. VM slow is 1 Alerts, 2 Guest OS, 3 Performance (%), 4 Metrics, 5 Configuration, 6 Events, logs and known bugs. ESXi host and cluster are 1 Alerts, 2 Performance (%), 3 Metrics, 4 Scope, 5 Configuration, 6 Events, logs and known bugs. Resource pool, datastore and port group are 1 Alerts, 2 Metrics, 3 Scope, 4 Configuration, 5 Events, logs and known bugs. Distributed switch is 1 Alerts, 2 Metrics, 3 Configuration, 4 Events, logs and known bugs. VM folder is 1 Alerts, 2 Performance (%), 3 Scope, 4 Events, logs and known bugs
- And each section is one box of the chart and one heading of the text, named as above, with the step line and arrow rules of [flow-standard.md](../knowledge-rules/flow-standard.md)
- And the `phase` values of the `steps` data stay `entry`, `problem`, `cause` and `closing`: Alerts and Guest OS are `entry`, Performance (%) and Metrics are `problem`, Scope, Configuration and the known events and tasks of the last section are `cause`, and the catch-all events and tasks, the log and the known bugs are `closing`. The order check of R-E2-059 applies unchanged, and the entry phase holds the alerts and, in VM slow, the Guest OS step
- And the technology flows return to the first step of the section after Metrics that holds a cause: Scope where the object has one, otherwise Configuration (R-E2-068). A Level 3 flow of a VM returns to step 5.1
- And a step number cited in another file is corrected in the same change (the threshold catalog, the Level 3 flows, the benchmark questions, the Private Cloud Manager cases)
- And the change is built in batches, each with its own pull request: the rules check, the templates and VM slow first; then ESXi host, cluster and resource pool; then datastore, port group, distributed switch and VM folder. Each batch runs the retrieval check before and after and does not lower it (255 of 291 questions complete, the count of needed files found not lower, no main file missing)

Test scenarios:
- T-E2-105a (anywhere, automated by the rules check, with a unit test in project/tools): a planted flow whose section names differ from the list, whose sections are out of order, or whose numbers have a gap fails; a flow that omits a section passes; a VM slow with a Scope section fails, and a flow other than VM and the distributed switch with no Scope section fails, one other than VM folder with no Configuration section fails, a VM, ESXi host, cluster or VM folder flow with no Performance (%) section fails and a resource pool, datastore, port group or distributed switch flow with one fails, and a VM or distributed switch flow with a Scope section fails.
- T-E2-105b (anywhere, automated by `retrieval_check.py`, BM25 only): before and after each batch, the numbers above.
- T-E2-105c (anywhere, manual by QA, separate thread): QA reads each converted flow against this list, finds every step in its section, and finds no step lost or reworded beyond its number.
- T-E2-105d (anywhere, manual by QA, real model): QA runs the screen answer check of the objects of the batch before and after, reads each answer that changed and quotes it in the pull request.
