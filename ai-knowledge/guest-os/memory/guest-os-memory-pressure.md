# Guest OS memory is under pressure

## Symptom
- The Guest OS pages heavily, free memory is low, or an application runs out of memory. The counters are Windows or Linux counters.
- Started from step 2.2 of [`guest-os/system/troubleshooting/ms-windows-slow`](../system/troubleshooting/ms-windows-slow.md) or [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md).
- A lower layer can cause a Guest OS memory problem; the Guest OS cannot cause the VM's. The drill down goes to the VM.

## Flow
```mermaid
flowchart TD
  S1[1. Paging with a high disk queue, or Linux memory pressure?]
  S1 -->|yes| S2[2. Commit, page file, available memory]
  S2 --> S3[3. Application: leak or reserved block]
  S3 --> S4[4. Is the VM taking memory from the guest?]
  S4 -->|no| E4[Cause inside the Guest OS or the application]
  S4 -->|ballooned or host-swapped| D4[VM Memory slow]
  click D4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
```

## Checks, in order
1. Paging, disk queue and Linux memory pressure (Guest OS) ([`guest-os/memory/windows-memory`](windows-memory.md), section Page file).
   - Page-in and page-out (Windows) or swap-in and swap-out, `si` and `so` in vmstat (Linux), together with a high disk queue ([`guest-os/storage/disk-queue`](../storage/disk-queue.md)) → step 2. Paging alone is not a shortage: binaries, memory-mapped files and prefetch cause page-in.
   - Linux: read the memory pressure while the problem occurs, also when Linux does not swap. The memory pressure is `avg10` in the `some` line of `/proc/pressure/memory`: the share of the last 10 seconds when at least one task waited for memory. Do not read `total`, because it counts from the start of Linux and is above 0 on almost every VM. `avg10` above 0 → step 2. Reason: a task also waits while Linux frees memory, compacts memory for a huge page, or reads back page cache that it dropped too early. `si` and `so` show none of these.
   - Linux without `/proc/pressure/memory`: the kernel is built or started without pressure stall information, which the start parameter `psi=1` turns on. Read `compact_stall` and the `allocstall` lines of `/proc/vmstat` two times in the slow period instead. One of them increases → step 2.
   - Otherwise → stop.
2. Commit, page file and available memory (Guest OS).
   - Windows: % Committed. Performance drops near 90%. A growing Commit Limit means Windows grows the page file under pressure. Low Free with high Standby is normal.
   - Linux: pressure stall information, `/proc/pressure/memory`, gives the share of time tasks stalled on memory: direct reclaim, compaction, swap-in and refault of pages that were in use, a refault being page cache that Linux dropped and reads back. Linux measures this wait; VMware Tools does not collect it, so VCF Operations does not show it. Read MemAvailable, not MemFree: low free memory alone is normal, because Linux uses it as page cache. MemAvailable estimates the memory available for new applications without swapping, counting the page cache that can be reclaimed.
   - Linux with `avg10` of the memory pressure above 0, no swap and enough MemAvailable: the shortage is not the size of the memory. Huge page compaction is one cause: [`guest-os/system/troubleshooting/linux-os-slow`](../system/troubleshooting/linux-os-slow.md) checks it in the step after its memory step. If Linux slow opened this flow, continue there and do not start it again.
   - → step 3.
3. Application (Guest OS). In Use growing steadily is a leak. An application that reserves a contiguous block up front (a Java heap, a database) counts all of it as used ([`vsphere/technology/memory/concepts/guest-os-vs-vm-memory`](../../vsphere/technology/memory/concepts/guest-os-vs-vm-memory.md), section Example: VM more accurate; database: [`guest-os/memory/sql-server-memory`](sql-server-memory.md)). → step 4.
4. Memory taken by the VM (VirtualMachine). The balloon driver runs inside the guest and takes Free pages first, then Cache, then Modified, then In Use, so the guest pages out ([`vsphere/technology/memory/concepts/ballooning`](../../vsphere/technology/memory/concepts/ballooning.md), section Mechanism). Read VM Memory Ballooned (row Memory Ballooned in the threshold catalog). VM Memory Latency excludes the balloon, so a low Latency does not clear the VM. VM Memory Ballooned above the first level of its row, or pages swapped by the host (double paging) → [`vsphere/technology/memory/vm-memory-slow`](../../vsphere/technology/memory/vm-memory-slow.md). None of these: the cause is inside the Guest OS or the application; size it ([`guest-os/system/guest-os-sizing`](../system/guest-os-sizing.md)).

## Order rationale
- Paging and the Linux memory pressure first: they are the signs that memory costs the application time.
- Inside the guest before the VM: commit, page file and the application are cheap to read and common.
- The VM last: it is the lower layer, and a drill down goes down.

## Interpretation
- A balloon with high page-out: the balloon forced the guest to give up pages. The VM flow finds why: a limit or host pressure.
- No balloon with high page-out: the guest is short of memory by itself.

## Misconceptions
- "Linux does not swap, so memory is fine" → tasks also wait for direct reclaim, compaction and refault. Read the memory pressure.
- "Windows In Use = VM Active" → different layers; no mapping.
- "Page-in means memory shortage" → binaries, mapped files and prefetch cause page-in.
- "VM Memory Latency is low, so the VM did not hurt the guest" → Latency excludes the balloon.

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
  document: Knowledge base synthesis of the files in internal_derive; Linux kernel documentation (pressure stall information, kernel parameters); Linux kernel source (mm)
  path: 'Steps 1 and 2, Linux, the events of a memory stall: the callers of psi_memstall_enter in mm/page_alloc.c (direct compaction, direct reclaim), mm/filemap.c (refault of a workingset page) and mm/page_io.c (swap-in of a workingset page); allocstall: mm/vmscan.c; psi=1: https://docs.kernel.org/admin-guide/kernel-parameters.html. Step 2, Linux: https://docs.kernel.org/accounting/psi.html, https://docs.kernel.org/filesystems/proc.html (/proc/meminfo)'
corrections: []
review_notes: []
status: draft
```
