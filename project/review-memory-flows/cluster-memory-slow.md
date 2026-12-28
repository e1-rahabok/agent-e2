# Review of Cluster Memory slow

Flow: [`vsphere/technology/memory/cluster-memory-slow`](../../ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 1.1, 1.1.1, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7. Kept as it is: none.
- Main fault: the steps list settings to read and often stop there. Six of the seven cause steps name no action, and steps 2.4 and 2.5 draw no conclusion.

## Phase 1: Problem

### 1.1 Worst and 90th percentile VM memory latency
- Verdict: change.
- Cause chain: the wait of a cluster is the wait of its VMs.
- Counter: worst and 90th percentile of the Memory Wait of the VMs, percent.
- Flat counter: no VM waits for a swapped, compressed or tiered page.
- Wait or cause: a wait, in the VM realm.
- Finding (sourced, high): the rows contain NVMe wait, and the step reads Latency alone. Evidence: [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml).
- Finding (judgement, high): both rows green ends the flow, also when ballooned guests page.
- Proposed change: add NVMe wait to the reading. Add the balloon exception of step 1.1 in [ESXi Memory slow](esxi-memory-slow.md).

### 1.1.1 Shared object of the slow VMs
- Verdict: change.
- Cause chain: VMs on one host share its free memory. VMs in one pool share its limit and shares, on every host.
- Counter: ESXi Memory State of each host, and the placement of the slow VMs.
- Flat counter: every host in High or Clear clears host pressure.
- Wait or cause: it sorts causes.
- Finding (judgement, high): two bullets overlap. Slow VMs on one host open the ESXi flow, and one host that reclaims while others have free memory opens phase 2. Both are true in the same case, and the step does not say to do both.
- Finding (judgement, high): "VMs wait and no host reclaims memory: a limit" leaves out pages reclaimed in the past and NVMe wait. It also ends with no next flow.
- Proposed change: if one host reclaims and others have free memory, do both: the ESXi flow finds what fills the host, and phase 2 finds why DRS leaves it there. For hosts in High or Clear, use the table in [README.md](README.md), section Common reading of the host state.
- Hand-off: add an end for each case. A limit on several VMs of one pool → [`vsphere/technology/memory/resource-pool-memory-slow`](../../ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md). A limit on single VMs → [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md). NVMe wait on tiered hosts → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md).

## Phase 2: Cause

### 2.1 Cluster-wide memory against usable capacity
- Verdict: change.
- Cause chain: the VMs of the cluster ask for more memory than the hosts have. DRS cannot fix it, because a move adds no memory.
- Counter: cluster-wide Consumed, Ballooned and swapped plus compressed, percent of the usable capacity.
- Flat counter: Ballooned and swapped memory at 0 on every host means that the cluster is not short.
- Wait or cause: a cause.
- Finding (judgement, high): Consumed near capacity is no shortage by itself, because idle pages stay in Consumed. Shortage is high Consumed with several hosts in Soft or worse.
- Finding (judgement, high): "room and VMs wait: a hot host that DRS leaves hot" ignores a limit, which is the other cause of a wait with free memory.
- Proposed change: conclude "no room" only with hosts in Soft or worse. For "room and VMs wait", name both causes and refer to step 1.1.1 for the limit.
- Action check: reducing VM sizes needs a power-off. Adding a host works after DRS has moved VMs to it. A failed host that returns ends the shortage.

### 2.2 DRS settings and rules
- Verdict: change.
- Cause chain: automation off, a high threshold or a rule leaves VMs on a full host.
- Counter: ESXi Memory State of the hosts, and the pending DRS recommendations and faults.
- Flat counter: no pending recommendation and no fault mean that DRS sees no better placement.
- Wait or cause: a cause, in the management layer.
- Finding (judgement, medium): the step does not read the DRS recommendations and faults, the direct evidence that DRS wants to move a VM and does not. Evidence: [`vsphere/object-types/cluster/concepts/drs-overview`](../../ai-knowledge/vsphere/object-types/cluster/concepts/drs-overview.md), section Cluster health indicators.
- Finding (sourced, high): the cluster option that balances on consumed memory is no longer shown from vCenter 7.0. The step is right to leave it out. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1900.
- Proposed change: read the pending recommendations and faults first. Add the actions: apply the recommendations, set the automation level to fully automated, or relax the rule. They work at the next DRS run, which is once a minute. Each vMotion costs CPU and network for a short time.

