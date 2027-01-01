# Standard of a flow

Part of the knowledge rules; overview and why: [KNOWLEDGE-ENGINEERING.md](../../KNOWLEDGE-ENGINEERING.md). For writers, reviewers and any model that writes or reads a flow. Not indexed. This page is the only place that states what an arrow and a step number mean, and the order of the steps of a Level 2 flow; every other file links here. The reviewer checks that, since a lint cannot tell a restated order from other text. `rules_check.py` checks structure: each flow's chart, steps and `steps` data agree; each step number that a file cites exists; and a line that says "Entered from" or "Started from" cites a step that opens the citing flow. The requirements behind it, with their reasons and sources, are R-E2-055 to R-E2-068, R-E2-071, R-E2-081 to R-E2-086, R-E2-088 and R-E2-103 in [flow-structure.md](../requirements/flow-structure.md); this page states the result as one standard and does not replace them.

A Level 2 flow is the troubleshooting flow of one object type that is slow: VM, ESXi host, cluster, resource pool, datastore, port group, distributed switch, VM folder. Level 1 is the pillar, here performance management, and its map of how the objects relate ([`sp5-framework/performance/performance-level-1`](../../ai-knowledge/sp5-framework/performance/performance-level-1.md)). Every Level 2 flow follows the same shape, so a reader, a model and the lint all know where to look. The Level 3 flows it calls (the technologies) are separate flows.

## Arrows and step numbers

This form holds for the Level 2 and the Level 3 flows (R-E2-081, R-E2-082) and for the performance health checks (R-E2-086). A flow whose steps are numbered 1, 2, 3 is in the older numbered form. It keeps the rules of [flows.md](flows.md) until it is rewritten, and one flow never mixes the two.

What an arrow means:
- An arrow means that a result leads somewhere: to a follow-up, to a later phase or to another flow. The result is written on the arrow.
- An arrow never means "then" and never means "causes". Steps that do not depend on each other have no arrow between them. An AI reads them together.
- A hand-off to another flow has an arrow when the [Level 1 chart](../../ai-knowledge/sp5-framework/performance/performance-level-1.md) draws a relationship between the two objects, or when both flows are about one object. Without a relationship, the step names the id of the flow in words, with no "→" and no arrow.
- Before you draw an arrow, name the result that chooses it. If there is none, draw no arrow.
- A link `A ~~~ B` draws no line and means nothing. It puts the phases from top to bottom and the steps in the order of their numbers, because GitHub places boxes with no arrow between them in any order. Do not write these links by hand: `python3 project/tools/flow_numbers.py --write` writes them after each change of a chart.

What a number means:
- The first number is the section: 1, 2, 3. Each section is one box in the chart and one heading in the text, `### 3. Metrics`. The section names are fixed (rule 3).
- The steps of a section are 3.1, 3.2, 3.3. They are independent.
- A follow-up adds one part to the number of the step that opens it. 2.2.1 needs the result of 2.2. When 2.1 and 2.4 have a follow-up, these are 2.1.1 and 2.4.1, and 2.2 and 2.3 have none.
- A follow-up that needs a second result sits under the step that opens it, and its condition names the other step.
- Another flow has a name and no number. Its box has a `click` line that opens its file.

What the text says:
- A step line starts at the start of the line with its number, its name and its object type: `2.1 Limit (VirtualMachine).` An empty line stands before it, because GitHub otherwise joins it to the bullet above.
- A follow-up starts with its condition, by name: "Do this step only when Host Thread Utilization is busy." The number alone is not enough: with it, the model loses track of which steps to do.
- Each phase after the first says when it runs, on its first line: "Do this phase only when Contention ...", with the name of each step that leads to it, or "Do this phase in every case."
- A step names each place that a result leads to: "→ step 2.2.1", "→ phase 2" or "→" and the flow id. These are the arrows of the chart.
- The section heading is `## Checks`.
- To name a step of another flow, write the id or the title of that flow beside the number: "`flow id`, step 2.2" (with its link) or "step 2.2 of VM CPU slow". A number beside any other word is read as a step of the flow it stands in.

