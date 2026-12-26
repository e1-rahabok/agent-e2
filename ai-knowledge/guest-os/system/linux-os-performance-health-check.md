# Linux: performance health check

## Purpose
- Prevents slowness of one Linux Guest OS. No user complains and no problem is known. The check looks for what can make it slow later.
- It covers performance only. Agent E2 has no health check of the other pillars for this object yet, so say that they were not checked.
- If users report slowness, do not start here. Open [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md), which looks for the cause of a problem that exists.
- The Guest OS and the VM are separate. This flow reads the inside of the Guest OS. The check of the VM below it is [`vsphere/object-types/vm/vm-performance-health-check`](../../vsphere/object-types/vm/vm-performance-health-check.md).

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 Guest OS Performance (%)"]
    S13["1.3 CPU queue"]
    S14["1.4 Disk queue"]
    S15["1.5 Paging"]
    S16["1.6 Receive drops"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the score"]
    S22["2.2 Trend of the free memory"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 Version and type"]
    S32["3.2 Drivers"]
    S33["3.3 Clock source"]
    S34["3.4 Huge page setting"]
    S35["3.5 Audit rules"]
    S36["3.6 Agents"]
    S37["3.7 Memory limit of the application"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S15 ~~~ S16 ~~~ S21 ~~~ S22 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S37 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T["Linux is slow"]
  S12 -->|not green| T["Linux is slow"]
  S13 -->|high| T["Linux is slow"]
  S14 -->|high| T["Linux is slow"]
  S15 -->|high with a disk queue| T["Linux is slow"]
  S16 -->|confirmed drops| T["Linux is slow"]
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds.

### 1. Rule out a problem
If a step finds a problem, open the Linux slow flow once. Then do phases 2 to 4 of this flow. The limits are the rows of the Guest OS in `catalog/thresholds-performance`. VMware Tools delivers these readings. Without VMware Tools, say that they are not known.

1.1 Active alerts (VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the Guest OS and its VM.
   - See [`guest-os/guest-os-alerts`](../guest-os-alerts.md).
   - If an alert is about performance, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 Guest OS Performance (%) (VirtualMachine).
   - Read Guest OS Performance (%) and its colour band. See [`guest-os/system/guest-os-performance`](guest-os-performance.md).
   - If it is not green, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md).
   - If it is green, still do the next steps. Reason: the score has no network reading, and one bad counter can hide in a green score.

1.3 CPU queue (VirtualMachine).
   - Read the Guest OS CPU Run Queue. The limit is the row `Guest OS/Guest CPU Run Queue per vCPU`. The metric of VCF Operations is already per vCPU. See [`guest-os/cpu/metrics/run-queue`](../cpu/metrics/run-queue.md).
   - If it is worse than green in its row, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md).

1.4 Disk queue (VirtualMachine).
   - Read the Guest OS Disk Queue. The limit is the row `Guest OS/Guest Disk Queue`. See [`guest-os/storage/disk-queue`](../storage/disk-queue.md).
   - If it is worse than green in its row, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md).

1.5 Paging (VirtualMachine).
   - Read the page-out rate, a sub-metric of Guest OS Performance (%). The limit is the row `Guest OS/Guest Page-Out Rate`.
   - If it is worse than green in its row and the disk queue is high too, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md). Reason: paging alone does not always mean that memory is short.

1.6 Receive drops (VirtualMachine).
   - Read the receive drops in VM Network Packets Dropped. How to confirm a receive drop is in [`vsphere/technology/network/vm-network-slow`](../../vsphere/technology/network/vm-network-slow.md), phase 1.
   - If the drops are confirmed, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md). Reason: the receive ring of the guest is full, and its cause is inside the Guest OS.

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit.

2.1 Trend of the score (VirtualMachine).
   - Compare the present Guest OS Performance (%) with its median over a longer period. The limit is the row `change-guest-os-performance`.
   - If the score is still green and moved down by the row or more, it is an early sign. Name the sub-metric that moved.

2.2 Trend of the free memory (VirtualMachine).
   - Read the free memory, a sub-metric of Guest OS Performance (%), now and over a longer period. The limit is the row `Guest OS/Guest Free Memory`.
   - If it keeps falling toward its row, it is an early sign. Low free memory alone is no problem yet.

### 3. Settings
Do this phase in every case. Each step asks if the setting can cause slowness when the load grows. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded.

