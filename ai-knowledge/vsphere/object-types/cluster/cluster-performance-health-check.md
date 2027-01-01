# Cluster: performance health check

## Purpose
- Prevents slowness of one cluster. No user complains and no problem is known. The check looks for what can make it slow later.
- A cluster is a set of ESXi hosts and performs by the same definition: none of its VMs faces contention ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). Phase 1 reads that, and the other phases look for what can break it.
- It is the performance check of [`vsphere/object-types/cluster/cluster-health-check`](cluster-health-check.md), which covers the other pillars. It also runs on its own.
- If users report slowness, do not start here. Open [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md), which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 Cluster Performance (%)"]
    S13["1.3 CPU problem"]
    S14["1.4 Memory problem"]
    S15["1.5 Storage problem"]
    S16["1.6 Network problem"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the score"]
    S22["2.2 Trend of Cluster Risk"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 ESXi power policy of the hosts"]
    S32["3.2 BIOS power profile and C-states"]
    S33["3.3 DRS settings and rules"]
    S34["3.4 Resource pools"]
    S35["3.5 EVC mode"]
    S36["3.6 Host differences"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S15 ~~~ S16 ~~~ S21 ~~~ S22 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T(["Details: Cluster is slow"])
  S12 -->|not green| T(["Details: Cluster is slow"])
  S13 -->|problem| T(["Details: Cluster is slow"])
  S14 -->|problem| T(["Details: Cluster is slow"])
  S15 -->|problem| T(["Details: Cluster is slow"])
  S16 -->|problem| T(["Details: Cluster is slow"])
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  class T detail
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Report in this order: the problem and what the slow flow found, the early signs, the settings, then the tasks, events, logs and known bugs. Say that the object is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked.

### 1. Rule out a problem
Read only the first phase of each technology flow, and do not open the flows that it names. This phase asks only if something is slow now. Open the slow flow also when the technology flow says that this object is not the cause. If a step finds a problem, open the cluster slow flow once. Then do phases 2 to 4 of this flow.

1.1 Active alerts (ClusterComputeResource).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the cluster, its hosts and its datastores.
   - If an alert is about performance, open the flow → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 Cluster Performance (%) (ClusterComputeResource).
   - Read Cluster Performance (%) and its colour band. See [`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md).
   - If it is not green, open the flow → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md).

1.3 CPU problem (ClusterComputeResource).
   - Read phase 1 of [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](../../technology/cpu/troubleshooting/cluster-cpu-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, or the host speed is far below the base frequency, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md).

1.4 Memory problem (ClusterComputeResource).
   - Read phase 1 of [`vsphere/technology/memory/cluster-memory-slow`](../../technology/memory/cluster-memory-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md).

1.5 Storage problem (ClusterComputeResource).
   - Read phase 1 of [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../../technology/storage/troubleshooting/cluster-storage-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md).

1.6 Network problem (ClusterComputeResource).
   - Read phase 1 of [`vsphere/technology/network/cluster-network-slow`](../../technology/network/cluster-network-slow.md), the phase Problem. It names the readings and their limits.
   - Read its step 1.1 only. The next step looks for what the affected hosts share.
   - If a reading is above its row, or a vmnic is near its link speed, there is a problem. Open the flow → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md).

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit. Read the signs before the settings.

2.1 Trend of the score (ClusterComputeResource).
   - Compare the present Cluster Performance (%) with its median over a longer period, such as the last month. On the first check, or when the date of the last check is not known, read the last month. The limit is the row `change-cluster-performance`. See [`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md).
   - If the score is still green and moved down by the row or more, it is an early sign. Name the sub-metric that moved.

2.2 Trend of Cluster Risk (ClusterComputeResource).
   - Compare the present Cluster Risk (%) with its median over a longer period. The limit is the row `change-cluster-risk`. See [`vsphere/object-types/cluster/models/cluster-risk`](models/cluster-risk.md).
   - If it moved to a worse value by the row or more, it is an early sign, also when Cluster Performance (%) is green. No VM waits today, and the next peak can change that. Advise the VMware admin to add no VM before the settings and the load are read.

### 3. Settings
Do this phase in every case. Each step asks if the setting can cause slowness when the load grows. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded. If there is no problem now, give the advice as a normal planned change, and do not call the setting a cause.

3.1 ESXi power policy of the hosts (HostSystem).
   - Read the power policy of each host.
   - If a host has Low Power, or a policy that its peers do not have, it is a finding. Advise the VMware admin to set the same policy on all the hosts: Balanced, unless the workload needs another. See [`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md).

3.2 BIOS power profile and C-states (HostSystem).
   - Read the power profile and the C-state settings in the BIOS of each host.
   - If a host differs from its peers, or the profile is not OS controlled, it is a finding. Advise the VMware admin to set the BIOS of every host to OS controlled, with the same settings. See [`vsphere/object-types/esxi/configuration/bios-settings`](../esxi/configuration/bios-settings.md).

3.3 DRS settings and rules (ClusterComputeResource).
   - Read the automation level of DRS, the VMs with an override, and the VM-host and VM-VM rules.
   - If DRS is off or in manual mode, it is a finding. Advise the VMware admin to let DRS move the VMs by itself, or to keep room for a peak on every host.
   - If a VM has an override with no recorded reason, it is a finding. Advise the VMware admin to remove the override.
   - If a rule ties many VMs to few hosts, it is a finding. No source gives a number for it, so name the rule, its VMs and its hosts. Advise the VMware admin to review the rule with its owner. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md), sections DRS and Cluster variants.

3.4 Resource pools (ResourcePool).
   - Read the limit of each pool of the cluster. If a pool has a limit that no contract sets, it is a finding. Advise the VMware admin to raise it, or to remove it.
   - Read what stands at the same level as each pool. If a VM does, it is a finding. Advise the VMware admin to move the VMs, so that each level holds only pools or only VMs. See [`vsphere/object-types/resource-pool/resource-pool-design`](../resource-pool/resource-pool-design.md). The full check of a pool is its own performance health check.

3.5 EVC mode (ClusterComputeResource).
   - Compare the EVC mode (Enhanced vMotion Compatibility) of the cluster with the newest mode that all its hosts support.
   - If the mode is behind, it is a finding. Advise the VMware admin to raise it to that mode. Each running VM keeps its old mode until it is powered off and on. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md), section EVC mode.

3.6 Host differences (HostSystem).
   - Compare the CPU model, the BIOS, the drivers, the firmware, the storage and the networks of the hosts.
   - If a host differs, it is a finding. Advise the VMware admin to give it the settings and the versions of its peers. A different CPU model stays until the next hardware change. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../esxi/configuration/esxi-configuration-review.md), section Consistency within a cluster.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. A cluster has no log of its own. The components that act for it have one. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (ClusterComputeResource).
   - Search the vCenter tasks of the cluster and its hosts for a change: DRS, HA, the EVC mode, a rule, a host that was added or removed, a host in maintenance mode.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (ClusterComputeResource).
   - Search the vCenter events of the cluster and its hosts for an HA failover or restart, and for a host that disconnected or lost a path. If one happened, it is a finding, also when the cluster recovered.
   - Count the vMotions. If there are many more than before, it is an early sign. See [`vsphere/object-types/cluster/metrics/vm-operations`](metrics/vm-operations.md) and [`sp5-framework/outputs/daily-health-check-dashboards`](../../../sp5-framework/outputs/daily-health-check-dashboards.md).

4.3 Logs (ClusterComputeResource).
   - Search the vCenter Server log for the DRS and HA entries of the cluster, and the HA agent log of its hosts, the master host first. Read the errors and warnings. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, or no search result is given, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (ClusterComputeResource).
   - Search the Broadcom knowledge base for performance bugs of the vCenter and ESXi builds, DRS and HA, and of the drivers and the firmware of the hosts.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Misconceptions
- "Cluster Performance (%) is green, so the settings are right" → the score measures contention only. A host with a low frequency or an old EVC mode does not show in it.
- "DRS balances the cluster, so the hosts can differ" → DRS moves the VMs, and each move to a different host changes how the VM performs.
- "The performance health check passed, so the cluster is healthy" → it is one of five checks. The cluster health check reads the others.

## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-performance-health-check
retriever_guide: health-check
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
steps:
- step: '1.1'
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the cluster, its hosts and its datastores
  object: ClusterComputeResource
  handoffs:
  - flow: vsphere/object-types/cluster/cluster-slow
- step: '1.2'
  phase: rule-out
  kind: metric
  object: ClusterComputeResource
  metric: Cluster Performance (%)
  test:
    compare: the colour bands of Cluster Performance (%)
  handoffs:
  - flow: vsphere/object-types/cluster/cluster-slow
- step: '1.3'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/cluster/cluster-slow
- step: '1.4'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/memory/cluster-memory-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/cluster/cluster-slow
- step: '1.5'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/storage/troubleshooting/cluster-storage-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/cluster/cluster-slow
- step: '1.6'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/network/cluster-network-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/cluster/cluster-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: ClusterComputeResource
  metric: Cluster Performance (%)
  test: change-cluster-performance
- step: '2.2'
  phase: early-sign
  kind: metric
  object: ClusterComputeResource
  metric: Cluster Risk (%)
  test: change-cluster-risk
- step: '3.1'
  phase: setting
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  expected: Balanced on every host, unless the workload needs High Performance
- step: '3.2'
  phase: setting
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  expected: OS controlled, and the same on every host
- step: '3.3'
  phase: setting
  kind: setting
  object: ClusterComputeResource
  path: DRS configuration and rules
  compare: the cluster configuration review
- step: '3.4'
  phase: setting
  kind: setting
  object: ResourcePool
  path: the resource pools of the cluster, their limits, and VMs at the same level as a pool
  compare: the design of the resource pool
- step: '3.5'
  phase: setting
  kind: setting
  object: ClusterComputeResource
  path: summary.currentEVCModeKey, and EVC CPU Mode (column of the VMs tab; runtime.minRequiredEVCModeKey is the nearest property of the vSphere API) for its VMs
  compare: the newest EVC mode that all the hosts support (the oldest summary.maxEVCModeKey of the hosts)
- step: '3.6'
  phase: setting
  kind: setting
  object: HostSystem
  path: Storage and network connectivity, BIOS, drivers and firmware
  compare: the other hosts of the cluster
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the cluster - a change of DRS, HA, EVC or a rule, a host added or removed, and every task that ended in error
  object: ClusterComputeResource
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the cluster - an HA failover or restart, a host that disconnected or lost a path, many more vMotions than before
  object: ClusterComputeResource
- step: '4.3'
  phase: change
  kind: log
  file: the vCenter Server log (vpxd) for the cluster and the HA agent log (fdm) of its hosts
  object: ClusterComputeResource
  keywords: DRS and HA errors and warnings that are new or more frequent since the last health check
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: vCenter and ESXi build, DRS, HA, driver, firmware, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/cluster/cluster-performance
- vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
- vsphere/technology/memory/cluster-memory-slow
- vsphere/technology/storage/troubleshooting/cluster-storage-slow
- vsphere/technology/network/cluster-network-slow
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/architecture/tasks-and-events
- vsphere/object-types/cluster/metrics/vm-operations
- sp5-framework/outputs/daily-health-check-dashboards
- vsphere/architecture/log-files
related:
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/cluster/cluster-health-check
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```
