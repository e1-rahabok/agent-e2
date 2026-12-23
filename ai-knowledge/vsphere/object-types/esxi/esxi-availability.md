# ESXi: availability

## Definition
- Availability of one ESXi host: not responding, disconnected, PSOD (purple screen of death) and soft errors. They show mostly in logs and events, not in metrics.
- Future, after 1.0: state what was not checked.
- Used as step 1 of the ESXi health check ([`vsphere/object-types/esxi/esxi-health-check`](esxi-health-check.md)).

## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-availability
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
- HostSystem
same_name: []
same_meaning: []
related:
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/esxi/esxi-performance
images:
source:
  document: Knowledge base
  path: Step 1 of the ESXi health check
corrections: []
review_notes:
status: draft
```
