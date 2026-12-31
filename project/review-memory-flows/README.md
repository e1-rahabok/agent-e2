# Review of the memory flows

One file for each flow, written with the [flow review method](../knowledge-rules/flow-review.md). The review changes no flow. The builder applies the proposed changes in a later pull request, and a separate reviewer checks each changed step.

The step numbers in these files are those of the flows when they were reviewed. The Level 2 flows have since moved to the sections of R-E2-105, so a step of a parent flow has a new number: read the step by its name.

## Review files
- VM Memory slow: [vm-memory-slow.md](vm-memory-slow.md).
- ESXi Memory slow: [esxi-memory-slow.md](esxi-memory-slow.md).
- Cluster Memory slow: [cluster-memory-slow.md](cluster-memory-slow.md).
- Resource pool Memory slow: [resource-pool-memory-slow.md](resource-pool-memory-slow.md).
- VM folder is slow, memory part: [vm-folder-slow.md](vm-folder-slow.md).
- Guest OS memory is under pressure: [guest-os-memory-pressure.md](guest-os-memory-pressure.md).
- Decision tree on memory overcommit: [is-overcommit-affecting-vm.md](is-overcommit-affecting-vm.md).
- Decision tree on memory tiering: [is-memory-tiering-slowing-host.md](is-memory-tiering-slowing-host.md).
- Memory steps of the VM, ESXi, cluster and resource pool flows: [parent-flows.md](parent-flows.md).

## Steps by verdict

| Flow | Change | Move or remove | Keep |
|---|---|---|---|
| VM Memory slow | 9 | 1 | 0 |
| ESXi Memory slow | 7 | 2 | 0 |
| Cluster Memory slow | 9 | 0 | 0 |
| Resource pool Memory slow | 6 | 1 | 0 |
| VM folder is slow | 2 | 0 | 7 |
| Guest OS memory | 4 | 0 | 0 |
| Tree on overcommit | 3 | 1 | 0 |
| Tree on tiering | 6 | 0 | 1 |

- Nearly every step changes because the shared faults below touch most of them. Many changes are one condition, one counter name or one action.

## Reading a review file
- Each step has the same fields: verdict, cause chain, counter, flat counter, wait or cause, findings, proposed change, hand-off and action. A field that has nothing to say is left out.
- Verdict: keep, change, move or remove.
- "Sourced" means that a vendor document, the kernel source or a knowledge file states the fact. "Judgement" means that the reviewer derived it from the mechanism.
- "Search summary" marks a Broadcom article that needs a sign-in. The reviewer read only the summary that a search gave. Confidence is medium at most.
- Confidence is high, medium or low.

## Faults found in more than one flow
1. The balloon is read as a wait. The balloon is a cause: the wait is the guest's read of a page that it gave up. The flows for the VM, the host, the cluster and the pool all miss the guest counter. The check of guest paging goes to the Guest OS memory flow, and the other flows send the reader there. Why ESXi ballooned the VM stays with the VM and the host flows.
2. VM Memory Latency is compared alone with a limit that is defined as Memory Contention plus NVMe wait. On a tiered host the first step reads green while VMs wait. The four flows and their parents have this fault.
3. The host state High or Clear ends the search. Three causes exist in that state: a limit, pages reclaimed in the past, and fetches from NVMe. Today some of these cases reach no next flow.
4. Amounts are read as if they were happening now. Ballooned, Compressed and Swapped are what is held. The rates and the targets show the present.
5. A slow component is listed as a cause of memory wait, although it raises no memory wait counter: remote memory across NUMA nodes, DIMM population, a failing DIMM.
6. Host cache is recommended. It is deprecated from vSphere 9.0 (sourced), and memory tiering replaces it (judgement, high).
7. The metadata of the four Level 3 flows lists [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md) in `internal_derive`, and the sections Log lines and Known bug search terms in `source.path`. No step uses them, because a Level 3 flow has no log step and no bug step.

