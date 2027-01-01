# VM folder is slow

## Symptom
- The VMs of one vSphere VM folder are slow in the same window, and the application team names the folder: the web servers of one application, one tier, one department.
- A folder groups VMs and carries permissions, and nothing else. It has no resource control (no shares, reservation or limit), no counter and no performance score ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes). It cannot slow a VM by itself.
- A folder groups VMs by the way the organisation works: a business unit, a department, an application, a tier ([`vcf-operations/dashboards/business-applications`](../../../vcf-operations/dashboards/business-applications.md), section vSphere folder structure). So the VMs of one folder usually run the same application on the same Guest OS image. When all of them have a problem, the common factor is the application or the Guest OS before it is a vSphere object.
- A folder spreads across hosts, clusters, datastores and port groups, so a shared host or datastore among its slow VMs is a second grouping that the folder does not explain.
- One VM of the folder slow → [`vsphere/object-types/vm/vm-slow`](../vm/vm-slow.md).
- Started also from step 1.1.1 of [`guest-os/system/troubleshooting/ms-windows-slow`](../../../guest-os/system/troubleshooting/ms-windows-slow.md), of [`guest-os/system/troubleshooting/linux-os-slow`](../../../guest-os/system/troubleshooting/linux-os-slow.md), or from step 2.1 of [`guest-os/cpu/guest-os-cpu-queue-high`](../../../guest-os/cpu/guest-os-cpu-queue-high.md) or of [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md), when other servers of the folder have the same Guest OS counter. Those flows read one server. This flow reads all of them.
- The members are the input of the flow: the VMs in the folder and in its subfolders, and whether they are the VMs the application team means. A folder name and its VM list can differ: a VM moved by hand sits in another folder, and a new VM may not have been filed yet. Read the same list the application team reads.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Score["2. Performance (%)"]
    S21["2.1 VM Performance (%) of each member"]
  end
  subgraph Scope["3. Scope"]
    S31["3.1 Shared object below the Guest OS"]
  end
  subgraph Events["4. Events, logs and known bugs"]
    S41["4.1 Tasks and events of known impact"]
    S42["4.2 Catch-all events and tasks"]
    S43["4.3 Log"]
    S44["4.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S21 -->|several not green| S211["2.1.1 Sub-metric of each member that is not green"]
  S31 -->|no shared object| S311["3.1.1 Shared factor inside the VMs"]
  S311 -->|Windows VM| TA(["Next object: Windows is slow"])
  S311 -->|Linux VM| TB(["Next object: Linux is slow"])
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
  class TA,TB detail
```

## Checks
Steps of one section, such as 4.1 and 4.2, are independent: do them together. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Alerts

1.1 Active alerts (Folder, VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the VMs of the folder. A folder has no alert of its own.
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the VMs.

### 2. Performance (%)
Do this phase in every case.

2.1 VM Performance (%) of each member (VirtualMachine).
   - Read VM Performance (%) of each VM of the folder in the slow period. See [`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md).
   - Read Guest OS Performance (%) of each VM in the same period: the rows Guest CPU Run Queue per vCPU, Guest Disk Queue, Guest Free Memory and Guest Page-Out Rate. See [`guest-os/system/guest-os-performance`](../../../guest-os/system/guest-os-performance.md). The score sits on the VM, and the counters belong to the Guest OS.
   - Guest OS Performance (%) holds no page-in. Read the page-in of each guest apart, as in step 1.1 of [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md), when a Guest OS memory flow sent you here.
   - Count the VMs of the folder that are not green in the same period, in either score. This count is the breadth of the folder, because a folder has no score.
   - If only one VM is not green, the folder is not the cause. Open the flow of that VM: [`vsphere/object-types/vm/vm-slow`](../vm/vm-slow.md).
   - If several VMs are not green, → step 2.1.1.
   - If every score is green and the users still have slow VMs, the wait is inside the Guest OS. The probable cause is the application or the Guest OS that the VMs share. Ask the application team, and open the Guest OS flow of step 3.1.1.

2.1.1 Sub-metric of each member that is not green (VirtualMachine).
   - Do this step only when VM Performance (%) of each member shows several VMs that are not green.
   - For each VM that is not green, read the band of each sub-metric of VM Performance (%). Each sub-metric that is not green makes the score low.
   - If a few VMs are not green and their low sub-metrics are different, the folder is not the cause. Open the flow [`vsphere/object-types/vm/vm-slow`](../vm/vm-slow.md) for each slow VM.
   - If all or most of the VMs are not green because of the same sub-metric, the VMs share a cause. The sub-metric shows where it is.
   - If the shared sub-metric is CPU Run, the VMs share a load, such as the same surge of users: read the list of shared factors in step 3.1.1. If it is CPU Ready, Co-stop or Overlap, they share a host, a pool or a limit: compare these objects in step 3.1.
   - If the shared sub-metric is a row of Guest OS Performance (%), or the page-in of the guests, the VMs share an application, a Guest OS image or a load. Read the list of shared factors in step 3.1.1.
   - If the shared sub-metric is Memory Ballooned or Memory Zip Swap, it shows memory that was taken and is no wait by itself. Open the flow [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md) for one of the VMs, and apply the result to the others.

