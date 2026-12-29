# VM starved of resources in a DRS cluster

## Symptom
- A VM in a DRS cluster shows contention: CPU Ready or Co-stop, or Memory Latency or swap-in.
- Its demand exceeds its entitlement. Entitlement is what the scheduler grants after reservations, limits and shares are applied.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Cluster state"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Am I alone?"]
    S22["2.2 Limit on the VM or a parent pool"]
    S23["2.3 Cluster demand against capacity"]
    S24["2.4 Host demand against capacity"]
    S241["2.4.1 DRS blockers"]
  end
  subgraph Own["3. The VM itself"]
    S31["3.1 Size, NUMA placement and load inside the guest"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S31
  S11 -->|green| Cause
  S21 -->|VMs of the host affected| TE(["Next object: ESXi host is slow"])
  S21 -->|only VMs of the pool affected| TP(["Next object: Resource pool is slow"])
  S24 -->|host oversubscribed, cluster has room| S241
  S24 -->|host not oversubscribed| Own
  S31 -->|CPU| T3a(["Details: VM CPU slow"])
  S31 -->|memory| T3b(["Details: VM Memory slow"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click T3a "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click T3b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  class TE,TP,T3a,T3b detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.4.1 follows 2.4 only.

### 1. Problem

1.1 Cluster state (ClusterComputeResource).
   - Read the state of the cluster. Yellow or red: capacity no longer covers all configured reservations; this VM may be one not getting its reservation. Fix the cluster state first. See [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../cluster/concepts/admission-control-and-cluster-state.md).
   - If the state is green, → phase 2.

### 2. Cause
Do this phase only when Cluster state is green.

2.1 Am I alone? (VirtualMachine).
   - Do this step only when a counter of the Symptom is not green on this VM: CPU Ready, CPU Co-stop, Memory Latency or swap-in.
   - Read each such counter on the other VMs of the same ESXi host, over the same period. If this VM is in a resource pool, read it on the other VMs of the pool too, on every host. Read swap-in on the VMs of the host only: Resource pool memory slow does not read it. Leave out a VM only when its counters are green and its consumption is low: it is idle.
   - Not alone: several of those VMs show the same counter above its row.
   - If VMs of the host are affected, and at least one is outside the pool of this VM, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../../esxi/esxi-slow.md). If this VM is in no pool, any affected VM of the host counts.
   - If only VMs of the pool are affected, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](../../resource-pool/resource-pool-slow.md).
   - If that flow opened this one, use its result and do not open it again.
   - Own cause: this VM is alone, no other VM is busy, it is clearly worse than the others, or the host or pool flow found no cause. Contention on this VM only, on a host that is not busy, points to step 2.2 or to phase 3. Alone does not clear the host or the pool.
   - If all the affected VMs are on one host while other hosts have room, step 2.4 finds the host oversubscribed, and → step 2.4.1 then says why DRS leaves the load there.

2.2 Limit on the VM or a parent pool"]
    S23["2.3 Cluster demand against capacity"]
    S24["2.4 Host demand against capacity"]
    S241["2.4.1 DRS blockers"]
  end
  subgraph Own["3. The VM itself"]
    S31["3.1 Size, NUMA placement and load inside the guest"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S31
  S11 -->|green| Cause
  S21 -->|VMs of the host affected| TE(["Next object: ESXi host is slow"])
  S21 -->|only VMs of the pool affected| TP(["Next object: Resource pool is slow"])
  S24 -->|host oversubscribed, cluster has room| S241
  S24 -->|host not oversubscribed| Own
  S31 -->|CPU| T3a(["Details: VM CPU slow"])
  S31 -->|memory| T3b(["Details: VM Memory slow"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click T3a "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click T3b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  class TE,TP,T3a,T3b detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.4.1 follows 2.4 only.

### 1. Problem

1.1 Cluster state (ClusterComputeResource).
   - Read the state of the cluster. Yellow or red: capacity no longer covers all configured reservations; this VM may be one not getting its reservation. Fix the cluster state first. See [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../cluster/concepts/admission-control-and-cluster-state.md).
   - If the state is green, → phase 2.

### 2. Cause
Do this phase only when Cluster state is green.

2.1 Am I alone? (VirtualMachine).
   - Read each counter of the Symptom that is not green on this VM (CPU Ready, CPU Co-stop, Memory Latency, swap-in) on the other VMs of the same ESXi host, over the same period. If this VM is in a resource pool, read it on the other VMs of the pool too, on every host. Leave out a VM only when its counters are green and its consumption is low: it is idle.
   - If VMs of the host are affected too, and at least one is outside the pool of this VM, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../../esxi/esxi-slow.md). If this VM is in no pool, any affected VM of the host counts.
   - If only VMs of the pool are affected, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](../../resource-pool/resource-pool-slow.md).
   - If all the affected VMs are on one host while other hosts have room, read step 2.4 and its follow-up 2.4.1 as well: the host flow does not say why DRS leaves the load there.
   - If that flow opened this one, use its result and do not open it again.
   - Look for the cause in this VM when it is alone, when no other VM is busy, when it is clearly worse than the others, or when the parent's flow found no cause. Contention on this VM only, on a host that is not busy, points to step 2.2 or to phase 3. An affected VM that is alone does not clear the host or the pool.

2.2 Limit on the VM or a parent pool (VirtualMachine, ResourcePool).
   - Read the limit of the VM, then of every parent pool up to the cluster.
   - If the VM demand is equal to or above a configured limit, the limit causes the contention; esxtop %MLMTD confirms a CPU limit. Raise or remove the limit.

2.3 Cluster demand against capacity (ClusterComputeResource).
   - Compare two readings of the cluster statistics, CPU and memory demand against capacity; no threshold applies.
   - If demand is above capacity, the cluster is overloaded; shares decide who gets what, and the shares of this VM give others more. Add capacity, or raise the shares or the reservation of this VM. Contention on all the hosts points here.

2.4 Host demand against capacity (HostSystem).
   - Read the host where the VM runs. Compare its demand with its capacity, as in step 2.3.
   - If the host is oversubscribed while the cluster has room, → step 2.4.1.
   - If the host is not oversubscribed, → phase 3.

2.4.1 DRS blockers (HostSystem, VirtualMachine).
   - Do this step only when Host demand against capacity finds the host oversubscribed while the cluster has room.
   - DRS does not move this VM, or enough other VMs, when:
     - a VM/VM or VM/Host rule requires the current placement;
     - DRS is deactivated (automation overridden) for the VM;
     - a host device (for example, a CD-ROM or USB device) is mounted to the VM;
     - the VM's reservation is too large for any other host;
     - the VM is not compatible with any other host (CPU, network, storage);
     - vMotion is not configured on the hosts;
     - the migration threshold is conservative, so only mandatory moves happen;
     - the load is unstable or vMotion cost exceeds the expected gain.
   - Remove the blocker, or move the migration threshold toward Aggressive and check again. If no blocker exists for this VM, look for the same blockers on the other VMs of the host.

### 3. The VM itself
Do this phase only when no step of phase 2 finds a cause, or when Host demand against capacity finds the host not oversubscribed.

3.1 Size, NUMA placement and load inside the guest (VirtualMachine).
   - No cluster-level cause is left. Check the VM itself: vCPU or memory size, NUMA placement, in-guest load.
   - For CPU, open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../../technology/cpu/troubleshooting/vm-cpu-slow.md).
   - For memory, open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../../technology/memory/vm-memory-slow.md).
   - Step 2.1 asked "Am I alone?" for these counters already. Skip that step in the flow that you open, use the result of step 2.1, and start at its cause phase.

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
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/memory/vm-memory-slow
related:
- vsphere/object-types/cluster/concepts/drs-overview
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/cluster/cluster-slow
source:
  document: VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: vSphere Resource Management > DRS Troubleshooting Information > Load Imbalance on Cluster, DRS Seldom or Never Performs vMotion Migrations, Virtual Machine Problems > Insufficient CPU or Memory Resources, DRS Does Not Move Any Virtual Machines from a Host (pp. 1950-1955); DRS Migration Threshold > DRS Score (p. 1896)
corrections: []
review_notes: []
status: draft
```
