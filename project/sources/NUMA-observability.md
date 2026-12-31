# NUMA & Observability

- Release: vSphere 9.1 (VCF 9.1.1). A claim about another release names it.
- Date: 2026-12-31

A claim with no tag is expert judgement, or waits for a source. "Search summary" in the Evidence section means that the page did not load and only the summary of a search engine was read.

## 1. Architectural Foundations

Modern x86 server architectures—including multi-chiplet AMD EPYC sockets and Intel Xeon compute-tile packages—do not eliminate Non-Uniform Memory Access (NUMA). Even when every core has a physical interconnect path to every DIMM, fabric traversal distance, memory controller ownership, and cache-coherency domains produce non-uniform latency and bandwidth tiers.

### 1.1 Socket Topologies & BIOS Partitioning
* **AMD EPYC 9005 Series (Turin):** Multi-CCD packaging paired with a centralized I/O Die (IOD) and DDR5 channels; Nodes Per Socket (NPS) partitions the socket. On ESX the default, NPS1 with CCX as NUMA Domain off, performs best in nearly all cases. NPS4 is worth a test only for a workload that needs very high bandwidth and the lowest latency, is highly NUMA optimized, and can be pinned [E3].
* **AMD EPYC 9006 Series (Venice / Socket SP7):** Moves to a dual-IOD architecture with 32-core Zen 6c CCDs (e.g., 256 cores across 8 CCDs on EPYC 9996). **NPS2** maps two NUMA domains per socket onto the two IODs, with a shared L3 cache per CCD (up to 128 MB). No AMD or Broadcom document that was found gives the default or the recommended NPS for ESX on this series.
* **Intel Xeon (Tiled / SNC):** Compute-tile and Sub-NUMA Clustering (SNC) layouts similarly expose multiple hardware NUMA domains per socket when controller locality outweighs monolithic interleaving.

### 1.2 VM vs. Host NUMA Semantics
* **Physical NUMA node (`pNUMA`):** Hardware compute/memory domain exposed via firmware/ACPI SRAT tables.
* **Virtual NUMA node (`vNUMA`):** Guest-visible ACPI/SRAT topology synthesized by ESXi (`numa.vcpu.maxPerVirtualNode`, `numa.vcpu.min`, and related controls) [E1]. It follows the vCPU count, not the configured memory [E2].
* **NUMA client / home node (`NHN`):** Scheduler placement binding linking a VM's worlds to its `pNUMA` node(s). A VM with more vCPUs than the cores of a node is split into several clients, each with a home node [E4].

---

## 2. vNUMA Configuration & `numa.autosize.once` 

vNUMA behavior across Hardware Version 20+ and vSphere 9.x requires verifying both VMX parameters and documentation discrepancies:

* **Documentation discrepancy:** Broadcom's *Virtual NUMA Controls* table lists `numa.autosize.once` default as `FALSE` while its prose description, and the *Advanced Virtual NUMA Attributes* table, say `TRUE` [E1]—confirm exact build behavior during release qualification rather than relying on a single column.
* **Re-evaluation triggers:** Modifying vCPU counts re-evaluates vNUMA topology [E2], and VMware's vSphere 9.x overhaul shifted emphasis away from ad-hoc legacy overrides toward explicit hardware-version-aware controls.
* **Sizing rule for wide VMs:** Align vCPU and memory allocations to avoid asymmetric vNUMA nodes and minimize cross-IOD/cross-socket traffic. For example, on a 256-core EPYC 9996 socket in NPS2, a 32-vCPU VM fits inside one 32-core CCD/L3 domain, whereas a 64-vCPU VM spans two CCDs and should remain confined to a single NPS2 node's memory boundary whenever possible.

---

## 3. Migration Mechanics

"NUMA migration" is overloaded in operational shorthand. Three distinct mechanisms exist:

| Mechanism | Control Plane | Memory & Fabric Impact | Guest Topology Impact |
| :--- | :--- | :--- | :--- |
| **Intra-host home-node rebalance** | ESXi NUMA scheduler | Reassigns home node; migrates 4 KB pages across the fabric to the new home node [E5] | Unchanged |
| **Power-cycle / vNUMA remap** | VMX / autosizer at boot | Fresh initial allocation on boot | May rebuild guest SRAT/nodes |
| **vMotion** | DRS or an administrator | Copies all the memory of the VM over the vMotion network; allocates on target host | Unchanged while the VM runs, so it can stop fitting the target host [E6] |

### 3.1 ESXi vs. KVM (`AutoNUMA`)
* **ESXi:** Biases placement around VM/client home nodes with periodic rebalance (every 2 seconds by default) and page migration [E5].
* **Linux / KVM (`AutoNUMA`):** Uses periodic page-table protection faults (`PROT_NONE`) for bidirectional page/task adjustment, which can introduce fault/TLB overhead under heavy shared or read-mostly mappings.

---

## 4. Observability Counters

