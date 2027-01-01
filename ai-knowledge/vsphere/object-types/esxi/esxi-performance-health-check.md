# ESXi host: performance health check

## Purpose
- Prevents slowness of one ESXi host. No user complains and no problem is known. The check looks for what can make it slow later.
- Performing means that none of the VMs of the host faces contention ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). Phase 1 reads that, and the other phases look for what can break it.
- It is the performance check of [`vsphere/object-types/esxi/esxi-health-check`](esxi-health-check.md), which covers the other pillars. It also runs on its own.
- If users report slowness, do not start here. Open [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md), which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 ESXi Performance (%)"]
    S13["1.3 CPU problem"]
    S14["1.4 Memory problem"]
    S15["1.5 VM memory problem"]
    S16["1.6 Storage problem"]
    S17["1.7 Network problem"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the score"]
    S22["2.2 Trend of the CPU load"]
    S23["2.3 Link speed of each vmnic"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 ESXi power policy"]
    S32["3.2 BIOS power profile and C-states"]
    S33["3.3 Hyper-Threading"]
    S34["3.4 Host against its peers"]
    S35["3.5 Storage paths"]
    S36["3.6 Advanced settings"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S15 ~~~ S16 ~~~ S17 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T(["Details: ESXi host is slow"])
  S12 -->|not green| T(["Details: ESXi host is slow"])
  S13 -->|problem| T(["Details: ESXi host is slow"])
  S14 -->|problem| T(["Details: ESXi host is slow"])
  S15 -->|problem| T(["Details: ESXi host is slow"])
  S16 -->|problem| T(["Details: ESXi host is slow"])
  S17 -->|problem| T(["Details: ESXi host is slow"])
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  class T detail
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Report in this order: the problem and what the slow flow found, the early signs, the settings, then the tasks, events, logs and known bugs. Say that the object is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked.

### 1. Rule out a problem
Read only the first phase of each technology flow, and do not open the flows that it names. This phase asks only if something is slow now. Open the slow flow also when the technology flow says that this object is not the cause. If a step finds a problem, open the host slow flow once. Then do phases 2 to 4 of this flow.

1.1 Active alerts (HostSystem).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the host, its datastores and its network. Include the hardware alarms.
   - If an alert is about performance, open the flow → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 ESXi Performance (%) (HostSystem).
   - Read ESXi Performance (%) and its colour band. See [`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md).
   - If it is not green, open the flow → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md).

1.3 CPU problem (HostSystem).
   - Read phase 1 of [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, or the host speed is far below the base frequency, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md).

1.4 Memory problem (HostSystem).
   - Read phase 1 of [`vsphere/technology/memory/esxi-memory-slow`](../../technology/memory/esxi-memory-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md).

1.5 VM memory problem (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md), the phase Problem, for the VMs with the highest readings. It names the readings and their limits.
   - If a reading leads to the next phase of that flow, there is a problem. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md).
   - If the paging of the Guest OS is not known, the balloon alone is no problem yet. Report that the paging is not known.

1.6 Storage problem (HostSystem).
   - Read phase 1 of [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md).

1.7 Network problem (HostSystem).
   - Read phase 1 of [`vsphere/technology/network/esxi-network-slow`](../../technology/network/esxi-network-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading leads to the next phase of that flow, there is a problem. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md).

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit. Read the signs before the settings.

2.1 Trend of the score (HostSystem).
   - Compare the present ESXi Performance (%) with its median over a longer period, such as the last month. On the first check, or when the date of the last check is not known, read the last month. The limit is the row `change-esxi-performance`. See [`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md).
   - If the score is still green and moved down by the row or more, it is an early sign. Name the sub-metric that moved.

2.2 Trend of the CPU load (HostSystem).
   - Read the thread utilization in ESXi CPU Utilization, now and over a longer period. See [`vsphere/technology/cpu/metrics/host/utilization`](../../technology/cpu/metrics/host/utilization.md). The limit is the row `flow-host-cpu-busy`.
   - If it rises toward the row while no VM waits, it is an early sign.

2.3 Link speed of each vmnic (HostSystem).
   - Compare the negotiated speed of each physical adapter with its configured speed.
   - If the actual speed is lower, it is an early sign. Advise the network team to test the cable, the transceiver and the switch port. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md), section Network connectivity.

### 3. Settings
Do this phase in every case. Each step asks if the setting can cause slowness when the load grows. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded. If there is no problem now, give the advice as a normal planned change, and do not call the setting a cause. If two findings are on the same resource, such as a rising CPU load and Hyper-Threading turned off, give the advice for the setting first.

3.1 ESXi power policy (HostSystem).
   - Read the power policy of the host.
   - If it is Low Power, or a Custom policy that lowers the frequency, it is a finding. Advise the VMware admin to set it to Balanced. See [`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md).

3.2 BIOS power profile and C-states (HostSystem).
   - Read the power profile and the C-state settings in the BIOS.
   - If the profile is not OS controlled, it is a finding. Advise the VMware admin to set the BIOS to OS controlled. See [`vsphere/object-types/esxi/configuration/bios-settings`](configuration/bios-settings.md).

3.3 Hyper-Threading (HostSystem).
   - Read if Hyper-Threading is present and turned off.
   - If it is off, it is a finding. Ask the security team if it was turned off for a side-channel risk. If it was not, advise the VMware admin to turn it on in the BIOS and in `VMkernel.Boot.hyperthreading`, and then to restart the host. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md), section CPU.

3.4 Host against its peers (HostSystem).
   - Compare the BIOS version, the drivers and the firmware with the other hosts of the cluster and with the compatibility guide.
   - If the host differs, it is a finding. Advise the VMware admin to give the host the versions of its peers, when the compatibility guide lists them. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md), section Consistency within a cluster.

3.5 Storage paths (HostSystem).
   - Read the multipathing policy and the count of the paths of each storage device.
   - If the policy or the count differs from the other hosts, or a device has one path, it is a finding. Advise the VMware admin and the storage team to give every host the same policy and the same paths, with at least two paths for each device. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md), section Storage connectivity.

3.6 Advanced settings (HostSystem).
   - List the advanced settings that differ from the default.
   - If one has no recorded reason, it is a finding. Advise the VMware admin to set it back to the default, or to record the reason. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md), section Advanced settings and management.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. A host has logs of its own. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (HostSystem).
   - Search the vCenter tasks of the host for a change: maintenance mode, an ESXi update, a reconfiguration. An update can also change the drivers.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (HostSystem).
   - Search the vCenter events of the host for a lost path, a lost datastore connection, a hardware sensor event and a disconnect from vCenter.
   - If one of them happened, it is a finding, also when the host recovered. If it repeats, report how often.

4.3 Logs (HostSystem).
   - Search the vmkernel log, the hostd log and the vobd log of the host for errors and warnings. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report.
   - Search the vmkernel log for "TSC disabled as reference timer", from the last start of the host. The TSC is the time stamp counter of the CPU. If the line is there, it is a finding: an application that reads the time very often can become slow on this host. Compare the ESXi release and the hardware with Broadcom KB 321363.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, or no search result is given, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (HostSystem).
   - Search the Broadcom knowledge base for performance bugs of the ESXi build, the drivers and the firmware.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Misconceptions
- "ESXi Performance (%) is green, so there is nothing to check" → the score measures contention only. A power policy that lowers the frequency does not show in it.
- "The host recovered from the lost path, so it is closed" → the event is the warning. Find out why the path was lost.
- "The performance health check passed, so the host is healthy" → it is one of five checks. The host health check reads the others.

## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-performance-health-check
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
- HostSystem
steps:
- step: '1.1'
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the host, its datastores and its network. Include the hardware alarms
  object: HostSystem
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
- step: '1.2'
  phase: rule-out
  kind: metric
  object: HostSystem
  metric: ESXi Performance (%)
  test:
    compare: the colour bands of ESXi Performance (%)
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
- step: '1.3'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
- step: '1.4'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/memory/esxi-memory-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
- step: '1.5'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/memory/vm-memory-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
- step: '1.6'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
- step: '1.7'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/network/esxi-network-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: HostSystem
  metric: ESXi Performance (%)
  test: change-esxi-performance
- step: '2.2'
  phase: early-sign
  kind: metric
  object: HostSystem
  metric: ESXi CPU Utilization
  test: flow-host-cpu-busy
- step: '2.3'
  phase: early-sign
  kind: setting
  object: HostSystem
  path: the negotiated speed of each vmnic
  compare: the configured speed and the other hosts of the cluster
- step: '3.1'
  phase: setting
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  expected: Balanced, unless the workload needs High Performance
- step: '3.2'
  phase: setting
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  expected: OS controlled
- step: '3.3'
  phase: setting
  kind: setting
  object: HostSystem
  path: Hyper-Threading state in the BIOS and in ESXi
  expected: on, unless a workload proved otherwise
- step: '3.4'
  phase: setting
  kind: setting
  object: HostSystem
  path: BIOS version, drivers and firmware
  compare: the other hosts of the cluster and the compatibility guide
- step: '3.5'
  phase: setting
  kind: setting
  object: HostSystem
  path: the multipathing policy and the number of paths of each storage device
  compare: the other hosts of the cluster
- step: '3.6'
  phase: setting
  kind: setting
  object: HostSystem
  path: the advanced settings that differ from the default
  compare: the standard of the organisation
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the host - maintenance mode, an ESXi update, a reconfiguration, and every task that ended in error
  object: HostSystem
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the host - a lost path, a lost datastore connection, a hardware sensor event, a disconnect from vCenter
  object: HostSystem
- step: '4.3'
  phase: change
  kind: log
  file: vmkernel log, hostd log and vobd log of the host
  object: HostSystem
  keywords: errors and warnings that are new or more frequent since the last health check; "TSC disabled as reference timer" since the last start of the host
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: ESXi build, driver, firmware, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/esxi/esxi-performance
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/technology/network/esxi-network-slow
- vsphere/technology/cpu/metrics/host/utilization
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/architecture/tasks-and-events
- vsphere/architecture/log-files
related:
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/esxi/esxi-health-check
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```
