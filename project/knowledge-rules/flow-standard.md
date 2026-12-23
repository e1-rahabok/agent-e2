# Standard of a Level 2 flow

Part of the knowledge rules; overview and why: [KNOWLEDGE-ENGINEERING.md](../../KNOWLEDGE-ENGINEERING.md). For writers, reviewers and any model that writes or reads a flow. Not indexed. The requirements behind it are R-E2-055 to R-E2-060 in [flow-structure.md](../requirements/flow-structure.md), which quote the author word for word; this page states the result as one standard and does not replace them.

A Level 2 flow is the troubleshooting flow of one object type that is slow: VM, ESXi host, cluster, resource pool, datastore, port group, distributed switch, VM folder. Level 1 is the pillar, here performance management, and its map of how the objects relate ([`sp5-framework/performance/performance-level-1`](../../ai-knowledge/sp5-framework/performance/performance-level-1.md)). Every Level 2 flow follows the same shape, so a reader, a model and the lint all know where to look. The Level 3 flows it calls (the technologies) are separate flows.

## The levels

The author's definition (2026-12-22, recorded in the workspace's [2026-12-22-level-2-versus-level-3.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-22-level-2-versus-level-3.md)):

- L0: Overall. Concept
- L1: Pillars of Operations. Example: Performance Management.
- L2: Object Type. Example: VM Slow.
- L3: Technology. Example: VM CPU Slow.

The author's answers of the same day (recorded in [2026-12-22-four-levels.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-22-four-levels.md)), word for word: a Level 3 flow is named "Object Technology slow" ("Agree"); on flows that point to each other, "Both. Level 3 will be interconnected. So it can get messy as there are many more diagrams at Level 3." (Claude's reading: Level 2 flows may point to each other and Level 3 flows to each other); Windows and Linux slow are Level 2 ("Level 2"); rename the technology files ("BTW, go ahead rename them").

The author's words (2026-12-22, recorded in the workspace's [2026-12-22-level-2-versus-level-3.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-22-level-2-versus-level-3.md)): "Level 2 is mixing with "Level 3". A VM Slow is level 2. It then call the 4 tech slow: VM CPU Slow, VM Memory Slow, VM Storage Slow, and VM Network Slow."

The author's ruling on the shape (2026-12-22, recorded in [2026-12-22-level-2-calls-level-3.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-22-level-2-calls-level-3.md)): "Level 2: VM slow. 1 file. Level 3: VM CPU slow, VM Memory slow, VM Storage slow, VM Network slow. 4 files. Level 2 file has links to the level 3 files. So in VM slow, there is 1 step called (CPU Slow). If I click it, it opens VM CPU slow. If you do that, you logically will not have 15 technology metrics right?"