### 2.3 VMs that DRS cannot move
- Verdict: change.
- Cause chain: a VM that is pinned or too large stays, so its host stays full.
- Counter: the override, the passthrough device, the reservation and the size of the VM.
- Flat counter: if no such VM is on the full host, this step is clear.
- Wait or cause: a cause.
- Finding (judgement, medium): the search covers the whole cluster. Only the VMs on the host that reclaims matter.
- Finding (search summary, medium): the override is a known cause. Evidence: [398210](https://knowledge.broadcom.com/external/article/398210).
- Proposed change: look at the VMs of the full host. Add the action: remove the override, or move the other VMs away by hand.

### 2.4 Reservations across the cluster
- Verdict: change.
- Cause chain: reserved and touched memory cannot be reclaimed. The other VMs give all the pages. Hosts that are fully reserved also accept no VM from DRS.
- Counter: the highest ESXi memory reservation, percent of the host.
- Flat counter: a low reservation clears the step.
- Wait or cause: a cause, for the VMs that have no reservation.
- Finding (judgement, high): the step reads the row and draws no conclusion.
- Finding (sourced, high): the vendor text supplies one. Reservations that fully commit the capacity of the cluster or of a host can stop DRS from migrating VMs. The text also advises to plan for at least 10% unreserved. The 10% is planning advice and gives no point where moves stop. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1825.
- Proposed change (judgement, medium): compare the reservation of each VM that should move with the unreserved memory of the peers. If no peer has enough, the reservations block the move. No percentage is needed. Lower the reservations that exceed the active working set of their VM.

### 2.5 Memory size of the hosts
- Verdict: change.
- Cause chain: a smaller host reaches the Soft threshold first with the same VMs.
- Counter: the memory size of each host, GB, beside its state.
- Flat counter: equal hosts clear the step.
- Wait or cause: a cause, only when the smaller host is the one that reclaims.
- Finding (judgement, high): the step reads a difference and draws no conclusion.
- Proposed change: if the host that reclaims has less memory than its peers, the size is part of the cause. Move large VMs to larger hosts now, and make the hosts equal at the next hardware change.

### 2.6 Memory tiering on some hosts only
- Verdict: change.
- Cause chain: the same VM has cold pages on NVMe on one host and all pages in DRAM on another.
- Counter: NVMe wait of the VMs, by host.
- Flat counter: NVMe wait at 0 on the tiered hosts clears the step.
- Wait or cause: a wait, on the tiered hosts.
- Finding (judgement, high): "A tiered host can look better than it is" gives no counter. The reason is that Latency leaves out NVMe fetches.
- Finding (sourced, high): in a mixed cluster, a non-tiered host above 75% CPU reduces the efficiency of tiering. Evidence: [`vsphere/technology/memory/concepts/memory-tiering`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-tiering.md), section Performance thresholds.
- Proposed change: compare NVMe wait between the hosts, and state the reason.
- Hand-off: missing. [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md) for each tiered host whose VMs wait.

### 2.7 Swap file location of the hosts
- Verdict: change.
- Cause chain: a slower swap datastore makes each swap-in longer on that host.
- Counter: swap-in rate of the host, with the latency of its swap datastore.
- Flat counter: without swap-in, the location does not matter.
- Wait or cause: it lengthens a wait.
- Finding (judgement, high): the step has no condition on swap-in and no action.
- Proposed change: do the step only when a host has swap-in. Use the same class of datastore on every host. The change applies at the next power-on, or at a vMotion to a host with another location.

## Metadata
- Remove [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md) and the two unused sections from `source.path`. Add the tiering decision tree.
