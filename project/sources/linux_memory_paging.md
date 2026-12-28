# Linux (RHEL) Memory Paging, Swap Readahead & PSI Telemetry

- Release: RHEL 8 and 9. The kernel behaviour is checked against the current kernel documents and source, not against the RHEL builds.
- Date: 2026-12-28

---

## 1. Summary

In Linux (RHEL 8/9, kernels 5.x/6.x), high `pswpin/s`, `vmstat si`, or `pgpgin/s` values **do not by themselves prove** that applications are stalled waiting on memory. The Linux kernel performs aggressive swap readahead (`vm.page-cluster`) and file-cache readahead (`MADV_WILLNEED` / sequential heuristics) that inflate page-in metrics per fault.

The main signal for tasks blocked on memory reclaim, swap-in, or refaults is **Pressure Stall Information (PSI, `/proc/pressure/memory`)** [E1]. It has a gap: the kernel counts a swap-in as a stall only for a page that was recently in active use (a workingset page) [E4]. A balloon takes cold pages first, so pressure near 0 with a raised `pswpin` rate does not prove that the swap-in is harmless.

---

## 2. Core Counter Mechanics & Behavior

| Metric / Interface | Internal Mechanism & What It Counts | Includes Prefetch / Readahead? | Diagnostic Role |
| :--- | :--- | :--- | :--- |
| **`/proc/vmstat`: `pswpin` / `sar -W`: `pswpin/s` / `vmstat`: `si`** | Pages (`pswpin`, `pswpin/s`) or KiB/s (`vmstat si`) read from swap devices per second. | **Yes** — includes swap readahead controlled by `vm.page-cluster` [E2][E3]. | Volume metric for swap-in activity. A high rate with PSI near zero does not prove it harmless (section 1). |
| **`/proc/vmstat`: `pswpout` / `sar -W`: `pswpout/s` / `vmstat`: `so`** | Pages (`pswpout`, `pswpout/s`) or KiB/s (`vmstat so`) written out to swap devices per second [E3]. | **No** (Write-only reclaim via `kswapd` or direct reclaim). | Pressure indicator. Spikes when `vmw_balloon` inflates or memory cgroups hit limits. |
| **`/proc/vmstat`: `pgmajfault` / `sar -B`: `majflt/s`** | Major page faults requiring backing-store I/O (both anonymous swap and file-backed mmap) [E3]. | **No** (Counts fault events, not extra readahead pages fetched during the fault). | Fault frequency metric; compare against `pswpin/s` to detect swap readahead amplification. |
| **`/proc/vmstat`: `pgpgin` / `sar -B`: `pgpgin/s`** | Total KiB paged in from all block devices (standard file reads + swap-in) [E3]. | **Yes** — includes page cache readahead and `MADV_WILLNEED`. | **Do not use** to isolate swap pressure. Reflects general disk read throughput. |
| **`/proc/vmstat`: `pgpgout` / `sar -B`: `pgpgout/s`** | Total KiB paged out to all block devices (dirty file writeback + swap-out) [E3]. | **No** | Reflects general disk write throughput. |
| **`/proc/pressure/memory` (`some`, `full`)** | Share of time in which **at least some** tasks (`some`) or **all non-idle** tasks at once (`full`) are stalled waiting on memory [E1] (reclaim, swap-in of workingset pages, refaults [E4]). | **No** — directly measures task stall duration. | **Primary stall indicator.** The kernel documents say that time in `full` has a severe impact on performance [E1]. |

---

## 3. Page-In, Readahead & `vm.page-cluster`

### 3.1 Swap Readahead (`vm.page-cluster`)
* Defined in `/proc/sys/vm/page-cluster` (sysctl: `vm.page-cluster`).
* Specifies the logarithmic number of contiguous pages read from swap in a single attempt [E2]:
  $$\text{Pages per swap read} = 2^{\text{page-cluster}}$$
* **Default:** `3` ($2^3 = 8$ pages = 32 KiB per swap fault on 4 KB page systems) [E2].
* **Behavior:** A single major fault (`majflt/s += 1`) can increment `pswpin/s` by up to `8` (`vmstat si` by `32` KiB/s).
* **Tuning note:** Setting `vm.page-cluster = 0` disables swap readahead, ensuring `1` fault = `1` page read (useful on ultra-low-latency NVMe/zram swap where extra pages waste bandwidth, though it increases IOPS under sequential swap-in).