3.1 Version and type (Guest OS).
   - Read the version and the patch level of Linux. Compare them with the standard of the organisation.
   - Compare the Guest OS type that is configured in vCenter with the one that VMware Tools reports.
   - If the version is outdated, or the two types differ, it is a finding. See [`guest-os/system/guest-os-configuration-review`](guest-os-configuration-review.md).

3.2 Drivers (Guest OS).
   - Read the drivers of the storage controller and the network adapter.
   - If PVSCSI or VMXNET3 is not used where it fits, it is a finding. See [`guest-os/system/guest-os-configuration-review`](guest-os-configuration-review.md), and [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md).

3.3 Clock source (Guest OS).
   - Read the current clock source.
   - If it is `hpet` or `acpi_pm`, it is a finding. Reason: each read of the time is then a system call, and an application that reads the time very often becomes slow. The step Clock source of the Linux slow flow says how to find the reason.

3.4 Huge page setting (Guest OS).
   - Read the active values, the ones in brackets, of `enabled` and `defrag`.
   - If `enabled` is not `never` and `defrag` is `always`, compare it with the advice of the application vendor. If the vendor advises another value, it is a finding. Reason: each application that gets huge pages can wait while the kernel makes a free block.

3.5 Audit rules (Guest OS).
   - List the audit rules with `auditctl -l`. Read `backlog` and `backlog_limit` in `auditctl -s`.
   - If there are many system call rules that one rule could replace, it is a finding. Reason: Linux evaluates each of them for each system call of every program. The security team decides if a rule changes.
   - If `backlog` is near `backlog_limit`, it is a finding. Reason: above the limit, a program that causes an audit event waits.

3.6 Agents (Guest OS).
   - List the agents and their total footprint.
   - If two agents do the same work, or an agent is not meant to be on this VM, it is a finding. Reason: agents add up, and they add up on every VM. See [`guest-os/system/guest-os-configuration-review`](guest-os-configuration-review.md), section Checks.

3.7 Memory limit of the application (Guest OS).
   - Read the memory limit of the application, such as the JVM heap or the database memory. Compare it with the memory of the Guest OS.
   - If the limit is larger than what the Guest OS can give, it is a finding. Reason: once the application fills it, the Guest OS pages and the application waits on the disk. See [`guest-os/system/guest-os-configuration-review`](guest-os-configuration-review.md).

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. vCenter records the tasks and events of the VM. What happens inside Linux is in the logs of Linux. See [`vsphere/architecture/tasks-and-events`](../../vsphere/architecture/tasks-and-events.md).

4.1 vCenter tasks (VirtualMachine).
   - Search the vCenter tasks of the VM of this Guest OS for a change: a reconfiguration, an upgrade of VMware Tools or the virtual hardware, a snapshot.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (VirtualMachine).
   - Search the vCenter events of the VM for a restart by HA, a restart of the Guest OS and a power operation that nobody asked for.
   - If one of them happened, it is a finding. Compare its time with the logs of the Guest OS.

4.3 Logs (Guest OS).
   - Search the system journal and the kernel log of Linux for errors and warnings, for example about drivers, disks and services that started or stopped.
   - Search the kernel log for lines with `clocksource` and `unstable`. If there is one, it is a finding. Reason: Linux writes there why it left the fast clock.
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report. Reason: almost all log lines are not useful.
   - If the meaning of a line is not known, give it to the administrator of Linux, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (Guest OS).
   - Search the knowledge base of the Linux vendor for known performance problems of the kernel version. Search the Broadcom knowledge base for those of the drivers and the VMware Tools version.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Order rationale
- The problem comes first. An object that is slow now needs its cause, and a list of settings delays it.
- The early signs come before the settings, because they show movement on this object. A setting shows only what is possible.
- The phases after the first run also when there is a problem. The next problem does not wait for this one.

## Interpretation
- Report in this order: the problem and what the slow flow found, then the early signs, then the settings, then the tasks, events, logs and known bugs.
- No problem and no finding → Linux is healthy for performance. Say that the VM below it and the other pillars were not checked.
- A finding in the Guest OS belongs to the team that owns the Guest OS. Tell the VMware admin which team that is, when it is known.

## Misconceptions
- "The load average is high, so Linux needs more vCPUs" → the load average also counts tasks that wait for the disk.
- "Huge pages are always faster" → an application can wait while the kernel makes a free block.
- "Linux is healthy, so the VM is" → the Guest OS cannot see what the VM waits for. The VM has its own check.

