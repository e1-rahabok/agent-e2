# VM folder is slow

## Symptom
- The VMs of one vSphere VM folder are slow in the same window, and the application team names the folder: the web servers of one application, one tier, one department.
- A folder is a group of VMs and nothing else. It has no resource control (no shares, reservation or limit), no counter and no performance score ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes). It cannot slow a VM by itself; the folder is the question, and its VMs hold the answer.
- A folder groups VMs by the way the organisation works: a business unit, a department, an application, a tier ([`vcf-operations/dashboards/business-applications`](../../../vcf-operations/dashboards/business-applications.md), section vSphere folder structure). So the VMs of one folder usually run the same application on the same Guest OS image. When all of them have a problem, the common factor is the application or the Guest OS before it is a vSphere object.
- A folder spreads across hosts, clusters, datastores and port groups, so a shared host or datastore among its slow VMs is a second grouping that the folder does not explain.
- One VM of the folder slow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md).

## Flow
```mermaid
flowchart TD
  S1[1. Members of the folder] --> S2[2. Breadth: the VMs of the folder in the same window]
  S2 -->|one VM, or a few that share nothing| E2[Stop: the folder is not the cause]
  S2 -->|every score green, users still slow| S4
  S2 -->|all or most VMs| S3[3. What the slow VMs share below the Guest OS]
  S3 -->|one host, pool, datastore or port group| E3[Stop: the shared object is the cause]
  S3 --> S4[4. What the slow VMs share in the Guest OS]
  S4 -.-> G4a[Windows is slow]
  S4 -.-> G4b[Linux is slow]
  S4 --> S5[5. Events of the window]
  S5 --> E5[Cause and action]
  click G4a "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click G4b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks, in order
1. Members of the folder (Folder, VirtualMachine). The VMs in the folder and in its subfolders, and whether they are the VMs the application team means. A folder name and its VM list can differ: a VM moved by hand sits in another folder, and a new VM may not have been filed yet. Read the same list the application team reads. → step 2.
2. Breadth (VirtualMachine). VM Performance (%) of each VM of the folder in the slow window, and for each VM that is not green, the sub-metric that pulls it down ([`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md)). The folder has no score; its breadth is the count of its VMs that are not green, in the same window. One VM, or a few VMs with different sub-metrics → stop: the folder is not the cause; read the slow VM in [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). All or most of the VMs not green → step 3. VMs with every score green and users still slow → the wait is inside the Guest OS → step 4.
3. Shared object below the Guest OS (VirtualMachine, HostSystem, Datastore, DistributedVirtualPortgroup, ResourcePool). For the slow VMs, the host, the datastore, the port group and the resource pool of each, side by side. One of them shared by all the slow VMs, while VMs of the folder outside it are fine → stop: that object is the cause and the folder only happens to hold its VMs; read [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md), [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md) or [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md). Nothing shared, or the slow VMs sit on every host and datastore of the folder → step 4.
4. Shared factor inside the VMs (Guest OS). What the slow VMs have in common that the other VMs of the vCenter do not: the same operating system and patch level, the same application and release, the same agents (antivirus, backup, monitoring), the same schedule (batch, backup, scan), the same surge of users, or the same dependency outside vSphere such as a database, a directory or a load balancer. The folder is where the shared factor is found: ask the application team what changed or peaked in the window. Then open the Guest OS flow for one slow VM, with the window → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../guest-os/system/troubleshooting/ms-windows-slow.md) for Windows, or → [`guest-os/system/troubleshooting/linux-os-slow`](../../../guest-os/system/troubleshooting/linux-os-slow.md) for Linux. A fix found there is applied to every VM of the folder. → step 5.
5. Events (Folder, VirtualMachine). The vCenter events of the window for the VMs of the folder: VMs moved into or out of the folder, reconfigured, upgraded (VMware Tools, hardware version), migrated or restored from a snapshot. A change that touched all the VMs at once is the cause to check first. The folder has no log of its own, and a known bug rarely depends on a folder, so the step has no log search.

