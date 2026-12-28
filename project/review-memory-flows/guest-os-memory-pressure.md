# Review of Guest OS memory is under pressure

Flow: [`guest-os/memory/guest-os-memory-pressure`](../../ai-knowledge/guest-os/memory/guest-os-memory-pressure.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: steps 1, 2, 3 and 4, and their order. Kept as it is: none as a whole. The Linux reading of `avg10`, MemAvailable and huge page compaction stays.
- Takes over: the check of guest paging under a balloon, from step 1.2 of [VM Memory slow](vm-memory-slow.md).
- Main fault: step 3 names a leak before step 4 has read the balloon. Under a growing balloon, In Use grows in the same way.

## Steps

### 1 Paging, disk queue and Linux memory pressure
- Verdict: change.
- Cause chain: an application touches a page that the guest has dropped or paged out. The guest reads it from disk, and the thread waits.
- Counter: page-in, pages per second, owned by the Guest OS. Linux also has the memory pressure `avg10`, percent of time.
- Flat counter: no page-in and no memory pressure mean that memory costs the application no time now.
- Wait or cause: a wait, in the Guest OS realm.
- Finding (sourced, high): the step names no Windows counter. Use Memory\Pages Input/sec and Memory\Page Reads/sec. They include program files and mapped files. Evidence: [Microsoft Learn](https://learn.microsoft.com/troubleshoot/windows-client/performance/how-to-determine-the-appropriate-page-file-size-for-64-bit-versions-of-windows).
- Finding (sourced, high): Linux `si` leaves out page cache that is read again. `workingset_refault_file` counts it. Evidence: [Linux kernel, control group v2](https://docs.kernel.org/admin-guide/cgroup-v2.html).
- Finding (judgement, medium): the condition "with a high disk queue" misses paging on a fast disk. Each hard fault still stops its thread, and a fast disk keeps the queue short. A high queue makes the case stronger and is no condition.
- Finding (judgement, medium): `avg10` above 0 is too sensitive, because one short stall gives a value above 0. Compare it with the time when the application was well.
- Proposed change: Windows: page-in clearly above its usual level in the slow period → next step. Linux: `avg10`, `pswpin` or a refault counter clearly above its usual level → next step. The queue is supporting evidence.
- Hand-off: "Otherwise → stop" needs an end. Return to the flow that opened this one. For step 1.2 of VM Memory slow, the result is that the balloon is clear.

### 2 Commit, page file and available memory
- Verdict: change, and make it step 3.
- Cause chain: the guest has promised more memory than it has. It pages, or an allocation fails.
- Counter: Windows % Committed; Linux MemAvailable, KB.
- Flat counter: enough available memory with page-in points to file reads, compaction or a balloon that came and went.
- Wait or cause: a cause, in the Guest OS realm.
- Finding (sourced, high): the size of the guest swap is missing. With ballooning, it must be at least the configured memory minus the reservation, or the guest can fail. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1874.
- Proposed change: add the check of the guest swap size. Keep the rest.

### 3 Application
- Verdict: change, and make it step 4.
- Cause chain: a process keeps memory that it no longer needs, or reserves a large block at its start.
- Counter: the memory of each process over time.
- Flat counter: processes that stay flat while In Use grows point to the balloon or to a driver.
- Wait or cause: a cause, in the application.
- Finding (sourced, high): "In Use growing steadily is a leak" is wrong under a balloon. The pages of the driver count as In Use. Evidence: [`vsphere/technology/memory/concepts/ballooning`](../../ai-knowledge/vsphere/technology/memory/concepts/ballooning.md), section Capacity impact.
- Finding (judgement, medium): In Use also grows with normal load. A leak keeps growing when the load falls.
- Proposed change: a leak is one process that grows steadily, also at constant load, while the balloon does not grow. Action: restart the process, which helps until it grows again, and ask the application owner for the fix.

### 4 Memory taken by the VM
- Verdict: change, and make it step 2.
- Cause chain: ESXi takes guest memory through the balloon, or swaps pages below the guest.
- Counter: VM Memory Ballooned and Swapped, KB, owned by the VMkernel.
- Flat counter: both at 0 in the slow period put the cause inside the guest.
- Wait or cause: a cause, set by the host, for the wait of step 1.
- Finding (search summary, medium): the driver does not know which pages the guest has pinned, so a guest with much pinned memory can run out of memory under a balloon. Evidence: [340369](https://knowledge.broadcom.com/external/article/340369), an old article.
- Finding (judgement, high): the step must come before the application step, for the reason above.
- Finding (judgement, high): the condition is the first level of the Ballooned row. Step 1 has already found page-in, so any balloon that grew before it matters.
- Finding (judgement, high): after the change, [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md) opens this flow and this flow opens it. Nothing stops the loop.
- Proposed change, as step text:
  - Read VM Memory Swapped and its swap-in rate. If pages are swapped in, ESXi took them below the guest, and the VM waits. Open the VM flow.
  - Read VM Memory Ballooned in the slow period, and compare the page-in of step 1 with the time before the balloon grew.
  - If page-in rose when or after the balloon grew, the balloon hurts the guest. Open the VM flow at phase 2, which finds why ESXi ballooned the VM.
  - If page-in is flat, the balloon costs nothing now. Do not act on it.
  - If page-in is high and did not change with the balloon, the guest is short of memory by itself. Continue in the guest.
- Hand-off: if step 1.2 of VM Memory slow opened this flow and the balloon hurts the guest, continue at phase 2 of that flow. Do not repeat its phase 1. In every other case, return to step 1.2 of that flow with the result that the balloon is clear, and go on with its other steps. Its step 1.1 reads the wait for swapped pages. Do not open this flow again.
- Action check: "size it" leads to more memory for the VM. With memory hot-add, the virtual NUMA layout is off (search summary of [311579](https://knowledge.broadcom.com/external/article/311579), medium), and a host under pressure then reclaims more. Add both costs.

## Format
- The flow is in the older numbered form with `Reason:` lines. The builder converts it to the phase form of the [flow standard](../knowledge-rules/flow-standard.md) in the same change: phase 1 has steps 1 and the balloon, phase 2 has the memory size and the application.
- The parent flows [`guest-os/system/troubleshooting/ms-windows-slow`](../../ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md) and [`guest-os/system/troubleshooting/linux-os-slow`](../../ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md) open this flow from their step 2.2. That hand-off is right and stays.
