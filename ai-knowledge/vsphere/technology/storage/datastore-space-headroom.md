# Will this datastore run out of space?

## Question
- Will this datastore run out of space before it can be expanded or reclaimed, and how far can its thin disks be overcommitted?
- The answer is a rank (act now, watch, fine), with the part of the used and provisioned space that drives it, and the reason.
- An operational question, answered by a decision tree; not a health check. Space is availability, not performance: on SSD storage a full datastore is not slower, it stops ([`vsphere/technology/storage/concepts/storage-dimensions`](concepts/storage-dimensions.md)).

## Flow
```mermaid
flowchart TD
  S1[1. vSAN?] -->|yes| S2[2. vSAN below 80% with rebuild room?]
  S1 -->|no| S3
  S2 --> S3[3. Free space now]
  S3 -->|near 0| E3[Act now: VMs that write will stop]
  S3 -->|room| S4[4. Snapshots]
  S4 --> S5[5. Unwritten thin space vs free space]
  S5 --> S6[6. Swap at power-on]
  S6 --> S7[7. Growth vs lead time]
  S7 --> S8[8. What can be reclaimed]
  S8 --> E8[Rank, driver, overcommit that fits]
```

## Checks, in order
If a value is not given, name it, where a person reads it, and what it decides. Do not give a verdict that depends on it.
1. Datastore type (Datastore). vSAN → step 2. VMFS or NFS → step 3. On an array with thin LUNs (thin on thin), ask the storage team for the free space of the array too: the datastore can show room the array no longer has. When a thin LUN has no physical space left, the host pauses the VMs and raises an out-of-space alarm, and a full LUN can go offline or be unmapped from the host (vSphere 9.1 documentation, Monitoring Space Use, p. 1533).
2. vSAN capacity (Datastore). Used space includes the copies the storage policy keeps: FTT that doubles space doubles used. The limit is 80%: above it vSAN rebalances, and it needs room to rebuild after a host failure or maintenance ([`vsphere/object-types/cluster/decision-tree/can-cluster-take-a-host-out`](../../object-types/cluster/decision-tree/can-cluster-take-a-host-out.md), step 6). Above 80% → act now. → step 3.
3. Free space now (Datastore): capacity − used. A datastore is full when used equals capacity. Then a VM whose thin disk or snapshot must grow cannot write; applications fail. Free space is consumed only by something that grows: thin disks, snapshots, swap files at power-on, new VMs. A datastore whose disks are all thick (provisioned close to used) and that holds no snapshot cannot fill by itself, however high its used %. Near 0 with a source that can grow → act now: advise the VMware admin to reclaim (step 8) or to expand. Near 0 with only thick disks → watch: a new snapshot, a swap file or a new VM can still fill it. Otherwise → step 4.
4. Snapshots (VirtualMachine): VM Disk Space | Snapshot ([`vsphere/technology/storage/metrics/virtual-motherboard/disk-space`](metrics/virtual-motherboard/disk-space.md)). A delta grows with every write to the disk under it. A snapshot kept beyond its change window is both a space risk and a performance cost ([`vsphere/technology/storage/concepts/snapshot-impact`](concepts/snapshot-impact.md)). Large or old snapshots → advise the VMware admin to remove them after the change is validated. → step 5.
5. Thin disks (Datastore). Provisioned − used is space the thin disks can still claim: a reservation in effect ([`sp5-framework/capacity/demand`](../../../sp5-framework/capacity/demand.md), section Demand). Provisioned ÷ capacity is the overcommit ratio of the datastore; count virtual disks only, not snapshots or swap ([`sp5-framework/capacity/overcommit`](../../../sp5-framework/capacity/overcommit.md)). On vSAN, multiply the provisioned size by the copies of the storage policy before comparing it with capacity or free space, because used space already holds the copies: RAID-1 with FTT=1 doubles both, so the ratio that fits on vSAN is about half the VMFS one. Unwritten thin space larger than free space → the datastore can fill with no new VM added: rank it high. → step 6.
6. Swap at power-on (VirtualMachine). Each VM creates a .vswp of configured memory − memory reservation at power-on, and deletes it at power-off ([`vsphere/technology/storage/concepts/vm-files`](concepts/vm-files.md)). Powered-off VMs need that space to start; an HA restart or a DR test powers many on at once. → step 7.
7. Growth (Datastore). Used space trend against the lead time to expand or reclaim ([`sp5-framework/capacity/forecasting`](../../../sp5-framework/capacity/forecasting.md)). Reality overrides the projection: a burst of writes or a new snapshot fills a datastore faster than any trend. → step 8.
8. Reclaimable (Datastore, VirtualMachine). Unmapped blocks of thin disks (TRIM and unmap), orphaned VMDKs, powered-off VMs (space returns only when deleted), ISO files and templates ([`sp5-framework/capacity/reclamation`](../../../sp5-framework/capacity/reclamation.md)). → answer.

