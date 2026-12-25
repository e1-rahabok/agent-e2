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
  subgraph Entry["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Problem["2. Problem"]
    S21["2.1 VM Performance (%) of each member"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Shared object below the Guest OS"]
    S32["3.2 Tasks and events of known impact"]
  end
  subgraph Closing["4. Closing"]
    S41["4.1 Catch-all events and tasks"]
    S42["4.2 Log"]
    S43["4.3 Known bug"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S41 ~~~ S42 ~~~ S43
  S21 -->|several not green| S211["2.1.1 Sub-metric of each member that is not green"]
  S31 -->|no shared object| S311["3.1.1 Shared factor inside the VMs"]
  S311 -->|Windows VM| TA["Windows is slow"]
  S311 -->|Linux VM| TB["Linux is slow"]
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`.

### 1. Alerts

1.1 Active alerts (Folder, VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the VMs of the folder. A folder has no alert of its own.
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.

### 2. Problem
Do this phase in every case.

2.1 VM Performance (%) of each member (VirtualMachine).
   - Read VM Performance (%) of each VM of the folder in the slow period. See [`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md).
   - Count the VMs of the folder that are not green in the same period. This count is the breadth of the folder, because a folder has no score.
   - If only one VM is not green, the folder is not the cause. Open the flow of that VM: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md).
   - If several VMs are not green, → step 2.1.1.
   - If every score is green and the users still have slow VMs, the wait is inside the Guest OS.

2.1.1 Sub-metric of each member that is not green (VirtualMachine).
   - Do this step only when VM Performance (%) of each member shows several VMs that are not green.
   - For each VM that is not green, find the sub-metric that makes its VM Performance (%) low.
   - If a few VMs are not green and their low sub-metrics are different, the folder is not the cause. Open the flow [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md) for each slow VM.
   - If all or most of the VMs are not green because of the same sub-metric, look for a shared cause.

### 3. Cause
Do this phase in every case. Read the results of phase 2 first.

3.1 Shared object below the Guest OS (VirtualMachine, HostSystem, Datastore, DistributedVirtualPortgroup, ResourcePool).
   - Write down the host, the datastore, the port group and the resource pool of each slow VM, side by side.
   - If all the slow VMs share one of these objects, and the VMs of the folder that do not use the object are fine, that object is the cause. The folder only contains the VMs. Open the flow of that object: [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md), [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md) or [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - In all other cases, → step 3.1.1.

3.1.1 Shared factor inside the VMs (Guest OS).
   - Do this step only when Shared object below the Guest OS finds no shared object that explains the slow VMs.
   - Find what the slow VMs have in common that the other VMs of the vCenter do not have. Examine each of these:
     - The same operating system and patch level.
     - The same application and release.
     - The same agents: antivirus, backup or monitoring.
     - The same schedule: batch, backup or scan.
     - The same surge of users.
     - The same dependency outside vSphere, such as a database, a directory or a load balancer.
   - The folder is where you find the factor that the slow VMs share. Ask the application team what changed or had a peak in the slow period.
   - Open the Guest OS flow for one slow VM and use the slow period. For Windows, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../guest-os/system/troubleshooting/ms-windows-slow.md). For Linux, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - If that flow finds a fix, apply the fix to every VM of the folder.

3.2 Tasks and events of known impact (Folder, VirtualMachine).
   - Search the tasks of the folder. A task exists when a folder is created, renamed or deleted, and when something moves into or out of the folder. A folder has no event type of its own, because the event model has no folder field. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).
   - Search the events of the VMs of the folder: a VM that was reconfigured, upgraded (VMware Tools, hardware version), migrated or restored from a snapshot.
   - If a change was made to all the VMs at the same time, examine that change first.

### 4. Closing
Do this phase in every case.

4.1 Catch-all events and tasks (Folder).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a reorganization of the folders, a bulk operation on the VMs.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.

