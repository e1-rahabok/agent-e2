# VM vs Guest OS

## Definition
- A VM is a virtual motherboard: a circuit board with electronics mounted on it.
- A VM is not a complete machine. It is not an operating system.
- The Guest OS (Windows, Linux) is a separate layer running on the VM.
- VM and Guest OS have a 1:1 relationship and are adjacent layers. They are still distinct.
- Common mistake: the word "machine" suggests a complete entity (like a washing machine or ATM). That mental model makes people mix up VM and Guest OS.

## Consequences for metrics
- OS-level metrics are not VM metrics. Examples that do not apply to a VM:
  - processes,
  - threads,
  - system calls per second.
- A VM introduces its own metrics and properties.
- Resources consumed by the Guest OS ≠ resources consumed by the VM. Power management and CPU SMT add to the difference.
- What each layer can and cannot see: section The four areas.

## Two realms
- VM (virtual motherboard) and Guest OS are 2 different realms. Each has its own kernel and its own metrics.
- The VM realm is managed by the VMkernel. It sees physical cores, physical threads, frequency and other VMs.
- The Guest OS realm is managed by Windows or Linux. It sees only vCPUs. It does not see physical threads, so it is unaware of Hyper-Threading.
- A statement about one realm does not transfer to the other. Example: Guest OS CPU Usage is not Hyper-Threading aware; VM CPU Usage and VM CPU Demand are, because they live in the VM realm.
- Before comparing two metrics, place each in its realm. Mixing realms gives contradictory answers.

## Availability: VM
- The virtual motherboard is unavailable in only two states:

| State | Meaning |
|---|---|
| Powered off | BIOS not running. |
| Frozen | System clock paused. Occurs during the actual downtime of vMotion (not stun time, not copy time). Healthy values: [`vsphere/object-types/vm/vmotion`](../object-types/vm/vmotion.md). |

- If the BIOS is running, the VM is 100% available, even if Windows or Linux has not booted.

## Availability: Guest OS
- Guest OS availability is checked inside the Guest OS, not from the VM: the kernel, scheduler, disk subsystem and core IPC and management layers must respond. A VM can be 100% available while its Guest OS is hung. The check and its commands: [`guest-os/system/guest-os-availability`](../../guest-os/system/guest-os-availability.md).

## Visibility layers: Definition
- Guest OS and VM see different parts of the same resource activity.
- Each layer has visibility the other layer does not have.
- Important: "demand" and "usage" here are plain-English words.
  - They are NOT the vSphere or VCF Operations metrics with the same names.
  - Those metrics were created for different purposes.

## The four areas
| Area | What it is | Visible to Guest OS | Visible to hypervisor |
|---|---|---|---|
| A | Queues inside the Guest OS: CPU run queue, RAM page file, disk queue length, driver queue, network card ring buffer. | Yes | No |
| B | What the Guest OS uses. | Yes | Yes |
| C | Work done by the hypervisor for the VM, outside the guest: CPU System, CPU MKS, CPU VMX, RAM Overhead, Disk Snapshot. | No | Yes |
| D | Unmet demand: CPU Ready, CPU Co-Stop, CPU Overlap, CPU VM Wait, RAM Contention, VM Outstanding IO. | No (Guest OS only experiences frozen time or slowness, cannot account for it) | Yes |

## Visibility layers: Formula
```text
Guest OS view:  usage  = B
                demand = A + B
VM view:        usage  = B + C
                demand = B + C + D
```

```mermaid
flowchart TB
  subgraph G["Guest OS view"]
    A["A: guest queues<br/>not visible to hypervisor"]
    B1["B: guest usage"]
  end
  subgraph V["VM view"]
    B2["B: guest usage"]
    C["C: hypervisor work for the VM<br/>not visible to guest"]
    D["D: unmet demand<br/>not visible to guest"]
  end
  B1 --- B2
```

## Area details
- A: these requests have not been sent to the hypervisor yet.
  - Example: Oracle sends IO to Windows. The Windows storage subsystem is full. Windows does not pass the IO down.
  - Result: VM-level disk IOPS under-reports demand.
- B: Guest OS CPU utilization roughly translates into VM CPU Run.
  - The two are calculated independently, likely sampled at different times, with different rollup techniques.
- C: work the hypervisor does for this VM outside the guest. Not virtualization overhead in the strict sense: disk snapshot work is in C, yet a snapshot is an optional capability, not overhead ([`vsphere/architecture/overhead`](overhead.md)).
- C: VMware Tools adds new metrics inside Windows/Linux for some visibility.
  - Tools does not modify existing Windows/Linux metrics. Those remain unaware of virtualization.
