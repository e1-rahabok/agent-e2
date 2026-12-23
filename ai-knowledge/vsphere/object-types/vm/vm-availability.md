# VM: availability

## Definition
- Availability of one VM: down, restarted by HA, unresponsive. It shows mostly in logs and events, not in metrics.
- Future, after 1.0: state what was not checked.
- Used as step 1 of the VM health check ([`vsphere/object-types/vm/vm-health-check`](vm-health-check.md)).

## Metadata
```yaml
id: vsphere/object-types/vm/vm-availability
retriever_guide: how-it-works
scope: vsphere
technology:
- system
pillar:
- availability
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
same_name: []
same_meaning: []
related:
- vsphere/object-types/vm/vm-health-check
- vsphere/object-types/vm/vm-performance
images:
source:
  document: Knowledge base
  path: Step 1 of the VM health check
corrections: []
review_notes:
status: draft
```