4.2 Log (Folder).
   - A folder has no log of its own, and its tasks are vCenter operations. Search the vCenter Server log for the tasks on the folder in the slow period.
   - Search the log of each slow VM (vmware.log) in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.

4.3 Known bug (Folder).
   - Search the Broadcom knowledge base for known bugs of the vCenter and ESXi builds. Add the words of the complaint.
   - A known bug rarely depends on a folder, so a result is not likely.
   - If no step found a cause, say that the cause is outside vSphere: the application or a dependency.

## Order rationale
- The active alerts come first: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
- The folder has no counters, so the problem steps read each member: the score, then the sub-metric of each member that is not green. The member list is the symptom's input.
- After the problem steps, what the slow VMs share below the Guest OS, then what they share inside it. The folder is where the shared factor is found.
- Tasks come with the events, because a folder has tasks and no event type of its own.
- Catch-all events, the log and the knowledge base come last, the same for every object. The knowledge base search is unlikely to hit for a folder, and the step says so.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| One VM not green, the others green | That VM | The VM flow. |
| All slow VMs on one host or datastore, folder VMs elsewhere fine | The host or the datastore | The flow of that object. |
| All VMs of the folder wait inside Windows or Linux, VM scores green | The application or the Guest OS they share | The Guest OS flow; the application team. |
| All VMs slow after a patch, a release or an agent change | The change | Roll back or fix once, then apply to every VM of the folder. |
| All VMs slow at the same hour every day | A shared schedule (batch, backup, scan) or a daily peak of users | Move the schedule or size the group. |
| All VMs not green with different sub-metrics, no shared object | Several causes at once, or a parent not listed in step 3.1 | Read each VM in the VM flow. |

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
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the VMs of the folder in the window
  object: Folder
- step: '2.1'
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
  then: {several not green: '2.1.1'}
- step: '2.1.1'
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the sub-metric rows of VM Performance (%)}
- step: '3.1'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: runtime.host, datastore, network and resourcePool of each slow VM
  compare: the VMs of the folder that are fine
  then: {no shared object: '3.1.1'}
- step: '3.1.1'
  phase: cause
  kind: handoff
  flow: guest-os/system/troubleshooting/ms-windows-slow
  relationship: folder-gos
  handoffs:
  - {flow: guest-os/system/troubleshooting/linux-os-slow, relationship: folder-gos}
- step: '3.2'
  phase: cause
  kind: event
  object: VirtualMachine
  window: the slow window
  search: tasks on the folder (move in or out, rename, delete); VM reconfigured, upgraded, migrated or restored from a snapshot
- step: '4.1'
  phase: closing
  kind: event
  object: Folder
  window: the slow window
  search: a change after a vCenter or ESXi update, a folder reorganization, a bulk operation on the VMs
- step: '4.2'
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the folder tasks and vmware.log of the slow VMs
  object: Folder
  keywords: folder name, tasks on the folder, in the window
  unlikely: true
- step: '4.3'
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
- vsphere/architecture/log-files
- vsphere/architecture/tasks-and-events
- sp5-framework/performance/performance-management
- vsphere/architecture/vm-vs-guest-os
- vsphere/object-types/vm-folder/vm-folder-performance-health-check
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: the statements that a folder has no resource control and carries only permissions and a grouping rest on the vSphere documentation for folders, https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-vcenter-esxi-management/GUID-031BDB12-D3B2-4E2D-80E6-604F304B4D0C.html (now redirected to Broadcom TechDocs), read as a search summary only, and on the contrast of a resource pool with a folder in resource-pool-design. Check the folder page of the vSphere 9.1 documentation.'
- 'To check: step 3.1.1 lists the factors the slow VMs of a folder share (patch level, application release, agents, schedule, user surge, outside dependency). The list comes from the author, 2026-12-21, in the workspace record spec/author-input/2026-12-21-vm-folder-slow.md (a folder groups the VMs of one application, so a common problem points to the Guest OS); the individual factors have no vendor page.'
status: draft
```
