# Linux load average, kernel work and clock source

## Layer
- Guest OS layer: Linux 5.0 and later, running on the VM. The VM is a virtual motherboard; it cannot see inside the Guest OS.
- Linux keeps these counters. vCenter and VCF Operations do not show them.
- The steps that read them are in [`guest-os/system/troubleshooting/linux-os-slow`](troubleshooting/linux-os-slow.md).

## Load average
- A count for the whole Guest OS. Linux does not divide it by the vCPU count.
- It counts two kinds of task: tasks that run or are runnable (state R), and tasks in uninterruptible sleep (state D), which usually wait for disk IO. So a high load average with idle vCPUs is a wait for IO, and more vCPUs do not help.
- The kernel samples it every 5 seconds and keeps three exponentially decaying averages: 1, 5 and 15 minutes. The 1-minute average still contains older samples, and a burst shorter than 5 seconds can fall between two samples.
- esxtop normalises its load average to the physical CPUs, so 1.00 there means that every physical CPU is busy. The Linux value has no such meaning.

## Huge page compaction
- A huge page needs one free contiguous block of memory. The kernel moves memory pages to make one, and a process can wait for it.
- `compact_stall` in `/proc/vmstat` increases with each such wait. It counts from the start of Linux, so only its increase shows a period.
- The kernel thread `khugepaged` also increases `compact_stall`, and no application waits for that thread. So an increase is no proof.
- Compaction is a memory wait that needs no swap. `avg10` in the `some` line of `/proc/pressure/memory` includes it: the share of the last 10 seconds when at least one task waited for memory. It is the sum of all memory waits, so it is not the size of the compaction wait alone.

## Network interrupt work
- Linux processes received packets in software interrupts. One vCPU can be full of this work while the other vCPUs are idle. It does not raise the run queue above the vCPU count, and the average of all vCPUs hides it.
- The rows of `/proc/softirqs` count interrupts and not time. A row such as `TIMER` counts many short ones, so two rows do not compare.
- Linux gives the interrupt work that is left over to the thread `ksoftirqd/N` of that vCPU. The thread shares the vCPU with the applications and takes time from them.
- The packets stay on that vCPU until their receive queues are spread, so more vCPUs alone do not help.
- One network connection stays on one receive queue, so more queues do not make one connection faster.

## Audit rules
- Linux evaluates each system call rule (`-S`) for each system call of every program, so many rules delay every system call. No wait counter shows it: it is system time.
- Above `backlog_limit`, a program that causes an audit event waits until the audit service has read older events. The program sleeps, and `%sys` does not show this wait.

## Clock source
- The TSC is the time stamp counter of the CPU. On ESXi, Linux trusts the TSC by design.
- With `tsc`, an application reads the time with no system call. With `hpet` or `acpi_pm`, each read is a system call that reads a virtual timer device, so each read takes longer. No wait counter shows it.
- It matters for an application that reads the time very often: a database that times each operation, or an application that writes a time stamp on each log line.
- An ESXi host that stopped using its own TSC makes the reads slow, and Linux does not see it.
- A start parameter of Linux can force another clock source. When Linux leaves the TSC by itself, it writes the reason in the kernel log.

## Misconceptions
- "The load average is above the vCPU count, so add vCPUs" → it also counts tasks that wait for IO. Read the run queue and the time of each vCPU.
- "Huge pages are always faster" → an application can wait while the kernel makes a free block.

## Metadata
```yaml
id: guest-os/system/linux-kernel-work-and-clock
retriever_guide: how-it-works
scope: guest-os
technology:
- cpu
- memory
- network
- system
pillar:
- performance
product:
- linux
layer:
- guest-os
internal_derive: []
related:
- guest-os/system/troubleshooting/linux-os-slow
- guest-os/system/linux-os-performance-health-check
- guest-os/cpu/metrics/run-queue
source:
  document: Knowledge base; Linux man-pages 6.19, proc_loadavg(5) (2026-02-08); Linux kernel source and documentation (transparent huge pages, network scaling, network sysctl); Linux manual pages auditctl(8), mpstat(1), vdso(7)
  path: 'Load average: proc_loadavg(5) DESCRIPTION (jobs in the run queue, state R, or waiting for disk I/O, state D, averaged over 1, 5 and 15 minutes), https://man7.org/linux/man-pages/man5/proc_loadavg.5.html; loadavg.c header comment (exponentially decaying average of nr_running + nr_uninterruptible); loadavg.h LOAD_FREQ (5-second intervals). Huge page compaction: https://docs.kernel.org/admin-guide/mm/transhuge.html (defrag values; compact_stall); mm/page_alloc.c (__alloc_pages_direct_compact counts COMPACTSTALL for any large allocation and is a memory stall of the pressure stall information); mm/khugepaged.c (khugepaged allocates huge pages with direct compaction). Network interrupt work: https://docs.kernel.org/networking/scaling.html (receive queues, interrupts, irqbalance); https://docs.kernel.org/admin-guide/sysctl/net.html (netdev_budget, netdev_budget_usecs); net/core/net-procfs.c and net/core/dev.c (third column, time_squeeze); kernel/softirq.c (ksoftirqd); https://man7.org/linux/man-pages/man1/sar.1.html; https://man7.org/linux/man-pages/man1/mpstat.1.html. Audit rules: https://man7.org/linux/man-pages/man8/auditctl.8.html (PERFORMANCE TIPS, -s, -b); kernel/audit.c (audit_log_start waits above the backlog limit). Clock source: arch/x86/kernel/cpu/vmware.c (vmware_set_capabilities); arch/x86/kernel/tsc.c, arch/x86/kernel/hpet.c, drivers/clocksource/acpi_pm.c and lib/vdso/gettimeofday.c (only the TSC is read with no system call); kernel/time/clocksource.c (unstable); https://man7.org/linux/man-pages/man7/vdso.7.html'
corrections: []
review_notes: []
status: draft
```