### 4.1 `esxtop` Memory & NUMA Counters
* **`NHN`:** Current NUMA home node(s) for the VM [E7].
* **`NMIG`:** NUMA node migrations for the VM/client between two samples [E10].
* **`NLMEM` / `NRMEM`:** Local vs. remote NUMA node memory residency. It says where the memory is, not how often it is read.
* **`N%L`:** Local memory ratio, calculated as $\text{NLMEM} / (\text{NLMEM} + \text{NRMEM})$.
* **`OVHD`:** VMkernel overhead memory supporting the VM.

### 4.2 `esxtop` CPU Counters (`MIG/s` vs. `NMIG`)
* **`MIG/s`:** Rate (per second) of world migrations across physical CPUs for load balancing. It is **not** simply the per-second derivative of `NMIG`: `MIG/s` includes intra-node/core-to-core dispatch moves that do not alter the VM's NUMA home node.
* **`%RDY` / `%CSTP` / `%MLMTD`:** Run-queue wait, co-stop synchronization wait, and CPU limit throttling.

### 4.3 `sched-stats` NUMA Subsystems
Use `sched-stats` to separate client placement from migration churn:
* `sched-stats -t numa-clients`: Per-VM `groupID`, `clientID`, `homeNode`, `affinity`, `nWorlds`, `localMem`, `remoteMem`, `currLocal%`, and `cummLocal%` (locality since power-on) [E8].
* `sched-stats -t numa-migration`: Migration breakdown counters (`balanceMig`, `loadMig`, `localityMig`, `pageMigRate` and others) sampled over intervals. VMware describes balance and locality migration [E11]; no document found defines the other columns. `localityMig` that rises every few seconds points to action affinity, which is off by default from 9.1 [E9].
* `sched-stats -t numa-pnode`, `numa-cnode`, `numa-global`: Host-wide node splits and cumulative locality/migration views.

---

## 5. Troubleshooting Runbook

1. **Baseline locality and home nodes:** Capture `esxtop` memory view (`m` -> `f` -> NUMA stats) alongside `sched-stats -t numa-clients` to verify whether `N%L` / `currLocal%` matches expected IOD/socket affinity. For a VM with several home nodes, also read the layout that the guest sees: `N%L` counts all its home nodes as local.
2. **Detect migration oscillation:** Poll `sched-stats -t numa-migration` in timed intervals (e.g., 60-second deltas) while watching `NMIG` and `MIG/s`.
3. **Separate CPU contention from NUMA stalls:**
   * High `%RDY` or `%CSTP` with stable `N%L` points to core oversubscription, wide-VM co-scheduling, or limits/affinities.
   * Climbing `NMIG` with falling `N%L` and guest latency spikes points to NUMA contention/action-affinity thrashing or oversized VMs.
4. **Verify host memory reclamation first:** Rule out ballooning, swapping, and compression before attributing stalls solely to NUMA fabric hops.
5. **Validate post-change state:** After adjusting vCPU/memory alignment, `numa.nodeAffinity`, or NPS topology, confirm `currLocal%` stabilization and `vmnic`/PCIe NUMA alignment via `vsish`.

## Evidence
- E1: Read. vSphere 9.1 documentation (PDF built 2026-11-02), Virtual NUMA Controls and Advanced Virtual NUMA Attributes, p. 1940-1941 and 1945. https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html (PDF: `project/sources/vmware-vsphere-9-1.pdf`)
- E2: Read. vSphere 9.1 documentation, Using Virtual NUMA, p. 1939. Same PDF as E1.
- E3: Read. Performance Best Practices for VMware vSphere 9.1 (revision 20260624), AMD EPYC Processor NUMA Settings, p. 30-31. PDF: `project/sources/vsphere-esxi-vcenter-server-91-performance-best-practices.pdf`
- E4: Read. vSphere 9.1 documentation, How ESX NUMA Scheduling Works, p. 1937. Same PDF as E1.
- E5: Read. vSphere 9.1 documentation, Dynamic Load Balancing and Page Migration, p. 1938. Same PDF as E1.
- E6: Read. Performance Best Practices for VMware vSphere 9.1 (revision 20260624), Virtual NUMA, p. 57. Same PDF as E3.
- E7: Read. vSphere 9.1 documentation, esxtop Memory Panel, p. 2157. Same PDF as E1.
- E8: Search summary. Broadcom KB 326198, Virtual Machines with preallocated memory might be placed NUMA remote at random power-ons. It names both sched-stats commands and the locality since power-on, and does not define the migration columns. https://knowledge.broadcom.com/external/article/326198
- E9: Search summary. Broadcom KB 439993, excessive NUMA migrations on ESXi 8.0.3. https://knowledge.broadcom.com/external/article/439993
- E10: Read. The esxtop man page, NMIG ("Number of NUMA migrations between two snapshots"), as quoted by Frank Denneman, Sizing VMs and NUMA nodes. https://frankdenneman.ai/2010-02-03-sizing-vms-and-numa-nodes/
- E11: Search summary. VMware vSphere Blog, balance migration and locality migration. https://blogs.vmware.com/vsphere/?p=3261
