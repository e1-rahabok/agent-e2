# Cluster is slow

## Symptom
- Cluster Performance (%) is yellow or worse, or several VMs of one cluster are slow in the same window, with or without contention ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md), step 3).
- The cluster KPI quantifies contention, the work that waits. It does not measure speed, the work that runs slower. A cluster can be slow with the KPI green: the VMs run with no Ready or Co-stop, at a lower CPU frequency.
- This flow finds which VMs and which shared cause, of contention or of speed.

## Flow
```mermaid
flowchart TD
  S1[1. Depth: worst VM] --> S2[2. Breadth: share of VMs]
  S2 -->|one VM deep| E2[That VM's flow]
  S2 -->|many VMs, or VMs slow with no row not green| S3[3. Host speed: frequency]
  S3 --> S4[4. Hot hosts and imbalance]
  S4 --> S5[5. Resource pools, shares, DRS rules, host settings]
  S5 --> S6[6. vSAN CPU Ready, ESXi error packets]
  S6 --> S7[7. Known bug and log]
  S7 --> E7[Shared cause and action]
  click E2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
1. Depth (VirtualMachine). The depth rows of Cluster Performance (%): worst VM peak vCPU Ready, Co-stop, memory wait and disk latency, each against its `kpi` row in `catalog/thresholds-performance` (group Depth, cluster-performance as `kb`) ([`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md)). Note which rows are not green and which VM is the worst. → step 2.
2. Breadth (ClusterComputeResource). The 90th percentile rows of Cluster Performance (%) against their `kpi` rows (group Breadth). A depth row not green with the breadth rows green: under 10% of the VMs → that VM's flow ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md), step 4); if they share one host → step 3. A breadth row not green: many VMs wait, a host or cluster cause → step 3. No row not green and the VMs are still slow: contention does not explain it → step 3.
3. Speed (HostSystem). Read the actual frequency of each host in the window against the CPU's base and maximum frequency: esxtop %A/MPERF per physical CPU ([`vsphere/tools/esxtop/cpu`](../../tools/esxtop/cpu.md)), and the VM's Run against Used ([`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](../../technology/cpu/troubleshooting/run-vs-used-gap.md)). A host held well below its base frequency runs every VM on it slower with no contention. Causes, in order: the ESXi power policy (Low Power, or a Custom policy that lowers frequency; Balanced is the default and usually costs little or no performance, so it is a cause only for a latency-sensitive workload that needs High Performance, [`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md)); the BIOS power profile and C-state settings ([`vsphere/object-types/esxi/configuration/bios-settings`](../esxi/configuration/bios-settings.md), [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md)); a power cap set in the host's management controller, possible when a power supply has failed (see review_notes: not yet confirmed from a vendor article). Hosts of one cluster that differ in power policy or BIOS profile show here as one host slower than its peers. → step 4.
4. Consumption (HostSystem). Imbalance among hosts ([`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../../technology/cpu/metrics/cluster/inter-host-imbalance.md)). Cluster utilization is rarely high (HA and buffer), so look for hot hosts: the hottest host and monster VMs are in Cluster Risk (%) ([`vsphere/object-types/cluster/models/cluster-risk`](models/cluster-risk.md)). → step 5.
5. Configuration (ClusterComputeResource, ResourcePool, HostSystem). VMs that are siblings of a resource pool; unbalanced shares; DRS settings, VM-host or VM-VM affinity; inconsistent host configuration: storage or network not on all hosts, and hosts that differ in BIOS, power policy, drivers or firmware ([`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md), [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../esxi/configuration/esxi-configuration-review.md)). → step 6.
6. Kernel and network (HostSystem). vSAN CPU Ready; ESXi error packets ([`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md)). → step 7.
7. Known bug and log (HostSystem): driver and firmware versions; events in the window ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md), its known bug and log checks).

## Order rationale
- Depth and breadth first: they tell a cluster problem from one VM's problem.
- Speed after breadth and before hot hosts: contention is read first because the KPI already measures it; when it is green, frequency is the next shared cause, and a cheap check (one counter per host, one setting) that explains every VM on the host at once.
- Hot hosts before configuration: cluster totals stay low while one host is full.
- Configuration before kernel and network: resource pools, shares and rules cause contention that load does not explain.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Many VMs affected | VMs that are siblings of a resource pool make pool VMs suffer | Fix the resource pool hierarchy. |
| Many VMs affected | Unbalanced shares: some VMs with large shares | Review shares. |
| Many VMs affected | High ESXi utilization on some hosts | Check imbalance causes: DRS settings, VM-host or VM-VM affinity, resource pools, inconsistent configuration (storage or network not on all hosts). |
| VMs slow, KPI green, no Ready or Co-stop; host frequency far below base | ESXi power policy Low Power or Custom, or a BIOS power profile that holds the CPU at a low frequency | Move the policy back to Balanced, the default, and the BIOS to OS controlled; High Performance only for a workload that needs it; re-read %A/MPERF. |
| One host slower than its peers in the cluster | That host differs in power policy, BIOS profile or firmware | Make the host identical to its peers. |
| vSAN CPU Ready | Kernel scheduling | Only changeable through ESXi advanced settings. |
| ESXi error packets | NIC | Check vmnic driver and firmware. |

## Misconceptions
- "Few VMs affected means the cluster is fine" → depth matters: one VM can be badly hit.
- "Cluster Performance (%) is green, so the cluster is not slow" → the KPI measures contention only. A host held at a low frequency runs its VMs slower with no Ready or Co-stop.
- "Cluster utilization is low, so contention cannot come from load" → one hot host is full while the cluster total is low.

## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-slow
retriever_guide: troubleshooting
up_front: 'Cluster Performance (%) is green, so the cluster is not slow'
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
internal_derive:
- vsphere/technology/cpu/troubleshooting/run-vs-used-gap
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/technology/cpu/concepts/power-states
- vsphere/tools/esxtop/cpu
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- vsphere/technology/network/metrics/host/errors
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: Provider Objects > Performance > Cluster Performance (%) > Troubleshooting
corrections: []
review_notes:
- 'To check: step 3, a power cap in the host''s management controller. Source to read in full and cite: Broadcom KB article "All hosts are running at a reduced CPU clock speed" (https://knowledge.broadcom.com/external/article/431738, found by search on 2026-12-21; the page did not load for the fetch, so it is not read). Then add the cause to vsphere/technology/cpu/configuration/host-power-management with its version and date.'
status: draft
```
