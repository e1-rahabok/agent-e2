# VM Memory slow

## Symptom
- VM memory Latency (VCF Operations: Memory Contention) is high, or the memory row of VM Performance (%) is yellow or worse.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md) (step 3.2), a health check performance step, an alert, or [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md), step 2.1.
- A past slow period: at the default statistics level, vCenter keeps the history of the swap-in rate and the balloon only. Latency, the decompression rate, Compressed, Swapped, the targets and ESXi Memory State are level 2: read them in VCF Operations, or raise the level.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Latency"]
    S12["1.2 Balloon"]
    S13["1.3 NVMe wait on a tiered host"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Swap-in rate and decompression rate"]
    S32["3.2 Memory limit on the VM or its pool"]
    S33["3.3 Shares and reservation"]
    S34["3.4 Host memory pressure"]
    S35["3.5 Balloon driver"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35
  S11 -->|not green from Latency| Alone
  S21 -->|own cause| Cause
  S21 -->|other VMs of the host too| TE
  S21 -->|only VMs of the pool| TP
  S12 -->|ballooned| TG(["Next object: Guest OS memory is under pressure"])
  S13 -->|not green with NVMe wait| TT(["Details: Is memory tiering slowing this host?"])
  S31 -->|swap-in| S311["3.1.1 Storage of the swap file"]
  S311 -->|slow for other reads too| TS(["Details: VM Storage slow"])
  S32 -->|limit on the pool| TP(["Next object: Resource pool Memory slow"])
  S34 -->|Soft, Hard or Low| TE(["Next object: ESXi Memory slow"])
  click TG "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click TT "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  class TG,TT,TS,TP,TE detail
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. Step 3.1.1 follows 3.1 only.

### 1. Problem
Do all the steps. VM Memory Latency shows neither the balloon nor the fetches from NVMe. If all three are clear, memory below the Guest OS is not the cause: return to the parent flow.

1.1 Latency (VirtualMachine).
   - Read VM Memory Latency and, on a host with memory tiering, NVMe wait. Compare the sum of the two with the row `VirtualMachine/Memory Wait`. Without tiering, NVMe wait is 0. See [`vsphere/technology/memory/metrics/virtual-motherboard/latency`](metrics/virtual-motherboard/latency.md).
   - VM Memory Latency shows that a VM waits for swapped or compressed pages.
   - If the sum is not green and Latency is part of it, → phase 2.

1.2 Balloon (VirtualMachine).
   - Read VM Memory Ballooned in the slow period. If it is 0, this step is clear.
   - The balloon is a cause, set by the host. The wait it can bring is inside the Guest OS: the guest reads back a page that it gave up. VM Memory Latency does not count it.
   - If the VM is ballooned, → [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md). It finds out if the guest pages because of the balloon. If it finds no such paging, this step is clear.
   - If that flow opened this flow because of the balloon, leave this step out and go to phase 2.
   - If nobody can read the guest, the harm is unknown. More virtual disk reads at the same time is weak evidence.

1.3 NVMe wait on a tiered host (VirtualMachine).
   - Do this step only when the host has memory tiering. Read the NVMe wait of the VM. See [`vsphere/object-types/cluster/cluster-performance`](../../object-types/cluster/cluster-performance.md), section NVMe wait formula.
   - If Latency plus NVMe wait is not green and NVMe wait is part of it, → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md). NVMe wait alone does not open phase 2.

### 2. Am I alone?
Do this phase only when Latency leaves the memory wait not green, when the Guest OS memory flow finds that the balloon makes the guest page, or when the VM swaps in and step 3.1 of [`vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster`](../../object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md) opened this flow. In the last case that step asked "Am I alone?" already: skip step 2.1 and use its result.

2.1 Am I alone? (VirtualMachine).
   - Read on the other VMs of the host, same period, and of the pool on every host, what is not green here: VM Memory Latency plus NVMe wait, or VM Memory Ballooned with the guest page-in. Leave out an idle VM: counter green and active memory low.
   - Affected VMs on the host, at least one outside this pool (no pool: any): → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).
   - Affected VMs only in the pool: → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
   - If the host or pool flow opened this flow, use its result and do not open it again.
   - Own cause (alone, no other VM busy, clearly worse, or the host or pool flow found none): → phase 3. Alone does not clear the host or the pool.

