# Windows is slow

## Symptom
- The application team says an application on Windows is slow. They see Windows counters (Task Manager, PerfMon), not vSphere or Kubernetes metrics, and they usually do not tell the Guest OS from the VM.
- First quantify the slowness in counters they can see. The Guest OS is a separate realm: it cannot see the VM's waits, and the VM cannot see Windows' queues.
- Started from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md), step 2.1, or from [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md) for one VM of a folder whose VMs are all slow. It ends with one of two verdicts: the wait is inside Windows, or it points below Windows to the VM.

## Flow
```mermaid
flowchart TD
  subgraph Symptom["1. Symptom"]
    S11["1.1 Quantify: what, when, how slow"]
  end
  subgraph Inside["2. Inside Windows"]
    S21["2.1 CPU: Processor Queue Length per processor high?"]
    S22["2.2 Memory: paging with disk queue, Committed"]
    S23["2.3 Disk: queue below the file system"]
    S24["2.4 Network: receive discards"]
    S25["2.5 File filter drivers: delay above the disk counters"]
    S26["2.6 File server: large cache flush"]
    S27["2.7 Virtualization-based security: on?"]
  end
  subgraph Verdict["3. Verdict"]
    S31["3.1 Wait inside Windows?"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27 ~~~ S31
  S21 -->|high| S211["2.1.1 CPU: why the queue"]
  S31 -->|started another way: no wait inside, or signs point below| TA["Users say the VM is slow"]
  click S211 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md" "Guest OS CPU queue is high" _blank
  click S22 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.1.1 follows 2.1 only.

### 1. Symptom

1.1 Quantify (Guest OS).
   - Ask which transaction is slow.
   - Ask how slow it is: the response time now, and the normal response time.
   - Ask when it is slow: at one time, on a schedule, or all the time. This is the slow period. Use it in every later step, in Windows and in vSphere.
   - Read the PerfMon counters of the slow period at their highest resolution. Do not use a daily average.

### 2. Inside Windows
Do this phase in every case. Do all the steps, also when one of them finds a cause.

2.1 CPU queue (Guest OS).
   - Read Processor Queue Length for each processor. See [`guest-os/cpu/metrics/run-queue`](../../cpu/metrics/run-queue.md), which also has the bands.
   - If the queue is high, → step 2.1.1. Reason: Windows leaves the running threads out of the queue, so any queue that lasts means that threads wait for a vCPU.

2.1.1 Why the queue (Guest OS).
   - Do this step only when CPU queue is high.
   - Open the Guest OS CPU flow → [`guest-os/cpu/guest-os-cpu-queue-high`](../../cpu/guest-os-cpu-queue-high.md). It reads the time of each vCPU, the kernel and driver work, and the context switch rate.
   - If every vCPU is busy, that flow also opens the VM flow. Reason: Windows cannot see that a vCPU waits for a physical thread.

2.2 Memory (Guest OS).
   - Open the Guest OS memory flow → [`guest-os/memory/guest-os-memory-pressure`](../../memory/guest-os-memory-pressure.md). It reads paging, % Committed and the page file. For the Windows facts, see [`guest-os/memory/windows-memory`](../../memory/windows-memory.md).
   - If the balloon takes guest memory, that flow also opens the VM flow.

2.3 Disk (Guest OS).
   - Read the current and the average disk queue length, and Avg. Disk sec/Transfer. See [`guest-os/storage/disk-queue`](../../storage/disk-queue.md).
   - If Avg. Disk sec/Transfer is high and the virtual disk latency of the VM is low, the IO waits inside Windows, between the partition manager and the virtual disk. An example is an IO that waits for a free slot of the PVSCSI adapter. This wait is before the IO reaches the virtual disk of the VM.
   - A normal Avg. Disk sec/Transfer does not prove that the application gets fast IO. Reason: the counter starts at the partition manager, below the file system and the file filter drivers. Step 2.5 checks the layers above the counter.
   - If there is a queue and the IOPS is low, each IO takes a long time. Reason: queue = IOPS × latency.
   - If the queue is high and the VM disk latency is high, the wait is below Windows: in the VM and its storage.

2.4 Network (Guest OS).
   - Read the receive drops of the VM on the VMXNET3 vNIC: VM Network Packets Dropped, receive. On the host, read the count of running out of buffers in vsish `rxSummary`.
   - If there are receive drops, the receive ring of the guest is full. The cause and the fix are inside Windows: the ring size, or the CPU that drains the ring.
   - No Windows counter is confirmed to have the ring-full count. See [`vsphere/technology/network/concepts/packet-drop-accounting`](../../../vsphere/technology/network/concepts/packet-drop-accounting.md) and the flow [`vsphere/technology/network/vm-network-slow`](../../../vsphere/technology/network/vm-network-slow.md).

2.5 File filter drivers (Guest OS).
   - A file filter driver sees each file request before the file system does. Antivirus, backup and encryption products install one. The delay of a file filter driver is above the point where Windows collects the disk counters, so the counters of step 2.3 do not show it. See [`guest-os/storage/windows-storage-io-path`](../../storage/windows-storage-io-path.md).
   - Read the IO time that the application reports in the slow period.
   - For SQL Server, read `sys.dm_io_virtual_file_stats` two times: at the start and at the end of the slow period. Reason: its values are totals since the SQL Server service started, so one reading is not the latency of the slow period.
   - For each file, subtract the first reading from the second. Divide the difference of `io_stall` by the difference of `num_of_reads` plus `num_of_writes`. The result is the average time of one IO, in milliseconds. If the slow period is over and there are no two readings, take them in the next slow period.
   - Compare the IO time of the application with Avg. Disk sec/Transfer, for the same volume and between the same two times. The counter is in seconds.
   - If the application reports slow IO and Avg. Disk sec/Transfer is normal, a file filter driver is the likely cause.
   - If the application reports slow IO and Avg. Disk sec/Transfer is high too, use the result of step 2.3.
   - If the application does not report its IO time, this comparison is not possible. List the file filter drivers, and test them as below.
   - To list the file filter drivers and their volumes, run `fltmc instances` in a command prompt with administrator rights. Search the altitude of each driver in the Microsoft list of allocated filter altitudes. It names the vendor and the type of product.
   - Ask the owner of the product if the data files of the application are excluded from the scan, as the vendor of the application recommends.
   - To prove the cause, measure the slow transaction of step 1.1 on a test copy of the VM, with and without the driver. Do not turn the antivirus off in production.

2.6 Large cache flush (Guest OS).
   - Do this step only for a file server that receives writes from remote clients.
   - Ask if the slowdowns come from time to time, while a remote client writes a large amount of data.
   - If they do, a flush of the file cache is a possible cause. It is not proof. Reason: Windows keeps the writes in memory, and writes a large amount to disk when a limit is reached. The client waits for that write.
   - Read the version of Windows. The limit and its setting differ before and after Windows Server 2016. See [`guest-os/memory/windows-memory`](../../memory/windows-memory.md), section Large cache flush on a file server.
   - Microsoft names no disk counter and no counter value as the sign of this flush.
   - To test the cause on Windows Server 2016 or later, raise the limit in steps, as Microsoft advises, and measure the same remote write after each step. Each step needs a restart of Windows, so agree the time with the owner of the file server. If the slowdowns stop, the flush was the cause.
   - Before Windows Server 2016, this limit for remote writes does not exist, so this test is not possible.
   - If the VM disk latency is high in the slow period, also check the storage below Windows. Reason: slow storage makes the flush longer.

2.7 Virtualization-based security (Guest OS).
   - Do this step for every slow Windows VM, also when the other steps found no cause. Reason: virtualization-based security (VBS) is a setting, and no counter in those steps names VBS as the cause.
   - VBS is a security feature of Windows. Windows runs a small hypervisor inside the VM and isolates a part of the memory. ESXi stays the hypervisor of the VM. Broadcom calls this nested virtualization and states that it can impact performance.
   - In Windows, open System Information (`msinfo32.exe`). Read `Virtualization-based security` in the System Summary. The value is Running, Enabled but not running, or Not enabled.
   - In the vSphere Client, read the VM setting Edit Settings > VM Options > Virtualization Based Security. To read the setting for many VMs, show the VBS column in the list of virtual machines.
   - If Windows shows Not enabled, VBS is not the cause.
   - If Windows shows Running or Enabled but not running, and the VM setting is off, the two sides differ. This difference is a possible cause. Reason: Broadcom states that the VBS options that stay in Windows can cause performance issues after VBS is turned off in vSphere. Turn VBS off in Windows too, or turn the VM setting on again.
   - If Windows shows Enabled but not running, and the VM setting is on, VBS does not run, so its cost is not the cause. Report the state to the Windows team. Reason: Windows does not have the protection that its policy asks for.
   - If Windows shows Running, and the VM setting is on, VBS is a possible cause. It is not proof.
   - If the host has memory tiering, read the VM's advanced setting `sched.mem.enableNestedTiering`. By default, memory tiering is off for a VM with nested virtualization, so a VBS VM keeps its memory in DRAM. The vSphere 9.1 documentation lets a VBS VM opt in with `sched.mem.enableNestedTiering = TRUE`, and says to test the workload first. Performance Best Practices for vSphere 9.1 states that vSphere 9.1 does not support VBS with memory tiering. Treat the opt-in as unsupported: do not recommend it, and report a VM that has it as a possible cause of the slowness, with the host's NVMe read bandwidth for that VM.
   - For a possible cause, read the CPU model of the ESXi host that ran the VM in the slow period. On Intel, Broadcom recommends Skylake-EP or later for the best performance, and Sandy Bridge can be slow. On AMD, Broadcom asks for Zen 2 (Rome) or later, and an older CPU can be slow.
   - For a possible cause, read the date when VBS was turned on. If the application was already slow before that date, VBS does not explain the start of the slowness.
   - To prove the cause, measure the slow transaction of step 1.1 on a test copy of the VM, with VBS on and then with VBS off. Broadcom gives no figure for the slowdown, so do not quote one.
   - Ask the security team before VBS is turned off. Reason: Credential Guard and memory integrity need VBS.
   - To turn VBS off, do the Windows side first: turn off the VBS options in Windows, and restart Windows. Then power off the VM, and clear the Virtualization Based Security setting in vSphere.

### 3. Verdict
Do this phase in every case. It needs the results of every step of phase 2.

3.1 Verdict.
   - If a step found a wait inside Windows, the cause is in the Guest OS or the application. Such a wait is a processor queue, paging, a disk wait with low VM disk latency, a delay in a file filter driver, a large cache flush, or a full ring.
   - For that cause, check the size of the Guest OS ([`guest-os/system/guest-os-sizing`](../guest-os-sizing.md)) and its configuration ([`guest-os/system/guest-os-configuration-review`](../guest-os-configuration-review.md)).
   - If step 2.7 found that VBS is a possible cause, report VBS beside the verdict, with the result of the test. Do not count VBS as a wait.
   - Then make sure that the VM has no contention in the slow period. Reason: a VM that waits makes the Windows queues worse.
   - If the VM slow flow opened this flow, do not open it again: it already runs and checks the VM. End this flow and give it the verdict, inside Windows or below Windows.
   - If this flow started in another way and no step found a wait inside Windows, open the VM flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../vsphere/object-types/vm/troubleshooting/vm-slow.md). Use the slow period from step 1.1.
   - If this flow started in another way and the signs point below Windows, open the same VM flow. These signs are: every vCPU is busy, or the disk queue is high and the VM disk latency is also high.

## Order rationale
- Quantify first: the application team describes the symptom in Windows terms; the time window and the slow transaction steer every later check.
- CPU first: the run queue is the primary Guest OS contention counter.
- Memory before disk: paging reads and writes the disk, so a disk queue can be a memory shortage; reading memory first keeps storage from being blamed.
- Network last of the counters: Windows has one network wait sign, inbound discards.
- The why after the what: a queue is the fact; locks, kernel time and imbalance explain it.
- File filter drivers, cache flush and virtualization-based security after the counters: each is one possible cause, and the counters of steps 2.1 to 2.4 are the evidence it is compared with. They come before the verdict because each can be the cause when those counters look normal.
- Verdict last: only after every Windows queue is read can the wait be placed inside or below Windows.

## Interpretation
- Queue high with idle vCPUs → adding vCPUs makes it worse (more context switching).
- Application reports slow IO, Windows disk counters and VM disk latency good → the delay is above the disk counters, in a file filter driver.
- Disk queue high, VM disk latency good → the delay is real for the application, but invisible to vSphere.
- VBS on in Windows and in vSphere → a normal, supported security setup with a possible cost. Prove the cost before anyone gives up the protection.
- VBS on, and the VM opted in to memory tiering → Broadcom does not support the combination in vSphere 9.1. Report it, whatever the counters show.
- Nothing high in Windows, users still slow → the VM, or a dependency outside the VM: continue in vm-slow.

## Misconceptions
- "Task Manager shows CPU at 100%, so the VM needs more vCPUs" → read the queue and VM CPU contention first; a busy vCPU can be waiting for a physical thread.
- "Queue 53 on 8 vCPUs, so add vCPUs" → check locks, vCPU imbalance and kernel time first.
- "The VM's disk latency is fine, so Windows sees no storage delay" → IO stuck in the Windows queue never reaches the VM.
- "The antivirus slows the disk, so Avg. Disk sec/Transfer shows it" → the counter starts below the antivirus driver. Compare it with the IO time that the application reports.
- "Page-in is high, so Windows is short of memory" → binaries, mapped files and prefetch cause page-in; look for page-in and page-out with a high disk queue.
- "Windows runs its own hypervisor for VBS, so ESXi is not the hypervisor any more" → ESXi still runs the VM. The Windows hypervisor runs inside the VM, as a second layer.
- "Memory tiering works for a VBS VM, because the documentation has an opt-in" → the documentation names the setting, and Performance Best Practices for vSphere 9.1 states that VBS with memory tiering is not supported. Both hold: a setting exists, and support does not.
- "Clear the VBS setting in vSphere to turn VBS off" → the Windows options stay on and can cause performance issues. Turn VBS off in Windows first.
- "Windows is slow, so the VM is slow" → Windows and the VM are separate realms; a wait inside Windows is not a vSphere problem.

## Metadata
```yaml
id: guest-os/system/troubleshooting/ms-windows-slow
retriever_guide: troubleshooting
scope: guest-os
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- windows
- vsphere
layer:
- guest-os
internal_derive:
- guest-os/memory/guest-os-memory-pressure
- vsphere/technology/memory/concepts/guest-os-vs-vm-memory
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- guest-os/cpu/metrics/run-queue
- guest-os/cpu/metrics/context-switch
- vsphere/object-types/vm/troubleshooting/vm-slow
- guest-os/cpu/metrics/processor-time
- guest-os/memory/windows-memory
- guest-os/storage/disk-queue
- guest-os/storage/windows-storage-io-path
- vsphere/technology/network/vm-network-slow
- guest-os/system/guest-os-sizing
- guest-os/system/guest-os-configuration-review
related:
- guest-os/system/troubleshooting/linux-os-slow
- vsphere/architecture/vm-vs-guest-os
- guest-os/system/guest-os-performance
source:
  document: 'Knowledge base synthesis of the files in internal_derive; step 2.7: Performance Best Practices for VMware vSphere 9.1 (revision 20260624, Microsoft Virtualization-Based Security, p. 56); vSphere 9.1 documentation (PDF built 2026-11-02); Microsoft Learn, Windows security, Windows drivers, Windows Server and SQL Server documentation (fetched 2026-12-24)'
  path: 'Step 2.5: https://learn.microsoft.com/en-us/troubleshoot/sql/database-engine/performance/troubleshoot-sql-io-performance, https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-io-virtual-file-stats-transact-sql, https://learn.microsoft.com/troubleshoot/sql/database-engine/security/antivirus-and-sql-server, https://learn.microsoft.com/en-us/windows-hardware/test/assessments/minifilter-diagnostics, https://learn.microsoft.com/windows-hardware/drivers/ifs/allocated-altitudes. Step 2.6: the Microsoft document of guest-os/memory/windows-memory. Step 2.7: Performance Best Practices p. 56 (Microsoft Virtualization-Based Security); vSphere Security pp. 1735-1739 (https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1/vsphere-security/securing-windows-guest-operating-systems-with-virtual-based-security/virtualization-based-security-best-practices.html); Microsoft, states in msinfo32 (https://learn.microsoft.com/sql/relational-databases/security/encryption/always-encrypted-enclaves-no-attestation-plan) and memory integrity (https://learn.microsoft.com/windows/security/hardware-security/enable-virtualization-based-protection-of-code-integrity)'
corrections:
- 'Step 2.7, memory tiering: the vSphere 9.1 documentation (Memory Tiering over NVMe, Virtual Machine Profiles, p. 1846) says a VBS VM can opt in to memory tiering with sched.mem.enableNestedTiering = TRUE. Performance Best Practices for vSphere 9.1 (p. 56) says vSphere 9.1 does not support VBS with memory tiering. The knowledge base follows the stricter statement: unsupported.'
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.4 (CPU, memory, disk, network) against field practice; step 1.1 (quantify in Guest OS counters first) is settled.'
status: draft
```
