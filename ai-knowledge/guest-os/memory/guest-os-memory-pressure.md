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
    S111["1.1.1 Am I alone?"]
  end
  subgraph Below["2. Below the guest"]
    S21["2.1 Is the VM taking memory from the guest?"]
  end
  subgraph Inside["3. Inside the guest"]
    S31["3.1 Commit, page file, available memory"]
    S32["3.2 Application: leak or reserved block"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32
  S11 -->|clearly above the usual level, flow started alone| S111
  S111 -->|other servers of the application or folder page too| TF(["Next object: VM folder is slow"])
  S111 -->|own cause| Below
  S11 -->|Windows slow or Linux slow opened this flow| Below
  S21 -->|swap-in by the host, or the balloon hurts| D4(["Next object: VM Memory slow"])
  S21 -->|the balloon does not explain the paging| Inside
  click TF "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  click D4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  class D4,TF detail
```

## Checks

Do not reopen the flow that opened this one; return to it with the result.

Steps such as 3.1 and 3.2 are independent: do them together. Step 1.1.1 follows 1.1 only.

### 1. Problem

1.1 Paging and Linux memory pressure (Guest OS).
   - Windows: read first the read wait, Memory\Page Reads/sec × PhysicalDisk\Avg. Disk sec/Read of the disk that holds the page file. The result is the seconds of waiting in each second, summed over all threads. It is a value derived from the two counters, and it counts high: Page Reads/sec also holds reads of program files and mapped files, from any disk. 100 reads/s at 0.5 ms give 0.05, and at 20 ms give 2. Read Memory\Pages Input/sec for the volume; one read can bring several pages.
   - Linux: read `pswpin` (the `si` column of vmstat), `pgmajfault` (major faults, which needed a disk read), `workingset_refault_file` and `workingset_refault_anon` in `/proc/vmstat`; each is a total since start, so read two times and take the difference.
   - Page-in is the wait. Page-out shows only that pages were given up. Page-in includes program files and mapped files, so a value above 0 is normal. Compare with a time when the application was well; for a ballooned VM, the time before the balloon grew. Page reads (Windows), page-in or memory pressure (Linux) clearly above that level → step 1.1.1. The read wait gives the size of the cost. A higher read wait with flat Page Reads/sec and flat page-in comes from a slower disk, not from memory → [`guest-os/storage/disk-queue`](../storage/disk-queue.md). A high disk queue ([`guest-os/storage/disk-queue`](../storage/disk-queue.md)) makes the case stronger and is no condition.
   - Linux: read the memory pressure while the problem occurs, also when Linux does not swap. The memory pressure is `avg10` in the `some` line of `/proc/pressure/memory`: the share of the last 10 seconds when at least one task waited for memory. Do not read `total`, which counts from the start of Linux and is above 0 on almost every VM. `avg10` above 0 → step 1.1.1. One short stall gives a value above 0, so compare it with the usual level.
   - Linux: `avg10` in the `full` line, the share of time when all tasks that had work waited for memory at once, shows how severe the wait is. The kernel documentation calls the impact of this state severe.
   - Linux: a low memory pressure with a raised `pswpin` does not clear the balloon. A swap-in counts as memory pressure only for a page that was recently in active use, and a balloon takes cold pages first. `pswpin` or `pgmajfault` clearly above the usual level → step 1.1.1.
   - Linux without `/proc/pressure/memory`: the kernel is built or started without pressure stall information, which the start parameter `psi=1` turns on. Read `compact_stall` and the `allocstall` lines of `/proc/vmstat` two times in the slow period instead. One of them increases → step 1.1.1.
   - If Windows slow or Linux slow opened this flow and the level is clearly above the usual one, they have asked the question: → phase 2. When VM Memory slow opened it, → step 1.1.1.
   - Otherwise → stop, and return to the flow that opened this one. If [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md), step 1.2, opened it, the balloon is clear.

1.1.1 Am I alone? (Guest OS).
   - Do this step only when Paging and Linux memory pressure is clearly above the usual level and this flow started on its own, such as from an alert. When Windows slow or Linux slow opened this flow, step 1.1.1 of that flow has asked the question: use its result and do not ask again. When VM Memory slow opened it, that flow has read the memory of the VMs, not the paging of the guests: ask here.
   - Read the same counter on the other servers of the same application, and if it has no application object, of the same VM folder ([`vcf-operations/dashboards/business-applications`](../../vcf-operations/dashboards/business-applications.md), section Finding sibling Guest OS), in the same period: Page Reads/sec and Pages Input/sec on Windows; the memory pressure, `pswpin` and `pgmajfault` on Linux. Guest OS Performance (%) holds the page-out rate and the free memory, and no page-in, so read the page-in on each server.
   - Leave out an idle server: its page-in is at the usual level and its memory use is low. A server with low memory use and a high page-in counts: it can be ballooned.
   - Not alone: several servers page above their usual level → [`vsphere/object-types/vm-folder/vm-folder-slow`](../../vsphere/object-types/vm-folder/vm-folder-slow.md). If that flow opened this flow, use its result and do not open it again.
   - Own cause: this server is alone, no other server is busy, it is clearly worse than the others, or the folder flow found no cause → phase 2. Alone does not clear the folder or the host.

### 2. Below the guest
Do this phase only when Paging and Linux memory pressure is clearly above the usual level. When Am I alone? ran, also only when it finds that this server is alone, has no busy sibling or is clearly worse than its siblings, or when the VM folder flow found no cause.

2.1 Memory taken by the VM (VirtualMachine).
   - Read VM Memory Swapped and its swap-in rate, and VM Memory Ballooned, in the slow period. The balloon driver takes Free pages first, then Cache, then Modified, then In Use ([`vsphere/technology/memory/concepts/ballooning`](../../vsphere/technology/memory/concepts/ballooning.md), section Mechanism). VM Memory Latency excludes the balloon, so a low Latency does not clear the VM.
   - If pages are swapped in, the host took them below the guest and the VM waits → [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md).
   - If the VM is ballooned, compare Page Reads/sec (Windows), the memory pressure (Linux) and the page-in of step 1.1 with the time before the balloon grew. If one of them rose when or after the balloon grew, the balloon hurts the guest → [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md), phase 2, which asks "Am I alone?"; phase 3 finds why ESXi ballooned the VM.
   - If none of them rose, the balloon costs nothing now. Do not act on it. A higher Windows read wait alone, or a higher Linux pressure with flat `pswpin`, `pgmajfault` and refault counters while the guest disk got slower, points to storage, not to the balloon.
   - If [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md), step 1.2, opened this flow and the balloon hurts the guest, continue at phase 2 of that flow and do not repeat its phase 1. In every other case that it opened this flow, return to that step with the result that the balloon is clear, and do not open this flow again.
   - If the balloon does not explain the paging → phase 3.

### 3. Inside the guest
Do this phase only when Memory taken by the VM does not explain the paging. Steps 3.1 and 3.2 are independent: do them together.

3.1 Commit, page file and available memory (Guest OS).
   - Windows: % Committed. Performance drops near 90%. A growing Commit Limit means Windows grows the page file under pressure. Low Free with high Standby is normal.
   - Linux: pressure stall information, `/proc/pressure/memory`, gives the share of time tasks stalled on memory: direct reclaim, compaction, swap-in and refault of pages that were in use, a refault being page cache that Linux dropped and reads back. Linux measures this wait; VMware Tools does not collect it, so VCF Operations does not show it. Read MemAvailable, not MemFree: low free memory alone is normal, because Linux uses it as page cache. MemAvailable estimates the memory available for new applications without swapping, counting the page cache that can be reclaimed.
   - With ballooning, the guest swap must be at least the configured memory minus the memory reservation, or the guest can fail (vSphere 9.1 documentation, p. 1874).
   - Linux with `avg10` of the memory pressure above 0, no swap and enough MemAvailable: the shortage is not the size of the memory. Huge page compaction is one cause: [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md) checks it in the step after its memory step. If Linux slow opened this flow, continue there and do not start it again.

3.2 Application (Guest OS).
   - Read the memory of each process over time. A leak is one process that grows steadily, also at constant load, while the balloon does not grow: the pages of the balloon driver count as In Use too. Action: restart the process, which helps until it grows again, and ask the application owner for the fix.
   - An application that reserves a contiguous block up front (a Java heap, a database) counts all of it as used ([`vsphere/technology/memory/concepts/guest-os-vs-vm-memory`](../../vsphere/technology/memory/concepts/guest-os-vs-vm-memory.md), the example VM more accurate; database: [`guest-os/memory/sql-server-memory`](sql-server-memory.md)).
   - Without a finding, size the guest ([`guest-os/system/guest-os-sizing`](../system/guest-os-sizing.md)). While memory hot-add is enabled on a VM, its virtual NUMA layout is off. On a host under pressure, the host reclaims more from a larger VM.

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
- 'To check: Section ''Checks'', step 3.2: that memory hot-add turns off the virtual NUMA layout comes from a search summary of Broadcom KB 311579, not read in full (https://knowledge.broadcom.com/external/article/311579).'
status: draft
```
