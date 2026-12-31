# VMware vSphere NUMA & Observability Technical Manual (Level 400)

## 1. Architectural Foundations: Why Chiplet & SoC Designs Still Require NUMA

Modern x86 server architectures—including multi-chiplet AMD EPYC sockets and Intel Xeon compute-tile packages—do not eliminate Non-Uniform Memory Access (NUMA). Even when every core has a physical interconnect path to every DIMM, fabric traversal distance, memory controller ownership, and cache-coherency domains produce non-uniform latency and bandwidth tiers.

### 1.1 Socket Topologies & BIOS Partitioning
* **AMD EPYC 9005 Series (Turin):** Multi-CCD packaging paired with a centralized I/O Die (IOD) and DDR5 channels; virtualization guidance commonly partitions sockets via Nodes Per Socket (NPS), such as NPS4, to align scheduler domains with memory-channel groups.
* **AMD EPYC 9006 Series (Venice / Socket SP7):** Moves to a dual-IOD architecture with 32-core Zen 6c CCDs (e.g., 256 cores across 8 CCDs on EPYC 9996). By default, the platform targets **NPS2**, mapping two NUMA domains per socket around the dual-IOD layout with per-CCD shared L3 cache (up to 128 MB per CCD).
* **Intel Xeon (Tiled / SNC):** Compute-tile and Sub-NUMA Clustering (SNC) layouts similarly expose multiple hardware NUMA domains per socket when controller locality outweighs monolithic interleaving.

### 1.2 VM vs. Host NUMA Semantics
* **Physical NUMA node (`pNUMA`):** Hardware compute/memory domain exposed via firmware/ACPI SRAT tables.
* **Virtual NUMA node (`vNUMA`):** Guest-visible ACPI/SRAT topology synthesized by ESXi (`numa.vcpu.maxPerVirtualNode`, `numa.vcpu.min`, and related controls).
* **NUMA client / home node (`NHN`):** Scheduler placement binding linking a VM's worlds to preferred `pNUMA` node(s).

---

## 2. vNUMA Configuration & `numa.autosize.once` Reality Check

vNUMA behavior across Hardware Version 20+ and vSphere 9.x requires verifying both VMX parameters and documentation discrepancies:

* **Documentation discrepancy:** Broadcom's *Virtual NUMA Controls* table lists `numa.autosize.once` default as `FALSE` while its prose description notes `TRUE` for template-derived power-on retention behavior—confirm exact build behavior during release qualification rather than relying on a single column.
* **Re-evaluation triggers:** Modifying vCPU counts re-evaluates vNUMA topology, and VMware's vSphere 9.x overhaul shifted emphasis away from ad-hoc legacy overrides toward explicit hardware-version-aware controls.
* **Sizing rule for wide VMs:** Align vCPU and memory allocations to avoid asymmetric vNUMA nodes and minimize cross-IOD/cross-socket traffic. For example, on a 256-core EPYC 9996 socket in NPS2, a 32-vCPU VM fits inside one 32-core CCD/L3 domain, whereas a 64-vCPU VM spans two CCDs and should remain confined to a single NPS2 node's memory boundary whenever possible.

---

## 3. Migration Mechanics: Home-Node Rebalance, vNUMA Remap, and vMotion

"NUMA migration" is overloaded in operational shorthand; three distinct mechanisms exist:

| Mechanism | Control Plane | Memory & Fabric Impact | Guest Topology Impact |
| :--- | :--- | :--- | :--- |
| **Intra-host home-node rebalance** | ESXi NUMA scheduler | Reassigns home node; migrates 4 KB pages locally across IMC/fabric | Unchanged |
| **Power-cycle / vNUMA remap** | VMX / autosizer at boot | Fresh initial allocation on boot | May rebuild guest SRAT/nodes |
| **vMotion** | DRS / `vmotiond` | Streams working set over vMotion network; allocates on target host | Re-evaluated against target host |

### 3.1 ESXi vs. KVM (`AutoNUMA`)
* **ESXi:** Biases placement around VM/client home nodes with periodic rebalance and page migration.
* **Linux / KVM (`AutoNUMA`):** Uses periodic page-table protection faults (`PROT_NONE`) for bidirectional page/task adjustment, which can introduce fault/TLB overhead under heavy shared or read-mostly mappings.

---

## 4. Observability Counters & Telemetry Reference

### 4.1 `esxtop` Memory & NUMA Counters
* **`NHN`:** Current NUMA home node(s) for the VM.
* **`NMIG`:** NUMA node migrations for the VM/client (verify interval vs. cumulative semantics in your `esxtop` / batch export mode).
* **`NLMEM` / `NRMEM`:** Local vs. remote NUMA node memory residency.
* **`N%L`:** Local memory ratio, calculated as $\text{NLMEM} / (\text{NLMEM} + \text{NRMEM})$.
* **`OVHD`:** VMkernel overhead memory supporting the VM.

### 4.2 `esxtop` CPU Counters (`MIG/s` vs. `NMIG`)
* **`MIG/s`:** Rate (per second) of world migrations across physical CPUs for load balancing. It is **not** simply the per-second derivative of `NMIG`: `MIG/s` includes intra-node/core-to-core dispatch moves that do not alter the VM's NUMA home node.
* **`%RDY` / `%CSTP` / `%MLMTD`:** Run-queue wait, co-stop synchronization wait, and CPU limit throttling.

### 4.3 `sched-stats` NUMA Subsystems
Use `sched-stats` to separate client placement from migration churn:
* `sched-stats -t numa-clients`: Per-VM `groupID`, `clientID`, `homeNode`, `affinity`, `nWorlds`, `localMem`, `remoteMem`, `currLocal%`, and `cummLocal%`.
* `sched-stats -t numa-migration`: Migration breakdown counters (such as `localityMig` and related rebalance metrics) sampled over intervals.
* `sched-stats -t numa-pnode`, `numa-cnode`, `numa-global`: Host-wide node splits and cumulative locality/migration views.

---

## 5. Troubleshooting Runbook: Isolating CPU vs. Memory vs. NUMA Faults

1. **Baseline locality and home nodes:** Capture `esxtop` memory view (`m` -> `f` -> NUMA stats) alongside `sched-stats -t numa-clients` to verify whether `N%L` / `currLocal%` matches expected IOD/socket affinity.
2. **Detect migration oscillation:** Poll `sched-stats -t numa-migration` in timed intervals (e.g., 60-second deltas) while watching `NMIG` and `MIG/s`.
3. **Separate CPU contention from NUMA stalls:**
   * High `%RDY` or `%CSTP` with stable `N%L` points to core oversubscription, wide-VM co-scheduling, or limits/affinities.
   * Climbing `NMIG` with falling `N%L` and guest latency spikes points to NUMA contention/action-affinity thrashing or oversized VMs.
4. **Verify host memory reclamation first:** Rule out ballooning, swapping, and compression before attributing stalls solely to NUMA fabric hops.
5. **Validate post-change state:** After adjusting vCPU/memory alignment, `numa.nodeAffinity`, or NPS topology, confirm `currLocal%` stabilization and `vmnic`/PCIe NUMA alignment via `vsish`.
