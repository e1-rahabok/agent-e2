# Linux is slow

## Symptom
- The application team says an application on Linux is slow. They see Linux tools (top, vmstat, iostat, sar), not vSphere or Kubernetes metrics, and they usually do not tell the Guest OS from the VM.
- First quantify the slowness in counters they can see. The Guest OS is a separate realm: it cannot see the VM's waits, and the VM cannot see Linux's queues.
- Written for Linux 5.0 and later.
- Started from [`vsphere/object-types/vm/vm-slow`](../../../vsphere/object-types/vm/vm-slow.md), step 2.1, or from [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md) for one VM of a folder whose VMs are all slow. It ends with one of two verdicts: the wait is inside Linux, or it points below Linux to the VM.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Symptom["1. Symptom"]
    S11["1.1 Quantify: what, when, how slow"]
    S111["1.1.1 Am I alone?"]
  end
  subgraph Inside["2. Inside Linux"]
    S21["2.1 CPU: run queue above vCPU count?"]
    S22["2.2 Memory: swap and memory pressure"]
    S23["2.3 Huge page compaction"]
    S24["2.4 Disk: queue and wait inside Linux"]
    S25["2.5 Network: receive drops"]
    S26["2.6 Network: interrupt work of one vCPU"]
    S27["2.7 Audit rules: system time high?"]
    S28["2.8 Logs and known issues"]
    S29["2.9 Clock source: tsc?"]
  end
  subgraph Verdict["3. Verdict"]
    S31["3.1 Cause inside Linux?"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27 ~~~ S28 ~~~ S29 ~~~ S31
  S11 -->|slow period known| S111
  S111 -->|other servers of the application or folder slow too| TF(["Next object: VM folder is slow"])
  S21 -->|queue or pressure high| S211["2.1.1 CPU: cause of the queue"]
  S211 -->|always| TQ(["Details: Guest OS CPU queue is high"])
  S22 -->|always| TM(["Details: Guest OS memory is under pressure"])
  S31 -->|started another way: no cause inside, or signs point below| TA(["Next object: Users say the VM is slow"])
  click TF "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  click TQ "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md" "Guest OS CPU queue is high" _blank
  click TM "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-slow.md" "Users say the VM is slow" _blank
  class TQ,TM,TA,TF detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.1.1 follows 2.1 only. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Symptom

1.1 Quantify (Guest OS).
   - Ask the user which transaction is slow.
   - Ask the user how slow it is: the response time now, and the normal response time.
   - Ask the user when it is slow: at one time, on a schedule, or all the time. This is the slow period. Use it in every later step, in Linux and in vSphere.
   - Read the counters of the slow period at their highest resolution: the sar history, or vmstat and iostat at 1-5 seconds while the problem occurs.
   - If the slow period is known, → step 1.1.1.
   - If the slow period is not known, name it as the first value that is missing, and do phase 2 with the values that are given.

1.1.1 Am I alone? (Guest OS).
   - Do this step only when Quantify gave the slow period.
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - List the other servers of the same application, and if it has no application object, the other VMs of the same VM folder: [`vcf-operations/dashboards/business-applications`](../../../vcf-operations/dashboards/business-applications.md), section Finding sibling Guest OS. Ask the application team if the same transaction is slow on them in the slow period.
   - Read Guest OS Performance (%) of each such server in the slow period: the rows Guest CPU Run Queue per vCPU, Guest Disk Queue, Guest Free Memory and Guest Page-Out Rate ([`guest-os/system/guest-os-performance`](../guest-os-performance.md)).
   - Guest OS Performance (%) holds no page-in. Read the page-in apart on each server: `pswpin`, `pgmajfault` and the memory pressure (`avg10` of `/proc/pressure/memory`). The memory flow of step 2.2 uses this reading and does not ask again.
   - Not alone: several servers show the same row not green, or the same slow transaction → [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md).
   - If the VM folder flow or the VM slow flow opened this flow, use its result and do not open the folder flow again.
   - Do phase 2 in every case. The folder flow reads what the servers share, and phase 2 reads this server. The folder flow opens this flow for one server to find the shared factor inside the VMs, so phase 2 is that reading.

### 2. Inside Linux
Do this phase in every case. Do all the steps, also when one of them finds a cause.

2.1 CPU queue (Guest OS).
   - Read the run queue: `r` in vmstat. See [`guest-os/cpu/metrics/run-queue`](../../cpu/metrics/run-queue.md).
   - Compare the run queue with the vCPU count.
   - Read the load average (`uptime`, `/proc/loadavg`) and compare it with the vCPU count. See [`guest-os/system/linux-kernel-work-and-clock`](../linux-kernel-work-and-clock.md), section Load average.
   - If the load average is high and the vCPUs are idle, tasks wait for IO. Read the disk in step 2.4. Do not recommend more vCPUs.
   - Read the pressure stall information in `/proc/pressure/cpu`. It gives the share of time when at least one task waited for a CPU. Compare `avg10` of the `some` line with a normal period.
   - If `avg10` is clearly higher than in the normal period, → step 2.1.1, also when the run queue is not above the vCPU count.
   - If the run queue is above the vCPU count, → step 2.1.1.
   - If the run queue is not above the vCPU count and `avg10` is as in the normal period, the CPU queue is not the cause.

2.1.1 Cause of the queue (Guest OS).
   - Do this step only when CPU queue is above the vCPU count, or the CPU pressure is clearly higher than normal.
   - Open the Guest OS CPU flow → [`guest-os/cpu/guest-os-cpu-queue-high`](../../cpu/guest-os-cpu-queue-high.md). It reads the time of each vCPU, the kernel and driver work, and the context switch rate.
   - If every vCPU is busy, that flow also opens the VM flow.

2.2 Memory (Guest OS).
   - Read the memory before the disk.
   - Open the Guest OS memory flow → [`guest-os/memory/guest-os-memory-pressure`](../../memory/guest-os-memory-pressure.md). It reads the memory pressure, swap and MemAvailable.
   - If the balloon takes guest memory, that flow also opens the VM flow.

2.3 Huge page compaction (Guest OS).
   - Do this step also when Linux does not swap. A memory pressure above 0 with no swap has three possible causes: compaction, page cache that Linux frees, or page cache that Linux reads back. This step checks the compaction. See [`guest-os/system/linux-kernel-work-and-clock`](../linux-kernel-work-and-clock.md), section Huge page compaction.
   - Read `compact_stall` in `/proc/vmstat` two times in the slow period.
   - If `compact_stall` does not increase, compaction is not the cause.
   - If `compact_stall` increases, read the memory pressure while the problem occurs: `avg10` in the `some` line of `/proc/pressure/memory`.
   - Read the active value, the one in brackets, of `/sys/kernel/mm/transparent_hugepage/enabled`. If the active value is `never`, the applications get no huge pages. Another program or driver that asks for large contiguous memory is then a possible cause. Ask the Linux admin which one does.
   - If the active value of `enabled` is not `never`, read the active value of `/sys/kernel/mm/transparent_hugepage/defrag`. The value decides which applications wait for compaction.
   - If the active value of `defrag` is `always`, each application that gets huge pages can wait. If the active value is `madvise`, the kernel default, or `defer+madvise`, only an application that asks for huge pages can wait.
   - If the active value is `defer`, the kernel compacts in the background and the application does not wait. If the active value is `defer` or `never`, another program or driver that asks for large contiguous memory is a possible cause. Ask the Linux admin which one does.
   - If `compact_stall` increases and `avg10` is above 0, or Linux has no `/proc/pressure/memory`, compaction is a possible cause inside Linux.
   - An increase of `compact_stall` is no proof.
   - To prove the cause, advise the Linux admin to set `defer` on a test VM with the same load, to compare the response time of the slow transaction, and to read the advice of the application vendor before a change of the production VM.

2.4 Disk (Guest OS).
   - If step 2.2 found paging, the disk queue can be the result of the memory shortage. Report the memory shortage as the cause, and the disk queue as its possible result.
   - Read the queue size (`aqu-sz`) and the wait of each request (`r_await`, `w_await`) in iostat. Read `/proc/pressure/io`. See [`guest-os/storage/disk-queue`](../../storage/disk-queue.md).
   - If the wait is high in Linux and the VM disk latency is low, the IO waits inside Linux: in the queue, the IO scheduler or the filesystem. This wait is before the IO reaches the VM.
   - If the wait is high in Linux and the VM disk latency is high, the wait is below Linux: in the VM and its storage.
   - If the queue and the wait are as in a normal period, the disk is not the cause.

2.5 Network receive drops (Guest OS).
   - Read the ring-full drops of the vmxnet3 interface: `pkts rx OOB` for each receive queue in `ethtool -S`. Do not use RX dropped in `ip -s link`, because it leaves these drops out.
   - If there are ring-full drops, the receive ring of the guest is full. The cause and the fix are inside Linux. See [`vsphere/technology/network/vm-network-slow`](../../../vsphere/technology/network/vm-network-slow.md).
   - If there are no ring-full drops, a full receive ring is not the cause. If there are, advise the Linux admin with the result of the VM network flow: a larger ring, more receive queues, or more CPU for the Guest OS.

2.6 Network interrupt work (Guest OS).
   - The sign is one full vCPU while the other vCPUs are idle. Do this step also when the run queue is not above the vCPU count. See [`guest-os/system/linux-kernel-work-and-clock`](../linux-kernel-work-and-clock.md), section Network interrupt work.
   - Read `%soft` of each vCPU in `mpstat -P ALL` in the slow period. `%soft` is the share of time that a vCPU spends on software interrupts.
   - Do not read the average of all vCPUs.
   - Compare `%soft` of each vCPU with the other vCPUs, and with the normal period in the sar history (`sar -u ALL -P ALL`). No source gives a limit for `%soft`, so a clear difference is the sign.
   - If no vCPU has a `%soft` clearly above the other vCPUs or above its normal period, this step shows no sign of network interrupt work.
   - If a vCPU has a `%soft` clearly above, read the `NET_RX` row of `/proc/softirqs` two times. `NET_RX` counts the software interrupts for received packets on each vCPU.
   - Compare the increase of `NET_RX` on that vCPU only with the increase of `NET_RX` on the other vCPUs. Do not compare `NET_RX` with another row. On a VM with one vCPU, skip this comparison and use the third column of `/proc/net/softnet_stat`.
   - Read the line of that vCPU in `/proc/net/softnet_stat` two times. The third column, a hexadecimal number, counts how often the processing of received packets used up its packet or time budget in one cycle.
   - Read the CPU time of the thread `ksoftirqd/N` in `top`. N is the number of the vCPU.
   - If the third column increases, received packets keep that vCPU busy. Network interrupt work is a cause inside Linux. A busy `ksoftirqd/N` confirms that the vCPU does not finish this work in time.
   - If the third column does not increase and `NET_RX` increases the most on that vCPU, report network interrupt work as a possible cause.
   - If neither is true, the software interrupts have another source. Report `%soft` of that vCPU.
   - Read `/proc/interrupts` for the receive queues of the vmxnet3 interface. If one vCPU takes the interrupts of most queues, advise the Linux admin to spread the queues over more vCPUs. Do not recommend more vCPUs for it. A manual setting can be replaced by the `irqbalance` service.

2.7 Audit rules (Guest OS).
   - Do this step and step 2.9 also when no wait is high. See [`guest-os/system/linux-kernel-work-and-clock`](../linux-kernel-work-and-clock.md), section Audit rules.
   - Read `%sys` of each vCPU in `mpstat -P ALL` in the slow period. `%sys` is the share of time in the kernel, without interrupts.
   - Compare `%sys` with `%system` of a normal period in the sar history. If there is no normal period to compare with, list the audit rules.
   - If `%sys` is not higher than in the normal period, the system call rules show no sign of a delay. Read `backlog` in every case.
   - If `%sys` is higher, list the audit rules with `auditctl -l`. If the list is empty, report the high system time with the verdict.
   - Read `backlog` and `backlog_limit` in `auditctl -s`. If `backlog` is above `backlog_limit`, a program that causes an audit event waits until the audit service has read older events.
   - Audit rules are a possible cause and no proof. To prove the cause, advise the Linux admin to run the same load on a test VM with and without the rules, and to compare the response time.
   - The security team decides if a rule changes. The number of rules can go down with no loss: one rule can name several system calls when the other fields are the same.

2.8 Logs and known issues (Guest OS).
   - Read the system journal and the kernel log in the slow period. Search for entries about CPU, drivers and services that started or stopped. If one is at the start of the slow period, it is a possible cause: report it and its time. If there is none, the logs do not rule out a cause.
   - Search the knowledge base of the distribution for known issues of the Guest OS build, its drivers and VMware Tools. The list changes, so it is not in the knowledge base.
   - If no search result is given, name the search terms, so that the Linux admin can search. Do not name an issue from memory.

2.9 Clock source (Guest OS).
   - Read `/sys/devices/system/clocksource/clocksource0/current_clocksource`.
   - If the clock source is `tsc`, the setting in Linux is right. See [`guest-os/system/linux-kernel-work-and-clock`](../linux-kernel-work-and-clock.md), section Clock source.
   - If the clock source is `tsc` and the slow application reads the time very often, report this with the verdict. Ask the VMware admin to do the log step of [`vsphere/object-types/esxi/esxi-slow`](../../../vsphere/object-types/esxi/esxi-slow.md) for the ESXi host of the VM.
   - If the clock source is `hpet` or `acpi_pm`, each read of the time takes longer. It is a possible cause only for an application that reads the time very often.
   - Search `/proc/cmdline` for `clocksource=`, `tsc=` and `notsc`.
   - Search the kernel log for lines with `clocksource` and `unstable`. They say why Linux left the TSC.
   - Report the clock source, and the reason if the kernel log gives one. If a start parameter forces a clock source other than `tsc`, or stops the use of the TSC, such as `notsc`, advise the Linux admin to remove the parameter. Do not advise removing `clocksource=tsc`.

### 3. Verdict
Do this phase in every case. It needs the results of every step of phase 2. If step 1.1.1 opened the VM folder flow, add its result to the verdict.

3.1 Verdict.
   - If nothing is high in Linux and the users still report slowness, the cause is in the VM, or in a dependency outside the VM, such as another server that the application calls. Report both as possible.
   - If a step found a cause inside Linux, the cause is in the Guest OS or the application. Such a cause is a run queue, a memory stall, a disk wait with low VM disk latency, a full ring, a vCPU full of network interrupt work, audit rules, or a clock source other than `tsc` for an application that reads the time very often.
   - For that cause, read the size of the Guest OS ([`guest-os/system/guest-os-sizing`](../guest-os-sizing.md)) and its configuration ([`guest-os/system/guest-os-configuration-review`](../guest-os-configuration-review.md)).
   - Then read the contention of the VM in the slow period, in the result of the VM flow. If that result is not given, say that contention of the VM is not ruled out.
   - If the VM slow flow opened this flow, do not open it again: it already runs and checks the VM. End this flow and give it the verdict, inside Linux or below Linux.
   - If this flow started in another way and no step found a cause inside Linux, open the VM troubleshooting flow → [`vsphere/object-types/vm/vm-slow`](../../../vsphere/object-types/vm/vm-slow.md). Use the slow period from step 1.1.
   - If this flow started in another way and the signs point below Linux, open the same VM flow. These signs are: every vCPU is busy, or the disk wait is high and the VM disk latency is also high.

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
- guest-os/system/linux-kernel-work-and-clock
- vsphere/object-types/vm/vm-slow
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
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.9 (CPU, memory, compaction, disk, receive drops, interrupt work, audit rules, logs, clock source) against field practice; step 1.1 (quantify in Guest OS counters first) is settled.'
- 'To check: Section ''Checks'', steps 2.1 to 2.4: the vmstat fields (r, si, so, cs), the iostat fields (aqu-sz, r_await, w_await) and mpstat per-vCPU time; procps and sysstat man pages.'
- 'To check: Section ''Checks'', step 2.9: that a read of hpet or acpi_pm in a VM reaches a timer device that ESXi emulates, and what one read costs; no Broadcom page read for it.'
status: draft
```
