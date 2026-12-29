# Windows memory management

## Layer
- Guest OS layer: Windows or Linux, running on the VM. The VM is a virtual motherboard; it cannot see inside the Guest OS.
- Counters here come from inside the Guest OS (PerfMon, WMI, or VMware Tools). vCenter and VCF Operations store some of them on the VirtualMachine object. That is a data path, not ownership.

## Nature
- Poorly documented; even Microsoft sources conflict. The Sysinternals article series Pushing the Limits of Windows describes virtual memory and is a reference.

## Categories
```text
Cached    = Standby + Modified
Available = Standby + Free
In Use    = Total - (Modified + Standby + Free)
```
![Windows memory categories](images/windows-memory-categories-diagram.png)
- Available: usable immediately, without saving the page first.
- Sysinternals also shows Transition and Zeroed.

| Category | Facts |
|---|---|
| In Use | Main Task Manager counter. Not the minimum Windows requires: Windows compresses In Use pages even with plenty free (example: 457 MB of 6.8 GB compressed, 8.9 GB available). ESXi compresses only when low on free. VCF Operations (since 8.6): Used Memory. Memory leaks grow In Use until the OS runs out. |
| Modified | Changed pages no longer used. Must be written to disk before reuse. Part of Cache, not Available. Written in batches to reduce IO (and SSD wear). |
| Standby | Three levels in VMware Tools: Standby Core, Standby Normal, Standby Reserve. Behaviour differs by application: example Exchange 2013 with Standby Normal swinging up to 90%; example Tableau where Standby Reserve grew after memory doubled. Hard to size on. |
| Cache | More cache, fewer misses. Prefetch and SuperFetch show the complexity; the UI simplifies it. |
| Free | Immediately usable, excluding cache. Low Free is fine with high Standby; it can touch 0 MB momentarily. |

![Windows In Use with compressed pages](images/windows-memory-in-use-with-compressed-pages.png)
![Windows Standby Normal swinging widely on an Exchange 2013 mailbox server; Standby Core and Standby Reserve stay negligible](images/windows-memory-standby-normal-swings-on-exchange-server.png)

## Free memory guidance
- Server VMs: read free memory against the Guest OS KPI row "Free memory (MB)" in the threshold catalog (one place per number).
- VDI VMs run with less: the free memory of every desktop adds up (10K users × 100 MB = 1 TB). The KPI has no VDI level.
- Near-zero free memory with healthy other metrics is ideal: no waste.
- Free, page-in rate and commit ratio are capacity (utilization) metrics, not contention. They cannot measure severity. Windows has no counter for the time that a thread waits for memory. Linux measures this wait as memory pressure, `/proc/pressure/memory` ([`guest-os/memory/guest-os-memory-pressure`](guest-os-memory-pressure.md), step 1.1).
- A freed guest page only updates the guest free list; the hypervisor keeps the page mapped. Hence high Consumed after Active has dropped.

## Page file
- Paging is integral: Windows uses the page file while physical memory is free. Microsoft advises not disabling it. Let Windows manage its size.
- System-managed size: the minimum depends on page file use history, RAM ÷ 8 (at most 32 GB) and the crash dump setting; the maximum is 3 × RAM or 4 GB, whichever is larger. Windows grows the file when the commit charge passes 90% of the commit limit (Microsoft Learn, How to determine the appropriate page file size for 64-bit versions of Windows).
- Processes see virtual memory backed by RAM and page file. Paging moves pages between page file and RAM.
- Page file size is a poor sizing input: SuperFetch prefetches pages that are never used. Paging rate (recent 300 s in VCF Operations) is more realistic.
- Page in: a potential performance indicator. Page out: a potential capacity indicator.
- Paging does not always mean memory shortage: application binary load, memory-mapped files (processes exchanging data, large files), proactive prefetch (page-in with no page-out), background trimming of idle processes to the page file.
- High page-in and page-out together with a high disk queue: likely a memory performance problem.
- Judge by change and by the application's history; no universal threshold. %pagefile 100% = page file full; no guidance.
- VMware Tools: Guest | Swap Space Remaining.

## Paging metrics
- Unit: pages, not MB. Windows mixes 4 KB and 2 MB (large) pages per process; no conversion possible.
- Page-in rate: reads through the paging and cache system, including cacheable reads (double-counted pages/s).
- Page-out: less important; usually idle pages. Large pages are never paged out.
- 3,325 VMs, 4 months, 99th percentile of 5-minute values: 97% below 32,000 pages; a few above 500,000.
![Windows page-out 99th percentile distribution across 3,325 VMs over 4 months](images/windows-memory-page-out-99th-percentile-distribution-across-vms.png)
- Example arithmetic: 10,000 pages/s × 4 KB × 300 s = 12 GB in 5 minutes.
- Across about 3K VMs: page-in max about 4x page-out; at the 99th percentile about 9x. Likely read-only pages (binaries) discarded instead of written.
- Both are momentary: the 99th percentile is usually far below the maximum (about 1,000 VMs checked).
- Example Oracle RAC VM: page-in and page-out correlated. 100,000 pages/s × 4 KB = 400 MB/s, 120 GB in 5 minutes.
- Profile view: highest and 99th percentile page-in and page-out, colour thresholds 1,000, 10,000, 100,000 (each 10x), plus sums. At least 1 week (2,016 points; the 99th percentile drops the top 20), preferably 3 months.
![Page-in vs page-out averages across about 3K VMs](images/windows-memory-page-in-vs-page-out-average-across-vms.png)

