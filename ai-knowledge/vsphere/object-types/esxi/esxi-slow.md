# ESXi host is slow

## Symptom
- The VMs of one host are slow, or ESXi Performance (%) is yellow or worse ([`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md)). The VMs of other hosts in the cluster are fine.
- ESXi is a provider with no contention of its own: its contention is the contention of its VMs. A host can also be slow with no contention: every VM runs, at a lower speed ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md)).
- Several hosts or the whole cluster are slow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  S1[1. Breadth: all VMs of the host or one] -->|one VM| E1[That VM's flow]
  S1 -->|many VMs| S2[2. Contention: which sub-metric]
  S2 -->|CPU| T2a[ESXi CPU contention is high]
  S2 -->|memory| T2b[ESXi memory pressure]
  S2 -->|memory latency| T2d[VM memory latency is high]
  S2 -->|storage| T2c[ESXi storage latency is high]
  S2 -.->|storage, many hosts of one datastore| E2d[Datastore flow]
  S2 -.->|network, one port group across hosts| E2g[Port group flow]
  S2 -->|network| S2n[Bad network packets]
  S2 -->|none or all green| S3[3. Speed: frequency]
  T2a & T2b & T2c & T2d & S2n --> S3
  S3 --> S4[4. Consumption and hot host]
  S4 --> S5[5. Configuration: host against its peers]
  S4 -.->|VMs of one pool wait| E4p[Resource pool flow]
  S5 --> S6[6. Known bug and log]
  S6 --> E6[Cause and action]
  click E4p "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click E2d "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click E2g "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click E1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
  click T2a "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high.md" "ESXi CPU contention is high" _blank
  click T2b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-pressure.md" "ESXi memory pressure reclaims memory from VMs" _blank
  click T2d "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-latency-high.md" "VM memory latency (contention) is high" _blank
  click T2c "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/host-storage-latency.md" "ESXi storage latency is high" _blank
```

## Checks, in order
1. Breadth (VirtualMachine). Are all the VMs of the host slow in the same window, or one? One VM → that VM's flow ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md)). Many VMs of the host and few elsewhere → the cause is the host. → step 2.
2. Contention (HostSystem, VirtualMachine). ESXi Performance (%) and the sub-metric that pulls it down, each against its `kpi` row in `catalog/thresholds-performance` (rows with esxi-performance as `kb`). Read the worst VM and the 90th percentile, never the host average, which hides the VM that suffers ([`vsphere/technology/cpu/metrics/comparisons/host-contention-metrics`](../../technology/cpu/metrics/comparisons/host-contention-metrics.md)):
   - CPU Ready or Co-stop → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high`](../../technology/cpu/troubleshooting/esxi-cpu-contention-high.md).
   - Memory latency → [`vsphere/technology/memory/vm-memory-latency-high`](../../technology/memory/vm-memory-latency-high.md); memory reclaimed from VMs → [`vsphere/technology/memory/esxi-memory-pressure`](../../technology/memory/esxi-memory-pressure.md).
   - Disk latency → [`vsphere/technology/storage/troubleshooting/host-storage-latency`](../../technology/storage/troubleshooting/host-storage-latency.md).
   - Disk latency on one datastore across the hosts that mount it → [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md).
   - Bad network packets → [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md) and [`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md).
   - Dropped packets on the VMs of one port group across the hosts that run them → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md).
   - No row is not green and the VMs are still slow → step 3.
3. Speed (HostSystem). The actual frequency of each physical CPU against the CPU's base and maximum frequency: esxtop %A/MPERF ([`vsphere/tools/esxtop/cpu`](../../tools/esxtop/cpu.md)), and the VM's Run against Used ([`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](../../technology/cpu/troubleshooting/run-vs-used-gap.md)). A host held well below its base frequency runs every VM on it slower with no contention. Causes, in order: the ESXi power policy (Low Power, or a Custom policy that lowers frequency; Balanced is the default and usually costs little or no performance, so it is a cause only for a latency-sensitive workload that needs High Performance, [`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md)); the BIOS power profile and C-state settings ([`vsphere/object-types/esxi/configuration/bios-settings`](configuration/bios-settings.md), [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md)). → step 4.
4. Consumption (HostSystem). Core Utilization and Thread Utilization, memory state, device and path throughput ([`vsphere/technology/cpu/metrics/host/core-utilization`](../../technology/cpu/metrics/host/core-utilization.md), [`vsphere/technology/memory/metrics/host/state`](../../technology/memory/metrics/host/state.md)). A full host explains contention found in step 2; a hot host against its cluster belongs to the cluster flow. The VMs of one pool wait while the others on the host do not: the limit, shares and reservations of the pool explain the wait → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md). → step 5.
5. Configuration (HostSystem). The host against its peers in the cluster: BIOS version and power settings, ESXi power policy, drivers and firmware ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md)). A host that differs from its peers makes the same VM perform differently after a move. → step 6.
6. Known bug and log (HostSystem). Driver, firmware and ESXi build in the window against known issues, and the events of the window ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md), its known bug and log checks). Nothing found → the cause is outside the host: say so.

## Order rationale
- Breadth first: one slow VM is not a host problem.
- Contention before speed: the KPI already measures contention; when it is green, frequency is the next cause that every VM of the host shares.
- Consumption after speed: utilization explains contention; it does not explain a slower clock.
- Configuration before known bug and log: a setting that differs from the peers is cheaper to find than a bug.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Many VMs wait, one sub-metric red | Contention of that resource | The detail flow of that sub-metric. |
| VMs slow, KPI green, host frequency far below base | ESXi power policy Low Power or Custom, or a BIOS profile that holds the CPU at a low frequency | Move the policy back to Balanced and the BIOS to OS controlled; re-read %A/MPERF. |
| One host slower than its peers | The host differs in power policy, BIOS profile, drivers or firmware | Make the host identical to its peers. |

## Misconceptions
- "ESXi Performance (%) is green, so the host is not slow" → the KPI measures contention only. A host held at a low frequency runs its VMs slower with no Ready or Co-stop.
- "The host's average Ready is low, so no VM waits" → the average hides the worst VM; read the worst VM and the 90th percentile.

## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-slow
retriever_guide: troubleshooting
up_front: 'ESXi Performance (%) is green, so the host is not slow'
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
- HostSystem
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/object-types/esxi/esxi-performance
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/object-types/datastore/datastore-slow
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
- vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high
- vsphere/technology/memory/vm-memory-latency-high
- vsphere/technology/memory/esxi-memory-pressure
- vsphere/technology/storage/troubleshooting/host-storage-latency
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/host/errors
- vsphere/tools/esxtop/cpu
- vsphere/technology/cpu/troubleshooting/run-vs-used-gap
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/technology/cpu/concepts/power-states
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/memory/metrics/host/state
- vsphere/object-types/esxi/configuration/esxi-configuration-review
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes: []
status: draft
```
