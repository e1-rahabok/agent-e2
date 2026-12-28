# Windows Server Memory Paging, Read-Ahead & Counter Telemetry (2016–2025)

- Release: Windows Server 2016 to 2025
- Date: 2026-12-28

---

## 1. Summary

A high `Memory\Pages Input/sec` or `Memory\Pages/sec` rate **does not independently prove** that threads are stalled waiting on disk. Windows Server aggressively batches page reads via Memory Manager cluster read-ahead, file cache read-ahead, and `SysMain` (Superfetch).

In a VMware vSphere guest experiencing ESXi memory ballooning (`vmmemctl`), the guest OS reclaims memory by trimming working sets, purging clean Standby List pages, and paging cold private pages out to `pagefile.sys`. Performance degrades **only when active threads experience synchronous hard faults (demand page-ins)** on a backing storage subsystem that cannot absorb the resulting I/O latency.

---

## 2. Core Counter Mechanics & Behavior

| Performance Counter | Internal Mechanism & What It Counts | Includes Prefetch / Read-Ahead? | Diagnostic Role |
| :--- | :--- | :--- | :--- |
| **`Memory\Pages Input/sec`** | Rate at which pages are read from disk to resolve hard page faults. Counts **individual 4 KB pages**, including adjacent pages fetched in the same cluster read. | **Yes** (Clustered read-ahead, file cache, `SysMain`). | Volume metric. High values are benign if `Page Reads/sec` and disk latency remain low. |
| **`Memory\Pages Output/sec`** | Rate at which modified pages are written to `pagefile.sys` or memory-mapped files to free physical frames (Modified Page Writer / Mapped Page Writer). | **No** (Write-only, asynchronous unless free list is exhausted). | Pressure indicator. Spikes during balloon inflation or working-set trimming. |
| **`Memory\Page Reads/sec`** | Rate of **distinct disk read operations** issued to resolve hard page faults, regardless of how many pages each read fetches [E2]. Hard faults include program files and mapped files [E3]. | **Partly** (one 8-page cluster read = `1`; reads by `SysMain` count too, section 3.2). | Closest counter to the number of waits. |
| **`Memory\Page Writes/sec`** | Rate of **distinct disk write operations** issued to write dirty pages to disk. | **No** | Measures write IOPS load from the Modified Page Writer. |
| **`Memory\Pages/sec`** | Composite rate: `Pages Input/sec + Pages Output/sec`. | **Yes** (Inherits `Pages Input/sec` read-ahead). | High-level paging activity; never interpret without splitting Input vs. Output. |
| **`Memory\Page Faults/sec`** | Total fault rate (Hard + Soft faults: Transition, Demand Zero, Copy-on-Write). | **N/A** | **Do not use** to diagnose disk paging. High values occur normally in memory-rich systems. |
| **`Memory\Available MBytes`** | Instantaneous physical RAM immediately available for allocation (Free + Zero + Standby lists; last-observed value, not averaged). | **N/A** | Capacity metric confirming whether memory is actually constrained. |
| **`Memory\% Committed Bytes In Use`** | Ratio of `Committed Bytes` to `Commit Limit` (`RAM + Pagefile`). | **N/A** | Virtual memory exhaustion indicator; spikes when ballooning forces pagefile growth/pressure. |

---

## 3. Page-In & Prefetch 

### 3.1 Hard Faults vs. Soft Faults
* **Soft Faults:** Resolved entirely in RAM via the **Standby List** (transition fault), **Zero Page List** (demand-zero), or page-table updates. Zero disk latency.
* **Hard Faults:** Target page is not resident in physical memory and must be read from `pagefile.sys` or a memory-mapped file on disk. Only hard faults increment `Pages Input/sec` and `Page Reads/sec`.

### 3.2 Sources of Prefetch / Read-Ahead Inflation
1. **Memory Manager Cluster Read-Ahead:** On a hard fault, Windows reads the faulting page plus a contiguous cluster of surrounding pages (typically up to 7 adjacent pages for code/sequential data) in a **single disk I/O operation**.
   * *Counter effect:* `Pages Input/sec` increments by $N$ (e.g., 8); `Page Reads/sec` increments by `1`.
2. **SysMain / Superfetch:** Proactively populates the Standby List during idle cycles.
   * *Counter effect:* Increments both `Pages Input/sec` and `Page Reads/sec`, but runs at low I/O priority (`Very Low`), avoiding foreground thread stalls.
