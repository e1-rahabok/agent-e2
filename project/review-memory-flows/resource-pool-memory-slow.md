# Review of Resource pool Memory slow

Flow: [`vsphere/technology/memory/resource-pool-memory-slow`](../../ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 1.1, 2.1, 2.2, 2.3, 2.4, 2.5. Removed: 2.6. Kept as it is: none.
- Main fault: phase 2 mixes two cases. A limit acts at all times. Shares and reservations act only when the hosts or a parent pool are short of memory. The flow does not say which case each step needs.

## Phase 1: Problem

### 1.1 Location of the wait
- Verdict: change.
- Cause chain: the pool limits or divides memory. ESXi enforces the result on each host as a memory target of each VM.
- Counter: Memory Wait and reclaimed memory of the VMs in the pool, against the VMs of other pools on the same hosts.
- Flat counter: VMs of the pool with no wait and no guest page-in clear the pool.
- Wait or cause: it reads the wait and sorts the causes.
- Finding (judgement, high): balloon alone is read as a problem of the pool. The signal is guest page-in, as in step 4 of the [Guest OS memory flow](guest-os-memory-pressure.md).
- Finding (sourced, high): VM Memory Latency is compared alone with the row Memory Wait, which contains NVMe wait. Evidence: [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml).
- Finding (judgement, high): two cases have no next step: other pools wait too while the state is High or Clear, and only one VM of the pool waits.
- Proposed change: use the table in [README.md](README.md), section Common reading of the host state, for every host. Add the balloon reading with the guest counter.
- Hand-off: one VM → [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md). Other pools wait and the state is High or Clear → look for a limit on a parent that the pools share, then NVMe wait with [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md).

## Phase 2: Cause

### 2.1 Memory limit on the pool or a parent
- Verdict: change.
- Cause chain: the VMs of the pool together may not hold more than the limit. ESXi reclaims the excess, with free memory on the host.
- Counter: total Consumed of the pool against its limit, KB.
- Flat counter: a pool total clearly below the limit clears the limit.
- Wait or cause: a cause.
- Finding (judgement, high): "If there is a limit, the limit is the cause" overstates. A limit far above the Consumed of the pool does nothing.
- Finding (sourced, high): the hosts in High or Clear with ballooned or swapped VMs in the pool confirm a limit. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2037.
- Finding (judgement, medium): the limit is for the whole cluster and is divided between the hosts, so VMs on one host can be held while the pool total is a little under the limit.
- Proposed change: the limit is the cause when the pool total is flat at or near it, the VMs have reclaimed memory, and the hosts are in High or Clear.
- Action check: the limit can be raised on a running pool. The wait ends as the guests touch their pages. The pool then takes more memory from the cluster: read the free memory of the hosts first. When a contract sets the limit, reduce the VM sizes, which needs a power-off.

### 2.2 Shares against sibling pools
- Verdict: change.
- Cause chain: when the parent is short, it divides memory between its children by shares.
- Counter: the shares of each sibling, beside the reclaimed memory of its VMs.
- Flat counter: with free memory in the hosts and no limit on a parent, shares have no effect.
- Wait or cause: a cause.
- Finding (judgement, medium): "If the hosts have free memory, the shares are not the cause" has one exception. A parent pool at its limit divides by shares with free memory in the hosts.
- Finding (judgement, high): "Read the active memory of the VMs also" gives no conclusion. ESXi charges idle memory more than active memory, so a pool of idle VMs loses pages first. Evidence for the charge: [`vsphere/technology/memory/concepts/ballooning`](../../ai-knowledge/vsphere/technology/memory/concepts/ballooning.md), section Mechanism.
- Proposed change: state the exception, and the conclusion on idle memory. Action: change the shares, which works at once and takes memory from the siblings.

### 2.3 Pools and VMs at one level
- Verdict: change.
- Cause chain: a VM beside a pool competes with the whole pool as one child.
- Counter: the shares of the VM and of the pool.
- Flat counter: a level with only pools or only VMs clears the step.
- Wait or cause: a cause, only when shares act.
- Finding (judgement, high): the step has no condition and no action.
- Proposed change: do the step only when shares act, as in step 2.2. Action: move the VM into a pool of its own level, which works on a running VM.

### 2.4 Crowded pool
- Verdict: change.
- Cause chain: without Scalable Shares, more VMs divide the same pool shares.
- Counter: pool shares divided by the VMs of the pool.
- Flat counter: a value equal to the sibling pools clears the step.
- Wait or cause: a cause, only when shares act.
- Finding (judgement, medium): the count of VMs treats a small and a large VM as equal. Memory shares follow the configured memory, so the fair comparison is shares for each GB of configured memory.
- Proposed change: divide the pool shares by the configured memory of its powered-on VMs. Do the step only when shares act. Action: turn on Scalable Shares, or raise the shares of the pool.

### 2.5 Reservations of siblings and parents
- Verdict: change.
- Cause chain: memory that a sibling reserved and touched cannot be reclaimed, so this pool gives the pages.
- Counter: the reservations of the siblings, beside the state of the hosts.
- Flat counter: hosts in High or Clear clear the step.
- Wait or cause: a cause, only under host pressure.
- Finding (judgement, high): the step draws no conclusion from the reservations that it reads. The facts on VM and pool reservations are right.
- Proposed change: if siblings hold large reservations and the hosts are in Soft or worse, the reservations move the shortage to this pool. Action: lower a sibling reservation that exceeds the active memory of its VMs, or give this pool a reservation.
- Hand-off: [`vsphere/technology/memory/cluster-memory-slow`](../../ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md) matches the signal, for hosts in Soft or worse.

### 2.6 Expandable reservation
- Verdict: remove here. Step 3.6 of [`vsphere/object-types/resource-pool/resource-pool-slow`](../../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md) stays and reads the same setting for CPU and memory. The health check has it too: [`vsphere/object-types/resource-pool/resource-pool-performance-health-check`](../../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-performance-health-check.md), step 3.5.
- Cause chain: admission control finds no unreserved memory and refuses a power-on.
- Counter: the unreserved memory of the pool and its parents.
- Flat counter: running VMs keep running in every case.
- Wait or cause: a risk for the next power-on. No running VM waits.
- Finding (sourced, high): the step itself says that it slows no running VM. By the [flow standard](../knowledge-rules/flow-standard.md), a step that explains no slowness belongs to the health check.
- Proposed change: remove the step from this flow. Move its fact on the refused power-on to step 3.5 of the health check, which does not state it.

## Metadata
- Remove [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md) and the two unused sections from `source.path`. Add the tiering decision tree.
