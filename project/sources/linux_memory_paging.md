# Linux (RHEL) Memory Paging, Swap Readahead & PSI Telemetry

**Primary Sources:** `kernel.org` (*Documentation for `/proc/sys/vm`*, *PSI - Pressure Stall Information*), Red Hat Enterprise Linux Performance Tuning Guides

---

## 1. Summary

In Linux (RHEL 8/9, kernels 5.x/6.x), high `pswpin/s`, `vmstat si`, or `pgpgin/s` values **do not by themselves prove** that applications are stalled waiting on memory. The Linux kernel performs aggressive swap readahead (`vm.page-cluster`) and file-cache readahead (`MADV_WILLNEED` / sequential heuristics) that inflate page-in metrics per fault.

The authoritative signal for whether runnable threads are actually blocked on memory reclaim, swap-in, or refaults is **Pressure Stall Information (`/proc/pressure/memory`)**.

---

## 2. Core Counter Mechanics & Behavior

| Metric / Interface | Internal Mechanism & What It Counts | Includes Prefetch / Readahead? | Diagnostic Role |
| :--- | :--- | :--- | :--- |
| **`/proc/vmstat`: `pswpin` / `sar -B`: `pswpin/s` / `vmstat`: `si`** | Pages (`pswpin`, `pswpin/s`) or KiB/s (`vmstat si`) read from swap devices per second. | **Yes** — includes swap readahead controlled by `vm.page-cluster`. | Volume metric for swap-in activity. High rate is harmless if PSI `some`/`full` remain near zero. |
| **`/proc/vmstat`: `pswpout` / `sar -B`: `pswpout/s` / `vmstat`: `so`** | Pages (`pswpout`, `pswpout/s`) or KiB/s (`vmstat so`) written out to swap devices per second. | **No** (Write-only reclaim via `kswapd` or direct reclaim). | Pressure indicator. Spikes when `vmw_balloon` inflates or memory cgroups hit limits. |
| **`/proc/vmstat`: `pgmajfault` / `sar -B`: `majflt/s`** | Major page faults requiring backing-store I/O (both anonymous swap and file-backed mmap). | **No** (Counts fault events, not extra readahead pages fetched during the fault). | Fault frequency metric; compare against `pswpin/s` to detect swap readahead amplification. |
| **`/proc/vmstat`: `pgpgin` / `sar -B`: `pgpgin/s`** | Total KiB paged in from all block devices (standard file reads + swap-in). | **Yes** — includes page cache readahead and `MADV_WILLNEED`. | **Do not use** to isolate swap pressure. Reflects general disk read throughput. |
| **`/proc/vmstat`: `pgpgout` / `sar -B`: `pgpgout/s`** | Total KiB paged out to all block devices (dirty file writeback + swap-out). | **No** | Reflects general disk write throughput. |
| **`/proc/pressure/memory` (`some`, `full`)** | Percentage of wall-clock time where **at least one** (`some`) or **all** (`full`) runnable tasks are stalled waiting on memory (reclaim, swap-in, refaults). | **No** — directly measures task stall duration. | **Primary stall indicator.** Separates harmless background prefetch from real latency. |

---

## 3. Page-In, Readahead & `vm.page-cluster`

### 3.1 Swap Readahead (`vm.page-cluster`)
* Defined in `/proc/sys/vm/page-cluster` (sysctl: `vm.page-cluster`).
* Specifies the logarithmic number of contiguous pages read from swap in a single clustered I/O operation:
  $$\text{Pages per swap read} = 2^{\text{page-cluster}}$$
* **Default:** `3` ($2^3 = 8$ pages = 32 KiB per swap fault on 4 KB page systems).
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

The Linux kernel community (`kernel.org`) and Red Hat do **not** publish a fixed `pswpin/s` or `si` rate above which a server is universally slow. Performance engineering relies on **PSI stall percentages** correlated with reclaim metrics:

| Signal / Metric | Healthy | Warning | Critical / Stalled | Source / Basis |
| :--- | :--- | :--- | :--- | :--- |
| **`/proc/pressure/memory` (`some avg10`)** | `< 1.00%` | `1.00% – 10.00%` | `> 10.00%` sustained | Operational best practice aligned with `kernel.org` PSI docs |
| **`/proc/pressure/memory` (`full avg10`)** | `0.00%` | `0.10% – 2.00%` | `> 2.00%` sustained | Operational best practice aligned with `kernel.org` PSI docs |
| **`pswpin/s ÷ majflt/s` ratio** | `~1` (random) to `~8` (default `page-cluster=3`) | High ratio **with** `some avg10 > 1%` | High ratio **with** `full avg10 > 2%` | Derived from `vm.page-cluster` mechanics |
| **`/proc/meminfo`: `MemAvailable`** | `> 10%` of total RAM | `5% – 10%` | `< 5%` with active direct reclaim | RHEL operational guidance |

### 5.1 Triage Workflow (CLI)
```bash
# 1. Check real memory stall time (PSI)
cat /proc/pressure/memory

# 2. Sample swap-in/out and major faults (1-second interval)
sar -B 1 10

# 3. Inspect swap readahead setting
sysctl vm.page-cluster

# 4. Check ESXi balloon inflation from inside the guest
vmware-toolbox-cmd stat balloon
```
* **If `pswpin/s` or `vmstat si` is high, but `some avg10 ≈ 0.00`:** Harmless swap readahead or background activity. No workload stall.
* **If `some avg10 > 10.00` or `full avg10 > 2.00` alongside elevated `pswpin/s` and `majflt/s`:** Runnable tasks are actively stalled on memory. Inspect ESXi host ballooning (`esxtop` → `MEMCTL`), cgroup limits, and backing swap storage latency.
