# Windows is slow

## Symptom
- The application team says an application on Windows is slow. They see Windows counters (Task Manager, PerfMon), not vSphere or Kubernetes metrics, and they usually do not tell the Guest OS from the VM.
- First quantify the slowness in counters they can see. The Guest OS is a separate realm: it cannot see the VM's waits, and the VM cannot see Windows' queues.
- Started from [`vsphere/object-types/vm/vm-slow`](../../../vsphere/object-types/vm/vm-slow.md), step 2.1, or from [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md) for one VM of a folder whose VMs are all slow. It ends with one of two verdicts: the wait is inside Windows, or it points below Windows to the VM.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Symptom["1. Symptom"]
    S11["1.1 Quantify: what, when, how slow"]
    S111["1.1.1 Am I alone?"]
  end
  subgraph Inside["2. Inside Windows"]
    S21["2.1 CPU: Processor Queue Length per processor high?"]
    S22["2.2 Memory: paging with disk queue, Committed"]
    S23["2.3 Disk: queue below the file system"]
    S24["2.4 Network: receive discards"]
    S25["2.5 File filter drivers: delay above the disk counters"]
    S26["2.6 File server: large cache flush"]
    S27["2.7 Logs and known issues"]
  end
  subgraph Verdict["3. Verdict"]
    S31["3.1 Wait inside Windows?"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27 ~~~ S31
  S11 -->|slow period known| S111
  S111 -->|other servers of the application or folder slow too| TF(["Next object: VM folder is slow"])
  S21 -->|high| S211["2.1.1 CPU: cause of the queue"]
  S211 -->|always| TQ(["Details: Guest OS CPU queue is high"])
  S22 -->|always| TM(["Details: Guest OS memory is under pressure"])
  S31 -->|started another way: no wait inside, or signs point below| TA(["Next object: Users say the VM is slow"])
  click TF "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  click TQ "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md" "Guest OS CPU queue is high" _blank
  click TM "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-slow.md" "Users say the VM is slow" _blank
  class TQ,TM,TA,TF detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.1.1 follows 2.1 only. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Symptom

1.1 Quantify (Guest OS).
   - Ask the user which transaction is slow.
   - Ask the user how slow it is: the response time now, and the normal response time.
   - Ask the user when it is slow: at one time, on a schedule, or all the time. This is the slow period. Use it in every later step, in Windows and in vSphere.
   - Read the PerfMon counters of the slow period at their highest resolution. Do not use a daily average.
   - If the slow period is known, → step 1.1.1.
   - If the slow period is not known, name it as the first value that is missing, and do phase 2 with the values that are given.

1.1.1 Am I alone? (Guest OS).
   - Do this step only when Quantify gave the slow period.
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - List the other servers of the same application, and if it has no application object, the other VMs of the same VM folder: [`vcf-operations/dashboards/business-applications`](../../../vcf-operations/dashboards/business-applications.md), section Finding sibling Guest OS. Ask the application team if the same transaction is slow on them in the slow period.
   - Read Guest OS Performance (%) of each such server in the slow period: the rows Guest CPU Run Queue per vCPU, Guest Disk Queue, Guest Free Memory and Guest Page-Out Rate ([`guest-os/system/guest-os-performance`](../guest-os-performance.md)).
   - Guest OS Performance (%) holds no page-in. Read the page-in apart on each server: Pages Input/sec and Page Reads/sec. The memory flow of step 2.2 uses this reading and does not ask again.
   - Not alone: several servers show the same row not green, or the same slow transaction → [`vsphere/object-types/vm-folder/vm-folder-slow`](../../../vsphere/object-types/vm-folder/vm-folder-slow.md).
   - If the VM folder flow or the VM slow flow opened this flow, use its result and do not open the folder flow again.
   - Do phase 2 in every case. The folder flow reads what the servers share, and phase 2 reads this server. The folder flow opens this flow for one server to find the shared factor inside the VMs, so phase 2 is that reading.

### 2. Inside Windows
Do this phase in every case. Do all the steps, also when one of them finds a cause.

2.1 CPU queue (Guest OS).
   - Read Processor Queue Length and divide it by the vCPU count: Windows shows one total. See [`guest-os/cpu/metrics/run-queue`](../../cpu/metrics/run-queue.md), which also has the bands.
   - If the queue is high, → step 2.1.1.
   - If the queue is not high, the CPU queue is not the cause.

2.1.1 Cause of the queue (Guest OS).
   - Do this step only when CPU queue is high.
   - If the queue is high and the vCPUs are idle, do not recommend more vCPUs.
   - Open the Guest OS CPU flow → [`guest-os/cpu/guest-os-cpu-queue-high`](../../cpu/guest-os-cpu-queue-high.md). It reads the time of each vCPU, the kernel and driver work, and the context switch rate.
   - If every vCPU is busy, that flow also opens the VM flow.

2.2 Memory (Guest OS).
   - Read the memory before the disk.
   - Open the Guest OS memory flow → [`guest-os/memory/guest-os-memory-pressure`](../../memory/guest-os-memory-pressure.md). It reads paging, % Committed and the page file. For the Windows facts, see [`guest-os/memory/windows-memory`](../../memory/windows-memory.md).
   - If the balloon takes guest memory, that flow also opens the VM flow.

2.3 Disk (Guest OS).
   - If step 2.2 found paging, the disk queue can be the result of the memory shortage. Report the memory shortage as the cause, and the disk queue as its possible result.
   - Read the current and the average disk queue length, and Avg. Disk sec/Transfer. See [`guest-os/storage/disk-queue`](../../storage/disk-queue.md).
   - If Avg. Disk sec/Transfer is high and the virtual disk latency of the VM is low, the IO waits inside Windows, between the partition manager and the virtual disk. An example is an IO that waits for a free slot of the PVSCSI adapter. This wait is before the IO reaches the virtual disk of the VM.
   - A normal Avg. Disk sec/Transfer does not prove that the application gets fast IO. Step 2.5 checks the layers above the counter.
   - If there is a queue and the IOPS is low, each IO takes a long time.
   - If the queue is high and the VM disk latency is high, the wait is below Windows: in the VM and its storage.
   - If the queue and Avg. Disk sec/Transfer are as in a normal period, no wait shows at this layer.

2.4 Network (Guest OS).
   - Read the receive drops of the VM on the VMXNET3 vNIC: VM Network Packets Dropped, receive. On the host, read the count of running out of buffers in vsish `rxSummary`.
   - If there are receive drops, the receive ring of the guest is full. The cause and the fix are inside Windows: the ring size, or the CPU that drains the ring.
   - No Windows counter is confirmed to have the ring-full count. See [`vsphere/technology/network/concepts/packet-drop-accounting`](../../../vsphere/technology/network/concepts/packet-drop-accounting.md) and the flow [`vsphere/technology/network/vm-network-slow`](../../../vsphere/technology/network/vm-network-slow.md).
   - If there are no receive drops, a full receive ring is not the cause. If there are, advise the Windows admin with the result of the VM network flow: a larger ring, more receive queues, or more CPU for the Guest OS.

2.5 File filter drivers (Guest OS).
   - Do this step also when the counters of steps 2.1 to 2.4 look normal.
   - A file filter driver sees each file request before the file system does. Antivirus, backup and encryption products install one. The delay of a file filter driver is above the point where Windows collects the disk counters, so the counters of step 2.3 do not show it. See [`guest-os/storage/windows-storage-io-path`](../../storage/windows-storage-io-path.md).
   - Read the IO time that the application reports in the slow period.
   - For SQL Server, read `sys.dm_io_virtual_file_stats` two times: at the start and at the end of the slow period.
   - For each file, subtract the first reading from the second. Divide the difference of `io_stall` by the difference of `num_of_reads` plus `num_of_writes`. The result is the average time of one IO, in milliseconds. If the slow period is over and there are no two readings, advise the Windows admin to take them in the next slow period.
   - Compare the IO time of the application with Avg. Disk sec/Transfer, for the same volume and between the same two times. The counter is in seconds.
   - If the application reports slow IO and Avg. Disk sec/Transfer is normal, a file filter driver is the likely cause.
   - If the application reports slow IO and Avg. Disk sec/Transfer is high too, use the result of step 2.3.
   - If the application does not report its IO time, this comparison is not possible. List the file filter drivers, and test them as below.
   - To list the file filter drivers and their volumes, run `fltmc instances` in a command prompt with administrator rights. Search the altitude of each driver in the Microsoft list of allocated filter altitudes. It names the vendor and the type of product.
   - Ask the owner of the product if the data files of the application are excluded from the scan, as the vendor of the application recommends.
   - To prove the cause, advise the Windows admin to measure the slow transaction of step 1.1 on a test copy of the VM, with and without the driver. Do not recommend that the antivirus is turned off in production.

2.6 Large cache flush (Guest OS).
   - Do this step only for a file server that receives writes from remote clients.
   - Ask if the slowdowns come from time to time, while a remote client writes a large amount of data.
   - If they do, a flush of the file cache is a possible cause. It is not proof.
   - Read the version of Windows. The limit and its setting differ before and after Windows Server 2016. See [`guest-os/memory/windows-memory`](../../memory/windows-memory.md), section Large cache flush on a file server.
   - Microsoft names no disk counter and no counter value as the sign of this flush.
   - To test the cause on Windows Server 2016 or later, advise the Windows admin to raise the limit in steps, as Microsoft advises, and to measure the same remote write after each step. Each step needs a restart of Windows, so the admin must agree the time with the owner of the file server. If the slowdowns stop, the flush was the cause.
   - Before Windows Server 2016, this limit for remote writes does not exist, so this test is not possible.
   - If the VM disk latency is high in the slow period, also check the storage below Windows.

2.7 Logs and known issues (Guest OS).
   - Read the System and Application event logs in the slow period. Search for entries about CPU, drivers and services that started or stopped. If one is at the start of the slow period, it is a possible cause: report it and its time. If there is none, the logs do not rule out a cause.
   - Search the Microsoft knowledge base for known issues of the Guest OS build, its drivers and VMware Tools. The list changes, so it is not in the knowledge base. If no search result is given, name the search terms, so that the Windows admin can search. Do not name an issue from memory.

### 3. Verdict
Do this phase in every case. It needs the results of every step of phase 2. If step 1.1.1 opened the VM folder flow, add its result to the verdict.

3.1 Verdict.
   - If nothing is high in Windows and the users still report slowness, the cause is in the VM, or in a dependency outside the VM, such as another server that the application calls. Report both as possible.
   - If a step found a wait inside Windows, the cause is in the Guest OS or the application. Such a wait is a processor queue, paging, a disk wait with low VM disk latency, a delay in a file filter driver, a large cache flush, or a full ring.
   - For that cause, read the size of the Guest OS ([`guest-os/system/guest-os-sizing`](../guest-os-sizing.md)) and its configuration ([`guest-os/system/guest-os-configuration-review`](../guest-os-configuration-review.md)).
   - Then read the contention of the VM in the slow period, in the result of the VM flow. If that result is not given, say that contention of the VM is not ruled out.
   - If the VM slow flow opened this flow, do not open it again: it already runs and checks the VM. End this flow and give it the verdict, inside Windows or below Windows.
   - If this flow started in another way and no step found a wait inside Windows, open the VM flow → [`vsphere/object-types/vm/vm-slow`](../../../vsphere/object-types/vm/vm-slow.md). Use the slow period from step 1.1.
   - If this flow started in another way and the signs point below Windows, open the same VM flow. These signs are: every vCPU is busy, or the disk queue is high and the VM disk latency is also high.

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
- vsphere/object-types/vm/vm-slow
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
- guest-os/system/ms-windows-performance-health-check
source:
  document: 'Knowledge base synthesis of the files in internal_derive; Microsoft Learn, Windows drivers, Windows Server and SQL Server documentation (fetched 2026-12-24)'
  path: 'Step 2.5: https://learn.microsoft.com/en-us/troubleshoot/sql/database-engine/performance/troubleshoot-sql-io-performance, https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-io-virtual-file-stats-transact-sql, https://learn.microsoft.com/troubleshoot/sql/database-engine/security/antivirus-and-sql-server, https://learn.microsoft.com/en-us/windows-hardware/test/assessments/minifilter-diagnostics, https://learn.microsoft.com/windows-hardware/drivers/ifs/allocated-altitudes. Step 2.6: the Microsoft document of guest-os/memory/windows-memory.'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.4 (CPU, memory, disk, network) against field practice; step 1.1 (quantify in Guest OS counters first) is settled.'
status: draft
```
