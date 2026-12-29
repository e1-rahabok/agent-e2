# Guest OS CPU queue is high

## Symptom
- The Guest OS run queue per vCPU is high: the row Guest CPU Run Queue per vCPU of Guest OS Performance (%) is yellow or worse, or the Guest OS CPU queue alert fired.
- Started from step 2.1.1 of [`guest-os/system/troubleshooting/ms-windows-slow`](../system/troubleshooting/ms-windows-slow.md) or [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md), which read the queue in step 2.1. They have asked whether the server is alone.
- The Guest OS is a separate realm: it cannot see the VM's waits, so the drill down goes below the guest, to the VM flow.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Queue per vCPU"]
    S12["1.2 Per vCPU time"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 In-guest cause"]
    S32["3.2 Wait below the guest"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S31 ~~~ S32
  S11 -->|queue above the green limit, flow started alone| Alone
  S21 -->|other servers of the application or folder have it too| TF(["Next object: VM folder is slow"])
  S21 -->|own cause| Cause
  S12 -->|some or every vCPU busy| Cause
  S32 -->|always| TV(["Next object: VM CPU slow"])
  S32 -->|VM clear| TN(["Details: Does this VM need more vCPUs?"])
  click TF "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md" "Does this VM need more vCPUs?" _blank
  class TV,TN,TF detail
```

## Checks

Do not reopen the flow that opened this one; return to it with the result.

Phase 2 follows phase 1 and comes before the Cause.

### 1. Problem

1.1 Queue per vCPU (Guest OS).
   - Start here. Read the row Guest CPU Run Queue per vCPU in `catalog/thresholds-performance`, group Guest OS contention, kb [`guest-os/system/guest-os-performance`](../system/guest-os-performance.md). VCF Operations already divides by the vCPU count; a PerfMon or `vmstat` total is divided first ([`guest-os/cpu/metrics/run-queue`](metrics/run-queue.md)).
   - Windows excludes running threads, so a sustained queue means threads wait for a vCPU. Linux includes running threads, so compare `r` with the vCPU count; a high Linux load average with idle vCPUs points to disk IO, because the load average counts tasks in uninterruptible sleep.
   - If the queue is above the green limit and the flow started on its own, → phase 2, after step 1.2.
   - At or below the green limit of the row, the queue is not the cause. If one thread or one vCPU is full, go on with Per vCPU time: a slow clock or a shared core is slow with a queue of 0. Otherwise return to the flow that opened this one.

1.2 Per vCPU time (Guest OS).
   - Windows: % Processor Time per vCPU ([`guest-os/cpu/metrics/processor-time`](metrics/processor-time.md)). Linux: user and system time per vCPU (`mpstat`).
   - A vCPU that ESXi has stopped looks busy to the guest ([`vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu`](../../vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu.md), section Frozen time).
   - If every vCPU is busy, → phase 3, Wait below the guest (after phase 2 when it ran).
   - If only some vCPUs are busy, → phase 3, both steps (after phase 2 when it ran): the second reads the wait of those vCPUs. More vCPUs do not help: the work is not parallel.
   - If no vCPU is busy and the queue is high, threads arrive in bursts. Report the thread design of the application. Do not add vCPUs.

### 2. Am I alone?
Do this phase only when Queue per vCPU is above the green limit and this flow started on its own. Windows slow and Linux slow have asked: use their result.

2.1 Am I alone? (Guest OS).
   - Read the row Guest CPU Run Queue per vCPU on the other servers of the application, or of the VM folder if it has no application object ([`vcf-operations/dashboards/business-applications`](../../vcf-operations/dashboards/business-applications.md)), same period. Leave out an idle server: queue green, CPU use low. A blocked server counts.
   - On the levels of the row, more than half of more than five above the first level is most servers. Below that, a group needs an excess over the background of a normal day (no background: two or more above most others; in a large set the concentration decides), one application, folder or setting in common, and one window. A share alone is no group. Up to five: a small set, say so.
   - Not alone (a group, most servers, or an outlier above the median of the group): → [`vsphere/object-types/vm-folder/vm-folder-slow`](../../vsphere/object-types/vm-folder/vm-folder-slow.md). A weak group or an outlier: the own cause runs too; most servers: only when that flow finds none. If it opened this flow, use its result and do not open it again. A group with only a setting in common opens no flow: phase 3 reads that setting on the affected servers too.
   - Own cause (alone, no group, or the folder flow found none that explains this server): → phase 3, when Per vCPU time shows a busy vCPU. Alone does not clear the folder.

### 3. Cause
Do this phase only when Per vCPU time shows that one, some or every vCPU is busy. When Am I alone? ran, also only when it finds that the cause is this server's, or the VM folder flow found no cause.

3.1 In-guest cause (Guest OS).
   - Do this step only when some vCPUs are busy and others idle.
   - Look for what fits a queue on some vCPUs: a process with processor affinity, interrupts that all go to one vCPU, a driver, or a spin lock. A thread that waits for a blocking lock leaves the queue: it gives slow work with a low queue.
   - Read the context switch rate against the bands of [`guest-os/cpu/metrics/context-switch`](metrics/context-switch.md). Privileged, DPC and Interrupt Time on Windows, or system time and interrupts on Linux, show kernel or driver work ([`guest-os/cpu/windows-cpu-scheduling`](windows-cpu-scheduling.md)). On Windows, a deferred procedure call (DPC) of a driver blocks every thread of its processor while it runs. Compare % DPC Time and % Interrupt Time of each vCPU with the Microsoft limits in [`guest-os/cpu/metrics/processor-time`](metrics/processor-time.md), section Driver work. Low kernel and interrupt time on the full vCPU puts the cause in the application.
   - For Linux interrupts, do step 2.6 of [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md).
   - Spreading interrupts or removing an affinity works at once. A manual setting is lost at a restart.

3.2 Wait below the guest (Guest OS, VirtualMachine).
   - Linux with the VM's steal clock shows the frozen time as Steal Time (`st` in `mpstat` and `top`): above 0 means that the wait is the VM's. Steal Time leaves out Overlap, so 0 does not clear the VM. Windows and Linux without the steal clock show nothing.
   - Open the VM flow at step 1.2, with the time window and the verdict "the queue points to the VM" → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md).
   - If the VM flow finds no wait, open the tree → [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../../vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md), which also checks the size ([`guest-os/system/guest-os-sizing`](../system/guest-os-sizing.md)).

## Metadata
```yaml
id: guest-os/cpu/guest-os-cpu-queue-high
retriever_guide: troubleshooting
scope: guest-os
technology:
- cpu
pillar:
- performance
product:
- windows
- linux
- vsphere
layer:
- guest-os
internal_derive:
- guest-os/cpu/metrics/run-queue
- guest-os/cpu/metrics/processor-time
- guest-os/cpu/metrics/context-switch
- guest-os/cpu/windows-cpu-scheduling
- guest-os/system/guest-os-performance
- guest-os/system/guest-os-sizing
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus
- guest-os/system/troubleshooting/linux-os-slow
related:
- guest-os/system/troubleshooting/ms-windows-slow
- guest-os/system/troubleshooting/linux-os-slow
- guest-os/guest-os-alerts
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: n/a
corrections: []
review_notes:
- 'To check: Section ''Checks'', step 2.2: Steal Time (`st`) needs the VM''s steal clock; `stealclock.enable`, hardware version 13 or later (guest-os-vs-vm-cpu).'
status: draft
```
