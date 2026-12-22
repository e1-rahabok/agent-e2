# Tasks and events of vCenter objects

## Definition
- A vCenter task records an operation on a managed entity. The task record carries the entity it applies to (`entity`, and `entityName` kept for the history) (vSphere Web Services API 8.0 U3, TaskInfo).
- A vCenter event records something that happened. The event base type carries the objects it concerns in these fields: `datacenter`, `computeResource`, `host`, `vm`, `ds`, `net`, `dvs` (vSphere Web Services API 8.0 U3, vim.event.Event).

## Folder
- The event base type has no `folder` field, and the types derived from it include none for a folder (list read in the API 8.0 U3 reference on 2026-12-22).
- Not every vCenter operation generates an event. Creating or deleting a folder is the named example: the Tasks subsystem holds it, and no event exists to key on (William Lam, 2019-02-11).
- A folder is a managed entity, so a task can name it as its entity. A task on a folder leaves a task record, and the VMs inside it keep their own events.
- Reading a folder: search the tasks for the folder as the entity (create, rename, move into or out of, delete), and the events of its member VMs and hosts.

## Misconceptions
- "A folder has events like a host or a VM" → the event model has no folder object field; the folder shows up in tasks, and the events are those of the VMs inside it.
- "No event means no change" → the change can be in a task.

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
- 'To check: the claim that a folder leaves a task rests on the TaskInfo entity field (any managed entity) and on one blog post of 2019 for creation and deletion. No Broadcom page lists the tasks a folder produces. Rename and move are the API methods Rename_Task and MoveIntoFolder_Task, not yet checked in the 9.1 API reference.'
- 'To check: the event and task pages are of the API 8.0 U3. Read the 9.1 reference.'
status: draft
```
