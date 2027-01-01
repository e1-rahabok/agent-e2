# Guest OS memory is under pressure

## Symptom
- The Guest OS pages heavily, free memory is low, or an application runs out of memory. The counters are Windows or Linux counters.
- Started from step 2.2 of [`guest-os/system/troubleshooting/ms-windows-slow`](../system/troubleshooting/ms-windows-slow.md) or [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md), or from step 1.2 of [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md).
- A lower layer can cause a Guest OS memory problem; the Guest OS cannot cause the VM's. The drill down goes to the VM.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Paging, or Linux memory pressure?"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Below["3. Below the guest"]
    S31["3.1 Is the VM taking memory from the guest?"]
  end
  subgraph Inside["4. Inside the guest"]
    S41["4.1 Commit, page file, available memory"]
    S42["4.2 Application: leak or reserved block"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S41 ~~~ S42
  S11 -->|clearly above the usual level, flow started alone or from VM Memory slow| Alone
  S21 -->|other servers of the application or folder page too| TF(["Next object: VM folder is slow"])
  S21 -->|own cause| Below
  S11 -->|Windows slow or Linux slow opened this flow| Below
  S31 -->|swap-in by the host, or the balloon hurts| D4(["Next object: VM Memory slow"])
  S31 -->|the balloon does not explain the paging| Inside
  click TF "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  click D4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  class D4,TF detail
```

## Checks

Do not reopen the flow that opened this one; return to it with the result. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

Steps such as 4.1 and 4.2 are independent: do them together.

### 1. Problem

1.1 Paging and Linux memory pressure (Guest OS).
   - Windows: read first the read wait, Memory\Page Reads/sec × PhysicalDisk\Avg. Disk sec/Read of the disk that holds the page file. The result is the seconds of waiting in each second, summed over all threads. It is a value derived from the two counters, and it counts high: Page Reads/sec also holds reads of program files and mapped files, from any disk. 100 reads/s at 0.5 ms give 0.05, and at 20 ms give 2. Read Memory\Pages Input/sec for the volume; one read can bring several pages.
   - Linux: read `pswpin` (the `si` column of vmstat), `pgmajfault` (major faults, which needed a disk read), `workingset_refault_file` and `workingset_refault_anon` in `/proc/vmstat`; each is a total since start, so read two times and take the difference.
   - Page-in is the wait. Page-out shows only that pages were given up. Page-in includes program files and mapped files, so a value above 0 is normal. Compare with a time when the application was well; for a ballooned VM, the time before the balloon grew. Page reads (Windows), page-in or memory pressure (Linux) clearly above that level → phase 2. The read wait gives the size of the cost. A higher read wait with flat Page Reads/sec and flat page-in comes from a slower disk, not from memory → [`guest-os/storage/disk-queue`](../storage/disk-queue.md). A high disk queue ([`guest-os/storage/disk-queue`](../storage/disk-queue.md)) makes the case stronger and is no condition.
   - Linux: read the memory pressure while the problem occurs, also when Linux does not swap. The memory pressure is `avg10` in the `some` line of `/proc/pressure/memory`: the share of the last 10 seconds when at least one task waited for memory. Do not read `total`, which counts from the start of Linux and is above 0 on almost every VM. `avg10` above 0 → phase 2. One short stall gives a value above 0, so compare it with the usual level.
   - Linux: `avg10` in the `full` line, the share of time when all tasks that had work waited for memory at once, shows how severe the wait is. The kernel documentation calls the impact of this state severe.
   - Linux: a low memory pressure with a raised `pswpin` does not clear the balloon. A swap-in counts as memory pressure only for a page that was recently in active use, and a balloon takes cold pages first. `pswpin` or `pgmajfault` clearly above the usual level → phase 2.
   - Linux without `/proc/pressure/memory`: the kernel is built or started without pressure stall information, which the start parameter `psi=1` turns on. Read `compact_stall` and the `allocstall` lines of `/proc/vmstat` two times in the slow period instead. One of them increases → phase 2.
   - If Windows slow or Linux slow opened this flow and the level is clearly above the usual one, they have asked the question: → phase 3. When VM Memory slow opened it, → phase 2.
   - Otherwise → stop, and return to the flow that opened this one. If [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md), step 1.2, opened it, the balloon is clear.

### 2. Am I alone?
Do this phase only when Paging and Linux memory pressure (step 1.1) is clearly above the usual level and this flow started on its own, such as from an alert, or when VM Memory slow opened it: that flow read memory, not paging. Windows slow and Linux slow have asked already: skip this phase.

2.1 Am I alone? (Guest OS).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../sp5-framework/performance/am-i-alone.md).
   - Read the same counter on the other servers of the same application, and if it has no application object, of the same VM folder ([`vcf-operations/dashboards/business-applications`](../../vcf-operations/dashboards/business-applications.md), section Finding sibling Guest OS), in the same period: Page Reads/sec and Pages Input/sec on Windows; the memory pressure, `pswpin` and `pgmajfault` on Linux. Guest OS Performance (%) holds the page-out rate and the free memory, and no page-in, so read the page-in on each server.
   - A server with low memory use and a high page-in counts: it can be ballooned.
   - A group, most servers, or an outlier: → [`vsphere/object-types/vm-folder/vm-folder-slow`](../../vsphere/object-types/vm-folder/vm-folder-slow.md).
   - Own cause: → phase 3.

### 3. Below the guest
Do this phase only when Paging and Linux memory pressure is clearly above the usual level. When Am I alone? ran, also only when it finds that the cause is on this server.

3.1 Memory taken by the VM (VirtualMachine).
   - Read VM Memory Swapped and its swap-in rate, and VM Memory Ballooned, in the slow period. The balloon driver takes Free pages first, then Cache, then Modified, then In Use ([`vsphere/technology/memory/concepts/ballooning`](../../vsphere/technology/memory/concepts/ballooning.md), section Mechanism). VM Memory Latency excludes the balloon, so a low Latency does not clear the VM.
   - If pages are swapped in, the host took them below the guest and the VM waits → [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md).
   - If the VM is ballooned, compare Page Reads/sec (Windows), the memory pressure (Linux) and the page-in of step 1.1 with the time before the balloon grew. If one of them rose when or after the balloon grew, the balloon hurts the guest → [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md), phase 2, which asks "Am I alone?"; phase 3 finds why ESXi ballooned the VM.
   - If none of them rose, the balloon costs nothing now. Do not recommend an action for it. A higher Windows read wait alone, or a higher Linux pressure with flat `pswpin`, `pgmajfault` and refault counters while the guest disk got slower, points to storage, not to the balloon.
   - If [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md), step 1.2, opened this flow and the balloon hurts the guest, continue at phase 2 of that flow and do not repeat its phase 1. In every other case that it opened this flow, return to that step with the result that the balloon is clear, and do not open this flow again.
   - If the balloon does not explain the paging → phase 4.

### 4. Inside the guest
Do this phase only when Memory taken by the VM does not explain the paging. Steps 4.1 and 4.2 are independent: do them together.

4.1 Commit, page file and available memory (Guest OS).
   - Windows: read % Committed. Near 90% and above, performance drops and the commit is a possible cause. If the Commit Limit grows, Windows grows the page file under pressure. Do not report low Free with high Standby as a shortage: it is normal.
   - Linux: read MemAvailable, not MemFree. Low free memory alone is normal, because Linux uses it as page cache. MemAvailable estimates the memory for new applications without swapping. If it is low while the memory pressure is above its usual level, the size of the memory is a possible cause. No source gives a limit for low.
   - Linux: read the memory pressure in `/proc/pressure/memory`. It counts direct reclaim, compaction, swap-in and the refault of pages that were in use, a refault being page cache that Linux dropped and reads back. VMware Tools does not collect it, so VCF Operations does not show it: ask the Linux admin for it.
   - If the VM is ballooned, compare the guest swap with the configured memory minus the memory reservation. If the swap is smaller, the guest can fail (vSphere 9.1 documentation, p. 1874). Advise the admin of the Guest OS to enlarge it.
   - Linux with `avg10` of the memory pressure above 0, no swap and enough MemAvailable: the shortage is not the size of the memory. Huge page compaction is one cause: [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md) checks it in the step after its memory step. If Linux slow opened this flow, continue there and do not start it again.

4.2 Application (Guest OS).
   - Read the memory of each process over time. If one process grows steadily, also at constant load, while the balloon does not grow, it is a leak: the pages of the balloon driver count as In Use too. Advise the application owner to restart the process, which helps until it grows again, and to fix the leak.
   - Do not report a Java heap or a database as a leak because its memory is large: it reserves a contiguous block up front, and all of it counts as used ([`vsphere/technology/memory/concepts/guest-os-vs-vm-memory`](../../vsphere/technology/memory/concepts/guest-os-vs-vm-memory.md), the example VM more accurate; database: [`guest-os/memory/sql-server-memory`](sql-server-memory.md)).
   - If nothing is found, advise the VMware admin to size the guest ([`guest-os/system/guest-os-sizing`](../system/guest-os-sizing.md)). Name two costs: while memory hot-add is enabled on a VM, its virtual NUMA layout is off, and on a host under pressure the host reclaims more from a larger VM.

## Metadata
```yaml
id: guest-os/memory/guest-os-memory-pressure
retriever_guide: troubleshooting
scope: guest-os
technology:
- memory
pillar:
- performance
product:
- windows
- linux
- vsphere
layer:
- guest-os
internal_derive:
- guest-os/memory/windows-memory
- guest-os/memory/sql-server-memory
- guest-os/storage/disk-queue
- guest-os/system/guest-os-sizing
- vsphere/technology/memory/concepts/ballooning
- vsphere/technology/memory/concepts/guest-os-vs-vm-memory
- vsphere/technology/memory/vm-memory-slow
related:
- guest-os/system/troubleshooting/ms-windows-slow
- guest-os/system/troubleshooting/linux-os-slow
- guest-os/system/guest-os-performance
source:
  document: Knowledge base synthesis of the files in internal_derive; vSphere 9.1 documentation (PDF built 2026-11-02); Microsoft Learn (page file sizing); Linux kernel documentation (pressure stall information, control group v2, kernel parameters); Linux kernel source (mm)
  path: 'Step 1, Windows: the read wait is derived from Page Reads/sec and Avg. Disk sec/Read. Step 1, Linux, full and swap-in: https://docs.kernel.org/accounting/psi.html and mm/page_io.c. Guest page-in: https://learn.microsoft.com/troubleshoot/windows-client/performance/how-to-determine-the-appropriate-page-file-size-for-64-bit-versions-of-windows and https://docs.kernel.org/admin-guide/cgroup-v2.html; guest swap size (p. 1874); Steps 1 and 3, Linux, the events of a memory stall: the callers of psi_memstall_enter in mm/page_alloc.c (direct compaction, direct reclaim), mm/filemap.c (refault of a workingset page) and mm/page_io.c (swap-in of a workingset page); allocstall: mm/vmscan.c; psi=1: https://docs.kernel.org/admin-guide/kernel-parameters.html. Step 3, Linux: https://docs.kernel.org/accounting/psi.html, https://docs.kernel.org/filesystems/proc.html (/proc/meminfo)'
corrections: []
review_notes:
- 'To check: Section ''Checks'', step 4.2: that memory hot-add turns off the virtual NUMA layout comes from a search summary of Broadcom KB 311579, not read in full (https://knowledge.broadcom.com/external/article/311579).'
status: draft
```