- D: The guest experiences frozen time or slowness, but cannot identify or account for it.

## CPU performance of each layer
- Guest OS CPU performance is measured with the CPU run queue of the Guest OS ([`guest-os/cpu/metrics/run-queue`](../../guest-os/cpu/metrics/run-queue.md)).
- VM CPU performance is measured with two counters, CPU Ready and CPU Co-stop ([`vsphere/technology/cpu/concepts/vcpu-states`](../technology/cpu/concepts/vcpu-states.md)). The kind of value decides if they are added:

| Value of Ready and Co-stop | Add them? | Reason |
|---|---|---|
| 5-minute average (%) | Yes | Both cover the same 5 minutes. In most cases Ready is the larger part of the sum. |
| 20-second peak (%) | No: read each against its own limit | The two peaks can come from different 20-second periods in the 5 minutes ([`vsphere/object-types/vm/vm-performance`](../object-types/vm/vm-performance.md), section Reasons). |

- When the question does not say which kind of value it gives, state both cases.
- To find if there is a CPU performance problem, read all three: a low value in one layer does not clear the other layer.
- CPU Run shows the work done and shows no wait. Ready relative to Run says only how bad a Ready value is ([`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../technology/cpu/metrics/virtual-motherboard/ready.md), section Read against Run).

## Visibility layers: Consequences for metrics
- You size the Guest OS, but you reclaim the VM.
  - Sizing uses what happens inside the VM.
  - Reclamation uses the footprint on ESXi (outside the VM).
- Normal VM-level metrics do not prove the full IO path is healthy. Area A is invisible to the hypervisor.
- Applications that manage their own resources (Java VM, databases) add another layer not shown here.
- Containers add yet another virtualization layer.

## Reference
- Detailed scientific treatment: Benjamin Serebrin and Daniel Hecht, https://link.springer.com/chapter/10.1007%2F978-3-642-29737-3_26
- A result in one realm does not replace a check in the other: the VM does not see the queues inside the Guest OS, and the Guest OS does not see the waits of the VM.

## Misconceptions
- "Guest OS crashed, so the VM is down" → wrong. The VM is available while BIOS runs; the Guest OS is unavailable.
- "Show me the process and thread count of this VM" → wrong layer. Processes and threads are Guest OS metrics; the VM is a virtual motherboard with no processes of its own.
- "Demand is not affected by Hyper-Threading because the Guest OS cannot see threads" → mixes realms. Demand is a VM-realm kernel counter; the VMkernel sees threads.
- "VM disk IOPS and latency are normal, so storage is not the problem" → incomplete when the guest disk queue is high: the IO may still be queued in area A, which the hypervisor does not see.
- "Guest OS demand = A + B is the same as VM CPU Demand" → wrong. Demand and usage in the four areas are plain-English words; the vSphere Demand and Usage metrics have their own formulas and purposes.
- "A counter stored on the VM object is a VM metric; the VM includes its Guest OS" → no. A VM is the virtual motherboard; the Guest OS is a separate layer above it. A counter belongs to the layer that produces it, not to the object that stores it.
- "The Guest OS run queue is high, so the host is overloaded" → the run queue is inside the Guest OS; check VM contention first.
- "No vSphere counter is high, so the users are wrong" → with no VM contention and a wait inside the Guest OS, the Guest OS is short of vCPU or memory, or the application is the bottleneck. The cause can also be outside the VM; say what was checked and what is not visible.

## Metadata
```yaml
id: vsphere/architecture/vm-vs-guest-os
retriever_guide: how-it-works
up_front: 'A counter stored on the VM object is a VM metric; the VM includes its Guest OS'
scope: vsphere
technology:
- cpu
- memory
- storage
- network
pillar:
- availability
- performance
- capacity
product:
- vsphere
- windows
- linux
object:
- VirtualMachine
- HostSystem
internal_derive: []
related:
- vsphere/technology/memory/concepts/guest-os-vs-vm-memory
- vsphere/technology/storage/concepts/guest-os-vs-vm-storage
- vsphere/architecture/kernel-worlds
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- vsphere/architecture/overhead
- sp5-framework/observability/thresholds
- guest-os/system/guest-os-availability
- guest-os/cpu/metrics/run-queue
- vsphere/technology/cpu/concepts/vcpu-states
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/object-types/vm/vm-performance
source:
  document: Knowledge base
  path: The World of Metrics > Metrics Nuances > Virtualization Impact > What, exactly, is a VM?; The World of Metrics > Metrics Nuances > Virtualization Impact > Visibility (from former vsphere/architecture/vm-vs-guest-os)
corrections: []
review_notes: []
status: draft
```