### 3. Scope
Do this phase in every case. Read the results of section 2 first.

3.1 Shared object below the Guest OS (VirtualMachine, HostSystem, Datastore, DistributedVirtualPortgroup, ResourcePool).
   - Read the host, the datastore, the port group and the resource pool of each slow VM. List them side by side.
   - If all the slow VMs share one of these objects, and the VMs of the folder that do not use the object are fine, that object is the cause. The folder only contains the VMs. Open the flow of that object: [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md), [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md) or [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - In all other cases, → step 3.1.1.

3.1.1 Shared factor inside the VMs (Guest OS).
   - Do this step only when Shared object below the Guest OS finds no shared object that explains the slow VMs.
   - Compare the slow VMs with the other VMs of the vCenter on each line below. What the slow VMs have in common, and the other VMs do not have, is a possible cause:
     - The same VM settings from one template, such as a memory limit, a CPU limit, Scheduling Affinity, which ties every copy to the same processors, or Latency Sensitivity.
     - The same operating system and patch level.
     - The same application and release.
     - The same agents: antivirus, backup or monitoring.
     - The same schedule: batch, backup or scan.
     - The same surge of users.
     - The same dependency outside vSphere, such as a database, a directory or a load balancer.
   - Ask the application team what changed or had a peak in the slow period.
   - If a Guest OS flow opened this flow, do not open it again for the same counter: it has read one server, and this flow has now read all of them. Use its result for the other servers.
   - Otherwise open the Guest OS flow for one slow VM and use the slow period. For Windows, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../guest-os/system/troubleshooting/ms-windows-slow.md). For Linux, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - If that flow finds a fix, advise the owner of the VMs to apply the fix to every VM of the folder.
   - If the VMs became slow after a patch, a release or an agent change, advise the application team to roll the change back or to fix it once, and then to apply that to every VM of the folder.
   - If the VMs are slow at the same hour every day, the probable cause is a shared schedule (batch, backup or scan) or a daily peak of users. Advise the application team to move the schedule, or the VMware admin to size the group.
   - If all the VMs are not green, with different sub-metrics and no shared object, several causes at once are possible, or a parent that step 3.1 does not list. Do the VM flow for each VM.

### 4. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps.

4.1 Tasks and events of known impact (Folder, VirtualMachine).
   - Search the tasks of the folder. A task exists when a folder is created, renamed or deleted, and when something moves into or out of the folder. A folder has no event type of its own, because the event model has no folder field. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).
   - Search the events of the VMs of the folder: a VM that was reconfigured, upgraded (VMware Tools, hardware version), migrated or restored from a snapshot.
   - If a change was made to all the VMs at the same time, compare the time of that change with the start of the slow period. If the slow period started after the change, the change is a possible cause.

4.2 Catch-all events and tasks (Folder).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a reorganization of the folders, a bulk operation on the VMs.
   - If there is a change, report it and its time, for the VMware admin to interpret. Do not recommend a remediation for it.
   - If there is none, report that no change was found.

4.3 Log (Folder).
   - A folder has no log of its own, and its tasks are vCenter operations. Search the vCenter Server log for the tasks on the folder in the slow period.
   - Search the log of each slow VM (vmware.log) in the slow period.
   - If there is an entry, report it and its time. If there is none, the log does not rule out a cause.

4.4 Known bug (Folder).
   - Search the Broadcom knowledge base for known bugs of the vCenter and ESXi builds. Add the words of the complaint.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a bug is found, report the build that it affects. Do not report the folder as its cause.
   - If no step found a cause, say that the cause is outside vSphere: the application or a dependency.

## Metadata
```yaml
id: vsphere/object-types/vm-folder/vm-folder-slow
retriever_guide: troubleshooting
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
  test: {compare: the colour bands of VM Performance (%) and of Guest OS Performance (%)}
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
- step: '4.1'
  phase: cause
  kind: event
  object: VirtualMachine
  window: the slow window
  search: tasks on the folder (move in or out, rename, delete); VM reconfigured, upgraded, migrated or restored from a snapshot
- step: '4.2'
  phase: closing
  kind: event
  object: Folder
  window: the slow window
  search: a change after a vCenter or ESXi update, a folder reorganization, a bulk operation on the VMs
- step: '4.3'
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the folder tasks and vmware.log of the slow VMs
  object: Folder
  keywords: folder name, tasks on the folder, in the window
  unlikely: true
- step: '4.4'
  phase: closing
  kind: known-bug
  terms: vCenter and ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- sp5-framework/performance/performance-level-1
- vcf-operations/dashboards/business-applications
- vsphere/object-types/vm/vm-performance
- vsphere/object-types/vm/vm-slow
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
- 'To check: step 3.1.1 lists the factors the slow VMs of a folder share (patch level, application release, agents, schedule, user surge, outside dependency). (A folder groups the VMs of one application, so a common problem points to the Guest OS); the individual factors have no vendor page.'
status: draft
```