## Order rationale
- Members first: a wrong list gives a wrong breadth.
- Breadth before any cause: one slow VM is not a folder problem, and the folder has no score to say so.
- The shared object below before the Guest OS: one look at the host, datastore, port group and pool of each VM rules out a parent that the folder only mirrors, and sends the question to that parent's flow.
- The Guest OS and the application after that: a folder groups VMs that run the same workload, so what is left in common is the workload.
- Events last: they add what the counters do not show, and a change of the whole group explains the whole group.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| One VM not green, the others green | That VM | The VM flow. |
| All slow VMs on one host or datastore, folder VMs elsewhere fine | The host or the datastore | The flow of that object. |
| All VMs of the folder wait inside Windows or Linux, VM scores green | The application or the Guest OS they share | The Guest OS flow; the application team. |
| All VMs slow after a patch, a release or an agent change | The change | Roll back or fix once, then apply to every VM of the folder. |
| All VMs slow at the same hour every day | A shared schedule (batch, backup, scan) or a daily peak of users | Move the schedule or size the group. |
| All VMs not green with different sub-metrics, no shared object | Several causes at once, or a parent not listed in step 3 | Read each VM in the VM flow. |

## Misconceptions
- "The folder has no counter and no control, so there is nothing to troubleshoot" → the folder is a group: the counters of its VMs and what they share are the checks.
- "The VMs of the folder are slow, so the folder is the cause" → a folder holds no setting that changes performance; what the VMs share is the cause.
- "A folder works like a resource pool" → a resource pool divides CPU and memory; a folder only groups objects and carries permissions ([`vsphere/object-types/resource-pool/resource-pool-design`](../resource-pool/resource-pool-design.md)).
- "VMs of one folder run on the same hosts" → a folder is a view of the inventory; its VMs can sit on any host, cluster or datastore.

## Metadata
```yaml
id: vsphere/object-types/vm-folder/vm-folder-slow
retriever_guide: troubleshooting
up_front: 'The folder has no counter and no control, so there is nothing to troubleshoot'
scope: vsphere
technology:
- cpu
- memory
- storage
- network
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- Folder
- VirtualMachine
steps:
- step: 1
  kind: setting
  object: Folder
  path: Folder contents, Virtual Machines, including subfolders
  compare: the VMs the application team means
  then: {otherwise: 2}
- step: 2
  kind: metric
  metric: VM Performance (%)
  test: {compare: 'VM Performance (%) of each VM of the folder in the slow window'}
  then: {all or most VMs: 3, every score green: 4}
- step: 3
  kind: setting
  object: VirtualMachine
  path: Summary of each slow VM, host, datastore, network and resource pool
  compare: the slow VMs against each other
  then: {nothing shared: 4}
- step: 4
  kind: handoff
  flow: guest-os/system/troubleshooting/ms-windows-slow
  relationship: folder-gos
  handoffs:
  - flow: guest-os/system/troubleshooting/linux-os-slow
    relationship: folder-gos
  then: {otherwise: 5}
- step: 5
  kind: event
  object: Folder
  window: the slow window
  search: VMs moved into or out of the folder, reconfigured, upgraded or restored
  then: {nothing found: end}
internal_derive:
- sp5-framework/performance/performance-level-1
- vcf-operations/dashboards/business-applications
- vsphere/object-types/vm/vm-performance
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/datastore/datastore-slow
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/object-types/resource-pool/resource-pool-design
- guest-os/system/troubleshooting/ms-windows-slow
- guest-os/system/troubleshooting/linux-os-slow
related:
- sp5-framework/performance/performance-management
- vsphere/architecture/vm-vs-guest-os
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: the statements that a folder has no resource control and carries only permissions and a grouping rest on the vSphere documentation for folders, https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-vcenter-esxi-management/GUID-031BDB12-D3B2-4E2D-80E6-604F304B4D0C.html (now redirected to Broadcom TechDocs), read as a search summary only, and on the contrast of a resource pool with a folder in resource-pool-design. Check the folder page of the vSphere 9.1 documentation.'
- 'To check: step 4 lists the factors the slow VMs of a folder share (patch level, application release, agents, schedule, user surge, outside dependency). The list comes from the author, 2026-12-21, in the workspace record spec/author-input/2026-12-21-vm-folder-slow.md (a folder groups the VMs of one application, so a common problem points to the Guest OS); the individual factors have no vendor page.'
status: draft
```
