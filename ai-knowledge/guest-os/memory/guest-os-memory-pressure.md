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
    S11["1.1 Paging and Linux memory pressure"]
    S12["1.2 Memory taken by the VM"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Commit, page file and available memory"]
    S22["2.2 Application: leak or reserved block"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S22
  S11 -->|above its usual level| Cause
  S12 -->|swap-in by the host, or the balloon hurts| TV(["Next object: VM Memory slow"])
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  class TV detail
```

## Checks
Do the steps of a phase together.

### 1. Problem

1.1 Paging and Linux memory pressure (Guest OS).
   - Windows: read Memory\Pages Input/sec and Memory\Page Reads/sec. Linux: read `pswpin` (the `si` column of vmstat), `workingset_refault_file` and `workingset_refault_anon` in `/proc/vmstat`; each is a total since start, so read two times and take the difference.
   - Page-in is the wait. Page-out shows only that pages were given up. Page-in includes program files and mapped files, so a value above 0 is normal. Compare with a time when the application was well. See [`guest-os/memory/windows-memory`](windows-memory.md), section Page file.
   - A high disk queue ([`guest-os/storage/disk-queue`](../storage/disk-queue.md)) makes the case stronger and is no condition.
   - Linux: read the memory pressure while the problem occurs, also when Linux does not swap. It is `avg10` in the `some` line of `/proc/pressure/memory`: the share of the last 10 seconds when at least one task waited for memory. Do not read `total`, which counts from the start of Linux. Compare `avg10` with its usual level.
   - Linux without `/proc/pressure/memory`: the kernel is built or started without pressure stall information, which the start parameter `psi=1` turns on. Read `compact_stall` and the `allocstall` lines of `/proc/vmstat` two times in the slow period instead.
   - If page-in or a Linux reading is clearly above its usual level, → phase 2.
   - Otherwise the guest is not paging: finish Memory taken by the VM, then read the End line below phase 2.

1.2 Memory taken by the VM (VirtualMachine).
   - Read VM Memory Swapped and its swap-in rate, and VM Memory Ballooned, in the slow period. The balloon driver takes Free pages first, then Cache, then Modified, then In Use ([`vsphere/technology/memory/concepts/ballooning`](../../vsphere/technology/memory/concepts/ballooning.md), section Mechanism). VM Memory Latency excludes the balloon, so a low Latency does not clear the VM.
   - If pages are swapped in, the host took them below the guest and the VM waits → [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md).
   - If the VM is ballooned, compare the page-in of Paging and Linux memory pressure with the time before the balloon grew. If page-in rose when or after the balloon grew, the balloon hurts the guest → [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md), phase 2, which finds why ESXi ballooned the VM.
   - If page-in is flat, the balloon costs nothing now. Do not act on it.
   - If step 1.2 of VM Memory slow opened this flow and the balloon hurts the guest, continue at phase 2 of that flow and do not repeat its phase 1. In every other case that it opened this flow, return to its step 1.2 with the result that the balloon is clear, and do not open this flow again.

### 2. Cause
Do this phase only when Paging and Linux memory pressure is above its usual level. When Memory taken by the VM shows that the balloon causes the paging, the cause is below the guest.

2.1 Commit, page file and available memory (Guest OS).
   - Windows: % Committed. Performance drops near 90%. A growing Commit Limit means Windows grows the page file under pressure. Low Free with high Standby is normal.
   - Linux: read MemAvailable, not MemFree. Low free memory alone is normal, as Linux uses it as page cache. MemAvailable estimates the memory available for new applications without swapping.
   - With ballooning, the guest swap must be at least the configured memory minus the memory reservation, or the guest can fail (vSphere 9.1 documentation, p. 1874).
   - Linux with `avg10` of the memory pressure above its usual level, no swap and enough MemAvailable: the shortage is not the size of the memory. Huge page compaction is one cause: [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md) checks it in the step after its memory step. If Linux slow opened this flow, continue there and do not start it again.

2.2 Application (Guest OS).
   - Read the memory of each process over time. A leak is one process that grows steadily, also at constant load, while the balloon does not grow: the pages of the balloon driver count as In Use too.
   - An application that reserves a contiguous block up front (a Java heap, a database) counts all of it as used ([`vsphere/technology/memory/concepts/guest-os-vs-vm-memory`](../../vsphere/technology/memory/concepts/guest-os-vs-vm-memory.md), section Example: VM more accurate; database: [`guest-os/memory/sql-server-memory`](sql-server-memory.md)).
   - Action for a leak: restart the process, which helps until it grows again, and ask the application owner for the fix.

End: without a finding above, size the guest ([`guest-os/system/guest-os-sizing`](../system/guest-os-sizing.md)) and return to the flow that opened this one. Adding memory to a VM with memory hot-add turns off its virtual NUMA layout, and on a host under pressure the host then reclaims more.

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
  path: 'Guest page-in: https://learn.microsoft.com/troubleshoot/windows-client/performance/how-to-determine-the-appropriate-page-file-size-for-64-bit-versions-of-windows and https://docs.kernel.org/admin-guide/cgroup-v2.html; guest swap size (p. 1874); Steps 1.1 and 2.1, Linux, the events of a memory stall: the callers of psi_memstall_enter in mm/page_alloc.c (direct compaction, direct reclaim), mm/filemap.c (refault of a workingset page) and mm/page_io.c (swap-in of a workingset page); allocstall: mm/vmscan.c; psi=1: https://docs.kernel.org/admin-guide/kernel-parameters.html. Step 2.1, Linux: https://docs.kernel.org/accounting/psi.html, https://docs.kernel.org/filesystems/proc.html (/proc/meminfo)'
corrections: []
review_notes:
- 'To check: Section ''Checks'', end: that memory hot-add turns off the virtual NUMA layout comes from a search summary of Broadcom KB 311579, not read in full (https://knowledge.broadcom.com/external/article/311579).'
status: draft
```
