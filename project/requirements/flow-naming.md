# Requirements: name each flow by its slow object

Specification only. Nothing is renamed or built until the author approves this plan. These requirements belong to milestone M4 in the workspace's [ROADMAP.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/ROADMAP.md). The author's words are in the workspace's [record of 2026-12-21](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-21-slow-naming.md).

## Opinion

Agree. Reasons:
- A user reports a symptom: "the cluster is slow". Contention is one cause among several, and the file name `cluster-vm-contention` states a cause before the check has found it. Flows start from the symptom ([project/knowledge-rules/flows.md](https://github.com/e1-rahabok/agent-e2/blob/main/project/knowledge-rules/flows.md)).
- The author's case is right and the current file cannot show it. A host that power management holds at a low frequency keeps its VMs running, with no Ready or Co-stop, at a lower speed. Cluster Performance (%) is built from contention, so it stays green. The VM CPU knowledge already holds this pattern ([run-vs-used](https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/metrics/comparisons/run-vs-used.md)); the cluster flow has no step for it.
- One word, "slow", makes the names predictable for the reader, for the retriever and for the Level 1 drawing.
- Not every object has a "slow" flow today, and some named flows are not entry flows. The technology flows were first kept under their cause names. The author's ruling of 2026-12-22 renames them: see R-E2-062 in [flow-structure.md](flow-structure.md).

## What exists today

| Object | Entry flow today | Under the rule |
|---|---|---|
| VM | `vm/troubleshooting/vm-slow` | Stays. |
| Guest OS | `ms-windows-slow`, `linux-os-slow` | Stay. The VM flow's step 2.1 picks one; no `guest-os-slow` file. |
| Cluster | `cluster/cluster-vm-contention` | Rename to `cluster-slow`; add the speed path. |
| ESXi host | none (`esxi-health-check`, `esxi-cpu-slow`, `esxi-memory-slow`, `esxi-storage-slow` are separate flows) | New `esxi-slow`. |
| Resource pool | none (`resource-pool-cpu-slow`, `resource-pool-design`) | New `resource-pool-slow`. |
| Datastore | none (`esxi-storage-slow`, `datastore-space-headroom`) | New `datastore-slow`. |
| Port group | none (`vm-network-slow`, ESXi error packets) | New `port-group-slow`. |
| VM folder | none | New `vm-folder-slow` in `vm-folder/`: a folder has no counter and no control, so the flow reads the counters of its VMs, finds what they share, and hands off to the Guest OS flow (the author, 2026-12-21, recorded in the workspace's [2026-12-21-vm-folder-slow.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-21-vm-folder-slow.md)). |

## Requirements

### R-E2-051 One naming rule: the object, then "slow"

Milestone: M4.

Why: a consistent word lets a user, the retriever and a drawing find the entry flow of an object without a lookup table.

Source: DESIGN-2; the author, 2026-12-21: "So it's a consistent English word."

- Given an object type that users call slow (VM, cluster, ESXi host, resource pool, datastore, port group)
- When its entry troubleshooting flow is named
- Then the file is `ai-knowledge/vsphere/object-types/<object folder>/<object>-slow.md` (the rules check allows a `troubleshooting` kind folder only with two or more files, so a lone flow sits in the object folder, as `cluster-slow` does; `vm-slow` stays in the `troubleshooting` folder of the VM), and the scope id in [`ai-knowledge/catalog/scope.yaml`](../../ai-knowledge/catalog/scope.yaml) is `<object>-slow`
- And the exact names are `vm-slow`, `cluster-slow`, `esxi-slow`, `resource-pool-slow`, `datastore-slow`, `port-group-slow`, `vm-folder-slow`; the Guest OS keeps `ms-windows-slow` and `linux-os-slow`
- And the flow's first check separates contention from speed, so that a slow object with no contention is not sent away as healthy
- And a technology flow stays as the detail that a "slow" flow hands off to; its name follows R-E2-062 (object, technology, "slow")
- And the rule is written in [`project/knowledge-rules/flows.md`](../knowledge-rules/flows.md), with the rules check enforcing the file name against the object

Test scenarios:
- T-E2-051a (anywhere, automated by the rules check, to write): a troubleshooting flow in an object folder whose file name does not match the rule fails the check.

### R-E2-052 The cluster flow gains a speed path: power management and host differences

Milestone: M4.

Why: contention is the work waiting; speed is the work running slower. Cluster Performance (%) reads only the first. When depth and breadth are green and the VMs are still slow, the cause is the speed of the hosts.

Source: DESIGN-2; the author, 2026-12-21, as in the record.

- Given a cluster whose VMs are slow in a window and whose contention rows (depth and breadth) are green
- When the `cluster-slow` flow runs
- Then a step after breadth reads the speed of each host in the window: the actual frequency against the base and the maximum frequency of that CPU (esxtop `%A/MPERF`; VM Run against Used, [run-vs-used](https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/metrics/comparisons/run-vs-used.md))
- And the causes are checked in this order: the ESXi host power policy, the BIOS power profile and C-state settings, then a power or thermal cap in the host's hardware log (links: [host-power-management](https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/configuration/host-power-management.md), [bios-settings](https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/configuration/bios-settings.md), [power-states](https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/concepts/power-states.md))
- And the configuration step names the host consistency check of R-E2-047 to R-E2-050, so a host whose power policy or BIOS differs from its peers shows as the group of one
- And the flow's chart, steps and `internal_derive` list agree, with the Mermaid boxes linking the new files
- And the misconception "Cluster Performance (%) is green, so the cluster is not slow" is added, marked up front
- And no number is invented: a threshold appears only as a row of [`ai-knowledge/catalog/thresholds-performance.yaml`](../../ai-knowledge/catalog/thresholds-performance.yaml) that carries a source. The catalog holds no frequency row today (checked 2026-12-21). Until one exists, the step states the comparison to the CPU's base and maximum frequency in words and gives no limit.

Test scenarios:
- T-E2-052a (anywhere, automated by the rules check): the flow's chart and steps agree, and every threshold it names has a catalog row.
- T-E2-052b (anywhere, run on the real model): twenty wordings of "cluster slow, nothing contended" with their neighbours, in [`benchmark/runner/screen_answer_check.yaml`](../../benchmark/runner/screen_answer_check.yaml); the table is reported before and after.

### R-E2-053 The other four "slow" flows are entry flows that hand off to the technology flows

Milestone: M4.

Why: a user of a host, a pool, a datastore or a port group starts from "it is slow", not from a metric.

Source: DESIGN-2; the author, 2026-12-21, as in the record.

- Given the names of R-E2-051
- When `esxi-slow`, `resource-pool-slow`, `datastore-slow` and `port-group-slow` are written
- Then each holds a short flow of the same shape as `vm-slow`: symptom, contention or speed, consumption, configuration, known bug, log
- And each step links the existing detail file instead of repeating it; no step states a VMware fact that no existing file states, and a fact that is missing is added to the right file in the same piece of work, with its source
- And each file is a scope entry with examples, and an entry in [`ai-knowledge/catalog/user-terms.yaml`](../../ai-knowledge/catalog/user-terms.yaml)

Test scenarios:
- T-E2-053a (anywhere, automated by the scope check): each new flow is in `scope.yaml`, in `user-terms.yaml` and linked from the health check of its object.

### R-E2-054 The migration keeps every link and measures retrieval before and after

Milestone: M4.

Why: a rename breaks links, the clickable boxes, the scope id, the old-id table and a benchmark question's main file. The retrieval check caps what the agent can answer, so a change to names needs its before and after number ([`CLAUDE-PROJECT.md`](../../CLAUDE-PROJECT.md), Validation).

Source: DESIGN-2.

- Given the plan below is approved
- When the rename and the new files are built
- Then each step is its own pull request, in this order, with `python3 project/tools/retrieval_check.py` run before the first and after each:
  1. Baseline, run on 2026-12-21: 252 of 291 questions complete with options (87%), 193 of 291 stem only (66%), main file missing on 0 and 14. These match the number the author quoted; [`project/plan.md`](../plan.md) shows 253 and is out of date.
  2. Specification: the rule in `flows.md` and the rules check; the requirements here. No rename.
  3. Rename `cluster-vm-contention` to `cluster-slow`, in the same folder (a kind folder with one file fails the rules check). One pull request updates: the file's `id`, title and metadata; the links and `internal_derive` entries in `vm-slow`, `cluster-alerts`, `cluster-health-check`, `cluster-utilization-vs-contention` and `vm-insufficient-resources-in-drs-cluster`; the chart link in `vm-slow` and `cluster-health-check`; `scope.yaml` (the id and flow of the cluster entry, and the `hands_off_to` of `vm-slow`; the Guest OS scope ids `windows-slow` and `linux-slow` stay as they are under the rule); `sp5-framework/performance/README.md`; [`REPOSITORY-MAP.md`](../../REPOSITORY-MAP.md); the needed-files line of benchmark question L4-113 (the old id is one of its four needed files; its main file is `cluster-health-check`, which does not change); [`harness/test_flow_executor.py`](../../harness/test_flow_executor.py) and [`project/tools/test_flow_map_diagram.py`](../tools/test_flow_map_diagram.py); [`project/plan.md`](../plan.md). A line in [`project/tools/moved_ids.yaml`](../tools/moved_ids.yaml) maps the old id to the new one, and its three older lines point to the new id.
  4. Add the speed path (R-E2-052).
  5. Add the four new flows (R-E2-053), one pull request each.
- And private-cloud-manager's `scenario-stories.yaml` name the old id: it gets its own pull request after step 3 merges. The Level 1 drawing is now [`sp5-framework/performance/performance-level-1`](../../ai-knowledge/sp5-framework/performance/performance-level-1.md) and names the new id. isvara's generated files (`search-terms.json`, the export records, `dashboard-files.json`) are not edited by hand: they refresh from Agent E2's export at the next pinned commit.
- And these files hold the old id and stay as history, not edited: the benchmark result files (`answers.csv`, `meta_*.json`), agent-e2's [`project/question-bank-audit-2026-11-15.md`](../question-bank-audit-2026-11-15.md) and the workspace's `spec/author-input/2026-12-21-performance-level-1-diagram.md`.
- And each pull request passes QA by a thread other than the builder.

Test scenarios:
- T-E2-054a (anywhere, automated by the rules check): no active file uses the old id.
- T-E2-054b (anywhere, automated by `retrieval_check.py`): complete reading sets after each step are not lower than the baseline; a drop is explained or the step is reverted.

## What rests on Internet sources only

- The order of the power causes (ESXi policy, BIOS profile) and the use of `%A/MPERF` come from existing knowledge files that cite Performance Best Practices for vSphere 9.1 (revision 20260624): [host-power-management](https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/configuration/host-power-management.md) and [power-states](https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/concepts/power-states.md).
- `power-states` says firmware thermal management sets the frequency of each core. It does not say that a server power cap, set in the management controller (iDRAC, iLO), holds all cores at a lower frequency when the power supplies are short.
- That second part rests on one Internet source found by search on 2026-12-21 and not yet read in full: Broadcom KB article [All hosts are running at a reduced CPU clock speed](https://knowledge.broadcom.com/external/article/431738). Step 4 of R-E2-054 adds it to `host-power-management`, with the article read in full and its revision date recorded, and marks it in `review_notes` as to check. Until then the speed path states the cause as a possibility.
- The list of settings for the host consistency check (R-E2-049) already marks its Internet rows `unverified`.