## Other counters
| Counter | Facts |
|---|---|
| Active File Cache Memory | Active subset of the system file cache (System Cache Resident Bytes, Memory \ Cache Bytes). Last observed value. |
| Committed Bytes | Committed virtual memory; not all written to the page file yet. Measures demand: can rise without In Use rising (example: committed 2x usage, Free and Cached unchanged). |
| Commit Limit | RAM + the current page file size. A growing limit is an early warning: Windows grows pagefile.sys under pressure. |
| % Committed | Keep below 80%. Performance drops at 90%. With the page file disabled, Windows slowed and applications crashed despite over 1 GB free. |

- Reserved memory (databases, JVM reserve a contiguous block) holds no data until committed. Committed memory is guaranteed in RAM or on disk (page file).

## Large cache flush on a file server
- Windows holds file writes in the system file cache and writes them to disk later. The pages not yet written are dirty pages.
- Microsoft describes one slowdown from this: a fast remote client writes a large amount of data to a file server whose storage is slower.
- Before Windows Server 2016: when the dirty pages reach the limit of the cache, further writes behave as write-through. A large amount of data can go to the disk at once. On slow storage this gives long delays, and the remote connection can time out.
- Windows Server 2016 and later: remote writes have a limit of their own, 5 GB per file by default. Windows flushes the file inline when the limit is exceeded. Heavy writes can slow down from time to time, and a time-out is unlikely.
- The limit is the registry value `RemoteFileDirtyPageThreshold` (DWORD, in pages of 4,096 bytes) under `HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management`. Microsoft advises a change only when heavy remote writes are consistently slow: raise it in steps of 256 MB, between 128 MB and 50% of the available memory, and restart Windows after each change. The value -1 removes the limit and is not recommended, because remote connections can time out.
- The slowdown needs remote writes to a file server. It does not explain a slow application on another kind of VM.

## Needed Memory (VMware Tools)
```text
Needed = physical - max(0, Unneeded - 5% of physical)
Unneeded = Free + Reserve Cache + Normal Priority Cache
```
- Derived by VMware Tools, not a Windows counter. Includes some cache; 5% buffer per general Microsoft guidance. Below it, the guest may swap.
- 10 GB VM: available 0 → 10 GB; available 2 GB → 8.5 GB; available 8 GB → 2.5 GB.
- Low free memory alone does not mean more memory is required: check other metrics case by case.

## Misconceptions
- "In Use is the minimum Windows requires" → Windows compresses In Use pages it does not use.
- "Page-in means memory shortage" → binaries, mapped files and prefetch cause page-in.

## Metadata
```yaml
id: guest-os/memory/windows-memory
retriever_guide: how-it-works
scope: guest-os
technology:
- memory
pillar:
- capacity
- performance
product:
- windows
- vcf-operations
layer:
- guest-os
internal_derive:
- vsphere/technology/memory/concepts/guest-os-vs-vm-memory
related:
- vsphere/technology/memory/metrics/virtual-motherboard/utilization
- guest-os/system/guest-os-sizing
- guest-os/system/guest-os-performance
images:
  - path: images/windows-memory-categories-diagram.png
    product: [windows]
    object: [VirtualMachine]
    topic: 'Windows memory categories'
    image_type: diagram
  - path: images/windows-memory-in-use-with-compressed-pages.png
    product: [windows]
    object: [VirtualMachine]
    metric: ['Guest OS Memory In Use', 'Guest OS Memory Compressed']
    image_type: screenshot
  - path: images/windows-memory-standby-normal-swings-on-exchange-server.png
    product: [windows]
    object: [VirtualMachine]
    metric: ['Guest OS Memory Standby Normal', 'Guest OS Memory Standby Core', 'Guest OS Memory Standby Reserve']
    image_type: timeline
    sample: '1 VM'
  - path: images/windows-memory-page-out-99th-percentile-distribution-across-vms.png
    product: [windows]
    object: [VirtualMachine]
    metric: ['Guest OS Memory Page Out']
    image_type: distribution
    sample: '3,325 VMs, 4 months'
  - path: images/windows-memory-page-in-vs-page-out-average-across-vms.png
    product: [windows]
    object: [VirtualMachine]
    metric: ['Guest OS Memory Page In', 'Guest OS Memory Page Out']
    image_type: table
    sample: 'about 3,000 VMs'
source:
  document: Knowledge base; Microsoft Learn, How to determine the appropriate page file size for 64-bit versions of Windows; Microsoft Learn, Troubleshoot Cache and Memory Manager Performance Issues, and Performance tuning for SMB file servers (fetched 2026-12-24)
  path: 'MS Windows > Memory. Large cache flush: https://learn.microsoft.com/en-us/windows-server/administration/performance-tuning/subsystem/cache-memory-management/troubleshoot, https://learn.microsoft.com/windows-server/administration/performance-tuning/role/file-server/smb-file-server'
corrections: []
review_notes:
- 'To check: Section ''Categories'': the category definitions against the references not read: https://blogs.technet.microsoft.com/markrussinovich/2008/11/17/pushing-the-limits-of-windows-virtual-memory/, http://brandonlive.com/2010/02/21/measuring-memory-usage-in-windows-7/'
status: draft
```
