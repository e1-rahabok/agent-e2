# Templates and content libraries

## Two kinds of template
- vSphere has two kinds of template. They are different objects in different places.

| | VM template | OVF and OVA template |
|---|---|---|
| What it is | A VM in the vCenter inventory, converted into a template. It cannot be powered on. | A library item: an OVF or OVA package stored as files in a content library. It is not in the inventory. |
| Where it lives | A VM folder, with its disks on a datastore | Only in a content library |
| Used to | Clone a VM in the same vCenter | Deploy a VM in the same vCenter or another one |
| Versioning | Only when the template is also in a content library | Always, through the item's content version |
| VCF Operations, vCenter adapter | A VirtualMachine object with `summary\|config\|isTemplate` = true | Not present |

- An OVF or OVA template is not a VM. Its name, size, sync state and version belong to the library, not to a host or a datastore.

## Content library
- A content library holds library items and belongs to one vCenter.
- Two types:
  - Local: its items are created and stored in this library.
  - Subscribed: its items are synchronised from a published library, so each item has a source item.
- A library item has a type (`ovf`, `ova`, `vm-template`, `iso`, `other`), a size, a content version and a flag that says whether its files are stored locally (cached).
- A subscribed item can be out of date with its source. An item can be checked for security compliance.
- A library can hold a VM template as an item of type `vm-template`.

## Object relationships
- vCenter holds Datacenters and content libraries.
- A VM template sits in a Datacenter's VM folder, on a datastore and a host.
- A library item sits in its content library.
- A VM template in the inventory and a library item are linked only by the operation that created one from the other, such as cloning a VM into a library as a template. The item model of the vSphere Automation API has no field that points to the inventory VM it came from.
- One template can be the source of many VMs. A VM comes from at most one template. vSphere does not record this link on the VM, and VCF Operations does not store it.

## Source
- Content Library ItemModel, vSphere Automation API 9.1: the item fields `name`, `type`, `size`, `cached`, `content_version`, `last_sync_time`, `source_id`, `security_compliance` and `certificate_verification_info`.

## Misconceptions
- "A template in a content library is a VM" → it is a set of files in the library, not in the inventory.
- "The template of a VM can be read from the VM" → vSphere keeps no link from a VM to its template.

## Metadata
```yaml
id: vsphere/architecture/templates-and-content-libraries
retriever_guide: how-it-works
scope: vsphere
technology:
- storage
pillar:
- capacity
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
- Datacenter
internal_derive: []
related:
- vsphere/architecture/object-relationships
source:
  document: Knowledge base; Content Library ItemModel, vSphere Automation API 9.1
corrections: []
review_notes:
- 'To check: Section ''Content library'': item types and fields against https://developer.broadcom.com/xapis/vsphere-automation-api/9.1/data-structures/Content%20Library%20ItemModel/'
status: draft
```
