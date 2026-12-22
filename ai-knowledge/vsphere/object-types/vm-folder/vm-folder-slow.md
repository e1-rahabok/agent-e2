# VM folder is slow

## Symptom
- The VMs of one vSphere VM folder are slow in the same window, and the application team names the folder: the web servers of one application, one tier, one department.
- A folder is a group of VMs and nothing else. It has no resource control (no shares, reservation or limit), no counter and no performance score ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes). It cannot slow a VM by itself.
- A folder groups VMs by the way the organisation works: a business unit, a department, an application, a tier ([`vcf-operations/dashboards/business-applications`](../../../vcf-operations/dashboards/business-applications.md), section vSphere folder structure). So the VMs of one folder usually run the same application on the same Guest OS image. When all of them have a problem, the common factor is the application or the Guest OS before it is a vSphere object.
- A folder spreads across hosts, clusters, datastores and port groups, so a shared host or datastore among its slow VMs is a second grouping that the folder does not explain.
- One VM of the folder slow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md).
- The members are the input of the flow: the VMs in the folder and in its subfolders, and whether they are the VMs the application team means. A folder name and its VM list can differ: a VM moved by hand sits in another folder, and a new VM may not have been filed yet. Read the same list the application team reads.

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. VM Performance (%) of each member]
    S2[2. Sub-metric of each member that is not green]
  end
  S1 & S2 --> S3[3. Active alerts]
  S3 --> S4[4. Shared object below the Guest OS]
  S4 --> S5[5. Shared factor inside the VMs]
  S5 -.-> H1[Windows flow]
  S5 -.-> H2[Linux flow]
  S5 --> S6[6. Tasks and events of known impact]
  S6 --> S7[7. Catch-all events and tasks]
  S7 --> S8[8. Log]
  S8 --> S9[9. Known bug]
  S9 --> END[Stop: the cause is outside the folder, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks, in order
Steps 1 to 2 are independent: read them in any order, then read every result before step 3. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. VM Performance (%) of each member (VirtualMachine). Read VM Performance (%). Read it for each VM of the folder in the slow window. The folder has no score; its breadth is the count of its VMs that are not green, in the same window ([`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md)). One VM, or a few VMs with different sub-metrics: the folder is not the cause, read the slow VM in [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). → step 3.
2. Sub-metric of each member that is not green (VirtualMachine). Read VM Performance (%). For each VM that is not green, the sub-metric that pulls it down. All or most of the VMs not green with the same sub-metric points to a shared cause. VMs with every score green and users still slow: the wait is inside the Guest OS. → step 3.
3. Active alerts (Folder, VirtualMachine). The vCenter alarms and the VCF Operations alerts on the VMs of the folder in the window. A folder has no alert of its own. The platform has already drawn a conclusion; read it before the settings. → step 4.
4. Shared object below the Guest OS (VirtualMachine, HostSystem, Datastore, DistributedVirtualPortgroup, ResourcePool). For the slow VMs, the host, the datastore, the port group and the resource pool of each, side by side. One of them shared by all the slow VMs, while VMs of the folder outside it are fine: stop, that object is the cause and the folder only happens to hold its VMs. Read the flow of that object: [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md), [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md) or [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md). → step 5.
5. Shared factor inside the VMs (Guest OS). What the slow VMs have in common that the other VMs of the vCenter do not: the same operating system and patch level, the same application and release, the same agents (antivirus, backup, monitoring), the same schedule (batch, backup, scan), the same surge of users, or the same dependency outside vSphere such as a database, a directory or a load balancer. The folder is where the shared factor is found: ask the application team what changed or peaked in the window. Then open the Guest OS flow for one slow VM, with the window: Windows → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../guest-os/system/troubleshooting/ms-windows-slow.md), Linux → [`guest-os/system/troubleshooting/linux-os-slow`](../../../guest-os/system/troubleshooting/linux-os-slow.md). A fix found there is applied to every VM of the folder. → step 6.
6. Tasks and events of known impact (Folder, VirtualMachine). A folder has tasks and no events: creating, moving into and out of, renaming and deleting a folder leave a task. The events are those of its VMs: reconfigured, upgraded (VMware Tools, hardware version), migrated or restored from a snapshot. A change that touched all the VMs at once is the cause to check first. → step 7.
7. Catch-all events and tasks (Folder). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a folder reorganization, a bulk operation on the VMs. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 8.
8. Log (Folder). Search the vCenter Server log for the tasks on the folder and the log of the slow VMs (vmware.log) in the window. A folder has no log of its own; its tasks are vCenter operations. The chance of a hit is low because slowness rarely leaves a log line. → step 9.
9. Known bug (Folder). Search Broadcom knowledge base articles for known bugs of the vCenter and ESXi builds, with the symptom words. A known bug rarely depends on a folder, so a hit is unlikely. Nothing found in any step → the cause is outside vSphere: the application or a dependency. Say so.

## Order rationale
- The folder has no counters, so the problem steps read each member: the score, then the sub-metric of each member that is not green. The member list is the symptom's input.
- Alerts first among the causes, then what the slow VMs share below the Guest OS, then inside it. The folder is where the shared factor is found.
- Tasks come with the events, because a folder has tasks and no events.
- Catch-all events, the log and the knowledge base come last, the same for every object. The knowledge base search is unlikely to hit for a folder, and the step says so.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| One VM not green, the others green | That VM | The VM flow. |
| All slow VMs on one host or datastore, folder VMs elsewhere fine | The host or the datastore | The flow of that object. |
| All VMs of the folder wait inside Windows or Linux, VM scores green | The application or the Guest OS they share | The Guest OS flow; the application team. |
| All VMs slow after a patch, a release or an agent change | The change | Roll back or fix once, then apply to every VM of the folder. |
| All VMs slow at the same hour every day | A shared schedule (batch, backup, scan) or a daily peak of users | Move the schedule or size the group. |
| All VMs not green with different sub-metrics, no shared object | Several causes at once, or a parent not listed in step 4 | Read each VM in the VM flow. |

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
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
  then: {done: 3}
- step: 2
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the sub-metric rows of VM Performance (%)}
  then: {done: 3}
- step: 3
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the VMs of the folder in the window
  object: Folder
  then: {otherwise: 4}
- step: 4
  phase: cause
  kind: setting
  object: VirtualMachine
  path: runtime.host, datastore, network and resourcePool of each slow VM
  compare: the VMs of the folder that are fine
  then: {otherwise: 5}
- step: 5
  phase: cause
  kind: handoff
  flow: guest-os/system/troubleshooting/ms-windows-slow
  relationship: folder-gos
  handoffs:
  - {flow: guest-os/system/troubleshooting/linux-os-slow, relationship: folder-gos}
  then: {otherwise: 6}
- step: 6
  phase: cause
  kind: event
  object: VirtualMachine
  window: the slow window
  search: tasks on the folder (move in or out, rename, delete); VM reconfigured, upgraded, migrated or restored from a snapshot
  then: {otherwise: 7}
- step: 7
  phase: closing
  kind: event
  object: VirtualMachine
  window: the slow window
  search: a change after a vCenter or ESXi update, a folder reorganization, a bulk operation on the VMs
  then: {otherwise: 8}
- step: 8
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the folder tasks and vmware.log of the slow VMs
  object: Folder
  keywords: folder name, tasks on the folder, in the window
  unlikely: true
  then: {otherwise: 9}
- step: 9
  phase: closing
  kind: known-bug
  terms: vCenter and ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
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
- 'To check: the log file names of the closing log step (vmware.log, vmkernel, hostd, vobd, vpxd and the HA agent log) and the log sources of each object, against Broadcom TechDocs, section vSphere log files. No Agent E2 file names them yet; they are the usual files and have not been verified from a vendor page.'
status: draft
```
