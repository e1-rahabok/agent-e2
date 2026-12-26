# Linux is slow

## Symptom
- The application team says an application on Linux is slow. They see Linux tools (top, vmstat, iostat, sar), not vSphere or Kubernetes metrics, and they usually do not tell the Guest OS from the VM.
- First quantify the slowness in counters they can see. The Guest OS is a separate realm: it cannot see the VM's waits, and the VM cannot see Linux's queues.
- Written for Linux 5.0 and later.
- Started from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md), step 2.1, or from [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md) for one VM of a folder whose VMs are all slow. It ends with one of two verdicts: the wait is inside Linux, or it points below Linux to the VM.

## Flow
```mermaid
flowchart TD
  subgraph Symptom["1. Symptom"]
    S11["1.1 Quantify: what, when, how slow"]
  end
  subgraph Inside["2. Inside Linux"]
    S21["2.1 CPU: run queue above vCPU count?"]
    S22["2.2 Memory: swap and memory pressure"]
    S23["2.3 Huge page compaction"]
    S24["2.4 Disk: queue and wait inside Linux"]
    S25["2.5 Network: receive drops"]
    S26["2.6 Network: interrupt work of one vCPU"]
    S27["2.7 Audit rules: system time high?"]
    S28["2.8 Clock source: tsc?"]
  end
  subgraph Verdict["3. Verdict"]
    S31["3.1 Cause inside Linux?"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27 ~~~ S28 ~~~ S31
  S21 -->|above the vCPU count| S211["2.1.1 CPU: why the queue"]
  S31 -->|started another way: no cause inside, or signs point below| TA["Users say the VM is slow"]
  click S211 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md" "Guest OS CPU queue is high" _blank
  click S22 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.1.1 follows 2.1 only.

### 1. Symptom

1.1 Quantify (Guest OS).
   - Ask which transaction is slow.
   - Ask how slow it is: the response time now, and the normal response time.
   - Ask when it is slow: at one time, on a schedule, or all the time. This is the slow period. Use it in every later step, in Linux and in vSphere.
   - Read the counters of the slow period at their highest resolution: the sar history, or vmstat and iostat at 1-5 seconds while the problem occurs.

### 2. Inside Linux
Do this phase in every case. Do all the steps, also when one of them finds a cause.

2.1 CPU queue (Guest OS).
   - Read the run queue: `r` in vmstat. See [`guest-os/cpu/metrics/run-queue`](../../cpu/metrics/run-queue.md).
   - Compare the run queue with the vCPU count. Reason: Linux includes the running threads in the run queue, so threads wait for a vCPU only when the run queue is above the vCPU count.
   - Read the load average (`uptime`, `/proc/loadavg`) and compare it with the vCPU count. Reason: the load average is a count for the whole Guest OS, and Linux does not divide it by the vCPU count.
   - The load average counts two kinds of task: tasks that run or are runnable (state R), and tasks in uninterruptible sleep (state D), which usually wait for disk IO.
   - If the load average is high and the vCPUs are idle, suspect the IO and not the CPU.
   - The kernel samples the load average every 5 seconds and keeps three exponentially decaying averages: 1, 5 and 15 minutes. The 1-minute average still contains older samples, and a burst shorter than 5 seconds can fall between two samples.
   - Read the pressure stall information in `/proc/pressure/cpu`. It gives the share of time when at least one task waited for a CPU.
   - If the run queue is above the vCPU count, → step 2.1.1.

2.1.1 Why the queue (Guest OS).
   - Do this step only when CPU queue is above the vCPU count.
   - Open the Guest OS CPU flow → [`guest-os/cpu/guest-os-cpu-queue-high`](../../cpu/guest-os-cpu-queue-high.md). It reads the time of each vCPU, the kernel and driver work, and the context switch rate.
   - If every vCPU is busy, that flow also opens the VM flow. Reason: Linux cannot see that a vCPU waits for a physical thread.

2.2 Memory (Guest OS).
   - Open the Guest OS memory flow → [`guest-os/memory/guest-os-memory-pressure`](../../memory/guest-os-memory-pressure.md). It reads the memory pressure, swap and MemAvailable.
   - If the balloon takes guest memory, that flow also opens the VM flow.

2.3 Huge page compaction (Guest OS).
   - Read `compact_stall` in `/proc/vmstat` two times in the slow period. Reason: `compact_stall` counts from the start of Linux, so only its increase shows the slow period.
   - `compact_stall` increases each time a process waits while the kernel moves memory pages to make one free contiguous block. A huge page needs such a block.
   - If `compact_stall` does not increase, compaction is not the cause.
   - If `compact_stall` increases, read the memory pressure while the problem occurs: `avg10` in the `some` line of `/proc/pressure/memory`. Reason: `avg10` is the share of the last 10 seconds when at least one task waited for memory, and it includes compaction.
   - Read the active value, the one in brackets, of `/sys/kernel/mm/transparent_hugepage/enabled`. If the active value is `never`, the applications get no huge pages, so look for another program or driver that asks for large contiguous memory.
   - If the active value of `enabled` is not `never`, read the active value of `/sys/kernel/mm/transparent_hugepage/defrag`. The value decides which applications wait for compaction.
   - If the active value of `defrag` is `always`, each application that gets huge pages can wait. If the active value is `madvise`, the kernel default, or `defer+madvise`, only an application that asks for huge pages can wait.
   - If the active value is `defer`, the kernel compacts in the background and the application does not wait. If the active value is `defer` or `never`, look for another program or driver that asks for large contiguous memory.
   - If `compact_stall` increases and `avg10` is above 0, or Linux has no `/proc/pressure/memory`, compaction is a possible cause inside Linux. The memory pressure is the sum of all memory waits, so it is not the size of the compaction wait alone.
   - An increase of `compact_stall` is no proof. Reason: the kernel thread `khugepaged` also increases `compact_stall`, and no application waits for that thread.
   - To prove the cause, set `defer` on a test VM with the same load, and compare the response time of the slow transaction. Read the advice of the application vendor before you change the production VM.

2.4 Disk (Guest OS).
   - Read the queue size (`aqu-sz`) and the wait of each request (`r_await`, `w_await`) in iostat. Read `/proc/pressure/io`. See [`guest-os/storage/disk-queue`](../../storage/disk-queue.md).
   - If the wait is high in Linux and the VM disk latency is low, the IO waits inside Linux: in the queue, the IO scheduler or the filesystem. This wait is before the IO reaches the VM.
   - If the wait is high in Linux and the VM disk latency is high, the wait is below Linux: in the VM and its storage.

2.5 Network receive drops (Guest OS).
   - Read the ring-full drops of the vmxnet3 interface: `pkts rx OOB` for each receive queue in `ethtool -S`. Do not use RX dropped in `ip -s link`, because it leaves these drops out.
   - If there are ring-full drops, the receive ring of the guest is full. The cause and the fix are inside Linux. See [`vsphere/technology/network/vm-network-slow`](../../../vsphere/technology/network/vm-network-slow.md).

2.6 Network interrupt work (Guest OS).
   - Do this step also when the run queue is not above the vCPU count. Reason: one vCPU can be full of interrupt work while the other vCPUs are idle.
   - Read `%soft` of each vCPU in `mpstat -P ALL` in the slow period. `%soft` is the share of time that a vCPU spends on software interrupts. Linux processes received packets in software interrupts.
   - Do not read the average of all vCPUs. Reason: the average hides one full vCPU behind many idle vCPUs.
   - Compare `%soft` of each vCPU with the other vCPUs, and with the normal period in the sar history (`sar -u ALL -P ALL`). No source gives a limit for `%soft`, so a clear difference is the sign.
   - If no vCPU has a `%soft` clearly above the other vCPUs or above its normal period, this step shows no sign of network interrupt work.
   - If a vCPU has a `%soft` clearly above, read the `NET_RX` row of `/proc/softirqs` two times. `NET_RX` counts the software interrupts for received packets on each vCPU.
   - Compare the increase of `NET_RX` on that vCPU only with the increase of `NET_RX` on the other vCPUs. Do not compare `NET_RX` with another row. Reason: the rows count interrupts and not time, and a row such as `TIMER` counts many short ones. On a VM with one vCPU, skip this comparison and use the third column of `/proc/net/softnet_stat`.
   - Read the line of that vCPU in `/proc/net/softnet_stat` two times. The third column, a hexadecimal number, counts how often the processing of received packets used up its packet or time budget in one cycle.
   - Read the CPU time of the thread `ksoftirqd/N` in `top`. N is the number of the vCPU. Reason: Linux gives the interrupt work that is left over to this thread, which shares the vCPU with the applications.
   - If the third column increases, received packets keep that vCPU busy. Network interrupt work is a cause inside Linux. A busy `ksoftirqd/N` confirms that the vCPU does not finish this work in time.
   - If the third column does not increase and `NET_RX` increases the most on that vCPU, report network interrupt work as a possible cause. Reason: the work takes time from the applications on that vCPU.
   - If neither is true, the software interrupts have another source. Report `%soft` of that vCPU.
   - Read `/proc/interrupts` for the receive queues of the vmxnet3 interface. If one vCPU takes the interrupts of most queues, spread the queues over more vCPUs. A manual setting can be replaced by the `irqbalance` service.
   - One network connection stays on one receive queue, so more queues do not make one connection faster.

2.7 Audit rules (Guest OS).
   - Read `%sys` of each vCPU in `mpstat -P ALL` in the slow period. `%sys` is the share of time in the kernel, without interrupts.
   - Compare `%sys` with `%system` of a normal period in the sar history. If there is no normal period to compare with, list the audit rules.
   - If `%sys` is not higher than in the normal period, the system call rules show no sign of a delay. Read `backlog` in every case. Reason: a program that waits for the audit service sleeps, and `%sys` does not show this wait.
   - If `%sys` is higher, list the audit rules with `auditctl -l`. If the list is empty, report the high system time with the verdict.
   - Linux evaluates each system call rule (`-S`) for each system call of every program. Reason: many of these rules delay every system call.
   - Read `backlog` and `backlog_limit` in `auditctl -s`. If `backlog` is above `backlog_limit`, a program that causes an audit event waits until the audit service has read older events.
   - Audit rules are a possible cause and no proof. To prove the cause, run the same load on a test VM with and without the rules, and compare the response time.
   - The security team decides if a rule changes. The number of rules can go down with no loss: one rule can name several system calls when the other fields are the same.

2.8 Clock source (Guest OS).
   - Read `/sys/devices/system/clocksource/clocksource0/current_clocksource`.
   - If the clock source is `tsc`, the setting in Linux is right. The TSC is the time stamp counter of the CPU. On ESXi, Linux trusts the TSC by design.
   - If the clock source is `tsc` and the slow application reads the time very often, report this with the verdict. Ask the VMware admin to do the log step of [`vsphere/object-types/esxi/esxi-slow`](../../../vsphere/object-types/esxi/esxi-slow.md) for the ESXi host of the VM. Reason: a host that stopped using its own TSC makes the reads slow, and Linux does not see it.
   - If the clock source is `hpet` or `acpi_pm`, each read of the time takes longer. Reason: with `tsc`, an application reads the time with no system call. With `hpet` or `acpi_pm`, each read is a system call that reads a virtual timer device.
   - A slow clock is a cause only for an application that reads the time very often. Examples: a database that times each operation, and an application that writes a time stamp on each log line.
   - Search `/proc/cmdline` for `clocksource=`, `tsc=` and `notsc`. Reason: a start parameter of Linux can force another clock source.
   - Search the kernel log for lines with `clocksource` and `unstable`. Reason: Linux writes there why it left the TSC.
   - Report the clock source and the reason as a cause inside Linux.

### 3. Verdict
Do this phase in every case. It needs the results of every step of phase 2.

3.1 Verdict.
   - If a step found a cause inside Linux, the cause is in the Guest OS or the application. Such a cause is a run queue, a memory stall, a disk wait with low VM disk latency, a full ring, a vCPU full of network interrupt work, audit rules, or a clock source other than `tsc`.
   - For that cause, check the size of the Guest OS ([`guest-os/system/guest-os-sizing`](../guest-os-sizing.md)) and its configuration ([`guest-os/system/guest-os-configuration-review`](../guest-os-configuration-review.md)).
   - Then make sure that the VM has no contention in the slow period. Reason: a VM that waits makes the Linux queues worse.
   - If the VM slow flow opened this flow, do not open it again: it already runs and checks the VM. End this flow and give it the verdict, inside Linux or below Linux.
   - If this flow started in another way and no step found a cause inside Linux, open the VM flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md). Use the slow period from step 1.1.
   - If this flow started in another way and the signs point below Linux, open the same VM flow. These signs are: every vCPU is busy, or the disk wait is high and the VM disk latency is also high.

## Order rationale
- Quantify first: the application team describes the symptom in Linux terms; the time window and the slow transaction steer every later check.
- CPU first: the run queue is the primary Guest OS contention counter.
- Memory before disk: paging reads and writes the disk, so a disk queue can be a memory shortage; reading memory first keeps storage from being blamed.
- Huge page compaction after the memory flow: compaction is a memory wait, and it shows in the memory pressure with no swap.
- Network after disk: receive drops first, then the interrupt work of the same packets. The interrupt work stands apart from the CPU steps, because one full vCPU does not raise the run queue above the vCPU count.
- Audit rules and the clock source after the waits: they are settings that make each system call or each read of the time slower, and no wait counter shows them.
- The why after the what: a queue is the fact; locks, kernel time and imbalance explain it.
- Verdict last: only after every Linux queue is read can the wait be placed inside or below Linux.

## Interpretation
- Load average high, vCPUs idle → tasks wait for IO (state D): step 2.4. More vCPUs do not help.
- Memory pressure (`avg10` of the `some` line) above 0 with no swap → compaction, page cache that Linux frees or page cache that Linux reads back: step 2.3 checks the compaction.
- One vCPU full of `%soft`, the other vCPUs idle → received packets on one vCPU: step 2.6. More vCPUs alone do not help, because the packets stay on that vCPU until their receive queues are spread.
- Disk wait high in Linux, VM disk latency good → the delay is real for the application, but invisible to vSphere.
- Clock source `tsc`, and an application that reads the time often is still slow → the ESXi host can have stopped using its own TSC. Linux cannot see it. It is a check of the host, in the log step of [`vsphere/object-types/esxi/esxi-slow`](../../../vsphere/object-types/esxi/esxi-slow.md), step 4.2.
- Nothing high in Linux, users still slow → the VM, or a dependency outside the VM: continue in vm-slow.

## Misconceptions
- "Load average is above the vCPU count, so add vCPUs" → load average includes tasks waiting for IO; read the run queue and per-vCPU time.
- "A Linux load average of 1.00 means every vCPU is busy, as in esxtop" → esxtop normalises its load average to the physical CPUs; the Linux figure is a count of R and D tasks, not divided by the vCPUs, and includes tasks waiting for IO.
- "Free memory is near 0, so Linux is short of memory" → Linux fills free memory with page cache; read MemAvailable, swap activity and memory pressure.
- "Linux does not swap, so memory does not slow the application" → tasks also wait for compaction, for page cache that Linux frees, and for pages that Linux reads back. Read the memory pressure.
- "The average CPU of the Linux VM is low, so CPU is not the cause" → one vCPU can be full of network interrupt work while the others are idle. Read each vCPU.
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
- vsphere/object-types/esxi/esxi-slow
- guest-os/storage/disk-queue
- vsphere/technology/network/vm-network-slow
- guest-os/system/guest-os-sizing
- guest-os/system/guest-os-configuration-review
related:
- guest-os/system/troubleshooting/ms-windows-slow
- vsphere/architecture/vm-vs-guest-os
- guest-os/system/guest-os-performance
- guest-os/system/linux-os-performance-health-check
source:
  document: Knowledge base synthesis of the files in internal_derive; Linux man-pages 6.19, proc_loadavg(5) (2026-02-08); Linux kernel source, kernel/sched/loadavg.c and include/linux/sched/loadavg.h; Linux kernel documentation (pressure stall information, transparent huge pages, network scaling, network sysctl); Linux kernel source (mm, net, kernel, arch/x86); Linux manual pages auditctl(8), mpstat(1), vdso(7)
  path: 'Step 2.1, load average: proc_loadavg(5) DESCRIPTION (jobs in the run queue, state R, or waiting for disk I/O, state D, averaged over 1, 5 and 15 minutes), https://man7.org/linux/man-pages/man5/proc_loadavg.5.html; loadavg.c header comment (exponentially decaying average of nr_running + nr_uninterruptible); loadavg.h LOAD_FREQ (5-second intervals). Steps 2.1 and 2.2, pressure stall information: https://docs.kernel.org/accounting/psi.html (some = share of time at least one task stalled; 10, 60 and 300 second averages). Step 2.2, MemAvailable: https://docs.kernel.org/filesystems/proc.html (/proc/meminfo). Step 2.3: https://docs.kernel.org/admin-guide/mm/transhuge.html (defrag values; compact_stall); mm/page_alloc.c (__alloc_pages_direct_compact counts COMPACTSTALL for any large allocation and is a memory stall of the pressure stall information); mm/khugepaged.c (khugepaged allocates huge pages with direct compaction). Step 2.6: https://docs.kernel.org/networking/scaling.html (receive queues, interrupts, irqbalance); https://docs.kernel.org/admin-guide/sysctl/net.html (netdev_budget, netdev_budget_usecs); net/core/net-procfs.c and net/core/dev.c (third column, time_squeeze); kernel/softirq.c (ksoftirqd); https://man7.org/linux/man-pages/man1/sar.1.html; https://man7.org/linux/man-pages/man1/mpstat.1.html. Step 2.7: https://man7.org/linux/man-pages/man8/auditctl.8.html (PERFORMANCE TIPS, -s, -b); kernel/audit.c (audit_log_start waits above the backlog limit). Step 2.8: arch/x86/kernel/cpu/vmware.c (vmware_set_capabilities); arch/x86/kernel/tsc.c, arch/x86/kernel/hpet.c, drivers/clocksource/acpi_pm.c and lib/vdso/gettimeofday.c (only the TSC is read with no system call); kernel/time/clocksource.c (unstable); https://man7.org/linux/man-pages/man7/vdso.7.html'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.8 (CPU, memory, compaction, disk, receive drops, interrupt work, audit rules, clock source) against field practice; step 1.1 (quantify in Guest OS counters first) is settled.'
- 'To check: Section ''Checks'', steps 2.1 to 2.4: the vmstat fields (r, si, so, cs), the iostat fields (aqu-sz, r_await, w_await) and mpstat per-vCPU time; procps and sysstat man pages.'
- 'To check: Section ''Checks'', step 2.8: that a read of hpet or acpi_pm in a VM reaches a timer device that ESXi emulates, and what one read costs; no Broadcom page read for it.'
status: draft
```