### 3. Cause
Do this phase only when Am I alone? finds that the cause is in this VM. Do all the steps, also when one of them finds a cause. When only the balloon opens the phase, no page was swapped or compressed: do the limit, the shares and the host memory pressure.

3.1 Swap-in rate and decompression rate (VirtualMachine).
   - Read the swap-in rate and the decompression rate of the VM. They split the wait by its source. See [`vsphere/technology/memory/metrics/virtual-motherboard/swap-in-rate`](metrics/virtual-motherboard/swap-in-rate.md).
   - If there is swap-in, → step 3.1.1.
   - Only decompression: each wait is short and costs CPU time. The cause is in the limit, the shares or the host memory pressure.
   - If both are 0 while Latency is high, the reading or its period is wrong: read the 20-second peak of the same window.
   - Action: first remove the cause that the other steps find. The pages then come back one by one, each with one wait. If swap-in still hurts after that, power off the VM and power it on in a maintenance window. Power-off deletes the swap file (`sched.swap.persist`, default False, vSphere 9.1 documentation, p. 1944). The cost is an outage of the VM.
   - Unswapping the pages of a running VM has no supported way. A manual command on the host is unsupported and can pause the VM; it is no routine action.

3.1.1 Storage of the swap file (Datastore).
   - Do this step only when Swap-in rate and decompression rate shows swap-in.
   - Read the read latency of the datastore that holds the swap file. Each swap-in is one read from it, so its latency is the length of the wait. Faster storage shortens the wait and leaves its cause.
   - Action: put the swap file (vswp) on faster storage. The order of preference is: local SSD, then remote SSD, then the fastest storage that is left. Do not use a thin-provisioned LUN. A local swap file can slow vMotion. The new location applies at the next power-on, or when a vMotion copies the file to a host with another location. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - If the datastore is slow for other reads too, → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../storage/troubleshooting/vm-storage-slow.md).

