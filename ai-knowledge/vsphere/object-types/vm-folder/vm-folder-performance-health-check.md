# VM folder: performance health check

## Purpose
- Prevents slowness of one VM folder. No user complains and no problem is known. The check looks for what can make it slow later.
- It covers performance only. Agent E2 has no health check of the other pillars for this object yet, so say that they were not checked.
- If users report slowness, do not start here. Open [`vsphere/object-types/vm-folder/vm-folder-slow`](vm-folder-slow.md), which looks for the cause of a problem that exists.
- A folder has no resource, no setting and no score of its own that changes performance. This flow reads its VMs together and looks for what they share. The check of one VM is [`vsphere/object-types/vm/vm-performance-health-check`](../vm/vm-performance-health-check.md).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 VM Performance (%) of each member"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the scores"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 Shared objects"]
    S32["3.2 VM settings that differ"]
    S33["3.3 Guest OS versions, agents and schedules"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T(["Details: VM folder is slow"])
  S12 -->|not green| T(["Details: VM folder is slow"])
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  class T detail
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Report in this order: the problem and what the slow flow found, what the VMs share, the VMs that differ from their peers, then the tasks, events, logs and known bugs. Say that the VMs of the folder are healthy for performance, as far as their scores show, only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked. If a finding is on one VM, do the performance health check of that VM.

### 1. Rule out a problem
If a step finds a problem, open the folder slow flow once. Then do phases 2 to 4 of this flow.

1.1 Active alerts (VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the VMs of the folder.
   - A folder has no alert of its own.
   - If an alert is about performance, open the flow → [`vsphere/object-types/vm-folder/vm-folder-slow`](vm-folder-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 VM Performance (%) of each member (VirtualMachine).
   - Read VM Performance (%) of each VM of the folder. See [`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md).
   - If one or more VMs are not green, open the flow → [`vsphere/object-types/vm-folder/vm-folder-slow`](vm-folder-slow.md). It decides if the cause is one VM or something that the VMs share.
   - If all are green, no VM of the folder is known to be slow. A score leaves out some readings, so the check of an important VM is its own performance health check.

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit. Read the signs before the settings.

2.1 Trend of the scores (VirtualMachine).
   - Compare the present VM Performance (%) of each VM with its median over a longer period. The limit is the row `change-vm-performance`.
   - Count the VMs whose score moved down by the row or more. If several moved in the same period, it is an early sign of something that they share. Name the sub-metric that moved.

### 3. Settings
Do this phase in every case. A folder has no performance setting, so the steps compare the VMs of the folder with each other. A difference that somebody chose for a known reason is not a finding. Report the difference and ask for the reason when none is recorded.

3.1 Shared objects (VirtualMachine).
   - Write down the host, the datastore, the port group and the resource pool of each VM, side by side.
   - If most VMs of the folder use one of these objects, report the object. It is no fault.

3.2 VM settings that differ (VirtualMachine).
   - Compare the limits, the shares, the reservations, the virtual hardware version and the VMware Tools version of the VMs with the same role.
   - If a VM differs from the others, it is a finding. Advise the VMware admin to give it the values of its peers, or to record the reason. What each setting does is in [`vsphere/object-types/vm/vm-performance-health-check`](../vm/vm-performance-health-check.md), phase 3.

3.3 Guest OS versions, agents and schedules (VirtualMachine).
   - Ask the admin of the Guest OS for the values that vCenter does not show. Compare the operating system, the patch level, the agents and the schedules of backup, scan and batch.
   - If all the VMs start a backup, a scan or a batch at the same time, it is a finding. Advise the owner of the schedule to spread the start times.
   - If one VM has another version or another agent than its peers, it is a finding. Advise the admin of the Guest OS to make it like its peers. See [`guest-os/system/guest-os-configuration-review`](../../../guest-os/system/guest-os-configuration-review.md).

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. A folder has no log and no event type of its own. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (Folder).
   - Search the vCenter tasks of the folder: created, renamed, deleted, and what moved into or out of it. Search the tasks of its VMs for a change that was made to many of them at the same time.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (VirtualMachine).
   - Search the vCenter events of the VMs of the folder for an HA restart, a migration, and a power operation that nobody asked for.
   - If the same event happened to several VMs in the same period, it is a finding. Compare these VMs with the table of step 3.1, and report each object that all of them use.

4.3 Logs (Folder).
   - Search the vCenter Server log for errors of the tasks on the folder. Search vmware.log of its VMs for errors and warnings that several VMs have. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, or no search result is given, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (VirtualMachine).
   - Search the Broadcom knowledge base for performance bugs of the VMware Tools versions, the virtual hardware versions and the builds that the VMs of the folder use.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Misconceptions
- "A folder sets the performance of its VMs" → a folder groups VMs. A resource pool gives them CPU and memory.
- "The average of the folder is good, so every VM is" → an average hides the one slow VM. Read each VM.
- "No event of the folder means no change" → the change is in a task, or in the events of its VMs.

## Metadata
```yaml
id: vsphere/object-types/vm-folder/vm-folder-performance-health-check
retriever_guide: health-check
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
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
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the VMs of the folder
  object: VirtualMachine
  handoffs:
  - flow: vsphere/object-types/vm-folder/vm-folder-slow
- step: '1.2'
  phase: rule-out
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test:
    compare: the colour bands of VM Performance (%)
  handoffs:
  - flow: vsphere/object-types/vm-folder/vm-folder-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: change-vm-performance
- step: '3.1'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: runtime.host, datastore, network and resourcePool of each VM
  compare: the other VMs of the folder
- step: '3.2'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: limits, shares, reservations, virtual hardware version and VMware Tools version of each VM
  compare: the VMs of the folder with the same role
- step: '3.3'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: operating system, patch level, agents and backup schedule of each VM
  compare: the other VMs of the folder
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the folder and its VMs - create, rename, delete, a move into or out of the folder, a bulk change of the VMs, and every task that ended in error
  object: Folder
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the VMs of the folder - HA restart, migration, a power operation that nobody asked for
  object: VirtualMachine
- step: '4.3'
  phase: change
  kind: log
  file: the vCenter Server log (vpxd) for the folder tasks and vmware.log of its VMs
  object: Folder
  keywords: folder name, and errors and warnings that are new or more frequent since the last health check
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: VMware Tools version, virtual hardware version, vCenter and ESXi build, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/vm-folder/vm-folder-slow
- vsphere/object-types/vm/vm-performance
- guest-os/system/guest-os-configuration-review
- vsphere/architecture/tasks-and-events
- vsphere/architecture/log-files
related:
- vsphere/object-types/vm-folder/vm-folder-slow
- vsphere/object-types/vm/vm-performance-health-check
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```