3. **File Cache Read-Ahead:** Sequential reads on memory-mapped files trigger asynchronous cache manager prefetching.

---

## 4. VMware Ballooning (`vmmemctl`) Behavior in Windows

When ESXi inflates the balloon driver:
1. `vmmemctl` allocates pinned non-paged memory inside the guest using standard kernel APIs (`MmAllocatePagesForMdlEx` or equivalent).
2. `Memory\Available MBytes` drops as Windows relinquishes Free, Zero, and low-priority Standby List pages.
3. Once available memory drops below internal working-set thresholds, the **Balance Set Manager** trims active process working sets and the **Modified Page Writer** writes dirty pages to `pagefile.sys` (`Pages Output/sec` and `Page Writes/sec` rise).
4. **Degradation point:** When an active application later references those paged-out pages, a hard fault storm ensues (`Page Reads/sec` climbs alongside `PhysicalDisk\Avg. Disk sec/Read`).

---

## 5. Threshold Guidance

No Microsoft page read for this note gives a `Pages Input/sec` threshold for Windows Server. The BizTalk levels are from a guide for BizTalk servers and are old for solid-state disks. A level marked unknown has no source: do not use it as a limit.

| Metric / Formula | Healthy | Warning | Critical / Stalled | Source / Basis |
| :--- | :--- | :--- | :--- | :--- |
| **`Memory\Available MBytes`** | `> 10%` of RAM (or `≥ 4 GB`) | `< 10%` of RAM | `< 1%` of RAM (or `< 500 MB`) | [E1] |
| **`Memory\% Committed Bytes In Use`** | `0–50%` | `60–80%` | `80–100%` | [E1] |
| **`Memory\Page Reads/sec`** | `≤ 5` sustained | `> 5` sustained | `> 20` sustained with latency (unknown origin) | `5`: [E2] |
| **`Pages Input/sec ÷ Page Reads/sec`** | `≤ 5` pages/read | `> 5` pages/read | High ratio + high `Page Reads/sec` (unknown origin) | `5`: [E2] |
| **`PhysicalDisk(*)\Avg. Disk sec/Read`** | `< 15 ms` | `> 25 ms` | `> 50 ms` | [E1] |
| **`Avg. Disk sec/Transfer × Pages/sec`** | `≤ 0.1` (`10%` disk time) | `> 0.1` | `> 0.2` (unknown origin) | `0.1`: [E2] |

### 5.1 Triage Workflow (PowerShell)
```powershell
Get-Counter -Counter @(
  '\Memory\Available MBytes',
  '\Memory\% Committed Bytes In Use',
  '\Memory\Pages Input/sec',
  '\Memory\Page Reads/sec',
  '\Memory\Pages Output/sec',
  '\Memory\Page Writes/sec',
  '\PhysicalDisk(_Total)\Avg. Disk sec/Read'
) -SampleInterval 2 -MaxSamples 15
```
The two conclusions below are judgement, not checked.

* **If `Pages Input/sec` is high, `Page Reads/sec` is low, and `Avg. Disk sec/Read < 15 ms`:** Benign clustered read-ahead. No action required.
* **If `Page Reads/sec > 5`, `Available MBytes < 10%`, and `Avg. Disk sec/Read > 25 ms`:** Likely demand page-in stall. Verify ESXi host ballooning (`esxtop` → `MEMCTL`) and right-size VM memory or reservations.

## Not checked
- The conclusions in section 5.1 join several levels. No source states them: they are judgement, not checked.
- A claim with no evidence tag in sections 1 to 4 is not checked against a primary source. This includes the size of a read-ahead cluster, the I/O priority of `SysMain` and the steps of the balloon driver.

## Evidence
- E1: Microsoft Learn, Scenario guide: Troubleshoot performance problems in Windows (read 2026-12-28) https://learn.microsoft.com/troubleshoot/windows-server/performance/troubleshoot-performance-problems-in-windows
- E2: Microsoft Learn, BizTalk Server, System-Level Bottlenecks (read 2026-12-28) https://learn.microsoft.com/biztalk/technical-guides/system-level-bottlenecks
- E3: Microsoft Learn, How to determine the appropriate page file size for 64-bit versions of Windows, section Performance counters (read 2026-12-28) https://learn.microsoft.com/troubleshoot/windows-client/performance/how-to-determine-the-appropriate-page-file-size-for-64-bit-versions-of-windows