3.2 Memory limit on the VM or its pool (VirtualMachine).
   - Read the memory Limit of the VM and its configured memory. A limit at or above the configured memory is not the cause.
   - Read VM Memory Consumed. If it is flat at a limit below the configured memory, and the VM has ballooned, compressed or swapped memory, the limit is the cause, even when the host has free memory. See [`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md) and [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - If the VM has no limit, Consumed is flat below the configured memory, the VM has reclaimed memory and ESXi Memory State is High or Clear, look for a limit on the pool or a parent pool → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
   - Action: remove or raise the limit. This works on a running VM. Read the free memory of the host first: the VM then takes more. The pages come back when the guest touches them, so the wait ends slowly. If it does not end, reload the VM configuration.

3.3 Shares and reservation (VirtualMachine).
   - Shares act when the memory asked for is above the supply: on a host short of memory, or in a pool at its limit. With nothing reclaimed, shares and reservation have no effect.
   - Shares: compare the reclaimed memory and the memory shares of this VM with its siblings, the VMs and pools under the same parent.
   - Reservation: compare it with the active working set. At least the active working set reduces swapping, and the full memory ends it. The effect on a running VM is gradual, and fewer VMs then fit on the host.
   - Idle memory: ESXi takes more from a VM that holds much idle memory, so a VM with low active memory loses its pages first.
   - Action: raise the shares or the reservation, or reduce the configured memory of an idle VM (right-size), which needs the VM powered off. If the VM is in a resource pool, make sure that the pool has enough for all its VMs.

3.4 Host memory pressure (HostSystem).
   - Read ESXi Memory State and the free memory of the host in the slow period, which can differ from now. See [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section Reading the state of a slow period.
   - Soft, Hard or Low: the host is short of memory now → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).
   - High or Clear: the host is not the cause now. A Balloon Target or Swap Target above 0 points to a limit: see the limit step. Targets at 0 with swap-in or decompression point to pages reclaimed in the past.
   - A swap-out rate above 0 is reclamation now. Swapped memory with no rate is from the past.

3.5 Balloon driver (VirtualMachine).
   - Do this step only when Swapped or Compressed is above 0. Without a working driver, ESXi compresses and swaps without knowing which pages the guest uses.
   - Swapped with a balloon of 0 is a hint only: pressure in the past leaves the same picture. The state of the driver is the proof. In esxtop, `MCTL?` shows Y or N, and `MCTLSZ` near `MCTLMAX` shows a balloon at its ceiling. See [`vsphere/tools/esxtop/memory`](../../tools/esxtop/memory.md) and [`vsphere/technology/memory/concepts/ballooning`](concepts/ballooning.md).
   - The states: never installed, not built into the Linux kernel, deactivated (`sched.mem.maxmemctl` is 0), not running (the guest boots), too slow for the demand, or at its maximum of 65% of configured memory.
   - Windows: the driver ships with VMware Tools. Read the status of VMware Tools ([`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md)).
   - Linux: the driver is the kernel module `vmw_balloon`, outside VMware Tools. Read `lsmod | grep vmw_balloon`. If it shows nothing, search for `vmw_balloon` in `/lib/modules/$(uname -r)/modules.builtin`. A driver that is too slow keeps `current` below `target` in `/sys/kernel/debug/vmmemctl` (root access).
   - Action, Windows: install or repair VMware Tools. Action, Linux: load `vmw_balloon` and remove it from any blacklist. A kernel without the module: use a distribution kernel that has it, or reserve the active working set of the VM. Deactivated: remove `sched.mem.maxmemctl` with the VM powered off.
   - The driver helps the next reclamation. Pages that are already swapped stay out.

Return to the parent flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md), the VM slow flow. Continue there at Known bugs, the step after its parallel checks. If another flow opened this flow, return to that flow instead.

## Metadata
```yaml
id: vsphere/technology/memory/vm-memory-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- memory
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
internal_derive:
- vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/memory/metrics/virtual-motherboard/latency
- vsphere/technology/memory/metrics/virtual-motherboard/swap-in-rate
- vsphere/architecture/resource-controls
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/object-types/cluster/cluster-performance
- vsphere/technology/memory/concepts/memory-limit
- vsphere/technology/memory/concepts/host-memory-states
- vsphere/technology/memory/resource-pool-memory-slow
- vsphere/technology/memory/concepts/ballooning
- vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices
- vsphere/technology/memory/configuration/host-level-swapping
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/tools/esxtop/memory
- guest-os/memory/guest-os-memory-pressure
related:
- vsphere/technology/memory/metrics/virtual-motherboard/swapped
- vsphere/technology/memory/metrics/virtual-motherboard/compressed
- vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm
- sp5-framework/performance/performance-management
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'Memory > VM > Contention Metrics > Latency; Resource Management, sched.swap.persist (p. 1944); Balloon driver states (p. 1873); project/sources/technology-slow-flows.md > Memory: causes at the VM'
corrections: []
review_notes:
- 'To check: Section ''Checks'', step 3.1: the unswap command, from a third-party article (https://www.yellow-bricks.com/2016/06/02/memory-pages-swapped-can-unswap/); no vendor document found.'
- 'To check: Section ''Checks'', step 3.2: the reload of the VM configuration after a limit change comes from a search summary of Broadcom KB 374743, not read in full (https://knowledge.broadcom.com/external/article/374743).'
- 'To check: Section ''Checks'', step 3.5: the Linux commands come from the kernel source and a source note, with no lab test (https://github.com/torvalds/linux/blob/master/drivers/misc/vmw_balloon.c).'
- 'To check: Section ''Checks'': the order of the steps is Claude''s judgment; no source gives an order.'
status: draft
```
