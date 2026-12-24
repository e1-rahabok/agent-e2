# Guest OS CPU queue is high

## Symptom
- The Guest OS run queue per vCPU is high: the row Guest CPU Run Queue per vCPU of Guest OS Performance (%) is yellow or worse, or the Guest OS CPU queue alert fired.
- Started from step 2.1.1 of [`guest-os/system/troubleshooting/ms-windows-slow`](../system/troubleshooting/ms-windows-slow.md) or [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md), which read the queue in step 2.1.
- The Guest OS is a separate realm. It cannot see the VM's waits: a vCPU that waits for a physical thread looks busy to the guest. The drill down goes below the guest, to the VM flow.

## Flow
```mermaid
flowchart TD
  S1[1. Queue per vCPU above the KPI level?]
  S1 -->|yes| S2[2. Per vCPU time: every vCPU busy?]
  S2 -->|one or some busy| S3[3. In-guest cause: locks, kernel, driver]
  S2 -->|every vCPU busy| S4[4. Wait below the guest]
  S3 --> S5[5. Guest OS logs]
  S5 --> S6[6. Vendor KB articles]
  S4 --> T4[VM CPU slow]
  click T4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
```

## Checks, in order
1. Queue per vCPU (Guest OS). The row Guest CPU Run Queue per vCPU in `catalog/thresholds-performance`, group Guest OS contention, kb [`guest-os/system/guest-os-performance`](../system/guest-os-performance.md). VCF Operations already divides by the vCPU count; a PerfMon or `vmstat` total is divided first ([`guest-os/cpu/metrics/run-queue`](metrics/run-queue.md)). Windows excludes running threads, so a sustained queue means threads wait for a vCPU. Linux includes running threads, so compare `r` with the vCPU count; a high Linux load average with idle vCPUs points to disk IO, because the load average counts tasks in uninterruptible sleep. At or below the green limit of the row → stop: CPU is not the cause. Above → step 2.
2. Per vCPU time (Guest OS). Windows: % Processor Time per vCPU ([`guest-os/cpu/metrics/processor-time`](metrics/processor-time.md)). Linux: user and system time per vCPU (`mpstat`). One vCPU busy and the rest idle, or only some busy → step 3. Every vCPU busy → step 4.
3. In-guest cause (Guest OS). The vCPUs are not all used, so the vCPU count is not the limit. Read the context switch rate against the bands of [`guest-os/cpu/metrics/context-switch`](metrics/context-switch.md). Privileged, DPC and Interrupt Time on Windows, or system time and interrupts on Linux, show kernel or driver work: locks, threads that cannot run in parallel, or a driver ([`guest-os/cpu/windows-cpu-scheduling`](windows-cpu-scheduling.md)). On Windows, a deferred procedure call (DPC) of a driver blocks every thread of its processor while it runs. Compare % DPC Time and % Interrupt Time of each vCPU with the Microsoft limits in [`guest-os/cpu/metrics/processor-time`](metrics/processor-time.md), section Driver work. On Linux, [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md) checks two causes of kernel time that this flow does not: network interrupt work and audit rules. If Linux slow opened this flow, it checks them later, so do not start it again. The cause is the application or the configuration. Adding vCPUs adds context switching. → step 5.
4. Wait below the guest (Guest OS, VirtualMachine). Every vCPU looks busy, and a vCPU frozen by Ready or Co-stop looks busy too ([`vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu`](../../vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu.md)). Linux with the VM's steal clock shows the frozen time as Steal Time (`st` in `mpstat` and `top`): above 0 for the window → the wait is the VM's. Windows and Linux without the steal clock show nothing. Open the VM flow with the time window from the Windows or Linux flow and the verdict "the queue points to the VM" → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md). The VM flow ends the investigation. When it finds no wait, the workload needs more vCPUs: [`guest-os/system/guest-os-sizing`](../system/guest-os-sizing.md).
5. Guest OS logs (Guest OS). Windows: the System and Application event logs in the window. Linux: the system journal and the kernel log in the window. Look for entries about CPU, drivers and services that started or stopped. The chance of a hit is low, because slowness seldom writes a log entry. → step 6.
6. Vendor KB articles (Guest OS). Search the Microsoft or distribution knowledge base for known issues of the Guest OS build, its drivers and VMware Tools. The list changes, so it is not in the knowledge base. The chance of a hit is low; the page may or may not yield a result.

## Order rationale
- The queue first: it is the primary Guest OS contention counter, and a low queue ends the flow.
- Per vCPU time next: it splits an in-guest cause from a wait below the guest, with one read.
- In-guest cause before logs and KB: counters give the cause; logs and KB only add what counters do not show.
- The VM last: it is the lower layer, and a drill down goes down.

## Interpretation
- Queue high, one vCPU busy, the rest idle: a thread that cannot run in parallel. More vCPUs do not help.
- Queue high, every vCPU busy, Steal Time above 0 on Linux: the VM waits for the host. The VM flow finds why.
- Queue high, every vCPU busy, no wait found in the VM flow: the workload demands more CPU than the VM has.

## Misconceptions
- "Task Manager shows CPU at 100%, so the VM needs more vCPUs" → read the queue first. A busy vCPU can be waiting for a physical thread.
- "Queue 53 on 8 vCPUs, so add vCPUs" → check locks and an imbalance between vCPUs first.
- "Privileged Time high means a CPU shortage" → it means kernel or driver work.
- "The Linux run queue means the same as the Windows queue" → Linux counts running threads too: compare with the vCPU count.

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
related:
- guest-os/system/troubleshooting/ms-windows-slow
- guest-os/system/troubleshooting/linux-os-slow
- guest-os/guest-os-alerts
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: n/a
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'', steps 5 and 6: the log files and the keywords for CPU entries on Windows and Linux; the vendor documentation to search.'
- 'To check: Section ''Checks, in order'', step 4: Steal Time (`st`) needs the VM''s steal clock; `stealclock.enable`, hardware version 13 or later (guest-os-vs-vm-cpu).'
status: draft
```
