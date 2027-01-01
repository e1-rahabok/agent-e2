# Is memory overcommit affecting this VM?

## Question
- Is host memory overcommit affecting this VM now?
- The answer is yes or no, with the indicator that shows it: the balloon, host swap or compression, or Guest OS paging.
- An operational question, answered by a decision tree; not troubleshooting. When the VM is already slow and memory is the suspect, start at [`vsphere/technology/memory/vm-memory-slow`](../vm-memory-slow.md).

## Principle
- The point where overcommitment starts to affect a workload depends on the workload.
- Some workloads show impact earlier than others.
- If a value is not given, name it, where a person reads it, and what it decides. Do not give a verdict that depends on it.
- Do all the steps in every case. A VM without a working balloon driver is swapped with a balloon of 0.

```mermaid
flowchart TD
  Sa[a. Balloon] --> Sb[b. ESXi Memory State]
  Sb --> Sc[c. Host swap and compression]
  Sc --> Sd[d. Guest OS paging]
```

## Step a: balloon
- Menu path: Monitor, Performance, Advanced. In the drop-down at the upper right, select Memory. Read Ballooned memory (Average).
- A balloon of 0 means no balloon now. It does not exclude compression and swap.
- A balloon needs a working driver in the VM.
- A balloon is a cause. It hurts only when the guest pages because of it: step d. → step b.

## Step b: ESXi Memory State
- Read the state of the host, and the Balloon Target and Swap Target of the VM. They tell overcommit from a limit. See [`vsphere/technology/memory/concepts/host-memory-states`](../concepts/host-memory-states.md), section Reading the state of a slow period.
- Soft, Hard or Low: the host is short of memory now. High or Clear: it is not; a target above 0 points to a limit.
- Consumed above Active is the normal state of a VM and tells nothing here. → step c.

## Step c: host swap and compression
- Read the swap-in rate, the decompression rate and VM Memory Latency. They show the wait now.
- Swapped or compressed amounts with rates of 0 are from the past, with no wait now. → step d.

## Step d: Guest OS paging
- Read it together with step a. Ask the admin of the Guest OS for the guest wait and page-in, as in step 1.1 of [`guest-os/memory/guest-os-memory-pressure`](../../../../guest-os/memory/guest-os-memory-pressure.md), and compare with the time before the balloon grew.
  - Windows: Memory\Page Reads/sec × PhysicalDisk\Avg. Disk sec/Read of the page file's disk, a derived read wait, and Memory\Pages Input/sec.
  - Linux: the memory pressure (`some` and `full`), `pswpin`, `pgmajfault` and the `workingset_refault` counters. A low pressure with a raised `pswpin` does not clear the balloon.
- A balloon with no rise in page reads, page-in or Linux memory pressure does not affect the VM.
- A higher read wait alone, or a higher Linux pressure with flat page-in counters while the guest disk got slower, points to storage.

## Verdicts
- Yes, by host swap or compression: Latency is not green, the rates are above 0 and the state is Soft or worse → [`vsphere/technology/memory/esxi-memory-slow`](../esxi-memory-slow.md).
- Yes, through the guest: the balloon grew, guest page reads, page-in or Linux memory pressure rose with it, not only the disk latency, and the state is Soft or worse → the same flow.
- Affected by a limit: the same signals with the state High or Clear and a target above 0. Overcommit is not the cause → [`vsphere/technology/memory/vm-memory-slow`](../vm-memory-slow.md).
- Still paying for past overcommit: the state is High or Clear, the targets are 0 and the rates are above 0 → the same VM flow.
- At risk: memory is ballooned, compressed or swapped, with no wait and no rise in guest page reads, page-in or Linux memory pressure.
- No: nothing is reclaimed, and Latency is green.
- A host with memory tiering: add NVMe wait to Latency, or ask [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](is-memory-tiering-slowing-host.md).

## Misconceptions
- "Ballooned memory above zero means the VM is short of memory now" → some ballooning is normal, and ballooning can reflect earlier reclamation. See [`vsphere/technology/memory/metrics/virtual-motherboard/ballooned`](../metrics/virtual-motherboard/ballooned.md).
- "No ballooning means no memory problem" → the indicator is valid only when the balloon driver works. Check Swapped and Compressed too.
- "Guest swap activity proves host overcommitment" → guest swap can have other causes. Check the host indicators first.

## Metadata
```yaml
id: vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm
retriever_guide: decision-tree
scope: vsphere
technology:
- memory
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
- HostSystem
internal_derive:
- vsphere/technology/memory/concepts/host-memory-states
- guest-os/memory/guest-os-memory-pressure
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
related:
- vsphere/technology/memory/configuration/host-level-swapping
- vsphere/technology/memory/metrics/virtual-motherboard/usage
source:
  document: Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: ESX Memory Considerations > Memory Overcommit Techniques > steps a-d (p. 34); steps b and d and the Verdicts differ from that text
corrections: []
review_notes: []
status: draft
```
