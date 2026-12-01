# Linux is slow

## Symptom
- The application team says an application on Linux is slow. They see Linux tools (top, vmstat, iostat, sar), not vSphere or Kubernetes metrics, and they usually do not tell the Guest OS from the VM.
- First quantify the slowness in counters they can see. The Guest OS is a separate realm: it cannot see the VM's waits, and the VM cannot see Linux's queues.
- Written for Linux 5.0 and later.
- Started from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md), step 1. It ends with one of two verdicts: the wait is inside Linux, or it points below Linux to the VM.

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
  S7 -->|yes| E7a[Guest OS or application: sizing, configuration]
  S7 -->|no, or points down| E7b[VM: vm-slow, step 2]
  click E7b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
1. Quantify (Guest OS). Ask which transaction is slow, how slow (response time against normal), and when (a time, a schedule, all the time). The window found here is the window of every later step, in Linux and in vSphere. Read the counters at their highest resolution in that window (sar history, or vmstat and iostat at 1-5 seconds while it happens). → step 2.
2. CPU queue (Guest OS). Run queue: `r` in vmstat ([`guest-os/cpu/metrics/run-queue`](../../cpu/metrics/run-queue.md)). Linux includes running threads, so compare it with the vCPU count: above it, threads wait for a vCPU. Load average (`uptime`, `/proc/loadavg`) counts tasks running or runnable (state R) plus tasks in uninterruptible sleep (state D, usually waiting for disk IO): a high load with idle vCPUs points to IO, not CPU. It is a count for the whole Guest OS, not divided by the vCPU count, so read it against the vCPU count. The kernel samples that count every 5 seconds and keeps three exponentially decaying averages (1, 5 and 15 minutes): the 1-minute figure still carries older samples, and a burst shorter than 5 seconds can fall between two samples. Pressure stall information: `/proc/pressure/cpu` gives the share of time at least one task waited for a CPU. Queue above vCPU count → step 3. Otherwise → step 4.
3. Why the queue (Guest OS). Per vCPU user and system time (mpstat), the context switch rate (`cs` in vmstat; [`guest-os/cpu/metrics/context-switch`](../../cpu/metrics/context-switch.md)).
   - Queue high, vCPUs not all busy, or one vCPU busy and the rest idle → locks, threads that cannot run in parallel, kernel work: the application or the configuration, not the vCPU count.
   - Queue high, every vCPU busy → the workload demands more runtime than Linux gets. Before adding vCPUs, check VM CPU contention in [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md), step 4: a vCPU waiting for a physical thread is invisible to Linux ([`vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu`](../../../vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu.md)).
   - → step 4.
4. Memory (Guest OS).
   - Swap-in and swap-out (`si`, `so` in vmstat) together with a high disk queue → likely a memory performance problem.
   - Pressure stall information: `/proc/pressure/memory` gives the share of time tasks stalled on memory (reclaim, swap-in, refault). Unlike Windows, Linux with pressure stall information measures this wait; VMware Tools does not collect it, so VCF Operations does not show it.
   - Low free memory alone is normal: Linux uses free memory as page cache. Read MemAvailable, not MemFree: MemAvailable estimates the memory available for new applications without swapping, counting the page cache that can be reclaimed.
   - → step 5.
5. Disk (Guest OS). Queue size (`aqu-sz`) and wait per request (`r_await`, `w_await`) in iostat; `/proc/pressure/io` ([`guest-os/storage/disk-queue`](../../storage/disk-queue.md)).
   - Wait high in Linux, VM disk latency low → the IO waits inside Linux (queue, IO scheduler, filesystem): it never reached the VM.
   - Wait high in Linux and VM disk latency high → the wait is below Linux: the VM and its storage.
   - → step 6.
6. Network (Guest OS). Ring-full drops on the vmxnet3 interface: `pkts rx OOB` per receive queue in `ethtool -S` (`ip -s link` RX dropped leaves them out): the guest's receive ring is full, caused and fixed inside Linux ([`vsphere/technology/network/vnic-rx-drops`](../../../vsphere/technology/network/vnic-rx-drops.md)). → step 7.
7. Verdict.
   - A wait found inside Linux (queue, memory stall, disk wait with low VM latency, ring full) → the cause is in the Guest OS or the application: Guest OS sizing ([`guest-os/system/guest-os-sizing`](../guest-os-sizing.md)) and configuration ([`guest-os/system/guest-os-configuration-review`](../guest-os-configuration-review.md)). Still confirm the VM has no contention in the window: a VM wait makes Linux queues worse.
   - No wait inside Linux, or the signs point down (every vCPU busy, disk wait with high VM latency) → the VM: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md), step 2, with the window from step 1.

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
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- guest-os/cpu/metrics/run-queue
- guest-os/cpu/metrics/context-switch
- vsphere/object-types/vm/troubleshooting/vm-slow
- guest-os/storage/disk-queue
- vsphere/technology/network/vnic-rx-drops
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
