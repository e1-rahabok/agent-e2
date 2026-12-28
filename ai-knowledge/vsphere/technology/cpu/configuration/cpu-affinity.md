# CPU affinity

## Setting
- Scheduling Affinity, in the VM's CPU settings: a list of logical processors, with ranges (example "0, 2, 4-7"). A logical processor is a hyper-thread on a hyper-threaded host and a core on any other.
- It applies to every vCPU of the VM and to the other threads (worlds) of the VM: mouse, keyboard, screen, CD-ROM and legacy devices.
- Not a VM-VM or VM-Host affinity rule. Those place VMs on hosts; CPU affinity places a VM on the processors of one host.

## Effects
- ESX balances load across processors by itself; manual affinity takes that away for the VM.
- Affinity can stop the host from meeting the reservation and shares of the VM. CPU admission control ignores affinity, so a VM with affinity may not get its full reservation.
- A VM without affinity is not harmed by a VM with it.
- After a vMotion the affinity may not fit: the new host can have a different number of processors.
- The NUMA scheduler cannot manage a VM that has affinity: no rebalancing and no memory migration ([`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md)).
- Affinity can stop the host from using the resources that cores and hyper-threads share.
- A vCPU runs only on the listed processors, so when they are busy it waits in Ready even while other cores of the host are free.

## Sizing the set
- Include at least one processor more than the vCPU count, so one of the VM's other threads can run while its vCPUs run: a one-vCPU VM with at least two processors, a two-vCPU VM with at least three. A display-heavy workload shows the loss first.

## Hyper-Threading
- Pinning vCPUs, of one VM or of different VMs, to both logical processors of one core (CPUs 0 and 1, for example) can cause poor performance, because the two share most core resources ([`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md)).
- VM CPU Ready counts the time when the listed processors are busy, even when other cores are free.

## Misconceptions
- "Affinity gives the VM its own cores" → it limits where the VM may run; it reserves nothing. Latency Sensitivity High with a 100% CPU reservation gives exclusive cores ([`vsphere/technology/cpu/configuration/latency-sensitivity`](latency-sensitivity.md)).
- "Affinity is a cheap fix for a noisy neighbour" → it can make the VM's own Ready worse and breaks NUMA management; fix the host's contention.
- "The affinity list moves with the VM" → the list is a set of processor numbers; a host with another processor count may not honor it.

## Metadata
```yaml
id: vsphere/technology/cpu/configuration/cpu-affinity
retriever_guide: what-to-set
scope: vsphere
technology:
- cpu
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
internal_derive: []
related:
- vsphere/technology/cpu/configuration/latency-sensitivity
- vsphere/object-types/vm/configuration/resource-settings-guidance
source:
  document: Performance Best Practices for VMware vSphere 9.1 (revision 20260624); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: 'Performance Best Practices: ESX CPU Considerations > Hyper-Threading (p. 28). vSphere 9.1, vSphere Resource Management > Using CPU Affinity with vSphere, Assign a Virtual Machine to a Specific Processor, Potential Issues with CPU Affinity (pp. 1830-1831); Configure Processor Scheduling Affinity (p. 962)'
corrections: []
review_notes:
- 'To check: Section ''Effects'', last bullet: Ready while other cores are free follows from the definition of Ready and the restriction; the documentation gives no metric for affinity. A lab test on a 9.1 host (affinity to two processors of a busy host, Ready of the VM) would confirm it.'
status: draft
```
