# Linux is slow

## Symptom
- The application team says an application on Linux is slow. They see Linux tools (top, vmstat, iostat, sar), not vSphere or Kubernetes metrics, and they usually do not tell the Guest OS from the VM.
- First quantify the slowness in counters they can see. The Guest OS is a separate realm: it cannot see the VM's waits, and the VM cannot see Linux's queues.
- Written for Linux 5.0 and later.
- Started from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md), step 2, or from [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md) for one VM of a folder whose VMs are all slow. It ends with one of two verdicts: the wait is inside Linux, or it points below Linux to the VM.

## Flow
```mermaid
flowchart TD
  S1[1. Quantify: what, when, how slow] --> S2[2. CPU: run queue above vCPU count?]
  S2 -->|yes| S3[3. CPU: why the queue]
  S2 -->|no| S4[4. Memory: swap and memory pressure]
  S3 --> S4
  S4 --> S5[5. Disk: queue and wait inside Linux]
  S5 --> S6[6. Network: receive drops]
  S6 --> S7{7. Wait inside Linux?}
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
   - Ask when it is slow: at one time, on a schedule, or all the time. This is the slow period. Use it in every later step, in Linux and in vSphere.
   - Read the counters of the slow period at their highest resolution: the sar history, or vmstat and iostat at 1-5 seconds while the problem occurs.
   - Go to → step 2.
2. CPU queue (Guest OS).
   - Read the run queue: `r` in vmstat. See [`guest-os/cpu/metrics/run-queue`](../../cpu/metrics/run-queue.md).
   - Compare the run queue with the vCPU count. Reason: Linux includes the running threads in the run queue, so threads wait for a vCPU only when the run queue is above the vCPU count.
   - Read the load average (`uptime`, `/proc/loadavg`) and compare it with the vCPU count. Reason: the load average is a count for the whole Guest OS, and Linux does not divide it by the vCPU count.
   - The load average counts two kinds of task: tasks that run or are runnable (state R), and tasks in uninterruptible sleep (state D), which usually wait for disk IO.
   - If the load average is high and the vCPUs are idle, suspect the IO and not the CPU.
   - The kernel samples the load average every 5 seconds and keeps three exponentially decaying averages: 1, 5 and 15 minutes. The 1-minute average still contains older samples, and a burst shorter than 5 seconds can fall between two samples.
   - Read the pressure stall information in `/proc/pressure/cpu`. It gives the share of time when at least one task waited for a CPU.
   - If the run queue is above the vCPU count, → step 3.
   - If the run queue is not above the vCPU count, → step 4.
3. Why the queue (Guest OS).
   - Open the Guest OS CPU flow → [`guest-os/cpu/guest-os-cpu-queue-high`](../../cpu/guest-os-cpu-queue-high.md). It reads the time of each vCPU, the kernel and driver work, and the context switch rate.
   - If every vCPU is busy, that flow also opens the VM flow. Reason: Linux cannot see that a vCPU waits for a physical thread.
   - Go to → step 4.
4. Memory (Guest OS).
   - Open the Guest OS memory flow → [`guest-os/memory/guest-os-memory-pressure`](../../memory/guest-os-memory-pressure.md). It reads swap, the pressure stall information and MemAvailable.
   - If the balloon takes guest memory, that flow also opens the VM flow.
   - Go to → step 5.
5. Disk (Guest OS).
   - Read the queue size (`aqu-sz`) and the wait of each request (`r_await`, `w_await`) in iostat. Read `/proc/pressure/io`. See [`guest-os/storage/disk-queue`](../../storage/disk-queue.md).
   - If the wait is high in Linux and the VM disk latency is low, the IO waits inside Linux: in the queue, the IO scheduler or the filesystem. This wait is before the IO reaches the VM.
   - If the wait is high in Linux and the VM disk latency is high, the wait is below Linux: in the VM and its storage.
   - Go to → step 6.
6. Network (Guest OS).
   - Read the ring-full drops of the vmxnet3 interface: `pkts rx OOB` for each receive queue in `ethtool -S`. Do not use RX dropped in `ip -s link`, because it leaves these drops out.
   - If there are ring-full drops, the receive ring of the guest is full. The cause and the fix are inside Linux. See [`vsphere/technology/network/vm-network-slow`](../../../vsphere/technology/network/vm-network-slow.md).
   - Go to → step 7.
7. Verdict.
   - If a step found a wait inside Linux, the cause is in the Guest OS or the application. Such a wait is a run queue, a memory stall, a disk wait with low VM disk latency, or a full ring.
   - For that cause, check the size of the Guest OS ([`guest-os/system/guest-os-sizing`](../guest-os-sizing.md)) and its configuration ([`guest-os/system/guest-os-configuration-review`](../guest-os-configuration-review.md)).
   - Then make sure that the VM has no contention in the slow period. Reason: a VM that waits makes the Linux queues worse.
   - If the VM slow flow opened this flow, do not open it again: it already runs and checks the VM. End this flow and give it the verdict, inside Linux or below Linux.
   - If this flow started in another way and no step found a wait inside Linux, open the VM flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md). Use the slow period from step 1.
   - If this flow started in another way and the signs point below Linux, open the same VM flow. These signs are: every vCPU is busy, or the disk wait is high and the VM disk latency is also high.

## Order rationale
- Quantify first: the application team describes the symptom in Linux terms; the time window and the slow transaction steer every later check.
- CPU first: the run queue is the primary Guest OS contention counter.
- Memory before disk: paging reads and writes the disk, so a disk queue can be a memory shortage; reading memory first keeps storage from being blamed.
- Network last: Linux has one network wait sign, ring-full drops.
- The why after the what: a queue is the fact; locks, kernel time and imbalance explain it.
- Verdict last: only after every Linux queue is read can the wait be placed inside or below Linux.

## Interpretation
- Load average high, vCPUs idle → tasks wait for IO (state D): step 5, not more vCPUs.
- Disk wait high in Linux, VM disk latency good → the delay is real for the application, but invisible to vSphere.
- Nothing high in Linux, users still slow → the VM, or a dependency outside the VM: continue in vm-slow.

## Misconceptions
- "Load average is above the vCPU count, so add vCPUs" → load average includes tasks waiting for IO; read the run queue and per-vCPU time.
- "A Linux load average of 1.00 means every vCPU is busy, as in esxtop" → esxtop normalises its load average to the physical CPUs; the Linux figure is a count of R and D tasks, not divided by the vCPUs, and includes tasks waiting for IO.
- "Free memory is near 0, so Linux is short of memory" → Linux fills free memory with page cache; read MemAvailable, swap activity and memory pressure.
- "The VM's disk latency is fine, so Linux sees no storage delay" → IO waiting in the Linux queue never reaches the VM.
- "The Linux run queue means the same as the Windows queue" → Linux counts running threads too; compare with the vCPU count.
- "Linux is slow, so the VM is slow" → Linux and the VM are separate realms; a wait inside Linux is not a vSphere problem.

## Metadata
```yaml
id: guest-os/system/troubleshooting/linux-os-slow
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
- linux
- vsphere
layer:
- guest-os
internal_derive:
- guest-os/memory/guest-os-memory-pressure
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- guest-os/cpu/metrics/run-queue
- guest-os/cpu/metrics/context-switch
- vsphere/object-types/vm/troubleshooting/vm-slow
- guest-os/storage/disk-queue
- vsphere/technology/network/vm-network-slow
- guest-os/system/guest-os-sizing
- guest-os/system/guest-os-configuration-review
related:
- guest-os/system/troubleshooting/ms-windows-slow
- vsphere/architecture/vm-vs-guest-os
- guest-os/system/guest-os-performance
source:
  document: Knowledge base synthesis of the files in internal_derive; Linux man-pages 6.19, proc_loadavg(5) (2026-02-08); Linux kernel source, kernel/sched/loadavg.c and include/linux/sched/loadavg.h; Linux kernel documentation (pressure stall information)
  path: 'Step 2, load average: proc_loadavg(5) DESCRIPTION (jobs in the run queue, state R, or waiting for disk I/O, state D, averaged over 1, 5 and 15 minutes), https://man7.org/linux/man-pages/man5/proc_loadavg.5.html; loadavg.c header comment (exponentially decaying average of nr_running + nr_uninterruptible); loadavg.h LOAD_FREQ (5-second intervals). Steps 2 and 4, pressure stall information: https://docs.kernel.org/accounting/psi.html (some = share of time at least one task stalled; 10, 60 and 300 second averages). Step 4, MemAvailable: https://docs.kernel.org/filesystems/proc.html (/proc/meminfo)'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 2 to 6 (CPU, memory, disk, network) against field practice; step 1 (quantify in Guest OS counters first) is settled.'
- 'To check: Section ''Checks, in order'', steps 2 to 5: the vmstat fields (r, si, so, cs), the iostat fields (aqu-sz, r_await, w_await) and mpstat per-vCPU time; procps and sysstat man pages.'
- 'To check: Section ''Checks, in order'', step 4: which events count as a memory stall in /proc/pressure/memory (reclaim, swap-in, refault); kernel/sched/psi.c, as https://docs.kernel.org/accounting/psi.html does not list them.'
status: draft
```
