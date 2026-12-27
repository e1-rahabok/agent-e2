# Tasks and events of vCenter objects

## Definition
- A vCenter task records an operation on a managed entity. The task record carries the entity it applies to (`entity`, and `entityName` kept for the history) (vSphere Web Services API 8.0 U3, TaskInfo).
- A vCenter event records something that happened. The event base type carries the objects it concerns in these fields: `datacenter`, `computeResource`, `host`, `vm`, `ds`, `net`, `dvs` (vSphere Web Services API 8.0 U3, vim.event.Event).

## Folder
- The event base type has no `folder` field, and the types derived from it include none for a folder (list read in the API 8.0 U3 reference on 2026-12-22).
- Not every vCenter operation generates a native event. Creating or deleting a folder is the named example, and the Tasks subsystem holds it (William Lam, 2019-02-11).
- The same post alarms on a folder creation through a generic `TaskEvent` (a type derived from the event base type in the API 8.0 U3 reference): its description ID `Folder.createFolder` identifies the task, and an alarm set on the datacenter matches it. So a task of a folder can surface as a `TaskEvent`, with the datacenter as the object field.
- A folder is a managed entity, so a task can name it as its entity. The VMs inside it keep their own events.
- Reading a folder: search the tasks for the folder as the entity (create, rename, move into or out of, delete), the `TaskEvent` entries of the datacenter, and the events of its member VMs and hosts.

## Reading them in a troubleshooting flow
- An alert is event based and the platform has already analyzed it, so the alerts of the slow period are an easy way to check the past.
- Each task or event has a documented impact on performance, and so a documented remediation.
- Slowness rarely leaves an event. A search of the slow period for a change that no other step covers finds a change after a vCenter or ESXi update, a reconfiguration, a power operation, or an object that was added, removed or reorganized.

## Misconceptions
- "A folder has events like a host or a VM" → the event model has no folder object field and no folder event type; the folder shows up in tasks, which can surface as `TaskEvent` entries, and the other events are those of the VMs inside it.
- "No event of the folder means no change" → the change can be in a task, or in a `TaskEvent` that names the task and not the folder.

## Metadata
```yaml
id: vsphere/architecture/tasks-and-events
retriever_guide: how-it-works
scope: vsphere
technology:
- system
pillar:
- performance
product:
- vsphere
object:
- Folder
- VirtualMachine
internal_derive: []
related:
- vsphere/architecture/log-files
- vsphere/object-types/vm-folder/vm-folder-slow
source:
  document: Knowledge base; vSphere Web Services API 8.0 U3 (vim.event.Event, vim.TaskInfo); William Lam, 2019-02-11
  path: https://developer.broadcom.com/xapis/vsphere-web-services-api/8.0U3/vim.event.Event.html
corrections: []
review_notes:
- 'To check: the `TaskEvent` path for folder tasks rests on the same 2019 post (Folder.createFolder). Whether rename, move and delete surface as `TaskEvent` is not checked.'
- 'To check: the claim that a folder leaves a task rests on the TaskInfo entity field (any managed entity) and on one blog post of 2019 for creation and deletion. No Broadcom page lists the tasks a folder produces. Rename and move are the API methods Rename_Task and MoveIntoFolder_Task, not yet checked in the 9.1 API reference.'
- 'To check: the event and task pages are of the API 8.0 U3. Read the 9.1 reference.'
status: draft
```
