# VMware Tools and the paravirtual devices

## CPU cost of emulated devices
- A guest reaches its disk and network through virtual devices. An emulated device (E1000, E1000e, Vlance, LSI Logic) copies what a physical card does, step by step, and ESX runs that copy on the host CPU. A paravirtual device (VMXNET3, PVSCSI) is built for a VM and does the same work with fewer steps.
- Performance Best Practices for vSphere 9.1:
  - PVSCSI gives a significant reduction in CPU utilization, and potentially higher throughput, against the default LSI Logic adapters: the best choice for very I/O-intensive guest applications (p. 60);
  - the VMXNET family passes traffic with minimal overhead and gives better performance in most cases than the emulated adapters; VMXNET3 is the one to use where the guest supports it (pp. 61-62).
- The cost shows when the load is high: more CPU for each I/O request leaves less for the application, and the kernel work for the I/O interrupts the vCPUs. That is the Overlap part of Contention ([`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../../../technology/cpu/metrics/virtual-motherboard/overlap.md)).

## Contents of VMware Tools
- The guest drivers for the paravirtual devices. A Windows guest has no VMXNET3 driver of its own (Performance Best Practices, p. 62), so Tools is installed first and the VMXNET3 adapter added after it; Tools also replaces the driver for the BusLogic SCSI adapter with VMware's, which has optimizations the Windows driver lacks (p. 55).
- The balloon driver. On Windows, ballooning does not work without Tools (p. 55). On Linux the driver is the kernel module `vmw_balloon`, outside Tools (Broadcom KB 313773): [`vsphere/technology/memory/concepts/ballooning`](../../../technology/memory/concepts/ballooning.md).
- Guest OS counters in VCF Operations: older Tools versions do not report some of them ([`vsphere/object-types/vm/configuration/vm-configuration-review`](vm-configuration-review.md), section VMware Tools).
- Install the latest version, and update it after each ESX upgrade (p. 55).

## Reading the VM
- Tools status in the VM summary: not installed, not running, or out of date.
- Adapter type of each virtual NIC and of each SCSI controller in the VM's hardware: VMXNET3 and VMware Paravirtual are the paravirtual ones. A VM with Tools running and an E1000e adapter still pays the emulation cost until the adapter changes.
- A VM that Tools cannot help: a guest OS with no Tools or no paravirtual driver, and an appliance whose vendor refuses software it has not certified. PVSCSI supports a boot drive in only some guest operating systems (Broadcom KB 1010398, named in Performance Best Practices, p. 60).
- An emulated adapter costs more CPU for each request, and the cost shows when the load is high.

## Misconceptions
- "Tools only adds a nicer console and a clean shutdown" → it brings the drivers of the paravirtual devices, which cut CPU per I/O under high load.
- "Tools is running, so the VM uses the paravirtual devices" → the adapter type is a separate setting of the VM; Tools only provides the driver.
- "E1000e is as good as VMXNET3" → Performance Best Practices names E1000e only for guests that cannot run VMXNET3.

## Metadata
```yaml
id: vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices
retriever_guide: what-to-set
scope: vsphere
technology:
- cpu
- storage
- network
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
internal_derive: []
related:
- vsphere/object-types/vm/configuration/vm-configuration-review
- vsphere/technology/cpu/metrics/virtual-motherboard/overlap
- vsphere/technology/network/concepts/passthrough-and-offload
- vsphere/technology/memory/concepts/ballooning
source:
  document: Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'Guest Operating Systems > Guest Operating System General Considerations (p. 55); Guest Operating System Storage Considerations (p. 60); Guest Operating System Networking Considerations, Selecting Virtual Network Adapters (pp. 61-62)'
corrections: []
review_notes:
- 'To check: the Performance Best Practices statement that Windows has no VMXNET3 driver of its own (p. 62) against Broadcom KB 82290 (VMware Tools drivers published to Windows Update, vmxnet3 and pvscsi) and the Broadcom blog Windows 11 inbox VMware drivers (core.vmware.com). Both were read only as search summaries; the pages did not load. If they hold, a recent Windows can run the paravirtual drivers without Tools, and the section ''Reading the VM'' reads the adapter type first.'
- 'To check: the link between a missing or old Tools and a higher Overlap: the documents give CPU per I/O for emulated against paravirtual devices, and the knowledge base gives kernel I/O work as the cause of Overlap. No document states the chain for one VM. A lab test (the same I/O load on E1000e and on VMXNET3, Overlap of the VM) would confirm it.'
status: draft
```