Claude's reading of it, open to the author's correction:
- A Level 2 flow has one step for each technology of its object, and the step opens the Level 3 flow of that object and technology. VM slow has four: CPU slow, Memory slow, Storage slow and Network slow. The four steps read in parallel, so they are the problem group of the flow.
- The technology metrics (CPU Ready, disk latency and the like) are read in the first step or steps of the Level 3 flow. A Level 2 flow does not repeat them. A Level 3 flow keeps its own order after them: the causes of that technology, then events, log and knowledge base.
- A metric that is no technology's (VM Performance (%)) stays a problem step of the Level 2 flow.
- A Level 3 flow names its object and its technology, so ESXi CPU slow and VM CPU slow are two flows. The author ruled the renaming of today's technology files ("BTW, go ahead rename them"); another change does it (R-E2-062).
- A Level 3 flow ends with one line that returns to its Level 2 flow and names the step to continue with, so Agent E2 can follow back up (R-E2-068; the author, 2026-12-23, recorded in the workspace's [2026-12-23-return-to-parent-flow.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-23-return-to-parent-flow.md)). It is text, not a drawn box.
- Windows slow and Linux slow are Level 2 flows. A Level 2 flow can open them as a side step.
- Open: a Level 2 flow of an object with no technology of its own (datastore, port group, distributed switch, VM folder) keeps its metrics until the author says otherwise.
- Built for VM slow: it has the VM Performance (%) step and four technology steps (CPU, Memory, Storage, Network slow) in its problem group, and the VM metrics sit in the first steps of the four Level 3 flows.
- Built for ESXi host, cluster and resource pool: each opens the slow flow of each of its technologies. The ESXi host and the cluster have four (CPU, Memory, Storage, Network); a resource pool has two (CPU, Memory), because it divides nothing else. The 14 technology flows are written from one source note, [technology-slow-flows.md](../sources/technology-slow-flows.md) (R-E2-063).
- Not yet changed: datastore, port group, distributed switch and VM folder keep their metrics.

## The rules

1. One instance (R-E2-058). The flow is about one VM, one host, one cluster. A question about many children belongs to the parent's flow.
2. Breadth and depth (R-E2-058). A parent reads where the affected children fall between a population and a narrow set. Many children point to something they share, so the flow has a step that looks for it. A narrow set points to one child, and the flow hands off to that child's flow. The two are the ends of one spectrum: the flow does not sort a case into two bins and does not read them in two stages.
3. Three phases in one order (R-E2-059):
   - **Problem.** The first steps measure the problem, the what. One step for each metric, never an event. The steps are independent, so they run in parallel and may be many.
   - **Cause.** The steps after them look for the cause. The first is the active alerts (a vCenter alarm or a VCF Operations alert), because the platform has already drawn a conclusion. Then the technology flows to hand off to, and what the affected children share. Then settings and properties, one for each step. Then the events, tasks and logs of known, documented impact.
   - **Closing.** The last steps are the same for every object type: the catch-all events and tasks (VCF changes whose impact an expert must read), the object's log, and the known bugs in the Broadcom knowledge base. The log files, the keywords and the search terms differ by object type; the order does not.
4. The parallel group is data (R-E2-060). This is Claude's recommendation, built on the author's "Go ahead and build" (the author left the marker to Claude). The chart draws the problem steps as one subgraph named `Problem` with one arrow out. A line before step 1 says that steps 1 to N are independent. Each entry of `steps` carries `phase`.
5. One cause, setting or source for each step. A step that names two splits in two. (Rule of the author's earlier reviews, in [flows.md](flows.md).)
6. A risk is not a cause. Use the measured counter of the window. (Same source.)
7. A step belongs to the object the flow troubleshoots. A check on another object goes to that object's flow. (Same source.)

The author's words for rules 1 to 3 are quoted in [flow-structure.md](../requirements/flow-structure.md). The order of the cause steps after the alerts (technology flows, what the children share, settings, then events and logs of known impact) and the closing order are Claude's design, open to the author's correction. The author's words fix only: metrics first, an alert first among the causes, known-impact events and logs in the flow, catch-all ones and the knowledge base last.

Exception, VM slow (R-E2-066, the author's ruling of 2026-12-23, recorded in the workspace's [2026-12-23-vm-slow-step-order.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-23-vm-slow-step-order.md)): an `entry` phase comes before the problem phase. It holds the active alerts, the Guest OS flows and VM Performance (%), in that order. The parallel group that follows also holds the other checks of the VM (settings and events of known impact). Its closing steps are the known bugs, the known events and tasks, the known logs, then one step for the unknown (kind `unknown`). The other seven flows keep the three phases and their closing order until the author rules on them.

## Steps to build the flow of an object

1. Find the object's metrics: the KPI or model rows of [`catalog/thresholds-performance`](../../ai-knowledge/catalog/thresholds-performance.yaml) that quantify its slowness. Each becomes one problem step. An object with no counters of its own (a folder) reads its members.
2. List the cause steps in this order: alerts; technology flows; what the affected children share; settings and properties of this object, one for each; tasks and events of known impact.
3. Write the closing steps with the object's own log source and knowledge base terms. An object with no log of its own names the log that records its changes (the vCenter Server log for a cluster, a pool or a folder; the hosts' logs for a pool).
4. Draw the chart first, then number the steps to match, then write `steps` as data (R-E2-055). The chart is the master.
5. Draw every arrow solid (`-->`). No dotted arrow, no legend (the author, 2026-12-23). A Level 3 flow adds its return line after the last step (R-E2-068) and draws nothing for it.
6. Run `python3 project/tools/rules_check.py`. It fails when the phases are out of order, a problem step is not a metric, the problem steps lead to different next steps, the first cause step is not an alarm, or the closing steps do not end with the log and known-bug searches.
7. Run the retrieval check ([`benchmark/runner/retrieval_check.py`](../../benchmark/runner/retrieval_check.py)) before and after. A new flow must not lower the reading-set recall or lose a main file.

## Worked example

The VM folder flow, shortened. Its full text is [`vm-folder-slow`](../../ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md). A folder has no counters, so its problem steps read its members.

```mermaid
flowchart TD
  subgraph Problem
    S1[1. VM Performance of each member]
    S2[2. Sub-metric of each member that is not green]
  end
  S1 & S2 --> S3[3. Active alerts]
  S3 --> S4[4. Shared object below the Guest OS]
  S4 --> S5[5. Shared factor inside the VMs]
  S5 --> S6[6. Tasks and events of known impact]
  S6 --> S7[7. Catch-all events and tasks]
  S7 --> S8[8. Log]
  S8 --> S9[9. Known bug]
```

| Steps | Phase | What they do |
|---|---|---|
| 1 and 2 | Problem | Read one metric each, in any order, then read both results. |
| 3 | Cause | Read the alerts first. |
| 4 and 5 | Cause | Look for what the slow VMs share, below and inside the Guest OS. |
| 6 | Cause | Read the tasks and events whose impact is known. |
| 7 to 9 | Closing | Catch-all events and tasks, the vCenter log, the known-bug search. The same three for every object. |

In the `steps` data, step 1 reads `phase: problem`, `kind: metric`, a `metric` and a `test`; step 3 reads `phase: cause`, `kind: alarm`; step 9 reads `phase: closing`, `kind: known-bug`. Every entry's `then` equals the arrows of the chart.

## Flows that follow the standard
- The eight flows: VM, ESXi host, cluster, resource pool, datastore, VM folder, port group, distributed switch.
