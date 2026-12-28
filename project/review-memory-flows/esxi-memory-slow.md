# Review of ESXi Memory slow

Flow: [`vsphere/technology/memory/esxi-memory-slow`](../../ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 1.1, 1.1.1, 2.1, 2.2, 2.3, 2.4, 2.7. Moved out: 2.5, 2.6. Kept as it is: none.
- Main fault: the flow clears a tiered host. Step 1.1 reads only Latency, and step 1.1.1 stops in the High state, so the tiering step is behind two gates that a tiered host rarely passes.

## Phase 1: Problem

### 1.1 Worst VM Memory Latency
- Verdict: change.
- Cause chain: a host has no memory wait of its own. The wait is the page faults of its VMs, and the page reads of their guests.
- Counter: worst and 90th percentile of the Memory Wait of the VMs, percent, 20-second peak.
- Flat counter: no VM waits for a swapped, compressed or tiered page. Guests that page under a balloon stay hidden.
- Wait or cause: a wait, in the VM realm.
- Finding (sourced, high): both rows are defined as Memory Contention plus NVMe wait, and the step reads Latency alone. Evidence: [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml).
- Finding (judgement, high): the flow stops when Latency is green, also when the state is Soft and ballooned guests page. The Symptom section lists the state and the balloon as reasons to start the flow, and step 1.1 then ignores both.
- Proposed change: compare Latency plus NVMe wait with the rows. Add: if VMs are ballooned, read guest page-in of the VMs with the largest balloon, as in step 4 of the [Guest OS memory flow](guest-os-memory-pressure.md). If a guest pages in because of the balloon, → step 1.1.1.
- Hand-off: the stop needs an end. If nothing waits, return to the parent flow.

### 1.1.1 ESXi Memory State and memory reclaimed
- Verdict: change.
- Cause chain: the free memory of the host sets the state. The state sets which reclamation runs.
- Counter: ESXi Memory State, and free memory in KB, owned by the VMkernel.
- Flat counter: High or Clear means no host-wide reclamation now.
- Wait or cause: a cause.
- Finding (sourced, high): "If VMs are ballooned in this state, a limit is the cause" names one of three cases. The other two are pages reclaimed in the past and NVMe fetches. Evidence: [`vsphere/technology/memory/concepts/swap-and-compression`](../../ai-knowledge/vsphere/technology/memory/concepts/swap-and-compression.md), section Swap out vs swap in; [`vsphere/technology/memory/concepts/memory-tiering`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-tiering.md), section Touching a page on NVMe.
- Finding (judgement, high): the step stops with a cause (a limit) and no next flow.
- Finding (sourced, medium): the state is a level 2 counter, so vCenter does not keep it at the default level. The present state says little on yesterday's slow period. Evidence: [memory counters](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/memory_counters.html).
- Proposed change: use the table in [README.md](README.md), section Common reading of the host state. Keep the bullets on Soft, Hard and Low.
- Hand-off: High or Clear with a limit → [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md) for one VM, or [`vsphere/technology/memory/resource-pool-memory-slow`](../../ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md) when the VMs share a pool. High or Clear with NVMe wait → step 2.3.

## Phase 2: Cause

### 2.1 Ballooned, compressed and swapped on the host
- Verdict: change.
- Cause chain: the VMkernel reclaims from the VMs above their target. A page that is touched again is a wait.
- Counter: swap-out and compression rates show reclamation now. Swap-in and decompression rates show the wait. The amounts show what is held.
- Flat counter: amounts without rates are the past.
- Wait or cause: the rates out are a cause, and the rates in are a wait.
- Finding (judgement, high): "swap out and no swap in: the pressure is in the past" is wrong here. The step runs only in Soft or worse, so the pressure is now, and the next bullet says so.
- Finding (judgement, high): "only one VM swaps in, its pages are cold" is reversed. A page that is swapped in was touched. The VM has a limit, low shares, or a working set that grew.
- Proposed change: replace the two bullets with the reading of the rates above. Add decompression.
- Hand-off: missing. For the VMs that swap in, open [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md), unless that flow opened this one.

### 2.2 ESXi Memory Consumed
- Verdict: change.
- Cause chain: the VMs, the kernel, vSAN and NSX together take the memory of the host. Less free memory brings the state down.
- Counter: ESXi Memory Consumed by consumer, KB. Active memory against capacity shows if the shortage is real.
- Flat counter: high Consumed in the High state is normal.
- Wait or cause: a cause, only together with the state.
- Finding (judgement, high): the step reads the available reservation and draws no conclusion from it. A large reservation held by idle VMs leaves less memory to reclaim from the others.
- Finding (judgement, medium): the step does not say which consumer grew. Without that, no action follows.
- Proposed change: compare each consumer with the time before the slow period. If the VMs grew, find them. If the kernel, vSAN or NSX grew, name it. If much memory is reserved and idle, the other VMs give all the pages. If active memory is close to the capacity, the host needs fewer VMs or more memory.

### 2.3 Memory tiering
- Verdict: change.
- Cause chain: as in step 1.3 of [VM Memory slow](vm-memory-slow.md).
- Counter: NVMe wait of the VMs, percent.
- Flat counter: tiering costs nothing now.
- Wait or cause: a wait.
- Finding (sourced, high): the step is reached only in Soft or worse. Tiering works from about 80% DRAM use and is normal in the High state. Evidence: [`vsphere/technology/memory/concepts/memory-tiering`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-tiering.md), section Mechanism.
- Proposed change: open the decision tree from step 1.1.1, in every state, when NVMe wait is part of the wait. Keep the step number and state the new condition.
- Hand-off: [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md) matches the signal.

### 2.4 Swap file placement and host cache
- Verdict: change. Rename to "Swap file placement".
- Cause chain: the datastore of the swap file sets the length of each swap-in.
- Counter: swap-in rate, with the read latency of the datastore in ms.
- Flat counter: without swap-in, placement does not matter.
- Wait or cause: it lengthens a wait.
- Finding (sourced, high): "Swap to host cache on SSD helps" recommends a mechanism that is deprecated from 9.0. Evidence: [host cache manager](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/vim.host.CacheConfigurationManager.html). That memory tiering replaces it is judgement, high: the reference names no direct replacement and suggests the tiering interface.
- Finding (judgement, high): the step has no condition and no action.
- Proposed change: do the step only when step 2.1 shows swap-in. Remove the host cache. For a new design from 9.0, name [`vsphere/technology/memory/concepts/memory-tiering`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-tiering.md) in its place. Add that a new location applies at the next power-on or at a vMotion to a host with another location.
- Hand-off: [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md) matches the signal.

### 2.5 DIMM population and BIOS
- Verdict: move to [`vsphere/object-types/esxi/esxi-slow`](../../ai-knowledge/vsphere/object-types/esxi/esxi-slow.md), step 3.2, the host against its peers.
- Cause chain: unbalanced channels reduce the memory bandwidth. Each access that misses the CPU cache can take longer. No page fault occurs.
- Counter: no memory wait counter. The time shows as more Run time for the same work, on every VM of the host.
- Flat counter: a flat VM Memory Latency says nothing about DIMM population.
- Wait or cause: a slower access in the hardware, for the whole host.
- Finding (judgement, high): the step cannot explain the symptom, and the flow reaches it only when the host reclaims memory, which is unrelated.
- Finding (sourced, high): the configuration fact is right: balance the channels and the sockets. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 14.
- Proposed change: add DIMM population and the BIOS memory settings to the comparison with the peers.

### 2.6 Failing DIMM
- Verdict: move to [`vsphere/object-types/esxi/esxi-slow`](../../ai-knowledge/vsphere/object-types/esxi/esxi-slow.md): the hardware health to step 1.1 with the alerts, and the log lines to step 4.2.
- Cause chain: the hardware corrects memory errors and interrupts a CPU for each. In a storm, the CPUs stop for short times, and ESXi can retire pages.
- Counter: memory error lines in vmkernel.log and the hardware health of the host. The CPU use of the host can rise.
- Flat counter: no error lines clear the DIMM.
- Wait or cause: a cause of CPU stalls. It is no memory shortage.
- Finding (judgement, high): the check is behind the Latency gate and the state gate. A failing DIMM raises neither, so the flow never reaches it in the case it is for.
- Finding (search summary, medium): the log term is `ApeiPageRetire`. Evidence: [434881](https://knowledge.broadcom.com/external/article/434881).
- Proposed change: move the check and add the log term. A Level 3 flow has no log step.
- Action check: replacing a DIMM needs maintenance mode and a host that is powered off. Add this.

### 2.7 Cluster headroom and balance
- Verdict: change.
- Cause chain: DRS places the VMs. One full host among hosts with free memory is a placement problem. Many full hosts are a capacity problem.
- Counter: ESXi Memory State and Consumed (%) of each host.
- Flat counter: peers with the same use mean that the cluster is short.
- Wait or cause: a cause, at the cluster.
- Finding (judgement, medium): "hotter" names no counter.
- Finding (judgement, high): no step gives an action for real host pressure.
- Proposed change: read the state and Consumed (%) of the peers. Add the actions: move VMs with vMotion to a host with free memory, which works at once; reduce oversized VMs, which needs a power-off; add memory or hosts, which takes longest.
- Hand-off: [`vsphere/technology/memory/cluster-memory-slow`](../../ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md) matches the signal, unless that flow opened this one.

## Metadata
- Remove [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md), `memory-hardware` and `bios-settings` from `internal_derive` with the moved steps, and the two unused sections from `source.path`.
- Add the VM and the resource pool memory flows.
