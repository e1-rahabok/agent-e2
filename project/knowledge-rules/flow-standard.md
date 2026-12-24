# Standard of a Level 2 flow

Part of the knowledge rules; overview and why: [KNOWLEDGE-ENGINEERING.md](../../KNOWLEDGE-ENGINEERING.md). For writers, reviewers and any model that writes or reads a flow. Not indexed. This page is the only place that states the order of the steps of a Level 2 flow; every other file links here. The reviewer checks that, since a lint cannot tell a restated order from other text. `rules_check.py` checks structure: each flow's chart, steps and `steps` data agree; each step number that a file cites exists; and a line that says "Entered from" or "Started from" cites a step that opens the citing flow. The requirements behind it, with their reasons and sources, are R-E2-055 to R-E2-068 and R-E2-071 in [flow-structure.md](../requirements/flow-structure.md); this page states the result as one standard and does not replace them.

A Level 2 flow is the troubleshooting flow of one object type that is slow: VM, ESXi host, cluster, resource pool, datastore, port group, distributed switch, VM folder. Level 1 is the pillar, here performance management, and its map of how the objects relate ([`sp5-framework/performance/performance-level-1`](../../ai-knowledge/sp5-framework/performance/performance-level-1.md)). Every Level 2 flow follows the same shape, so a reader, a model and the lint all know where to look. The Level 3 flows it calls (the technologies) are separate flows.

## The levels

- L0: Overall. Concept
- L1: Pillars of Operations. Example: Performance Management.
- L2: Object Type. Example: VM Slow.
- L3: Technology. Example: VM CPU Slow.

How the levels connect (R-E2-061, R-E2-062):
- A Level 2 flow is one file. It has one step for each technology of its object, and the step opens the Level 3 flow of that object and technology. VM slow has four: CPU slow, Memory slow, Storage slow and Network slow. The four steps read in parallel, so they are the problem group of the flow.
- The technology metrics (CPU Ready, disk latency and the like) are read in the first step or steps of the Level 3 flow. A Level 2 flow does not repeat them. A Level 3 flow keeps its own order after them: the causes of that technology, one for each step. It has no events, tasks, log or known-bug step. When its steps are done, it returns to its Level 2 flow, which reads the events, tasks, log and known bugs once for all of its technologies (R-E2-068).
- A metric that is no technology's (ESXi Performance (%)) stays a problem step of the Level 2 flow. In VM slow, VM Performance (%) is a step of the entry phase (R-E2-066, section The rules).
- A Level 3 flow is named by its object, its technology and "slow", so ESXi CPU slow and VM CPU slow are two flows.
- Flows of one level may point to each other: Level 2 flows to Level 2 flows, and Level 3 flows to Level 3 flows.
- A Level 3 flow ends with one line that returns to its Level 2 flow and names the step to continue with, so Agent E2 can follow back up (R-E2-068). It is text, not a drawn box.
- Windows slow and Linux slow are Level 2 flows. A Level 2 flow can open them as a side step.
- VM slow has the VM Performance (%) step and four technology steps (CPU, Memory, Storage, Network slow), and the VM metrics sit in the first steps of the four Level 3 flows.
- The ESXi host, cluster and resource pool flows each open the slow flow of each of their technologies. The ESXi host and the cluster have four (CPU, Memory, Storage, Network); a resource pool has two (CPU, Memory), because it divides nothing else. The 14 technology flows are written from one source note, [technology-slow-flows.md](../sources/technology-slow-flows.md) (R-E2-063).
- The datastore, port group, distributed switch and VM folder have no technology of their own, so their Level 2 flows keep their metrics.

## The rules

1. One instance (R-E2-058). The flow is about one VM, one host, one cluster. A question about many children belongs to the parent's flow.
2. Breadth and depth (R-E2-058). A parent reads where the affected children fall between a population and a narrow set. Many children point to something they share, so the flow has a step that looks for it. A narrow set points to one child, and the flow hands off to that child's flow. The two are the ends of one spectrum: the flow does not sort a case into two bins and does not read them in two stages.
3. Four phases in one order (R-E2-059):
   - **Entry.** Step 1 reads the active alerts (a vCenter alarm or a VCF Operations alert). An alert is event based and the platform has already analyzed it, so it is an easy way to check the past. Step 1 leads to every problem step: an alert does not end the flow and does not choose which metric to read.
   - **Problem.** The next steps measure the problem, the what. One step for each metric, never an event, and one step for each technology flow. The steps are independent, and an AI runs them, so they run in parallel and may be many.
   - **Cause.** The steps after them look for the cause. First the flows of other objects to hand off to, and what the affected children share. Then settings and properties, one for each step. Then the events, tasks and logs of known, documented impact.
   - **Closing.** The last steps are the same for every object type: the catch-all events and tasks (VCF changes whose impact an expert must read), the object's log, and the known bugs in the Broadcom knowledge base. The log files, the keywords and the search terms differ by object type; the order does not.
