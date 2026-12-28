# Review of the decision tree on memory tiering

Decision tree: [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 2, 3, 4, 5, 6 and 7. Kept as it is: 1.
- Main fault: the tree never reads NVMe wait, the signal that opens it from the VM flow. It reads bandwidth and latency apart, and a VM loses the product of both.

## Steps

### 1 NVMe consumed
- Verdict: keep.
- Cause chain: above about 80% DRAM use, ESXi places new and cold pages on NVMe.
- Counter: tier consumed, MB. At 0, no page is on NVMe, and tiering costs no page wait.
- Wait or cause: neither. It is a precondition.

### 2 Active memory against DRAM
- Verdict: change.
- Cause chain: when the active pages do not fit in DRAM, pages that are in use go to NVMe and come back.
- Counter: active memory, percent of DRAM.
- Flat counter: 50% or less means low risk.
- Wait or cause: a cause and a predictor. It is no wait.
- Finding (judgement, high): the step computes "at risk", and step 3 can then end the tree with "no". The question includes "or about to", so this answer is lost.
- Proposed change: keep the result of this step to the end. Low reads with active memory above 50% give "at risk".
- Sourced and right: the levels 50% and 75%. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 38.

### 3 NVMe read bandwidth
- Verdict: change.
- Cause chain: each read is a page that a vCPU touched, or a page that a vMotion copies.
- Counter: NVMe read bandwidth, MB/s, of the host.
- Flat counter: near 0 means no wait worth reading for most VMs.
- Wait or cause: half of the wait. The other half is the latency.
- Finding (judgement, medium): "near 0 → no" is a host total. One small VM can wait on few reads at a high latency, and steps 4 and 5 say so.
- Finding (sourced, high): a vMotion reads the pages from NVMe first. Reads in that window are no wait of a vCPU. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1871.
- Proposed change: end with "no" only when NVMe wait of the worst VM is green too. Leave out the time of a vMotion.

### 4 NVMe read latency
- Verdict: change.
- Cause chain: the device takes longer when it is busy, worn, cleaning up blocks or waking up.
- Counter: read latency of the NVMe tier, ns, of the host.
- Flat counter: below 200 µs clears the device. Many reads at that latency still slow a VM.
- Wait or cause: the length of each wait.
- Finding (sourced, high): the counter is level 3, so vCenter keeps no history at the default level. The tree does not say what to do without it. Evidence: [`vsphere/technology/memory/concepts/memory-tiering`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-tiering.md), section Monitoring counters.
- Proposed change: say that a past period needs VCF Operations or a higher level, and otherwise read it live while the problem lasts.
- Sourced and right: 200 µs and 400 µs. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 38.

### 5 VMs that read from NVMe
- Verdict: change.
- Cause chain: the VM that touches the page waits.
- Counter: NVMe wait of each VM, percent of vCPU time. The formula is in [`vsphere/object-types/cluster/cluster-performance`](../../ai-knowledge/vsphere/object-types/cluster/cluster-performance.md), section NVMe wait formula.
- Flat counter: green on every VM means that tiering slows no VM now.
- Wait or cause: the wait itself.
- Finding (judgement, high): the step ranks VMs by bandwidth. A VM with 2 vCPUs loses more than a VM with 32 vCPUs at the same bandwidth.
- Proposed change: calculate NVMe wait for the VMs with the most reads, and compare Memory Contention plus NVMe wait with the row `VirtualMachine/Memory Wait`.

### 6 Reclamation
- Verdict: change.
- Cause chain: a VM without tiering and without a full reservation competes for DRAM. A limit reclaims with free memory. Demand beyond both tiers reclaims from all.
- Counter: Ballooned, Compressed and Swapped, with their targets.
- Flat counter: nothing reclaimed clears the step.
- Wait or cause: a cause of another wait, which VM Memory Latency counts.
- Finding (judgement, high): the step has no next flow.
- Hand-off: add [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md) for a limit or one VM, and [`vsphere/technology/memory/esxi-memory-slow`](../../ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md) for demand beyond both tiers. Do not open the flow that opened this tree.

### 7 Configuration
- Verdict: change.
- Cause chain: a VM that does not suit tiering has active pages on NVMe.
- Counter: none. The step reads settings.
- Wait or cause: causes.
- Finding (sourced, high): "Disable tiering for them with a full memory reservation" reads as one action. Two are needed: `sched.mem.enableTiering` set to FALSE with the VM powered off, and the full reservation. The reservation alone leaves cold pages on NVMe. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), pp. 1867 and 1873.
- Proposed change: write both actions, here and in the verdict on one VM. Add the cost: a power cycle, and less DRAM for the other VMs.

## Verdicts
- "Stopped at step 1 or 3 → no" becomes: step 1 is 0, or NVMe wait is green and active memory is at most 50% of DRAM.
- Add: NVMe wait is green and active memory is above 50% → at risk.
- "NVMe reads with latency above 400 µs → yes" becomes: NVMe wait is not green. The latency tells if the device or the number of reads is the reason.
- The other verdicts stay.