## Order rationale
- vSAN first: its used space and its reserve follow different rules from VMFS and NFS.
- Free space now before anything else: a full datastore is an outage in progress.
- Snapshots before thin disks: they grow fastest and are the easiest to remove.
- Thin disks before growth: unwritten thin space can fill a datastore with no trend in the history.
- Reclaim last: what can be freed decides whether to reclaim or expand.

## Interpretation
- Act now: unwritten thin space or snapshots that can claim more than the free space, free space near 0 with a source that can grow, or vSAN above 80%. Advise the VMware admin to reclaim the easiest space first (snapshots, unmap), and then to expand.
- Watch: a high used % on a datastore of thick disks with no snapshots, growth that fills the datastore before an expansion can arrive, or snapshots that are large but smaller than free space.
- Rank by what can still grow against free space, not by used %: a datastore at 60% used with thin disks provisioned well above capacity can fill before a nearly full datastore of thick disks.
- Fine: free space covers the unwritten thin space, the snapshots and the swap of the powered-off VMs.
- Overcommit that fits: provisioned ÷ capacity at which the unwritten thin space that can grow before the next reclaim or expansion still fits in free space. There is no ratio that fits every datastore: it depends on how fast the thin disks fill.

## Misconceptions
- "Used is 60%, so the datastore is safe" → thin disks can claim their unwritten space at any time; compare provisioned − used with free space.
- "The datastore with the highest used % runs out first" → a datastore of thick disks with no snapshots cannot grow by itself. Rank by unwritten thin space and snapshots against free space.
- "On vSAN, compare provisioned with capacity as on VMFS" → used holds the policy copies; multiply provisioned by the copies (RAID-1 FTT=1: 2) before comparing.
- "A 95% full datastore is slow" → space does not change speed on SSD; it threatens availability.
- "Powering off a VM frees its datastore space" → it frees only its swap file; the disks stay until the VM is deleted.
- "Snapshots are small" → a delta grows with every write to the disk under it.
- "Projection says 90 days left" → a snapshot or a write burst can fill it first; 0 bytes left overrides any projection.
- "vSAN used space is the VM data" → it includes the copies of the storage policy.

## Metadata
```yaml
id: vsphere/technology/storage/datastore-space-headroom
retriever_guide: decision-tree
scope: vsphere
technology:
- storage
pillar:
- capacity
- availability
product:
- vsphere
- vsan
- vcf-operations
object:
- Datastore
- VirtualMachine
internal_derive:
- vsphere/technology/storage/concepts/storage-dimensions
- vsphere/technology/storage/metrics/virtual-motherboard/disk-space
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/storage/concepts/vm-files
- sp5-framework/capacity/overcommit
- sp5-framework/capacity/reclamation
related:
- sp5-framework/capacity/forecasting
- sp5-framework/capacity/demand
- vsphere/object-types/cluster/decision-tree/can-cluster-take-a-host-out
- vsphere/technology/storage/metrics/host/datastore
source:
  document: Knowledge base; VCF 9.1.x documentation (TechDocs), Planning Capacity in vSAN (updated 2026-11-05); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/vsan-deployment-administration-and-monitoring/vsan-planning-and-deployment/designing-and-sizing-a-virtual-san-cluster/sizing-a-virtual-san-datastore/planning-capacity-in-virtual-san.html; vSphere Storage > Monitoring Space Use (p. 1533)
corrections: []
review_notes:
- 'To check: Step 3: what a VM does when its VMFS datastore is full while the LUN still has space (paused with a question, or IO errors in the guest); the vSphere 9.1 documentation (p. 1533) covers only a thin LUN without physical space.'
status: draft
```