4. The parallel group is data (R-E2-060). The chart draws an arrow from step 1 to each problem step, and the problem steps as one subgraph named `Problem` that leads to one next step. A line before step 1 says that step 1 comes first and that steps 2 to N are independent. Each entry of `steps` carries `phase`.
5. One cause, setting or source for each step. A step that names two splits in two. (Detail: [flows.md](flows.md).)
6. A risk is not a cause. Use the measured counter of the window. (Detail: [flows.md](flows.md).)
7. A step belongs to the object the flow troubleshoots. A check on another object goes to that object's flow. (Detail: [flows.md](flows.md).)

What VM slow adds (R-E2-066):
- Its entry phase holds two more steps after the active alerts, read together: the Guest OS flows and VM Performance (%). They run in parallel because an AI runs the checks and both results are needed.
- The Guest OS step opens the Windows and the Linux flow, and leads to no other step: only VM Performance (%) leads to the parallel group. The Guest OS is a separate realm. The flow of the VM holds the step only because one VM runs one Guest OS. Its result is read beside the result of the VM checks at the end of the flow, and no check of the VM waits for it. In the `steps` data its `then` is `{result: end}`, which ends this branch and not the flow. The verdict step of the Windows and the Linux flow says not to open VM slow again when VM slow opened it.
- Its parallel group also holds the other checks of the VM: VMware Tools, the virtual hardware version, the EVC mode and Fault Tolerance (R-E2-071).
- VM Performance (%) is read for the counters that are bad. They show which technology flow needs the most attention, and all four technology flows still run: these counters serve monitoring and are too shallow to troubleshoot with.
- Its closing steps are the known bugs, the known events and tasks, the known logs, then one step for the unknown (kind `unknown`).

## Steps to build the flow of an object

1. Find the object's metrics: the KPI or model rows of [`catalog/thresholds-performance`](../../ai-knowledge/catalog/thresholds-performance.yaml) that quantify its slowness. Each becomes one problem step. An object with no counters of its own (a folder) reads its members.
2. Write step 1, the active alerts of the object and of the objects it depends on. List the cause steps in this order: flows of other objects; what the affected children share; settings and properties of this object, one for each; tasks and events of known impact.
3. Write the closing steps with the object's own log source and knowledge base terms. An object with no log of its own names the log that records its changes (the vCenter Server log for a cluster, a pool or a folder; the hosts' logs for a pool).
4. Draw the chart first, then number the steps to match, then write `steps` as data (R-E2-055). The chart is the master.
5. Draw every arrow solid (`-->`). No dotted arrow, no legend (R-E2-067). A Level 3 flow adds its return line after the last step (R-E2-068) and draws nothing for it.
6. Run `python3 project/tools/rules_check.py`. It fails when step 1 is not the active alerts or does not lead to every problem step, the phases are out of order, a problem step is neither a metric nor a technology flow, the Guest OS step of VM slow leads to another step, opens another flow than Windows and Linux or lacks one of its two arrows in the chart, the Windows or the Linux flow opens VM slow without the line against opening it again, the problem steps lead to different next steps, the closing steps do not end with the log and known-bug searches, or a Level 3 flow returns to another step than the one after the parallel group.
7. Run the retrieval check ([`benchmark/runner/retrieval_check.py`](../../benchmark/runner/retrieval_check.py)) before and after. A new flow must not lower the reading-set recall or lose a main file.

## Worked example

The VM folder flow, shortened. Its full text is [`vm-folder-slow`](../../ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md). A folder has no counters, so its problem steps read its members.

```mermaid
flowchart TD
  S1[1. Active alerts]
  subgraph Problem
    S2[2. VM Performance of each member]
    S3[3. Sub-metric of each member that is not green]
  end
  S1 --> S2
  S1 --> S3
  S2 & S3 --> S4[4. Shared object below the Guest OS]
  S4 --> S5[5. Shared factor inside the VMs]
  S5 --> S6[6. Tasks and events of known impact]
  S6 --> S7[7. Catch-all events and tasks]
  S7 --> S8[8. Log]
  S8 --> S9[9. Known bug]
```

| Steps | Phase | What they do |
|---|---|---|
| 1 | Entry | Read the active alerts. |
| 2 and 3 | Problem | Read one metric each, in any order, then read both results. |
| 4 and 5 | Cause | Look for what the slow VMs share, below and inside the Guest OS. |
| 6 | Cause | Read the tasks and events whose impact is known. |
| 7 to 9 | Closing | Catch-all events and tasks, the vCenter log, the known-bug search. The same three for every object. |

In the `steps` data, step 1 reads `phase: entry`, `kind: alarm`; step 2 reads `phase: problem`, `kind: metric`, a `metric` and a `test`; step 9 reads `phase: closing`, `kind: known-bug`. Every entry's `then` equals the arrows of the chart.

## Flows that follow the standard
- The eight flows: VM, ESXi host, cluster, resource pool, datastore, VM folder, port group, distributed switch.