What an instruction says (R-E2-101):
- The model reads the text it is given and writes an answer. It opens no vCenter, runs no command and changes nothing.
- A step holds five kinds of line: collect, read, route, advise, limit. They follow this order within one reading. A step with several readings finishes one before it starts the next. Background stands in the knowledge file that the step links.
- Collect: a person runs or looks up something first. Name the person and the command: "Ask the VMware admin for two samples of N%L in esxtop."
- A reading names the value, what it is compared with, and what each result means: a possible cause, ruled out, or the next step. Write "Read", "Compare" or "Search". List every cause. Where no source gives a limit, say so.
- A change is advice to a person: "Advise the VMware admin to raise the limit." Write "Do not recommend" for advice that the model must not give.
- Before a line rules out a cause, search the other lines of the flow and the linked files for one that still holds the cause open, such as an average that hides one full core. Put that exception in the same line.
- A value that is not given is no finding. The answer names the value and where a person reads it.
- A health check and a decision tree follow the same rules. A settings step of a health check says when the setting is a finding, and then gives the advice. A verdict of a decision tree that needs a change is advice to a named person.
- An object is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. The Checks section says this.
- A missing value never makes an object healthy and never decides a tree. Where one value decides a step, that step says that there is no verdict without it. The answer also says what the value would decide.
- `rules_check.py` fails a vague instruction, such as "find why", and an order to change something, in the steps and the verdicts of all three kinds of flow.

