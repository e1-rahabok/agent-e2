# VM starved of resources in a DRS cluster

## Symptom
- A VM in a DRS cluster shows contention: CPU Ready or Co-stop, or Memory Latency or swap-in.
- Its demand exceeds its entitlement. Entitlement is what the scheduler grants after reservations, limits and shares are applied.

## Flow
```mermaid
flowchart TD
  S1[1. Cluster yellow or red?] -->|yes| E1[Fix cluster state]
  S1 -->|no| S2[2. Demand at a limit on VM or any ancestor pool?]
  S2 -->|yes| E2[Raise or remove the limit]
  S2 -->|no| S3[3. Cluster demand above cluster capacity?]
  S3 -->|yes| E3[Add capacity or adjust shares]
  S3 -->|no| S4[4. Host overloaded?]
  S4 -->|no| S6[6. Check VM sizing and in-guest causes]
  S4 -->|yes| S5[5. Why does DRS not move VMs off the host?]
  S5 --> E5[Remove the blocker or lower the threshold]
  S6 -->|CPU| T6a["VM CPU Contention or Latency is high"]
  S6 -->|memory| T6b["VM memory latency (contention) is high"]
  click T6a "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high.md" "VM CPU Contention or Latency is high" _blank
  click T6b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-latency-high.md" "VM memory latency (contention) is high" _blank
```

## Checks, in order
1. Cluster state (ClusterComputeResource). Yellow or red: capacity no longer covers all configured reservations; this VM may be one not getting its reservation → fix the cluster state first. See [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../cluster/concepts/admission-control-and-cluster-state.md). Green → step 2.
2. Limits (VirtualMachine, then every parent ResourcePool up to the cluster). VM demand equal to or above a configured limit → the limit causes the contention; esxtop %MLMTD confirms a CPU limit. Raise or remove the limit. No limit reached → step 3.
3. Cluster demand vs capacity (ClusterComputeResource). Compare two readings of the cluster statistics, CPU and memory demand against capacity; no threshold applies. Demand above capacity → the cluster is overloaded; shares decide who gets what, and this VM's shares give others more. Add capacity, or raise this VM's shares or reservation. Capacity sufficient → step 4.
4. Host statistics (HostSystem where the VM runs). Compare the host's demand with its capacity, as in step 3. Host oversubscribed while the cluster has room → step 5. Host not oversubscribed → step 6.
5. DRS blockers. DRS does not move this VM, or enough other VMs, when:
   - a VM/VM or VM/Host rule requires the current placement;
   - DRS is deactivated (automation overridden) for the VM;
   - a host device (for example, a CD-ROM or USB device) is mounted to the VM;
   - the VM's reservation is too large for any other host;
   - the VM is not compatible with any other host (CPU, network, storage);
   - vMotion is not configured on the hosts;
   - the migration threshold is conservative, so only mandatory moves happen;
   - the load is unstable or vMotion cost exceeds the expected gain.
   Remove the blocker, or move the migration threshold toward Aggressive and check again. If no blocker exists for this VM, look for the same blockers on the other VMs of the host.
6. No cluster-level cause. Check the VM itself: vCPU or memory size, NUMA placement, in-guest load. CPU → [`vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high`](../../../technology/cpu/troubleshooting/vm-cpu-contention-high.md); memory → [`vsphere/technology/memory/vm-memory-latency-high`](../../../technology/memory/vm-memory-latency-high.md).

## Order rationale
- Cluster state first: in yellow or red, reservations themselves are not met, so the rest of the analysis is built on wrong assumptions.
- Limits second: a limit throttles the VM even on an idle cluster, and no DRS move fixes it.
- Cluster capacity before host: if the cluster as a whole is short, balancing cannot help.
- DRS blockers last: they explain why an imbalance persists when capacity exists elsewhere.

## Interpretation
- Contention on one host only, other hosts idle → DRS blocker (step 5).
- Contention on all hosts → cluster capacity or shares (step 3).
- Contention on one VM only, host not busy → limit (step 2) or the VM itself (step 6).

## Misconceptions
- "DRS is enabled, so it balances" → rules, mounted devices, overrides, incompatibility and the threshold can all stop it.
- "The cluster DRS Score is fine, so this VM is fine" → the cluster score is a weighted average of VM scores; check the VM's own DRS score.
- "A limit only matters when the host is busy" → a limit caps the VM even when resources are idle.
- "Increase the VM's reservation to fix contention" → only effective when the cluster has unreserved capacity; it can also block DRS moves.

## Metadata
```yaml
id: vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster
retriever_guide: troubleshooting
scope: vsphere
technology:
- cpu
- memory
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
- HostSystem
- ClusterComputeResource
- ResourcePool
internal_derive:
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- vsphere/architecture/resource-controls
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high
- vsphere/technology/memory/vm-memory-latency-high
related:
- vsphere/object-types/cluster/concepts/drs-overview
- vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high
- vsphere/technology/memory/vm-memory-latency-high
- vsphere/object-types/cluster/cluster-vm-contention
source:
  document: VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: vSphere Resource Management > DRS Troubleshooting Information > Load Imbalance on Cluster, DRS Seldom or Never Performs vMotion Migrations, Virtual Machine Problems > Insufficient CPU or Memory Resources, DRS Does Not Move Any Virtual Machines from a Host (pp. 1950-1955); DRS Migration Threshold > DRS Score (p. 1896)
corrections: []
review_notes: []
status: draft
```