## Metadata
```yaml
id: guest-os/system/linux-os-performance-health-check
retriever_guide: health-check
scope: guest-os
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- linux
- vsphere
layer:
- guest-os
steps:
- step: '1.1'
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the Guest OS and its VM
  object: VirtualMachine
  handoffs:
  - flow: guest-os/system/troubleshooting/linux-os-slow
- step: '1.2'
  phase: rule-out
  kind: metric
  object: VirtualMachine
  metric: Guest OS Performance (%)
  test:
    compare: the colour bands of Guest OS Performance (%)
  handoffs:
  - flow: guest-os/system/troubleshooting/linux-os-slow
- step: '1.3'
  phase: rule-out
  kind: metric
  object: VirtualMachine
  metric: Guest OS CPU Run Queue
  test: Guest OS/Guest CPU Run Queue per vCPU
  handoffs:
  - flow: guest-os/system/troubleshooting/linux-os-slow
- step: '1.4'
  phase: rule-out
  kind: metric
  object: VirtualMachine
  metric: Guest OS Disk Queue
  test: Guest OS/Guest Disk Queue
  handoffs:
  - flow: guest-os/system/troubleshooting/linux-os-slow
- step: '1.5'
  phase: rule-out
  kind: metric
  object: VirtualMachine
  metric: Guest OS Performance (%)
  test: Guest OS/Guest Page-Out Rate
  handoffs:
  - flow: guest-os/system/troubleshooting/linux-os-slow
- step: '1.6'
  phase: rule-out
  kind: metric
  object: VirtualMachine
  metric: VM Network Packets Dropped
  test:
    compare: the ring-full count that confirms a receive drop
  handoffs:
  - flow: guest-os/system/troubleshooting/linux-os-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: Guest OS Performance (%)
  test: change-guest-os-performance
- step: '2.2'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: Guest OS Performance (%)
  test: Guest OS/Guest Free Memory
- step: '3.1'
  phase: setting
  kind: setting
  object: Guest OS
  path: Linux version and patch level, and the Guest OS type in vCenter
  compare: the standard of the organisation, and the type that VMware Tools reports
- step: '3.2'
  phase: setting
  kind: setting
  object: Guest OS
  path: the storage controller driver and the network adapter driver
  expected: PVSCSI and VMXNET3 where each fits
- step: '3.3'
  phase: setting
  kind: setting
  object: Guest OS
  path: /sys/devices/system/clocksource/clocksource0/current_clocksource
  expected: tsc
- step: '3.4'
  phase: setting
  kind: setting
  object: Guest OS
  path: /sys/kernel/mm/transparent_hugepage/enabled and defrag
  compare: the advice of the application vendor
- step: '3.5'
  phase: setting
  kind: setting
  object: Guest OS
  path: 'the audit rules: auditctl -l and auditctl -s'
  compare: the rules that the security team needs
- step: '3.6'
  phase: setting
  kind: setting
  object: Guest OS
  path: the agents for backup, security, monitoring and logs
  compare: the agents that this VM is meant to have
- step: '3.7'
  phase: setting
  kind: setting
  object: Guest OS
  path: 'the memory limit of the application: JVM heap or database memory'
  compare: the memory that the Guest OS can give
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the VM - a reconfiguration, an upgrade of VMware Tools or the virtual hardware, a snapshot, and every task that ended in error
  object: VirtualMachine
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the VM - a restart by HA, a restart of the Guest OS, a power operation that nobody asked for
  object: VirtualMachine
- step: '4.3'
  phase: change
  kind: log
  file: the system journal and the kernel log of Linux
  object: Guest OS
  keywords: errors and warnings that are new or more frequent since the last health check; "clocksource" with "unstable"
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: Linux distribution, kernel version, driver versions, VMware Tools version, performance
  source: The knowledge base of the Linux vendor and Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- guest-os/system/troubleshooting/linux-os-slow
- guest-os/guest-os-alerts
- guest-os/system/guest-os-performance
- guest-os/cpu/metrics/run-queue
- guest-os/storage/disk-queue
- vsphere/technology/network/vm-network-slow
- guest-os/system/guest-os-configuration-review
- vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices
- vsphere/architecture/tasks-and-events
related:
- guest-os/system/troubleshooting/linux-os-slow
- vsphere/object-types/vm/vm-performance-health-check
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```