## Common reading of the host state
Use one table in every flow that reads ESXi Memory State, so that the flows cannot contradict each other. Read the state of the slow period, because the present state can differ.

| State in the slow period | Other signal | Cause | Next |
|---|---|---|---|
| Soft, Hard or Low | Any | Host pressure now | ESXi Memory slow |
| High or Clear | Balloon Target or Swap Target above 0 | A limit on the VM or a pool | Limit step |
| High or Clear | Targets 0, swap-in or decompression above 0 | Pages reclaimed in the past | Swap-in step |
| High or Clear | NVMe wait above 0 | Fetches from the NVMe tier | Tiering decision tree |

- Sourced: the states and their actions, [`vsphere/technology/memory/concepts/host-memory-states`](../../ai-knowledge/vsphere/technology/memory/concepts/host-memory-states.md); reclamation by a limit in the High state, [`vsphere/technology/memory/concepts/memory-limit`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-limit.md); free host memory with high swap or balloon means a limit, [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2037.
- Judgement, confidence medium: the use of the targets to tell a limit from the past. The balloon target follows the memory target of the VM, so it stays above 0 while a limit holds. A target can also be above 0 for a short time while the host leaves the Soft state. Swap Target above 0 alone is weaker evidence than a flat Consumed at the limit, so the limit step must confirm it.

## Guest counters of paging under a balloon
- Windows: Memory\Pages Input/sec (pages read from disk to resolve hard faults) and Memory\Page Reads/sec (the read operations). They include program files and mapped files, so a value above 0 is normal. Source: [Microsoft Learn, page file sizing](https://learn.microsoft.com/troubleshoot/windows-client/performance/how-to-determine-the-appropriate-page-file-size-for-64-bit-versions-of-windows).
- Linux: `pswpin` in `/proc/vmstat` (the `si` column of vmstat) for pages read back from swap; `workingset_refault_file` and `workingset_refault_anon` for pages that were evicted and read again. Each is a total since start, so read it two times and take the difference. Source: [Linux kernel, control group v2](https://docs.kernel.org/admin-guide/cgroup-v2.html).
- Linux: `avg10` in the `some` line of `/proc/pressure/memory` shows the time that tasks waited for memory.
- Page-out shows that the balloon took pages. Page-in shows that the guest wanted them back, and page-in is the wait.
- No vendor gives one limit for page-in. Compare it with the same VM before the balloon grew. The question on a field value is Q-E2-277 in [author-questions.md](../author-questions.md).
- ESXi sees none of these. It sees only more reads on the virtual disks.

## Vendor documents used
- The [source note on the balloon driver](../sources/vmware_tools_and_linux_memory_balloon_driver_vmw_balloon_technical_architecture.md). The section below lists what it adds and what to correct in it.
- [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), page numbers of the PDF built 2026-11-02, the copy in [`project/sources/`](../sources). A newer build of 2026-12-23 holds the same statements on every cited page, 13 to 23 pages later: p. 1371 is p. 1384 there.
- [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), revision 20260624.
- [vSphere Web Services API 9.1, memory counters](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/memory_counters.html) and [host cache manager](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/vim.host.CacheConfigurationManager.html).
- Broadcom knowledge base articles, by search summary: [321931](https://knowledge.broadcom.com/external/article/321931), [313375](https://knowledge.broadcom.com/external/article/313375), [311579](https://knowledge.broadcom.com/external/article/311579), [313773](https://knowledge.broadcom.com/external/article/313773), [374743](https://knowledge.broadcom.com/external/article/374743), [340369](https://knowledge.broadcom.com/external/article/340369), [434881](https://knowledge.broadcom.com/external/article/434881), [398210](https://knowledge.broadcom.com/external/article/398210).
- [Linux balloon driver source](https://github.com/torvalds/linux/blob/master/drivers/misc/vmw_balloon.c).

## Vendor statements that disagree
- Balloon driver on Linux. Performance Best Practices (pp. 33 and 55) puts the driver in VMware Tools. Article 313773 and the kernel source put it in the Linux kernel. The kernel source wins, because it is the code that runs.
- Host cache has been deprecated as of 9.0 with memory tiering as the replacement. The deprecation is sourced: the [API reference](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/vim.host.CacheConfigurationManager.html) says "Deprecated. as of vSphere API 9.0 with no direct replacement" and adds "you may consider using Memory Tiering APIs". The replacement is judgement, high. The documentation (p. 1371) still describes the setup and says that the function "will be deprecated in the future vSphere releases". Performance Best Practices (pp. 35-36) still recommends it. The API reference wins. That the two manuals lag behind is judgement, high.
- Host states. The API counter describes four threshold levels, and esxtop (p. 2156) lists high, soft, hard and low. The knowledge base has five, with Clear. The knowledge base wins: Clear changes the backing of new memory and reclaims nothing, so it reads the same as High in every flow.
- Overcommit with tiering. The documentation (p. 1870) says not to use overcommit with tiering. The knowledge base reads this as no allocation beyond DRAM plus NVMe. The knowledge base wins, because tiering exists to allocate more than DRAM.

## Source note on the balloon driver
The [source note on the balloon driver](../sources/vmware_tools_and_linux_memory_balloon_driver_vmw_balloon_technical_architecture.md) agrees with this review on the main point: on Linux the driver is a kernel module, independent of VMware Tools and open-vm-tools.
- It adds a driver state: some minimal or custom kernels are built without the module. See step 2.5 in [vm-memory-slow.md](vm-memory-slow.md).
- It adds a direct reading in the Linux guest: `target` and `current` in `/sys/kernel/debug/vmmemctl`. The [kernel source](https://github.com/torvalds/linux/blob/master/drivers/misc/vmw_balloon.c) confirms both names.

Correct these points before a knowledge file cites the note:
- Section 6, step 3: swap above 0 with a balloon of 0 does not prove a missing driver. Pressure in the past leaves the same picture, because the balloon deflates by itself and swapped pages stay out. `MCTL?` in esxtop shows the driver directly. Evidence: [`vsphere/technology/memory/concepts/ballooning`](../../ai-knowledge/vsphere/technology/memory/concepts/ballooning.md), section Ballooned vs compressed and swapped. Sourced, high.
- Section 6, step 3: `MEMCTL` is the total of the host. The balloon of one VM is `MCTLSZ`. Evidence: [`vsphere/tools/esxtop/memory`](../../ai-knowledge/vsphere/tools/esxtop/memory.md). Sourced, high.
- Section 6, step 2: the current driver has no `rate_alloc`, `rate_free`, `lock_fail` or `alloc_fail`. It prints failed locks beside `lock` and `batchLock`, and failed allocations as `allocFail`. Evidence: [kernel source](https://github.com/torvalds/linux/blob/master/drivers/misc/vmw_balloon.c). Sourced, high.
- Section 3.2: one batch holds 512 pages on x86, one 8-byte entry each in a 4 KB page, where the note says 256. Evidence: [kernel source](https://github.com/torvalds/linux/blob/master/drivers/misc/vmw_balloon.c). Sourced, high.
- Section 3.3: configured memory minus reservation is one ceiling, and 65% of configured memory is another. The smaller one holds. Judgement, high.
- Format: add the `Release:` line, the evidence tags and the `## Evidence` section that the [sources README](../sources/README.md) asks for.

## Statistics level
- At level 1, the default, vCenter keeps the history of the swap-in rate and the balloon. Latency, the decompression rate, Compressed, Swapped, the targets and the host state are level 2, so past values need VCF Operations or a higher level. Source: the API reference above.
- Proposed change: one line in the Symptom section of the four Level 3 flows that says where to read a past slow period.

## Corrections in other knowledge files
- [`vsphere/technology/memory/configuration/host-level-swapping`](../../ai-knowledge/vsphere/technology/memory/configuration/host-level-swapping.md), section Swap to host cache: say that it is deprecated from 9.0, that memory tiering replaces it, and that only a host that still has it configured uses it. Remove the line that recommends local SSD for it. The deprecation is sourced, high. The replacement is judgement, high.
- The same note, in one short line, where these files present host cache as a current layer: [`vsphere/technology/memory/concepts/host-memory-states`](../../ai-knowledge/vsphere/technology/memory/concepts/host-memory-states.md), [`vsphere/technology/memory/concepts/swap-and-compression`](../../ai-knowledge/vsphere/technology/memory/concepts/swap-and-compression.md), [`vsphere/technology/memory/concepts/memory-layers`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-layers.md), [`vsphere/technology/memory/concepts/memory-capacity`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-capacity.md) and [`vsphere/technology/memory/metrics/comparisons/vm-memory-metrics`](../../ai-knowledge/vsphere/technology/memory/metrics/comparisons/vm-memory-metrics.md). The counters stay, because vCenter and esxtop still show them. Judgement, high.
- [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../ai-knowledge/vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md), section Contents of VMware Tools: "Ballooning does not work without Tools" holds for Windows. On Linux the kernel module does it. Sourced, high.
- [`vsphere/tools/esxtop/memory`](../../ai-knowledge/vsphere/tools/esxtop/memory.md), section NUMA: "With CPU Hot Add, NUMA is off" needs the exception `numa.allowHotadd` on virtual hardware 20 or later. Sourced, high.
- [`vsphere/architecture/resource-controls`](../../ai-knowledge/vsphere/architecture/resource-controls.md), section Shares: add that a pool at its limit also divides its memory by shares while the host has free memory. Judgement, medium.
- [`vsphere/technology/memory/concepts/ballooning`](../../ai-knowledge/vsphere/technology/memory/concepts/ballooning.md): the poll interval of about one second is confirmed for Linux by the kernel source. The open review note can be closed for Linux. Sourced, high.

## Misconceptions to add
A flow has no Misconceptions section, so each one goes into the concept, metric or configuration file that owns the fact.
- [`vsphere/technology/memory/concepts/ballooning`](../../ai-knowledge/vsphere/technology/memory/concepts/ballooning.md): "The balloon is a wait" → the balloon is a cause. The wait is the guest's read of a page that it gave up. A balloon with no guest page-in costs nothing now.
- [`vsphere/technology/memory/metrics/virtual-motherboard/latency`](../../ai-knowledge/vsphere/technology/memory/metrics/virtual-motherboard/latency.md): "Remote NUMA memory raises VM Memory Latency" → a remote access causes no page fault, so the counter stays flat.
- [`vsphere/technology/memory/configuration/host-level-swapping`](../../ai-knowledge/vsphere/technology/memory/configuration/host-level-swapping.md): "Put the swap file on the host cache" → the host cache and the swap file location are two separate mechanisms. ESXi still creates the regular swap file.
- [`vsphere/technology/memory/concepts/memory-limit`](../../ai-knowledge/vsphere/technology/memory/concepts/memory-limit.md): "Consumed is flat, so a limit holds the VM" → a guest that has touched all its memory also has a flat Consumed, at its configured size.

## Order of work for the builder
1. The knowledge file corrections and the misconceptions, because the flows link to them.
2. VM Memory slow, then the Guest OS flow, because they hand off to each other.
3. ESXi, cluster and resource pool, then the two decision trees.
4. The memory lines of the parent flows and the VM folder flow.
5. [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md), step 2.3, takes over the NUMA check. See step 2.6 in [vm-memory-slow.md](vm-memory-slow.md).
- Run the retrieval check before and after. The questions that read these flows are in [screen_answer_check.yaml](../../benchmark/runner/screen_answer_check.yaml).