When a name or a number changes:
- Correct each file here that names the step. `rules_check.py` lists a step number that no longer exists, and it reads the knowledge files only. Search the other files, such as the requirements, the plan and [`benchmark/questions/`](../../benchmark/questions), for the id and the title of the flow.
- Private Cloud Manager names flows and steps in its cases. After the change has merged here, open a pull request in [private-cloud-manager](https://github.com/e1-rahabok/private-cloud-manager) that corrects them. Its `tools/check_flow_references.py` lists a flow or a step that no longer exists. Read each step that still exists but now says something else, because no check sees it.

The length of a number:
- A number has no limit, and the code reads any length. `rules_check.py` prints a flag for a number of four or more parts and does not fail.
- A flag asks for a second look, because the model makes more mistakes at each level. Look for an order that was numbered as a follow-up, and give those steps the same level. If the branch is truly that deep, move it to a flow of its own.
- In YAML, put the number in quotes: `step: '2.10'`. Without them, YAML reads 2.1.

## The levels

- L0: Overall. Concept
- L1: Pillars of Operations. Example: Performance Management.
- L2: Object Type. Example: VM Slow.
- L3: Technology. Example: VM CPU Slow.

How the levels connect (R-E2-061, R-E2-062):
- A Level 2 flow is one file. It has one step for each technology of its object, and the step opens the Level 3 flow of that object and technology. VM slow has four: CPU slow, Memory slow, Storage slow and Network slow. The four steps read in parallel, so they are the Metrics section of the flow.
- The technology metrics (CPU Ready, disk latency and the like) are read in the first step or steps of the Level 3 flow. A Level 2 flow does not repeat them. A Level 3 flow keeps its own order after them: the causes of that technology, one for each step. It has no events, tasks, log or known-bug step. When its steps are done, it returns to its Level 2 flow, which reads the events, tasks, log and known bugs once for all of its technologies (R-E2-068).
- A metric that is no technology's (ESXi Performance (%)) is the step of the Performance (%) section of the Level 2 flow. VM slow has the same section (R-E2-066).
- A Level 3 flow is named by its object, its technology and "slow", so ESXi CPU slow and VM CPU slow are two flows.
- Flows of one level may point to each other: Level 2 flows to Level 2 flows, and Level 3 flows to Level 3 flows.
- A Level 3 flow ends with one line that returns to its Level 2 flow and names the step to continue with, so Agent E2 can follow back up (R-E2-068). It is text, not a drawn box.
- Windows slow and Linux slow are Level 2 flows. A Level 2 flow can open them as a side step.
- VM slow has the VM Performance (%) step and four technology steps (CPU, Memory, Storage, Network slow), and the VM metrics sit in the first steps of the four Level 3 flows.
- The ESXi host, cluster and resource pool flows each open the slow flow of each of their technologies. The ESXi host and the cluster have four (CPU, Memory, Storage, Network); a resource pool has two (CPU, Memory), because it divides nothing else. The 14 technology flows are written from one source note, [technology-slow-flows.md](../sources/technology-slow-flows.md) (R-E2-063).
- The datastore, port group, distributed switch and VM folder have no technology of their own, so their Level 2 flows keep their metrics. The datastore, port group and distributed switch each end their Metrics section with one step that opens the flows of the other objects and technologies that the metrics point to.

## The rules

1. One instance (R-E2-058). The flow is about one VM, one host, one cluster. A question about many children belongs to the parent's flow. The one exception is the check of rule 8.
2. Breadth and depth (R-E2-058). A parent reads where the affected children fall between a population and a narrow set. Many children point to something they share, so the flow has a step that looks for it. A narrow set points to one child, and the flow hands off to that child's flow. The two are the ends of one spectrum: the flow does not sort a case into two bins and does not read them in two stages.
3. Seven sections in one order (R-E2-105, R-E2-059). The names are the same in every flow. A flow omits a section that has no step for its object and numbers on with no gap. Every section runs in every case.
   - **Alerts.** One step, which reads the active alerts (a vCenter alarm or a VCF Operations alert). An alert is event based and the platform has already analyzed it, so it is an easy way to check the past. An alert does not end the flow and does not choose which metric to read, so no arrow leaves it. Phase `entry`.
   - **Guest OS.** VM only: the hand-off to the Windows and the Linux flow (R-E2-066). Phase `entry`.
   - **Performance (%).** The score of the object (VM, ESXi host, cluster), or the score of each member (VM folder). A resource pool, a datastore, a port group and a distributed switch have no score, so their flows have no such section. Phase `problem`.
   - **Metrics.** One step for each metric, never an event, and one step for each technology flow, including the technology flows of a datastore, a port group and a distributed switch. The steps are independent, and an AI runs them, so they run in parallel and may be many. The VM folder has no Metrics section: the sub-metric of a member is the follow-up of its Performance (%) step, and it keeps its number under that step. Phase `problem`.
   - **Scope.** The step "Am I alone?" and what the affected children share, rule 8. Every object except VM and the distributed switch. Phase `cause`.
   - **Configuration.** Settings and properties, one for each step. Every object except the VM folder. Phase `cause`.
   - **Events, logs and known bugs.** First the events and tasks of known, documented impact (phase `cause`), then the closing steps, which follow one order in every object but a VM: the catch-all events and tasks (VCF changes whose impact an expert must read), the object's log, and the known bugs in the Broadcom knowledge base (phase `closing`). The log files, the keywords and the search terms differ by object type; the order does not. VM slow closes in its own order (R-E2-066).
4. The sections are data (R-E2-060). Each section is one subgraph of the chart, with its number and name as the title. All sections run in every case, so no arrow joins two sections, unless a result decides that a section is left out. Each entry of `steps` carries `phase`: `entry`, `problem`, `cause` or `closing`, as the list in rule 3 gives. The phases run in that order, so the order of the sections keeps it.
5. One cause, setting or source for each step. A step that names two splits in two. (Detail: [flows.md](flows.md).)
6. A risk is not a cause. Use the measured counter of the window. (Detail: [flows.md](flows.md).)
7. A step belongs to the object the flow troubleshoots. A check on another object goes to that object's flow. (Detail: [flows.md](flows.md).)
8. Am I alone? (R-E2-103). The flow of a child object asks once whether its siblings have the same problem. A sibling is another child of the same parent, of the same object type. The requirement lists the parents. The rule holds for the Level 3 flows too. The flows that still lack the step or the link are in [sibling-check-plan.md](../sibling-check-plan.md).
   - Place: the check follows a confirmed problem and comes before the cause, because whether an object has a problem does not depend on its siblings. In a Level 3 flow, and in Guest OS CPU queue high and Guest OS memory pressure, it is the only step of a phase of its own, "Am I alone?", between Problem and Cause. In a Level 2 flow it is the first step of the Scope section, which still runs in every case. In Windows slow and Linux slow, which start from a complaint, it follows the step that measures the complaint, for good. Every problem step that finds a contention or speed effect that a parent can cause leads to it. A consumption, size or placement finding does not, because a parent changes the contention of its children and never their consumption.
   - Reading: the window, the group test with its worked cases and the six readings are written once, in [`sp5-framework/performance/am-i-alone`](../../ai-knowledge/sp5-framework/performance/am-i-alone.md), for every flow. The step links that file and holds only what differs in its object: the counters that lead to it, the siblings to read (the other objects of which parent, and in which order when there are several), the hand-off to each parent's flow with the reading that opens it, the settings that its cause steps read, and where the own cause goes. It restates no part of the test or the readings: the rules check fails a flow whose step names the background, more than half, a share alone, a small set, the concentration or one window (a number for "a group" is wrong too), and a flow whose step links no file. The reading plan gives the file after the first flow whose step it reads (R-E2-103). Do not copy the file into a flow to make it read alone: a copy goes stale, and the budget of the reading plan has no room for it twice.
   - Readings: alone; weak group; outlier in a group; group with a shared parent; group with a shared setting; most siblings. The file says what each opens. No reading ends the search in the object, except most siblings after the parent's flow finds a cause. An object that is alone does not clear the parent, because the parent's limit, shares or placement rule can hit one child.
   - Loop: when the parent's flow opened this flow, use its result and do not open it again.
   - Without the step: an object with no parent, a group such as a VM folder, a Level 2 flow whose technology flows ask, a health check and a decision tree.

What VM slow adds (R-E2-066): its 18 steps stand in six sections, the seven of rule 3 without Scope.
- Section 1, Alerts (1.1), as in every flow.
- Section 2, Guest OS (2.1). It opens the Windows and the Linux flow, and leads to no other step. The Guest OS is a separate realm. The flow of the VM holds the step only because one VM runs one Guest OS. Its result is read beside the result of the VM checks at the end of the flow, and no check of the VM waits for it. In the `steps` data its `then` is `{result: end}`, which ends this branch and not the flow. The verdict step of the Windows and the Linux flow says not to open VM slow again when VM slow opened it.
- Section 3, Performance (%) (3.1), phase `problem`. It is read for the counters that are bad. They show which technology flow needs the most attention, and all four technology flows still run: these counters serve monitoring and are too shallow to troubleshoot with.
- Section 4, Metrics (4.1 to 4.4): CPU, memory, storage and network slow. The VM metrics sit in the first steps of the four Level 3 flows. Phase `problem`.
- Section 5, Configuration (5.1 to 5.5): VMware Tools, the virtual hardware version, NUMA with its follow-ups (migration, virtual NUMA layout), for a Windows VM virtualization-based security (R-E2-070), and Fault Tolerance (R-E2-071). NUMA stands here and in no technology flow, because it spans the CPU and the memory. Phase `cause`. The EVC mode is a check of Cluster is slow (R-E2-071).
- Section 6, Events, logs and known bugs (6.1 to 6.3): the known events and tasks (phase `cause`), the known bugs with their follow-up the known logs, then one step for the unknown (kind `unknown`). Known first, because each known step has a documented remediation. Phase `closing` from 6.2.
- A Level 3 flow of the VM returns to step 5.1.
- Every other Level 2 flow uses the same section names (rule 3, R-E2-105), so VM slow reads 1 to 6 and ESXi host reads 1 Alerts, 2 Performance (%), 3 Metrics, 4 Scope, 5 Configuration, 6 Events, logs and known bugs. Cluster slow reads the same as ESXi host, and Resource pool slow reads 1 Alerts, 2 Metrics, 3 Scope, 4 Configuration, 5 Events, logs and known bugs. Datastore slow and Port group slow read the same as Resource pool slow. Distributed switch slow reads 1 Alerts, 2 Metrics, 3 Configuration, 4 Events, logs and known bugs. VM folder slow reads 1 Alerts, 2 Performance (%), 3 Scope, 4 Events, logs and known bugs.

## The performance health check of an object

An object has two performance flows (R-E2-086). The slow flow starts from a problem and looks for its cause. The performance health check starts with no problem and looks for what can become one. It is the performance check of the health check of the object, which keeps its five checks.

- File: `<object>-performance-health-check` in the folder of the object, with the name of its slow flow: `vm-slow` and `vm-performance-health-check`. The files of Windows and Linux are in `guest-os/system`. Kind `health-check`, pillar `performance` only. Template: [performance-health-check.md](../templates/performance-health-check.md).
- Four phases in one order. Each entry of `steps` carries `phase`:
  1. Rule out a problem (`rule-out`). The active alerts, the score of the object when it has one, and the first phase of each technology flow that the slow flow opens. Every step opens the slow flow when its reading is not green, and opens no other flow. The step of a technology has the kind `flow-phase`: it names the flow and the phase (`flow_phase: 1. Problem`) and does not repeat the metrics or the limits.
  2. Early signs (`early-sign`). A reading that is still good and moves the wrong way, against a longer period of the same object. A limit comes from the threshold catalog. Where the catalog has none, the step reports the trend and gives no number.
  3. Settings (`setting`). One setting for each step. The step says what makes the setting a finding when nothing is slow, links the file that explains it, and advises a named person what to change.
  4. Tasks, events, logs and known bugs (`change`). One step each, in this order: the vCenter tasks (what was changed, what ended in error; its `search` starts with "vCenter tasks"), the vCenter events (what happened, what repeats; its `search` starts with "vCenter events"), the logs (kind `log`), then the known bugs of the versions in use. The first three read the time since the last check. A finding is what failed, repeats, is new or was not planned. An object with no log of its own names the log of the components that act for it ([log-files](../../ai-knowledge/vsphere/architecture/log-files.md)).
- Phases 2 to 4 run in every case, also when phase 1 found a problem. They open no flow.
- Name a technology flow in phase 1 without "→": the step reads one phase of it and does not go there.
- To choose the flow of a check, ask: can it explain a slowness that exists? If yes, it belongs to the slow flow. If it can only cause slowness later, it belongs to the health check. If both are true, both flows hold it, and each asks its own question.
- The Guest OS has a check of its own, so the health check of a VM has no Guest OS step. A technology has no health check.
- The two flows name each other in `related`.
- `rules_check.py` fails a performance health check of another shape. It also fails an object that has a slow flow and no performance health check (R-E2-088).

## Steps to build the flow of an object

Start from the template [object-slow.md](../templates/object-slow.md), which holds the seven sections of rule 3.

1. Find the object's metrics: the KPI or model rows of [`catalog/thresholds-performance`](../../ai-knowledge/catalog/thresholds-performance.yaml) that quantify its slowness. Each becomes one problem step. An object with no counters of its own (a folder) reads its members.
2. Write step 1, the active alerts of the object and of the objects it depends on. List the cause steps in this order: flows of other objects; what the affected children share; settings and properties of this object, one for each; tasks and events of known impact.
3. Write the closing steps with the object's own log source and knowledge base terms. An object with no log of its own names the log that records its changes (the vCenter Server log for a cluster, a pool or a folder; the hosts' logs for a pool).
4. Draw the chart first, by the section Arrows and step numbers, then write the steps to match, then write `steps` as data (R-E2-055). The chart is the master.
5. Draw every arrow solid (`-->`). No dotted arrow, no legend (R-E2-067). A Level 3 flow adds its return line after the last step (R-E2-068) and draws nothing for it.
6. Run `python3 project/tools/flow_numbers.py --write`, then `python3 project/tools/rules_check.py`. It fails when step 1.1 is not the active alerts, the phases are out of order, a problem step is neither a metric nor a technology flow, the closing steps do not end with the log and known-bug searches, or a Level 3 flow returns to another step than the first one after the problem phase. It fails an arrow with no result, an arrow between two steps of one level, a follow-up or a phase with no condition, a gap in the numbers, and a difference between the chart, the text and the `steps` data. In VM slow it fails when the Guest OS step leads to another step, opens another flow than Windows and Linux or lacks one of its two arrows, and when the Windows or the Linux flow opens VM slow without the line against opening it again. Read each flag that it prints.
7. Run the retrieval check ([`benchmark/runner/retrieval_check.py`](../../benchmark/runner/retrieval_check.py)) before and after. A new flow must not lower the reading-set recall or lose a main file.

