# Windows is slow

## Symptom
- The application team says an application on Windows is slow. They see Windows counters (Task Manager, PerfMon), not vSphere or Kubernetes metrics, and they usually do not tell the Guest OS from the VM.
- First quantify the slowness in counters they can see. The Guest OS is a separate realm: it cannot see the VM's waits, and the VM cannot see Windows' queues.
- Started from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md), step 2, or from [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md) for one VM of a folder whose VMs are all slow. It ends with one of two verdicts: the wait is inside Windows, or it points below Windows to the VM.

## Flow
```mermaid
flowchart TD
  S1[1. Quantify: what, when, how slow] --> S2[2. CPU: Processor Queue Length per processor high?]
  S2 -->|yes| S3[3. CPU: why the queue]
  S2 -->|no| S4[4. Memory: paging with disk queue, Committed]
  S3 --> S4
  S4 --> S5[5. Disk: queue inside Windows]
  S5 --> S6[6. Network: receive discards]
  S6 --> S7{7. Wait inside Windows?}
  S3 --> G3[Guest OS CPU queue is high]
  S4 --> G4[Guest OS memory is under pressure]
  S7 -->|yes| E7a[Guest OS or application: sizing, configuration]
  S7 -->|no, or points down| E7b[Users say the VM is slow]
  click G3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md" "Guest OS CPU queue is high" _blank
  click G4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click E7b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
1. Quantify (Guest OS).
   - Ask which transaction is slow.
   - Ask how slow it is: the response time now, and the normal response time.
   - Ask when it is slow: at one time, on a schedule, or all the time. This is the slow period. Use it in every later step, in Windows and in vSphere.
   - Read the PerfMon counters of the slow period at their highest resolution. Do not use a daily average.
   - Go to → step 2.
2. CPU queue (Guest OS).
   - Read Processor Queue Length for each processor. See [`guest-os/cpu/metrics/run-queue`](../../cpu/metrics/run-queue.md), which also has the bands.
   - If the queue is high, → step 3. Reason: Windows leaves the running threads out of the queue, so any queue that lasts means that threads wait for a vCPU.
   - If the queue is low, → step 4.
3. Why the queue (Guest OS).
   - Open the Guest OS CPU flow → [`guest-os/cpu/guest-os-cpu-queue-high`](../../cpu/guest-os-cpu-queue-high.md). It reads the time of each vCPU, the kernel and driver work, and the context switch rate.
   - If every vCPU is busy, that flow also opens the VM flow. Reason: Windows cannot see that a vCPU waits for a physical thread.
   - Go to → step 4.
4. Memory (Guest OS).
   - Open the Guest OS memory flow → [`guest-os/memory/guest-os-memory-pressure`](../../memory/guest-os-memory-pressure.md). It reads paging, % Committed and the page file. For the Windows facts, see [`guest-os/memory/windows-memory`](../../memory/windows-memory.md).
   - If the balloon takes guest memory, that flow also opens the VM flow.
   - Go to → step 5.
5. Disk (Guest OS).
   - Read the current and the average disk queue length, and Avg. Disk sec/Transfer. See [`guest-os/storage/disk-queue`](../../storage/disk-queue.md).
   - If Avg. Disk sec/Transfer is high and the virtual disk latency of the VM is low, the IO waits inside Windows: in a filter driver, the antivirus or the application. This wait is before the IO reaches the VM.
   - If there is a queue and the IOPS is low, each IO takes a long time. Reason: queue = IOPS × latency.
   - If the queue is high and the VM disk latency is high, the wait is below Windows: in the VM and its storage.
   - Go to → step 6.
6. Network (Guest OS).
   - Read the receive drops of the VM on the VMXNET3 vNIC: VM Network Packets Dropped, receive. On the host, read the count of running out of buffers in vsish `rxSummary`.
   - If there are receive drops, the receive ring of the guest is full. The cause and the fix are inside Windows: the ring size, or the CPU that drains the ring.
   - No Windows counter is confirmed to have the ring-full count. See [`vsphere/technology/network/concepts/packet-drop-accounting`](../../../vsphere/technology/network/concepts/packet-drop-accounting.md) and the flow [`vsphere/technology/network/vm-network-slow`](../../../vsphere/technology/network/vm-network-slow.md).
   - Go to → step 7.
7. Verdict.
   - If a step found a wait inside Windows, the cause is in the Guest OS or the application. Such a wait is a processor queue, paging, a disk wait with low VM disk latency, or a full ring.
   - For that cause, check the size of the Guest OS ([`guest-os/system/guest-os-sizing`](../guest-os-sizing.md)) and its configuration ([`guest-os/system/guest-os-configuration-review`](../guest-os-configuration-review.md)).
   - Then make sure that the VM has no contention in the slow period. Reason: a VM that waits makes the Windows queues worse.
   - If the VM slow flow opened this flow, do not open it again: it already runs and checks the VM. End this flow and give it the verdict, inside Windows or below Windows.
   - If this flow started in another way and no step found a wait inside Windows, open the VM flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md). Use the slow period from step 1.
   - If this flow started in another way and the signs point below Windows, open the same VM flow. These signs are: every vCPU is busy, or the disk queue is high and the VM disk latency is also high.

## Order rationale
- Quantify first: the application team describes the symptom in Windows terms; the time window and the slow transaction steer every later check.
- CPU first: the run queue is the primary Guest OS contention counter.
- Memory before disk: paging reads and writes the disk, so a disk queue can be a memory shortage; reading memory first keeps storage from being blamed.
- Network last: Windows has one network wait sign, inbound discards.
- The why after the what: a queue is the fact; locks, kernel time and imbalance explain it.
- Verdict last: only after every Windows queue is read can the wait be placed inside or below Windows.

## Interpretation
- Queue high with idle vCPUs → adding vCPUs makes it worse (more context switching).
- Disk queue high, VM disk latency good → the delay is real for the application, but invisible to vSphere.
- Nothing high in Windows, users still slow → the VM, or a dependency outside the VM: continue in vm-slow.

## Misconceptions
- "Task Manager shows CPU at 100%, so the VM needs more vCPUs" → read the queue and VM CPU contention first; a busy vCPU can be waiting for a physical thread.
- "Queue 53 on 8 vCPUs, so add vCPUs" → check locks, vCPU imbalance and kernel time first.
- "The VM's disk latency is fine, so Windows sees no storage delay" → IO stuck in the Windows queue never reaches the VM.
- "Page-in is high, so Windows is short of memory" → binaries, mapped files and prefetch cause page-in; look for page-in and page-out with a high disk queue.
- "Windows is slow, so the VM is slow" → Windows and the VM are separate realms; a wait inside Windows is not a vSphere problem.

## Metadata
```yaml
id: guest-os/system/troubleshooting/ms-windows-slow
retriever_guide: troubleshooting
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
- windows
- vsphere
layer:
- guest-os
internal_derive:
- guest-os/memory/guest-os-memory-pressure
- vsphere/technology/memory/concepts/guest-os-vs-vm-memory
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- guest-os/cpu/metrics/run-queue
- guest-os/cpu/metrics/context-switch
- vsphere/object-types/vm/troubleshooting/vm-slow
- guest-os/cpu/metrics/processor-time
- guest-os/memory/windows-memory
- guest-os/storage/disk-queue
- vsphere/technology/network/vm-network-slow
- guest-os/system/guest-os-sizing
- guest-os/system/guest-os-configuration-review
related:
- guest-os/system/troubleshooting/linux-os-slow
- vsphere/architecture/vm-vs-guest-os
- guest-os/system/guest-os-performance
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: n/a
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 2 to 6 (CPU, memory, disk, network) against field practice; step 1 (quantify in Guest OS counters first) is settled.'
status: draft
```