### 3.2 File Readahead & `MADV_WILLNEED`
* Sequential file reads and explicit `madvise(addr, len, MADV_WILLNEED)` syscalls populate the page cache asynchronously.
* **Counter effect:** Raises `pgpgin/s` substantially without incrementing `pswpin/s` or causing `PSI` stalls.

---

## 4. VMware Ballooning (`vmw_balloon`) Behavior in RHEL

When ESXi inflates the balloon driver:
1. The `vmw_balloon` kernel module allocates non-movable or movable pages and pins them to hand physical frames back to the hypervisor.
2. `MemAvailable` (`/proc/meminfo`) drops while `Balloon` (visible via `vmware-toolbox-cmd stat balloon` or `esxtop`) rises.
3. The kernel triggers `kswapd` (asynchronous reclaim): clean page cache is dropped first, then cold anonymous pages are pushed to swap (`pswpout/s` / `vmstat so` rises).
4. **Degradation point:** When active processes touch evicted pages or enter **direct reclaim**, `/proc/pressure/memory` (`some avg10` and `full avg10`) spikes alongside `majflt/s` and `pswpin/s`.

---

## 5. Threshold Guidance

The kernel documents read for this note give no `pswpin/s` or `si` rate, and no pressure percentage, above which a server is slow [E1][E2]. Red Hat's guides are not checked. The levels below are of **unknown origin**: no source for them is found. Do not use them as limits. Compare the VM with its own usual level.

| Signal / Metric | Healthy | Warning | Critical / Stalled | Origin |
| :--- | :--- | :--- | :--- | :--- |
| **`/proc/pressure/memory` (`some avg10`)** | `< 1.00%` | `1.00% – 10.00%` | `> 10.00%` sustained | Unknown |
| **`/proc/pressure/memory` (`full avg10`)** | `0.00%` | `0.10% – 2.00%` | `> 2.00%` sustained | Unknown |
| **`pswpin/s ÷ majflt/s` ratio** | `~1` (random) to `~8` (default `page-cluster=3`) | High ratio **with** `some avg10 > 1%` | High ratio **with** `full avg10 > 2%` | Unknown; `~1` to `~8` follows from `vm.page-cluster` |
| **`/proc/meminfo`: `MemAvailable`** | `> 10%` of total RAM | `5% – 10%` | `< 5%` with active direct reclaim | Unknown |

### 5.1 Triage Workflow (CLI)
```bash
# 1. Check real memory stall time (PSI)
cat /proc/pressure/memory

# 2. Sample swap-in/out and major faults (1-second interval)
sar -W 1 10
sar -B 1 10

# 3. Inspect swap readahead setting
sysctl vm.page-cluster

# 4. Check ESXi balloon inflation from inside the guest
vmware-toolbox-cmd stat balloon
```
The two conclusions below are judgement, not checked.

* **If `pswpin/s` or `vmstat si` is high, but `some avg10 ≈ 0.00`:** not proof of harmless activity (section 1). After a balloon grew, compare with the time before it.
* **If `some` or `full avg10` is above its usual level with raised `pswpin/s` and `majflt/s`:** tasks are stalled on memory. Inspect ESXi host ballooning (`esxtop` → `MEMCTL`), cgroup limits, and backing swap storage latency.

## Not checked
- The conclusions in section 5.1 join several levels. No source states them: they are judgement, not checked.
- A claim with no evidence tag in sections 1 to 4 is not checked against a primary source. This includes file readahead with `MADV_WILLNEED`, the `vmw_balloon` steps and the units of `vmstat`.

## Evidence
- E1: Linux kernel documentation, PSI - Pressure Stall Information (latest, read 2026-12-28) https://docs.kernel.org/accounting/psi.html
- E2: Linux kernel documentation, /proc/sys/vm, page-cluster (latest, read 2026-12-28) https://docs.kernel.org/admin-guide/sysctl/vm.html
- E3: sysstat, sar(1) manual page, options -B and -W (read 2026-12-28) https://man7.org/linux/man-pages/man1/sar.1.html
- E4: Linux kernel source, mm/page_io.c (psi_memstall_enter on swap-in of a workingset page; PSWPIN counts every page read) (master, read 2026-12-28) https://github.com/torvalds/linux/blob/master/mm/page_io.c