## Worked example

The VM folder flow, shortened. Its full text is [`vm-folder-slow`](../../ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md). A folder has no counters, so its problem steps read its members.

```mermaid
flowchart TD
  subgraph Entry["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Score["2. Performance (%)"]
    S21["2.1 VM Performance (%) of each member"]
  end
  subgraph Scope["3. Scope"]
    S31["3.1 Shared object below the Guest OS"]
  end
  subgraph Events["4. Events, logs and known bugs"]
    S41["4.1 Tasks and events of known impact"]
    S42["4.2 Catch-all events and tasks"]
    S43["4.3 Log"]
    S44["4.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S21 -->|several not green| S211["2.1.1 Sub-metric of each member that is not green"]
  S31 -->|no shared object| S311["3.1.1 Shared factor inside the VMs"]
  S311 -->|Windows VM| W[Windows is slow]
  S311 -->|Linux VM| L[Linux is slow]
  click W "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click L "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

- No arrow joins the sections, because no result chooses the next section.
- Step 2.1.1 follows 2.1 only when several VMs are not green, and it reads only those VMs. What to do when every score is green stands in 2.1, because 2.1.1 does not run then. Step 3.1.1 follows 3.1 only when the slow VMs share no object below the Guest OS.
- Step 4.1 has no arrow. It runs in every case, also when 3.1 finds a shared object.
- The full flow also names the flow of a shared object and the flow of one slow VM. They have no arrow, because the Level 1 chart draws no relationship from a folder to them.
- The Guest OS of the slow VM decides which flow step 3.1.1 opens.

In the `steps` data, step '1.1' reads `phase: entry`, `kind: alarm`; step '2.1' reads `phase: problem`, `kind: metric`, a `metric` and a `test`; step '4.4' reads `phase: closing`, `kind: known-bug`, and step '4.1' reads `phase: cause`. The `then` of an entry holds its follow-ups and the phases it leads to, as the arrows do.

## Flows that follow the standard
- The eight flows: VM, ESXi host, cluster, resource pool, datastore, VM folder, port group, distributed switch.
- The ten performance health checks: VM, ESXi host, cluster, resource pool, datastore, port group, distributed switch, VM folder, Windows, Linux.
