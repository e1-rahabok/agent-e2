# Guest OS configuration review

## Separation from the VM
- The Guest OS and the VM have their own requirements, and in large organizations two teams own them. The VM review (virtual motherboard and VMware Tools): [`vsphere/object-types/vm/configuration/vm-configuration-review`](../../vsphere/object-types/vm/configuration/vm-configuration-review.md).

## Checks
- **Type**
  - The Guest OS type set at VM creation can differ from what runs now, after an upgrade or a reinstall.
  - Compare the Guest OS property from vCenter (configured) with the one reported by VMware Tools (running). Update vCenter when they differ.
- **Version**
  - Outdated Windows or Linux versions.
  - Too many Linux distributions; within one version, too many builds and patch levels.
  - Too many Windows versions, and too many editions within each.
- **Drivers**
  - PVSCSI used where it fits.
  - VMXNET3, PVRDMA or SR-IOV used where each fits.
- **Agents**
  - Backup, security and monitoring agents add up. Know their total footprint: it is overhead on every VM.
  - Monitoring and log agents (Telegraf, the log agent) only on the VMs meant to have them, current, and collecting.
- **Windows drive letters**
  - Each letter keeps one purpose: C: for the OS only.
  - Temp drive and data drives used the same way on every server. The number of data drives varies, so assign them from Z: backwards.
- **Virtualization-based security (Windows)**
  - Read it on both sides: the state in Windows and the setting of the VM in vSphere. The two must agree.
  - It can cost performance, more on an older host CPU. The checks and the order to turn it off: [`vsphere/object-types/vm/vm-slow`](../../vsphere/object-types/vm/vm-slow.md), step Virtualization-based security.
  - VBS is a setting, and no counter of the VM or of Windows names VBS as the cause of slowness.
  - Broadcom states that the VBS options that stay in Windows can cause performance issues after VBS is turned off in vSphere.
  - Windows that shows Enabled but not running, with the VM setting on: VBS does not run, so its cost is not the cause, and Windows does not have the protection that its policy asks for.
  - Windows that shows Running, with the VM setting on, is a normal, supported security setup with a possible cost. Prove the cost before anyone gives up the protection.
  - Credential Guard and memory integrity need VBS.
  - Windows runs a small hypervisor inside the VM and isolates a part of the memory. ESXi stays the hypervisor of the VM. Broadcom calls this nested virtualization and states that it can impact performance.
  - To read the VM setting for many VMs, show the VBS column in the list of virtual machines in the vSphere Client.
  - Host CPU for VBS: on Intel, Broadcom recommends Skylake-EP or later for the best performance, and Sandy Bridge can be slow. On AMD, Broadcom asks for Zen 2 (Rome) or later, and an older CPU can be slow.
- **Applications**
  - Know what runs inside. A VM or host name saying webserver does not prove a web server runs.
  - Discover key processes and their connections (Telegraf, service discovery). Shared, overcommitted resources are easier to run when the workload is known; monitoring and troubleshooting need it; some ISVs require it for licensing.
  - A JVM heap or database memory limit must match the Guest OS memory. A limit larger than the memory the Guest OS can give it makes the Guest OS page once the application fills it. Guest OS memory beyond the limit, the OS and the other processes is never used by the application: wasted, unless another application runs.
- **Settings**
  - Too many setting options in the corporate standard.
  - Screen saver off: irrelevant on a server OS.

## Misconceptions
- "The Guest OS type in vCenter says Windows Server 2016, so that is what runs" → it is the value set at creation. Compare with the type VMware Tools reports.
- "The VM is named web01, so it runs a web server" → discover the processes and connections.
- "Give the JVM more heap than the Guest OS has free, for headroom" → once the heap fills past the memory the Guest OS can back, the Guest OS pages it out, and the application waits on disk.
- "One more agent costs little" → agents add up on every VM; count their total footprint.

## Metadata
```yaml
id: guest-os/system/guest-os-configuration-review
retriever_guide: what-to-set
scope: guest-os
technology:
- system
- storage
- network
pillar:
- performance
- security
- capacity
product:
- windows
- linux
layer:
- guest-os
internal_derive:
- sp5-framework/concepts/configuration-management
related:
- guest-os/system/troubleshooting/ms-windows-slow
- vsphere/object-types/vm/configuration/vm-configuration-review
- guest-os/system/guest-os-sizing
- vsphere/architecture/vm-vs-guest-os
source:
  document: Knowledge base
  path: 'Configuration Management > Review List > Consumer Objects > Guest OS'
corrections: []
review_notes: []
status: draft
```
