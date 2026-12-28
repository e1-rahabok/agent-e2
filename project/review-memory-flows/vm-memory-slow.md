# Review of VM Memory slow

Flow: [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Moved in part: the guest paging check of 1.2 goes to the Guest OS memory flow.
- Changed: 1.1, 1.2, 1.3, 2.1, 2.1.1, 2.2, 2.3, 2.4, 2.5. Moved out: 2.6. Kept as it is: none.
- Main fault: phase 1 is titled "The waits of the VM" and lists the balloon as one of them. The balloon is a cause of a wait inside the Guest OS.

## Phase 1: Problem

### 1.1 Latency
- Verdict: change.
- Cause chain: a vCPU touches a page that ESXi has taken away. The second-level page table has no entry, so the CPU exits to the VM monitor. The VMkernel reads the page from the swap file or decompresses it. The vCPU is blocked until the page is back.
- Counter: VM Memory Latency, percent of time, owned by the VMkernel. The swap-in rate and the decompression rate, in KBps, move with it.
- Flat counter: no vCPU waits for a swapped or compressed page. It says nothing on the balloon, on NVMe fetches or on remote memory.
- Wait or cause: a wait, in the VM realm.
- Finding (sourced, high): the limit is the row `VirtualMachine/Memory Wait`, which is Memory Contention plus NVMe wait. The step compares Latency alone with it. Evidence: [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml).
- Finding (sourced, high): the last bullet ends with "stop" and names no next flow. Evidence: [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md), step 1.1. A VM with no memory wait can still have a guest that is short of memory.
- Proposed change: compare Latency plus NVMe wait with the row. On a host without tiering, NVMe wait is 0.
- Hand-off: if 1.1, 1.2 and 1.3 are all clear, memory below the guest is not the cause. Return to the parent flow.

### 1.2 Balloon
- Verdict: change. The check of guest paging moves to [`guest-os/memory/guest-os-memory-pressure`](../../ai-knowledge/guest-os/memory/guest-os-memory-pressure.md). This step keeps one reading and the hand-off.
- Cause chain: the VMkernel sets a balloon target. The driver in the guest allocates and pins pages. The guest gives free pages, then drops cache, then writes pages to its own swap. Later an application needs a dropped or paged-out page, and the guest reads it from its virtual disk. The application waits for that read.
- Counter: guest page-in and cache re-reads, owned by the Guest OS, in pages per second. VM Memory Ballooned, in KB, shows only that the cause exists.
- Flat counter: VM Memory Ballooned at 0 in the slow period clears the balloon. A balloon with flat guest page-in is no problem now.
- Wait or cause: the balloon is a cause, set by the host. The wait is in the Guest OS realm. ESXi sees only more reads on the virtual disk.
- Finding (judgement, high): the wait belongs to the flow of the realm that measures it. The Guest OS memory flow already reads paging in its step 1 and the balloon in its step 4. The same check here is a duplicate, and it sits under the title "The waits of the VM".
- Finding (sourced, high): the step says "the paging of the Guest OS" and names no counter and no direction. Page-out happens while the balloon grows and is the guest giving pages up. Page-in is the wait. Evidence: [`vsphere/technology/memory/concepts/ballooning`](../../ai-knowledge/vsphere/technology/memory/concepts/ballooning.md), section Performance impact; [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 34, step d.
- Finding (judgement, high): the first level of the Ballooned row decides if the step goes on. The size of the balloon does not measure harm. A small balloon in a full guest hurts, and a large one in an idle guest does not.
- Proposed change, as step text:
  - Read VM Memory Ballooned. If it is 0 in the slow period, this step is clear.
  - If it is above 0, the balloon can slow the guest, also when Latency is low. Open the Guest OS memory flow. It finds out if the guest pages because of the balloon. If it returns with no such paging, this step is clear.
  - If the Guest OS memory flow opened this flow because of the balloon, leave this step out. → phase 2, which finds why ESXi ballooned the VM.
  - If nobody can read the guest, say that the harm is unknown. More virtual disk reads at the same time is weak evidence.
- What stays in this flow: the causes of the balloon, in steps 2.2, 2.3 and 2.4, and the driver, in step 2.5. The host sets the balloon, so the guest cannot find its cause.
- Hand-off: missing today. The Level 1 chart draws the relationship from VM to Guest OS (`vm-gos`), so an arrow is allowed.

### 1.3 NVMe wait on a tiered host
- Verdict: change.
- Cause chain: a vCPU touches a page on the NVMe tier. The CPU cannot read NVMe directly, so a page fault stops the vCPU until the VMkernel has fetched the page into DRAM.
- Counter: NVMe wait, percent of vCPU time, calculated from the NVMe read bandwidth of the VM and the read latency of the host.
- Flat counter: no page came back from NVMe. NVMe consumed can still be high, with cold pages.
- Wait or cause: a wait, in the VM realm.
- Finding (judgement, high): "above 0" sends almost every VM on a tiered host to phase 2. One cold page is enough. The row `VirtualMachine/Memory Wait` already has bands for this wait.
- Finding (judgement, high): NVMe wait has one cause, the tiering, so phase 2 has nothing to find. The flow already leaves out most of phase 2 for this case and reaches the decision tree only through step 2.4.
- Proposed change: compare Latency plus NVMe wait with the row. If the sum is not green and NVMe wait is part of it, open the decision tree from this step.
- Hand-off: [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md), moved from step 2.4.

## Phase 2: Cause
- Finding (judgement, high): when the balloon alone opens the phase, from the Guest OS memory flow, step 2.1 has nothing to show, because no page was swapped or compressed. Say so: do 2.2, 2.3 and 2.4.

### 2.1 Swap-in rate and decompression rate
- Verdict: change.
- Cause chain: as in 1.1. The two rates split the wait by its source: a disk read, or CPU work in the VMkernel.
- Counter: swap-in rate and decompression rate, KBps, owned by the VMkernel.
- Flat counter: with Latency high and both rates 0, the reading is wrong or the period differs. Read the 20-second peak of the same window. A small rest of Latency is the break of a shared page on a write.
- Wait or cause: a wait. The reclamation that took the page is the cause, and it can be days old.
- Finding (sourced, high): the citation is wrong. The section Delete Swap Files ([vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1876) is about files that a failed host left behind. The right source is `sched.swap.persist`, default False, on p. 1944: the swap file is deleted at power-off.
- Finding (judgement, high): the power cycle comes before the cause. While a limit or host pressure remains, ESXi swaps the same VM again after the power-on.
- Finding (judgement, high): the decompression rate is read and leads to nothing.
- Finding (third-party source, medium): the unswap command exists, `localcli --plugin-dir=/usr/lib/vmware/esxcli/int vm process unswap`. [The article](https://www.yellow-bricks.com/2016/06/02/memory-pages-swapped-can-unswap/) calls it internally supported and at your own risk. In its test, during the unswap of 12 GB, 3.5% of pings took 10 ms or more and 0.5% dropped. Without the unswap, the same two VMs had 0.29% and 0.21%. That the swap file keeps its size is judgement: ESXi creates the file at full size.
- Proposed change, as step text:
  - Swap-in above 0 → step 2.1.1.
  - Only decompression above 0: the wait is short for each page and costs CPU. Skip 2.1.1. The cause is in 2.2, 2.3 or 2.4.
  - Action: first remove the cause that 2.2, 2.3 or 2.4 finds. The pages then come back one by one, each with one wait. If swap-in still hurts after that, power off the VM and power it on in a maintenance window. The cost is an outage of the VM.
  - Replace the unswap bullet: the command is unsupported, can pause the VM and is no routine action.

### 2.1.1 Storage of the swap file
- Verdict: change.
- Cause chain: a swap-in is one read from the datastore that holds the swap file. The latency of that datastore is the length of the wait.
- Counter: the swap-in rate from 2.1, with the read latency of the datastore in ms.
- Flat counter: without swap-in, the datastore does not matter.
- Wait or cause: it lengthens a wait. The cause is the reclamation.
- Finding (sourced, high): "faster storage, such as the host swap cache" is wrong. The host cache is a separate mechanism and cannot be a swap file location. ESXi still creates the regular swap file. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 35.
- Finding (sourced, high): the host cache manager is deprecated as of vSphere API 9.0 and the 9.1 reference still says so. Evidence: [host cache manager](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/vim.host.CacheConfigurationManager.html). That memory tiering replaces it is judgement, high: the reference names no direct replacement and suggests the tiering interface.
- Finding (judgement, medium): a new location does not move the file of a running VM. It applies at the next power-on, or when a vMotion copies the file to a host with another location. Evidence: [`vsphere/technology/memory/configuration/host-level-swapping`](../../ai-knowledge/vsphere/technology/memory/configuration/host-level-swapping.md), section Swap space per host.
- Proposed change: remove the host cache. Keep the order local SSD, remote SSD, fastest storage left, and no thin-provisioned storage. Add when the change applies, and that a local swap file can slow vMotion (p. 36). State that faster storage shortens the wait and leaves its cause. For a new design from 9.0, name [`vsphere/technology/memory/concepts/memory-tiering`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-tiering.md) in place of the host cache. It is a design change, so it is no action for the slow VM of today.
- Hand-off: missing. If the datastore is slow for other reads too, open [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md), as the ESXi flow does with its storage flow.

### 2.2 Memory limit
- Verdict: change.
- Cause chain: the limit caps the physical memory behind the VM. The guest does not see it and fills its configured memory. ESXi takes the excess by balloon, then compression, then swap, on a host with free memory too.
- Counter: VM Memory Consumed against the configured limit, KB, owned by the VMkernel. Ballooned, Compressed or Swapped rises with it.
- Flat counter: Consumed below the limit and nothing reclaimed clears the limit.
- Wait or cause: a cause, in the VM realm.
- Finding (judgement, high): "Very high consumption can cause VM Memory Latency" is wrong. Consumed is memory that the VM has. A page that is in memory causes no wait.
- Finding (judgement, high): "no limit and Consumed flat → limit of the pool" is wrong for every VM that has touched all its memory. Its Consumed is flat at the configured size.
- Finding (sourced, high): a limit below the configured memory is needed for this step to matter. Free host memory with high swap or balloon points to a limit of the VM or its pool. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2037.
- Proposed change, as step text:
  - A configured limit at or above the configured memory is not the cause.
  - If Consumed is flat at a limit below the configured memory, and the VM has ballooned, compressed or swapped memory, the limit is the cause.
  - If the VM has no limit, Consumed is flat below the configured memory, the VM has reclaimed memory and the host state is High or Clear, look for a limit on the pool or a parent.
- Action check: the limit can be raised on a running VM. The pages come back when the guest touches them, so the wait ends slowly. The VM then takes more host memory: read the free memory of the host first. A search summary of [374743](https://knowledge.broadcom.com/external/article/374743) adds a reload of the VM configuration.
- Hand-off: [`vsphere/technology/memory/resource-pool-memory-slow`](../../ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md) matches the signal after the change.

### 2.3 Shares and reservation against other VMs
- Verdict: change.
- Cause chain: when the memory that is asked for exceeds the supply, ESXi gives each VM a target from its shares, its working set, its reservation and its limit. A VM above its target loses pages.
- Counter: none of its own. The evidence is that this VM is reclaimed and its siblings are not, with the shares and the reservation of each.
- Flat counter: with nothing reclaimed, shares and reservation have no effect.
- Wait or cause: a cause, in the VM realm.
- Finding (sourced, high): the step compares the VM with "the other VMs of the host". Shares count among siblings under one parent, between the reservation and the limit. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1825.
- Finding (judgement, medium): "Shares act only when the host is short of memory" is incomplete. A pool at its limit is short too and divides by shares while the host has free memory.
- Finding (sourced, high): the size and the cost of the reservation are missing. At least the active working set reduces swapping, and the full memory ends it. The effect on a running VM is gradual. Fewer VMs then fit on the host. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 36.
- Proposed change: split the step into three readings: shares among siblings, reservation against the active working set, idle memory. Add the cost and the timing of the reservation. For the right-size action, add that less configured memory needs the VM powered off.

### 2.4 Host memory pressure
- Verdict: change.
- Cause chain: free host memory falls below the Soft threshold. The VMkernel reclaims from the VMs that are above their target.
- Counter: ESXi Memory State, owned by the VMkernel, and the free memory of the host.
- Flat counter: High or Clear means that the host is not the cause now.
- Wait or cause: a cause, in the VMkernel.
- Finding (sourced, high): the step never reads the state. It reads what other VMs hold, which can be days old. Evidence: [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md), step 2.4; [`vsphere/technology/memory/metrics/virtual-motherboard/ballooned`](../../ai-knowledge/vsphere/technology/memory/metrics/virtual-motherboard/ballooned.md), section Meaning.
- Finding (judgement, high): "swap out and no swap in: the pressure is in the past" is reversed. A swap-out rate above 0 is reclamation now. Swapped memory with no rate is the past.
- Finding (judgement, high): the step contradicts the ESXi flow. It opens that flow when other VMs hold reclaimed memory, and that flow stops when the state is High or Clear.
- Finding (sourced, high): "does not always count" contradicts step 1.1, which says that Latency does not count NVMe fetches. Step 1.1 is right. Evidence: [`vsphere/technology/memory/metrics/virtual-motherboard/latency`](../../ai-knowledge/vsphere/technology/memory/metrics/virtual-motherboard/latency.md).
- Proposed change: use the table in [README.md](README.md), section Common reading of the host state. Move the tiering bullet to step 1.3.
- Hand-off: [`vsphere/technology/memory/esxi-memory-slow`](../../ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md), only for Soft, Hard or Low in the slow period.

### 2.5 Balloon driver
- Verdict: change.
- Cause chain: without a working driver, ESXi cannot ask the guest for pages. It compresses and swaps pages without knowing which ones the guest uses, so more of them are touched again.
- Counter: Swapped or Compressed above 0 with Ballooned 0 is a hint only. Pressure in the past leaves the same picture, because the balloon deflates and swapped pages stay out. The state of the driver is the proof. In esxtop, `MCTL?` shows Y or N, and `MCTLSZ` against `MCTLMAX` shows a balloon at its ceiling.
- Flat counter: with nothing swapped or compressed, the driver has no effect on this problem. Leave the finding to the health check.
- Wait or cause: it makes a wait worse. The cause of the reclamation is a limit or host pressure.
- Finding (sourced, high): "the missing driver is the cause" overstates. It explains swap in place of balloon. Steps 2.2 and 2.4 explain why ESXi reclaims. Evidence: [`vsphere/technology/memory/concepts/swap-and-compression`](../../ai-knowledge/vsphere/technology/memory/concepts/swap-and-compression.md), section Swap instead of ballooning.
- Finding (sourced, high): "VMware Tools installs the driver" holds for Windows. On Linux the driver is the kernel module `vmw_balloon`. Evidence: [313773](https://knowledge.broadcom.com/external/article/313773) by search summary, [kernel source](https://github.com/torvalds/linux/blob/master/drivers/misc/vmw_balloon.c) read.
- Finding (sourced, high): four more states exist: deactivated, not running (the guest boots), too slow for the demand, and at its maximum size. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1873.
- Finding (sourced, high): a sixth state exists on Linux: the kernel is built without the module. Evidence: [source note on the balloon driver](../sources/vmware_tools_and_linux_memory_balloon_driver_vmw_balloon_technical_architecture.md), section 4; the [kernel build option](https://github.com/torvalds/linux/blob/master/drivers/misc/Kconfig) `VMWARE_BALLOON` is optional.
- Proposed change, as step text:
  - Do this step only when Swapped or Compressed is above 0.
  - Find the state: never installed, not built into the Linux kernel, deactivated (`sched.mem.maxmemctl` is 0), not running, too slow, or at its maximum of 65% of configured memory.
  - Windows: read the status of VMware Tools. Linux: `lsmod | grep vmw_balloon`. If it shows nothing, search for `vmw_balloon` in `/lib/modules/$(uname -r)/modules.builtin`, because a built-in driver is not in `lsmod`.
  - Linux, too slow: `current` stays below `target` in `/sys/kernel/debug/vmmemctl`. Root access is needed.
  - Action, Windows: install or repair VMware Tools. Action, Linux: load `vmw_balloon` and remove it from any blacklist. If the kernel has no such module, use a kernel of the distribution that has it, or reserve the active working set of the VM. Action, deactivated: remove `sched.mem.maxmemctl` with the VM powered off.
  - The driver helps the next reclamation. Pages that are already swapped stay out.
- Confidence of the Linux commands: medium. The names are in the kernel source and in the source note, and no lab test was done.

### 2.6 Remote memory across NUMA nodes
- Verdict: move to [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md), step 2.3.
- Cause chain: a vCPU reads memory of another NUMA node. The page is in memory and mapped, so no page fault occurs. The instruction takes longer in the hardware. The vCPU stays in the Run state.
- Counter: N%L (local memory, percent) and NRMEM (remote memory, MB) in esxtop. The time shows as more Run time for the same work.
- Flat counter: N%L at 100% clears remote memory. VM Memory Latency is flat in both cases.
- Wait or cause: a slower access in the hardware. No memory wait counter moves.
- Finding (sourced, high): the step cannot explain the symptom of this flow, because VM Memory Latency counts page faults. Evidence: [`vsphere/technology/memory/metrics/virtual-motherboard/latency`](../../ai-knowledge/vsphere/technology/memory/metrics/virtual-motherboard/latency.md), section Mechanism.
- Finding (sourced, high): the CPU Hot Add text is wrong for virtual hardware 20 and later. The virtual NUMA layout is off there too by default. It stays only with `numa.allowHotadd` set to TRUE. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), pp. 1028 and 1940; [321931](https://knowledge.broadcom.com/external/article/321931) and [313375](https://knowledge.broadcom.com/external/article/313375) by search summary.
- Finding (judgement, high): the CPU flow already reads N%L, NRMEM and NMIG in step 2.3, so the step here is a duplicate. That step has two gaps. Its Hot Add line has no exception for `numa.allowHotadd`. It is also reached only when Ready, Co-stop or Overlap is not green, and remote memory raises none of the three.
- Proposed change: delete step 2.6 here. In the CPU flow, add the exception, and let a VM that is larger than one NUMA node reach step 2.3 also when step 1.2 is green.

## Metadata
- Remove [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md), the NUMA files and the esxtop file from `internal_derive`, unless a changed step links them. The driver step links esxtop.
- Remove "Log lines" and "Known bug search terms" from `source.path`, and replace "Delete Swap Files (p. 1876)" with "sched.swap.persist (p. 1944)".
- Add the Guest OS memory flow to `internal_derive`.
