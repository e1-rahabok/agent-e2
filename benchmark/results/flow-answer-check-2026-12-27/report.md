# Flow answer check, 2026-12-27

- Result: PASS
- Spent: US$0.81

| Executor | Answers | Median seconds | 90th percentile | Slowest | Median model calls | Most calls | Credit |
|---|---|---|---|---|---|---|---|
| on | 62 | 10.8 | 13.2 | 17.6 | 7.0 | 8 | 0.976 |
| off | 62 | 7.3 | 11.8 | 14.4 | 3.0 | 4 | 0.901 |

## Answers with the executor on

### cpu-01-busy-host, credit 1.00, 10.0 s, 5 calls

Grader: The answer correctly identifies the 14% CPU Ready as VM waiting for CPU, the busy host (96% thread utilization) as root cause with competing VMs, avoids the vCPU-add misconception, points to the ESXi CPU slow flow, and lists checking VM CPU shares relative to neighbors as next steps. Missed: -

The root cause is the ESXi host, which is too busy to serve the VM.

VM CPU Ready is 14%, which is above the red threshold of 8-16%, confirming the VM is waiting for CPU. ESXi CPU Thread Utilization is 96%, which exceeds the "busy" threshold of 75%, identifying the host as the root cause. Because the host is busy, other VMs are competing for CPU. Since the host is the cause, any potential issue with the VM's own size or NUMA configuration is not the primary driver of this specific contention.

The action is to open the flow ESXi CPU slow to determine why the host is busy.

Next, check the following:
1. The ESXi CPU slow flow to analyze host load and configuration.
2. VM CPU shares: if the VM has much smaller shares than its busy neighbors, the shares are the cause.
3. CPU Limit: check if VM CPU Usage stays flat at or near the limit.
4. VM size and NUMA: check if the vCPU count exceeds the physical threads of one L3 domain or NUMA node.
5. CPU affinity: check if Scheduling Affinity is configured.

### cpu-02-free-host, credit 1.00, 11.7 s, 6 calls

Grader: The answer correctly says the host is free so it is not the cause, points to the resource pool and its parents' limits, and covers VM size against L3/NUMA domains, meeting every key point and suggesting further checks. Missed: -

The cause is likely in the resource pool or the VM itself.

The VM CPU Ready peak of 11% is above the red threshold of 8-16%, confirming contention. The host is not the cause because its CPU Thread Utilization of 18% is below the "free" threshold of 25%. The lack of a CPU limit rules out a VM-level limit as the cause.

Because the host is not busy, the contention is caused either by the resource pool settings or the VM's own configuration and size.

Open the flow Resource pool CPU slow to check for limits on the pool or its parents.

Additionally, check the following:
- VM size and NUMA: Compare the 24 vCPUs against the physical threads of one L3 domain and one NUMA node to see if the VM is wide or reads remote memory.
- CPU affinity: Read the Scheduling Affinity in the VM settings; if a list is present, it may restrict vCPUs to busy processors regardless of host-wide free threads.
- Peak CPU Other Wait: Read the 20-second peak; if it is above 1%, a vCPU may be blocked by factors like snapshots, disk IO, or network IO.

Check VM CPU Usage and VM CPU Run.

### cpu-03-other-wait, credit 1.00, 9.8 s, 5 calls

Grader: The answer reaches the key conclusion that the VM is blocked by something other than CPU contention or is idle with miscounted Other Wait, citing the green Ready, Co-stop and Overlap values. It also covers the Run/Idle check, the ESXi build comparison, snapshots, and checking the other VMs for a shared cause, and it avoids the host-CPU-shortage and storage-latency traps. Missed: -

The VM is likely blocked by something other than memory, or it is idle and ESXi is counting the idle time wrongly.

The results point to this because CPU Ready (0.4% vs green 0-2%), Co-stop (0% vs green 0-1%), and Overlap (0.1% vs green 0-0.5%) are all green, ruling out standard CPU contention causes like host load, limits, or VM size. However, Other Wait is 22%, which is well above the 1% threshold.

To resolve this, if the wait is real, you should vMotion the VM, remove snapshots, and update ESXi, virtual hardware, and VMware Tools.

Check the following to determine if the wait is real and find the cause:
- Run, Idle and Other Wait: If Run is low and Idle + Other Wait add up to ~100%, the VM may be idle. If Run is not low, the VM is working and the wait is real.
- ESXi build: If Run is low and the build is between ESXi 7.0 U2 and 8.0 U3j, Other Wait is a cosmetic accounting issue and should be cleared.
- Snapshots: If a snapshot exists, it is the likely cause; remove it and re-read Other Wait.
- Breadth: Check Other Wait of other VMs on the same host and datastore to see if they share a common cause.

Next flow: Users say the VM is slow to check known bugs.

### cpu-04-limit, credit 1.00, 8.7 s, 5 calls

Grader: The answer correctly identifies the CPU limit as the cause (flat usage at the limit), rules out host CPU saturation at 40% thread utilization, and gives the remedy plus parent resource pool limit check, though it does not explicitly name %MLMTD or Max Limited. Missed: -

The CPU limit is the cause of the high CPU Ready.

The VM's CPU Usage is flat at 2,000 MHz, which equals the CPU Limit of 2,000 MHz; this confirms the limit is holding the VM back. The ESXi host's Thread Utilization is 40%, which is between 25% and 75% (reading as grey), ruling out a busy host as the root cause.

Raise or remove the limit, or accept it.

Next, check the limits of any parent resource pools to see if they also constrain the VM by opening the resource pool CPU slow flow.

Check VM size and NUMA, and CPU affinity.

### cpu-05-no-reading, credit 0.67, 14.0 s, 5 calls

Grader: It covers the peak metrics, the host, limit, NUMA, affinity and Other Wait checks with the right mechanisms, and does not tell the reader to add vCPUs, though some causes are stated more firmly than the key supports. Missed: The answer does not clearly say that a free host (low Thread Utilization) points to the resource pool and the VM itself; it only mentions the resource pool. It also adds unsupported claims such as 'VM too small' at Run above 95%.

To troubleshoot high CPU contention on a VM, follow these checks:

**Phase 1: Problem**
- **Consumption**: Read VM CPU Usage and VM CPU Run. If Usage is far below Run, the issue is CPU clock speed (open ESXi CPU slow). If Run is above 95%, the VM itself is too small.
- **Contention**: Read 20-second peaks of VM CPU Ready, Co-stop, and Overlap against their performance thresholds. Also read the 20-second peak of VM CPU Other Wait.
 - If Ready, Co-stop, or Overlap are not green: proceed to Phase 2.
 - If Other Wait is above its threshold (> 1%): proceed to Phase 3.
 - If both conditions are met: perform both Phase 2 and Phase 3.
 - If all are green and Other Wait is low: there is no issue at the VM level; check the Guest OS flow.

**Phase 2: Cause**
- **CPU Limit**: If VM CPU Usage stays flat at or near the CPU Limit, the limit caused the contention. If in a resource pool, check parent pool limits (open Resource pool CPU slow).
- **Host Thread Utilization**: If ESXi CPU Thread Utilization is >= 75%, the host is the root cause (open ESXi CPU slow). If < 25%, the host is not the cause (open Resource pool CPU slow).
 - If the host is busy, check **CPU Shares**: if the VM has much smaller shares than busy neighbors, shares are the cause.
- **VM Size and NUMA**: If the VM exceeds one L3 domain, NUMA node, or physical thread count of a domain, it may be too wide or reading remote memory.
- **CPU Affinity**: If a list exists in Scheduling Affinity and Ready is not green, affinity is the cause.

**Phase 3: Other Wait**
- **Run, Idle and Other Wait**: Read these as 5-minute averages. If Run is low and Idle + Other Wait ≈ 100%, the VM is either idle or blocked.
 - If low Run, check **ESXi build**: if the build is between ESXi 7.0 U2 and 8.0 U3j, Other Wait may be a known accounting error for idle VMs.
- **Breadth**: Check Other Wait on other VMs on the same host and datastore to find shared causes.
- **Snapshots**: Check for existing snapshots; if found, they are the likely cause.

### ds-01-kernel, credit 0.67, 11.1 s, 8 calls

Grader: It correctly places the wait in the ESXi kernel using KAVG above limit and DAVG within limit to rule out the array and fabric, and gives sensible next checks including queue depth and per-disk IOPS limits, though it is less precise on the key next-step framing. Missed: Does not cite the specific limits (KAVG limit 0.5 ms, DAVG limit 5 ms) explicitly in the framing, and does not name queue depth or a virtual disk IOPS limit as the first check, though it mentions queue depth and IOPS limit indirectly.

The wait is in the ESXi kernel.

Kernel latency (KAVG) is 3 ms, which is above its limit of 0.5 ms, indicating that IO commands are queuing inside the VMkernel. Device latency (DAVG) is 2 ms, which is below its limit of 5 ms, ruling out the storage array or fabric as the cause.

The action is to open the flow ESXi Storage slow to investigate the ESXi storage stack.

The most telling next checks are:
- Kernel queue: Read queue latency (QAVG) and queue depth at each level. If QAVG is high and DAVG is normal on the disks of one VM, a virtual disk IOPS limit is a possible cause.
- Per adapter and path: Read the latency of each adapter and path (95th or 99th percentile) to see if one bad path is hiding in the host total.
- Read vs write: Determine if only write latency is high, which can be expected if reads hit the cache.
- NVMe memory-tier device: Check if latency is high while IO is near zero, indicating a device waking from power-saving.
- Path policy and lost paths: Check for lost paths or a Fixed policy on an active-passive array.
- Fabric errors and lost packets: Check for CRC errors (FC) or drops/errors on storage uplinks (IP storage).
- Driver, firmware and slot: Compare adapter driver/firmware pairs with the compatibility guide and check BIOS power settings.

Check active alerts, QAVG, GAVG, Normalized Latency, top VM IOPS/throughput/latency, LUN vs datastore IOPS, snapshot read IOPS, and free space.

### ds-02-device, credit 1.00, 10.9 s, 7 calls

Grader: The answer concludes the array or fabric is the cause, citing DAVG 28 ms far above limit and KAVG 0.1 ms normal so queuing in ESXi is ruled out, with every host seeing it, and lists next checks including array-side latency and high-IOPS load checks. It contradicts no key point, and it does not blame ESXi queue depth or IOPS limits. It cites a KAVG limit of 0.5 ms, which the key does not state, but that does not contradict the key's conclusion. Missed: -

The cause is the storage array or the fabric.

The device latency (DAVG) is 28 ms, which is above the limit of 5 ms. The kernel latency (KAVG) is 0.1 ms, which is not above its limit of 0.5 ms. Because high device latency is observed on every host while kernel latency is normal, the results rule out queuing inside ESXi.

The action is to contact the array owner and open the flow ESXi Storage slow to investigate the fabric or HBA configuration.

Check the following:
- Read the latency on the array; if it is low, the cause is the fabric or the HBA configuration.
- Read the latency of each adapter and each path to identify a specific bad path.
- Read the read and write latency separately to see if only one side is high.
- Read the path policy of each LUN and find any lost paths.
- Read the invalid words and CRC errors for FC, or drops and errors for IP storage.
- Compare storage drivers and firmware with the compatibility guide.

Next flow: ESXi Storage slow to check the host storage stack.

Other checks: Active alerts, QAVG, GAVG, Normalized Latency, IOPS/Throughput of top VMs, VM Disk Latency, LUN IOPS vs datastore IOPS, Snapshot read IOPS, and Free space.

### ds-03-iops-limit, credit 1.00, 12.7 s, 8 calls

Grader: The answer correctly identifies the IOPS limit on the VM's virtual disks as the cause, uses the high KAVG/QAVG with normal DAVG to rule out the array, and lists concrete next checks including raising the limit or the storage policy setting. Missed: -

Suspect an IOPS limit on the virtual disks of the slow VM.

The kernel latency (KAVG) is 15 ms, which is above its limit (> 0.5 ms). The queue latency (QAVG) is 15 ms and the device latency (DAVG) is 1 ms, which is not above its limit (> 5 ms). High QAVG inside KAVG with normal DAVG on the disks of one VM points to an IOPS limit. These results rule out the array or the fabric as the cause because DAVG is normal.

Raise the limit or move the VM to a class that carries more IOPS.

Next, check the following:
- IOPS limit: Read the limit of each virtual disk; if it is too low, IO waits in the ESXi kernel queue, raising latency.
- Queue depth: Verify it is as expected and equal on every host.
- Storage I/O Control: Check if it is throttling IO (applicable before VCF 9.0).
- Storage drivers and firmware: Compare versions with the compatibility guide.
- Snapshots: Check for snapshots, as they add IO and latency.
- Events and tasks of known impact: Search for path changes, lost connectivity, or replication tasks.

Also, open the flow ESXi Storage slow to check the ESXi storage stack.

### ds-04-both, credit 1.00, 12.8 s, 7 calls

Grader: The answer correctly isolates the cause to esx-07 (its adapter or path) because only that host is slow while others read the same datastore normally, avoids the array-overload trap, cites both elevated KAVG and DAVG, and names the next step of following the ESXi Storage slow flow with adapter, path, driver and firmware checks. Missed: -

The cause is the host esx-07, its adapter, or its path. On esx-07, the kernel latency is 6 ms (above the 0.5 ms limit) and the device latency is 35 ms (above the 5 ms limit), while other hosts show normal values (0.1 ms and 1 ms). This discrepancy rules out the array or the fabric, as those would affect all hosts.

The action is to open the flow ESXi Storage slow.

The checks for this cause are:
- Worst VM Disk Latency: Determine if KAVG or DAVG is high to split the problem between the kernel and the device.
- Kernel queue: If KAVG is high, check if high QAVG and normal DAVG on one VM indicate an IOPS limit.
- Device: If DAVG is high, check array latency; low array latency points to the fabric or HBA configuration.
- Per adapter and path: Identify if latency is isolated to a specific adapter or path.
- Read vs write: Determine if only write latency is high, which is normal when reads hit cache.
- NVMe memory-tier device: Check if high latency occurs with near-zero IO, indicating a power-saving wake-up.
- Path policy and lost paths: Check for incorrect policies or lost paths that shift load.
- Fabric errors and lost packets: Look for CRC errors (FC) or drops/errors (IP) on storage uplinks.
- Driver, firmware and slot: Compare adapter pairs with compatibility guides and check slot bandwidth/BIOS power settings.

Next, open ESXi Storage slow to check the host's storage stack.

### ds-05-no-reading, credit 1.00, 11.4 s, 8 calls

Grader: The answer covers every key point: it reads KAVG and DAVG on each mounting host, maps high KAVG to ESXi queuing and high DAVG to the array or fabric, checks the top VMs by IOPS and throughput, and checks free space, IOPS limits, queue depth, and snapshots. It names no single cause as fact and does not look at one host only. Missed: -

Since no readings are provided, follow these checks phase by phase:

**Alerts**
Check active alerts on the datastore, its hosts, and its VMs to identify previously analyzed events.

**Problem**
Perform these checks for each host mounting the datastore:
- Kernel latency (KAVG): High values indicate IO queuing inside ESXi.
- Queue latency (QAVG): High QAVG with normal device latency on one VM's disks suggests an IOPS limit.
- Device latency (DAVG): High values indicate the cause is the array or fabric.
- Total latency (GAVG): Measures the latency seen by the guest.
- Normalized Latency (Datastore): Compare with VM observed latency to separate the device from upper layers.
- IOPS and Throughput of top VMs: Identify if a few VMs are saturating shared storage.
- Disk latency of VMs: Identify VMs with yellow or worse performance.
- LUN IOPS against datastore IOPS: If LUN IOPS > datastore IOPS, IO is coming from outside the datastore.
- Snapshot read IOPS: Compare datastore read IOPS and virtual disk read IOPS in Datastore Virtual Disk; if the former is higher, VMs have snapshots.
- Free space: Read in Datastore Virtual Disk; if near 0, treat as an outage.

**Cause**
- Technology flows: 
 - High KAVG or both KAVG and DAVG high: open ESXi Storage slow.
 - Only one host slow: open ESXi host is slow.
 - One VM significantly higher in IOPS/throughput/latency: open VM Storage slow.
- IOPS limit: Check virtual disk settings; low limits raise latency.
- Queue depth: Verify consistency and expected values across hosts.
- Storage I/O Control: Check for throttling.
- Storage drivers and firmware: Compare against compatibility guides.
- Snapshots: Confirm presence of snapshots.
- Events and tasks: Search for path changes or replication tasks.

**Closing**
Check catch-all events/tasks, search host vmkernel logs, and search for known bugs.

### pg-01-drops-one-host, credit 1.00, 13.6 s, 7 calls

Grader: The answer correctly concludes the host esx-12 or its uplinks is the cause because only one host shows 1.5% bad packets versus 0% elsewhere, avoids changing the port group or VMs, directs the user to the ESXi host flow, and lists checks including the vmnic, its link, driver, and firmware (via network slow and host-vs-peers driver/firmware comparison). Missed: -

The cause is the ESXi host esx-12 or its uplinks. The vmnic dropped packets on esx-12 are 1.5%, which is red (limit is 0%), while other hosts are green at 0%. This confirms that only one host is slow, ruling out causes that affect the entire port group or multiple hosts.

The action is to open the flow ESXi host is slow to investigate the host.

The checks for this cause are:
- Active alerts: Read vCenter alarms and VCF Operations alerts on the host, its datastores, and its network, including hardware alarms.
- ESXi Performance (%): Read the host's score and colour band.
- CPU slow: Open ESXi CPU slow to check for CPU contention.
- Memory slow: Open ESXi Memory slow to check for memory contention.
- Storage slow: Open ESXi Storage slow to check for storage contention.
- Network slow: Open ESXi Network slow to check physical adapters, their team, and drivers.
- What the affected VMs share: Check if they share a resource pool, datastore, or port group to identify a common parent.
- The host against its peers: Compare BIOS, drivers, and firmware with other cluster hosts.
- Events and tasks of known impact: Search for maintenance mode changes, lost paths, or hardware sensor events.
- Catch-all events and tasks: Search for other changes like ESXi updates or host reconfigurations.
- Log: Search vmkernel, hostd, and vobd logs for errors or warnings.
- Known bug: Search the Broadcom knowledge base for the ESXi build, drivers, and firmware.

### esx-cpu-01-power, credit 1.00, 13.2 s, 6 calls

Grader: The answer correctly identifies that low Ready does not clear the host because the 1.2 GHz frequency is far below the 2.8 GHz base, and it names both the ESXi power policy and the BIOS power profile/C-state settings as checks, plus a next step. Missed: -

The cause is host self-configuration.

The VM CPU Ready is near 0, which rules out CPU contention caused by load. However, the actual frequency (1.2 GHz) is far below the base frequency (2.8 GHz), which means every VM on the host runs slower even though there is no contention.

Action: Move the power policy back to Balanced and the BIOS to OS controlled, then re-read the frequency.

Check the following to resolve the discrepancy:
- ESXi power policy: A policy of Low Power or a Custom policy that lowers frequency can hold the host back.
- BIOS power profile and C-state settings: BIOS settings can override the ESXi power policy; a profile that lowers frequency adds latency.
- Hyper-Threading: Check if it is on, as two busy threads of one core run slower than one thread alone.

Next flow: ESXi host is slow, which checks what the affected VMs share and compares the host against its peers.

### mem-01-balloon, credit 1.00, 12.4 s, 6 calls

Grader: The answer says yes, memory is slow, correctly explains that Memory Latency does not capture the balloon's effect on the guest, and lists checks for the VM and resource pool memory limit, shares and reservation, and host pressure from other VMs' ballooned and swapped memory, which covers the key points. Missed: -

Yes, VM memory is slow.

The VM is experiencing memory contention. While VM Memory Latency is low (0.1%), VM Memory Ballooned is red (12%) and the Guest OS is paging. The balloon can slow the guest even when VM Memory Latency is low because the hypervisor cannot see guest activity and VM Memory Latency does not count the balloon.

No specific cause is settled yet. If swap-in is later confirmed, the action is to power off the VM and power it on in regular maintenance to delete the swap file.

Check the following to find the cause:
- **Swap-in rate and decompression rate**: To see if the VM waits for swapped pages. If swap-in is present, check **Storage of the swap file**.
- **Memory limit**: Read the limit and **VM Memory Consumed**; if Consumed is flat near the limit, the limit is the cause.
- **Shares and reservation**: Compare with other VMs on the host.
- **Host memory pressure**: Check for ballooning or swapping on other VMs. If found, open the ESXi Memory slow flow.
- **Balloon driver**: Verify VMware Tools status.
- **Remote memory across NUMA nodes**: Check N%L in esxtop.
- **NVMe wait**: Check if the host has memory tiering.

### sto-01-guest-only, credit 1.00, 7.6 s, 5 calls

Grader: The answer identifies the virtual SCSI adapter queue as the cause, explains that IO waits in the Guest OS before reaching the virtual disk so ESXi latency excludes it, rules out datastore and array, recommends Paravirtual SCSI with spread disks, and gives a next check. Missed: -

The cause is the queue of the virtual SCSI adapter.

The Guest OS disk latency is high (60 ms), while the VM Disk Latency is low (2 ms). This discrepancy indicates that IO is waiting in the Guest OS before it reaches the virtual disk, which rules out the storage backend and ESXi kernel as the cause, as those would increase the VM Disk Latency.

Action: Use Paravirtual SCSI and spread the busy disks over several adapters.

Next, check the following to confirm or refine the cause:
- Virtual adapter and its queue: Read the type of the virtual SCSI adapter and count the busy disks behind each adapter. If a legacy adapter is used or too many disks share one adapter, it confirms the queue is the bottleneck.

### net-01-crc, credit 1.00, 8.8 s, 7 calls

Grader: The answer identifies the cable, transceiver, or port as the cause from the rising CRC errors, avoids the ring-size and VM misconceptions, says to tell the hardware or network team, and lists link speed/duplex and driver/firmware as next checks. Missed: -

The cause is the cable, the transceiver, or the port.

The reading of `esxcli network nic stats get -n vmnic2` shows that CRC errors are increasing between two readings. Per the troubleshooting flow, increasing CRC errors indicate a fault in the physical layer—specifically the cable, the transceiver, or the port. This result rules out causes related to the adapter's buffer capacity (missed, FIFO, or over errors) or software-based drops (firewall, VLAN, or checksum faults).

The action is to tell the hardware team or the network team.

To identify other contributing causes, check:
- Link speed and duplex: run `esxcli network nic list` to see if the speed is below the port speed or differs from the team/switch port.
- Driver, firmware and slot: compare the adapter's driver and firmware pair against the compatibility guide and cluster peers, and verify the slot bandwidth.
- Who fills the vmnic: use esxtop to identify which VMs or traffic types are utilizing the adapter.
- Balance of the team: check the load of each uplink and the teaming policy.
- Host CPU for network work: read ESXi CPU Core Utilization to determine if the host lacks CPU to process packets.

Next flow: Cluster Network slow to check if other hosts in the cluster share the same problem.

### vds-01-limit, credit 1.00, 9.3 s, 7 calls

Grader: The answer avoids the uplink-saturation misconception, uses the clean bad-packet counter and spare 25 Gbps uplink capacity to point to a limit, names NIOC limits and port group traffic shaping, and lists next checks such as NIOC version, MTU, LACP, and events. Missed: -

The results point to a Network I/O Control (NIOC) limit or a traffic shaping average. The VM traffic is flat at 2 Gbps while the 25 Gbps uplinks are almost empty; this indicates that a limit is capping the bandwidth even though the physical adapters have spare capacity. The ESXi bad network packets are at 0% (limit is the HostSystem/ESXi Bad Network Packets row), ruling out host-level drops, physical adapter faults, or saturation.

Action: Raise the value of the limit or remove it.

Check these remaining causes:
- Traffic shaping: read the settings of the port groups; if throughput is flat at the average bandwidth, traffic shaping is the cause.
- Network I/O Control: verify it is on and at version 3, then read the shares, reservations, and limits for each traffic type and vNIC.
- MTU: read the MTU and jumbo frame settings on the switch and end-to-end.
- Link aggregation groups: read the groups and LACP timeout to find differences between hosts.
- Events and tasks of known impact: search for configuration pushes, LACP flaps, or lost uplinks during the slow period.

Then perform the closing checks: catch-all events and tasks, vCenter and vmkernel logs, and search for known bugs.

### cpu-01-busy-host, credit 1.00, 12.9 s, 6 calls

Grader: The answer correctly identifies the busy host (96% thread utilization) as the root cause of the 14% CPU Ready, avoids the vCPU-add misconception, recommends the ESXi CPU slow flow, and points to comparing CPU shares with neighboring VMs. Missed: -

The host is the root cause of the VM waiting for CPU.

VM CPU Ready is 14%, which is above the red threshold of 8-16%, confirming CPU contention. ESXi CPU Thread Utilization is 96%, which exceeds the 75% threshold for a busy host. This rules out the host being free or only somewhat busy.

The host is out of CPU, meaning other VMs are competing for the same physical threads, which is the root cause of the VM's waiting.

To find why the host is busy, open the flow ESXi CPU slow, which checks for host-level CPU contention and load.

Additionally, check the following to further refine the cause:
- CPU shares: if the VM has much smaller shares than its neighbors and they are busy, shares are the cause.
- CPU Limit: if VM CPU Usage stays flat at or near the limit, the limit caused the Ready.
- VM size and NUMA: if the VM is wider than one L3 domain or NUMA node, it can increase Ready and Co-stop.
- CPU affinity: if a list is configured, it limits where vCPUs run and can cause Ready even if other cores are free.

Check VM CPU Usage, VM CPU Run, and Peak Other Wait.

### cpu-02-free-host, credit 1.00, 11.6 s, 6 calls

Grader: The answer correctly concludes the wait is not host saturation (host at 18% thread utilization is free), points to the resource pool including parent pool limits, and covers the VM size versus L3 domain and NUMA node check, plus next steps. Missed: -

The cause is likely in the resource pool or the VM itself.

The VM CPU Ready peak of 11% is above the red threshold of 8%, confirming contention. The ESXi CPU Thread Utilization of 18% is below the 25% threshold for a free host, which rules out host saturation. The absence of a CPU limit rules out a VM-level limit.

Because the host is free, the wait is caused by the resource pool configuration or the VM's own size and settings.

Next, open the flow Resource pool CPU slow to check for resource pool limits or sibling reservations.

Additionally, check the following:
- VM size and NUMA: compare the 24 vCPUs against the physical threads of one L3 domain and one NUMA node; if the VM is wider than these, it can cause higher Ready and Co-stop.
- CPU affinity: check for Scheduling Affinity settings; if a list is defined, it can cause Ready even when other cores are free.
- Other Wait: read the 20-second peak of VM CPU Other Wait; if it is above 1%, the vCPU is blocked by something other than memory, such as disk/network IO or snapshots.

Finally, read VM CPU Usage and VM CPU Run.

### cpu-03-other-wait, credit 1.00, 10.5 s, 5 calls

Grader: The answer correctly reads Ready, Co-stop and Overlap as green, identifies Other Wait at 22% as a blocked or idle VM signal rather than CPU contention, and covers Run/Idle checks, ESXi build known issue, snapshots, and breadth across VMs, matching every key point. Missed: -

The VM is likely blocked by a resource other than memory, or it is idle and ESXi is counting the idle time wrongly.

The VM's 20-second peaks for CPU Ready (0.4%), Co-stop (0%), and Overlap (0.1%) are all within the green limits (0-2%, 0-1%, and 0-0.5% respectively), ruling out standard CPU contention. However, Other Wait is 22%, which is well above the 1% threshold.

Because the VM is blocked or potentially idle, perform these checks:
1. Run, Idle and Other Wait: Read the 5-minute averages. If Run is low and Idle and Other Wait add up to ~100%, the VM may be idle. If Run is not low, the wait is real.
2. ESXi build: If Run was low, check if the host is between ESXi 7.0 Update 2 and 8.0 Update 3j. If so, Other Wait may be a cosmetic accounting issue with no performance impact.
3. Snapshots: Check for snapshots or backup snapshots. If present, remove them and re-read Other Wait.
4. Breadth: Check Other Wait for other VMs on the same host and datastore to identify shared causes.

If the wait is real, the recommended actions are to vMotion the VM, remove snapshots, or update ESXi, virtual hardware, and VMware Tools.

Next flow: Users say the VM is slow to check known bugs.

### cpu-04-limit, credit 1.00, 6.8 s, 5 calls

Grader: The answer correctly identifies the CPU limit as the cause since usage is flat at the limit, states the host at 40% is not the root cause, gives the action to raise/remove/accept the limit, and says to check parent resource pool limits as the next step. Missed: -

The CPU limit is the cause of the high CPU Ready.

The VM CPU Usage (2,000 MHz) is flat at the CPU Limit (2,000 MHz), which indicates the limit is holding the VM back. The host is not the cause because its Thread Utilization (40%) is between 25% and 75%, which reads as grey, meaning it is only somewhat busy and not the root cause of the contention.

Action: Raise or remove the limit, or accept it.

Next, check the limits of any parent resource pools to see if they also contribute to the contention by opening the flow Resource pool CPU slow. Other remaining checks include VM size and NUMA, and CPU affinity.

Not settled by the knowledge base: the interval of the provided metrics.

### cpu-05-no-reading, credit 1.00, 9.2 s, 5 calls

Grader: The answer reads Ready, Co-stop, Overlap and Other Wait separately, checks the limit, host thread utilization (busy host as root cause, free host leads to resource pool), VM size vs NUMA, and affinity, and for Other Wait it checks Run/Idle and snapshots, without recommending adding vCPUs or naming a single cause as fact. Missed: -

To troubleshoot high CPU contention on a VM, perform the following checks:

**Phase 1: Problem**
- **Consumption**: Read VM CPU Usage and VM CPU Run (Net Run, 5-minute average). If Usage is far below Run, open the ESXi CPU slow flow to check clock speed. If Run is above 95%, the VM is too small.
- **Contention**: Read 20-second peaks of VM CPU Ready, Co-stop, and Overlap against performance thresholds. Also read Peak CPU Other Wait (20s).
 - If Ready, Co-stop, or Overlap is not green: proceed to Phase 2.
 - If Other Wait is above its threshold: proceed to Phase 3.
 - If all are green/below thresholds: there is no issue at the VM level. For Windows, open Windows is slow; for Linux, open Linux is slow.

**Phase 2: Cause** (Only if Ready, Co-stop, or Overlap is not green)
- **Limit**: Compare VM CPU Usage (MHz) with the CPU Limit. If Usage is flat at the limit, the limit is the cause. Check parent resource pool limits via Resource pool CPU slow.
- **Host Thread Utilization**: Read ESXi CPU Thread Utilization. If >= 75% (busy), the host is the root cause; open ESXi CPU slow and check VM CPU shares. If < 25% (free), check the resource pool via Resource pool CPU slow.
- **VM Size and NUMA**: Compare vCPU and memory counts against the host's L3 domain and NUMA node. If the VM exceeds these, it may be too wide.
- **CPU Affinity**: Check Scheduling Affinity. If a list exists and Ready is not green, affinity is the cause.

**Phase 3: Other Wait** (Only if Other Wait is high)
- **Run, Idle, and Other Wait**: Read 5-minute averages. If Run is low and Idle + Other Wait ≈ 100%, check the ESXi build. If Run is not low, check for snapshots or breadth of impact.

### ds-01-kernel, credit 1.00, 13.2 s, 7 calls

Grader: The answer correctly places the wait inside the ESXi kernel using KAVG above its 0.5 ms limit and DAVG within its 5 ms limit, rules out the array and fabric, and names the ESXi storage slow flow as the next step along with queue depth and IOPS limit checks. Missed: -

The wait is in the ESXi kernel.

The kernel latency (KAVG) is 3 ms, which is above the limit of 0.5 ms, indicating that IO is queuing inside ESXi. The device latency (DAVG) is 2 ms, which is below the limit of 5 ms, ruling out the storage array or fabric as the cause.

The action is to open the flow ESXi Storage slow to check for ESXi storage slowness.

Next, check:
- Queue latency (QAVG) and queue depth at each level of the stack: high QAVG with normal DAVG on one VM's disks suggests an IOPS limit.
- Latency of each adapter and path (95th/99th percentile): identifies if a specific path is the cause.
- Read vs write latency: determines if the issue is isolated to one operation type.
- NVMe memory-tier device: checks if high latency at near-zero IO is caused by power-saving wake-up.
- Path policy and lost paths: checks for suboptimal policies or path failures.
- Fabric errors and lost packets: checks for CRC errors (FC) or drops/errors (IP storage).
- Driver, firmware, and slot: verifies compatibility and hardware bandwidth.

Other checks: Active alerts, QAVG, GAVG, Normalized Latency, top VM IOPS/Throughput, VM Disk Latency, LUN vs datastore IOPS, snapshot read IOPS, and free space.

### ds-02-device, credit 1.00, 12.6 s, 7 calls

Grader: It reaches the array/fabric conclusion, correctly ties the 28 ms DAVG to the device side and the 0.1 ms KAVG to no ESXi queuing, notes the same latency on every host, says to contact the array owner, and lists concrete next checks. Missed: It does not mention checking for load from outside the datastore or a few VMs with very high IOPS.

The cause is the storage array or the fabric.

DAVG is 28 ms, which is above the limit of 5 ms, indicating that time is spent from the HBA to the array and back. KAVG is 0.1 ms, which is not above its limit of 0.5 ms, ruling out queuing inside ESXi (such as queue depth or saturated adapters). Because the high device latency is the same on every host, it is not a host-specific issue (adapter or path).

The action is to contact the array owner and open the ESXi storage latency flow.

The checks of the ESXi storage latency flow are:
- Read the latency on the array: if low, the cause is the fabric or HBA configuration; if high, the cause is the array.
- Read the latency of each adapter and each path (95th or 99th percentile): to identify if a specific path is the cause.
- Check if only write latency is high: this is expected if reads hit the cache.
- Check for NVMe memory-tier devices: high latency with near-zero IO indicates a power-saving wake-up.
- Read the path policy of each LUN and find lost paths: to see if the LUN is jumping between controllers or overloading remaining paths.
- Read FC invalid words/CRC errors or IP storage drops/errors: to identify cable, transceiver, or network port faults.
- Compare storage driver and firmware versions against the compatibility guide and peers.
- Read BIOS power settings: to check if deep C-states add latency.

Remaining checks: Active alerts, QAVG, GAVG, Normalized Latency, IOPS/Throughput of top VMs, VM Disk Latency, LUN vs Datastore IOPS, Snapshot read IOPS, Free space, IOPS limits, Queue depth, Storage I/O Control, Events and tasks, and Logs.

### ds-03-iops-limit, credit 1.00, 14.1 s, 8 calls

Grader: The answer correctly concludes an IOPS limit on the VM's virtual disks, reasons from high KAVG/QAVG with normal DAVG that the array is not the cause, and lists concrete next checks plus the action to raise the limit. Missed: -

Suspect an IOPS limit on the virtual disks of the slow VM.

The metrics for the VM show KAVG at 15 ms (above the 0.5 ms limit), QAVG at 15 ms, and DAVG at 1 ms (below the 5 ms limit). High QAVG and KAVG combined with a normal DAVG on the disks of a single VM point to an IOPS limit. Because the other VMs on the datastore are fine, the cause is not the array or the fabric.

The action is to raise the limit or move the VM to a class that carries more IOPS.

To confirm or find other causes, check:
- IOPS limit: read the limit of each virtual disk; if the IOPS stay flat at a limit, it is the cause.
- ESXi Storage slow: this flow checks the ESXi storage stack for kernel and device latency problems.
- Queue depth, Storage I/O Control, Storage drivers and firmware, Snapshots, Events and tasks of known impact.

### ds-04-both, credit 0.67, 12.8 s, 8 calls

Grader: It correctly identifies that the problem is isolated to esx-07 (host, adapter or path) and rules out the array, citing both latency values against their limits, but it does not state the concrete next steps to take. Missed: Does not say to continue with the ESXi host flow and check adapter, paths, driver and firmware specifically; the next-step checks from the key points (driver/firmware comparison against peers) are not stated.

The cause is host esx-07, its adapter, or its path.

On host esx-07, kernel latency is 6 ms (above the 0.5 ms limit) and device latency is 35 ms (above the 5 ms limit). On other hosts, kernel latency is 0.1 ms and device latency is 1 ms, both within limits. Because only one host is slow while others remain healthy on the same datastore, the array and shared fabric are ruled out.

Open the flow ESXi host is slow to check the host. The checks in that flow are:
- ESXi Performance (%) to check the host score.
- CPU slow flow to check VM CPU Ready, Co-stop, and ESXi CPU Core Utilization.
- Memory slow flow to check VM Memory Latency, ESXi Memory State, and reclaimed memory.
- Storage slow flow to check VM Disk Latency, kernel/device latency, and throughput.
- Network slow flow to check dropped/error packets and throughput.
- What the affected VMs share to identify common resource pools, datastores, or port groups.
- The host against its peers to compare BIOS, drivers, and firmware.
- Events and tasks of known impact for maintenance mode or lost paths.
- Catch-all events, logs, and known bugs.

### ds-05-no-reading, credit 1.00, 10.8 s, 8 calls

Grader: The answer checks kernel and device latency per host, explains that high KAVG means queuing in ESXi while high DAVG points to the array or fabric, identifies top-IOPS VMs, and covers free space, IOPS limits, queue depth, and snapshots, with concrete next steps such as logs and the knowledge base. Missed: -

To diagnose a slow datastore, follow these checks phase by phase:

**Alerts**
Check active alerts on the datastore, its hosts, and its VMs to identify event-based issues already analyzed by the platform.

**Problem**
Perform these checks for each host that mounts the datastore:
- Kernel latency (KAVG): If high, IO is queuing inside ESXi.
- Queue latency (QAVG): If high and device latency is normal on one VM's disks, suspect an IOPS limit.
- Device latency (DAVG): If high, the cause is the array or the fabric.
- Total latency (GAVG): Measures the total latency seen by the guest.
- Normalized Latency: Compare with VM observed latency to separate the device from upper layers.
- IOPS and Throughput of top VMs: Identify "villain" VMs that may be saturating shared storage.
- Disk latency of VMs: Find VMs with yellow or worse performance.
- LUN IOPS vs Datastore IOPS: If LUN IOPS is higher, the LUN receives IO from outside the datastore.
- Snapshot read IOPS: Compare datastore read IOPS with virtual disk read IOPS from the datastore's view; if the former is higher, VMs have snapshots.
- Free space: Read free space in Datastore Virtual Disk; if near 0, treat as an outage.

**Cause**
- Technology flows: Open the ESXi storage slow flow if kernel or both kernel and device latency are high. Open the ESXi slow flow if only one host is slow. Open the VM storage slow flow if one VM is significantly higher in load/latency.
- IOPS limit: Check virtual disk limits; too low limits raise VM latency.
- Queue depth: Ensure it is as expected and consistent across hosts.
- Storage I/O Control: Check if SIOC is throttling IO.
- Storage drivers and firmware: Compare versions against the compatibility guide.
- Snapshots: Identify VM snapshots.
- Events and tasks: Search for path changes, lost connectivity, or replication tasks.

**Closing**
- Search for catch-all events/tasks.
- Search host vmkernel logs for storage paths and SCSI lines.
- Search the Broadcom knowledge base for known bugs.

### pg-01-drops-one-host, credit 0.67, 12.3 s, 8 calls

Grader: It correctly isolates the cause to host esx-12 and its uplinks rather than the port group, avoids the wrong answer of changing port group or VM settings, and routes to the ESXi host flow with a reasonable set of host-level checks. Missed: Does not explicitly check the vmnic's link, driver and firmware as the specific next step, though it points to the host's uplinks and the 'Network slow' flow which covers physical adapter drops; also does not state that 1.5% is far above the ~0% healthy baseline in those exact terms (it does imply it).

The cause is host esx-12 or its uplinks. The vmnic dropped packets for esx-12 are 1.5%, which is red (green only at 0% per ESXi Network Error Packets and Unknown Protocol Frames), while other hosts are green at 0%. Since only VMs on esx-12 are affected, this rules out a port group-wide issue or a problem affecting multiple hosts.

The action is to open the ESXi host is slow flow to investigate the host.

The checks for this cause are:
- Active alerts (HostSystem): search for vCenter/VCF Operations alerts on the host, its datastores, and its network, including hardware alarms.
- ESXi Performance (%): read the host score and color band.
- CPU slow: open ESXi CPU slow to check for CPU contention.
- Memory slow: open ESXi Memory slow to check for memory contention.
- Storage slow: open ESXi Storage slow to check for disk latency.
- Network slow: open ESXi Network slow to check physical adapter drops, errors, and throughput.
- What the affected VMs share: identify if they share a resource pool or datastore.
- The host against its peers: compare BIOS, drivers, and firmware versions.
- Events and tasks of known impact: search for maintenance mode, lost paths, or hardware sensor events.
- Catch-all events and tasks: search for unclassified changes.
- Log: search vmkernel, hostd, and vobd logs for errors.
- Known bug: search the Broadcom KB for the ESXi build, drivers, and firmware.

### esx-cpu-01-power, credit 1.00, 10.1 s, 6 calls

Grader: The answer correctly identifies the host speed far below base as the cause, explains that Ready does not capture frequency-driven slowdown, names the ESXi power policy and BIOS power/C-state settings as checks, and suggests next steps. Missed: -

The cause is a low host speed, as the actual frequency (1.2 GHz) is far below the base frequency (2.8 GHz). This results in every VM on the host running slower even though there is no contention, which is supported by the VM CPU Ready being near 0. This rules out host load as the cause.

The mechanism is that when host speed is far below the base frequency, throughput falls for all VMs without triggering contention counters like CPU Ready.

The action is to investigate the host's self-configuration to determine why the frequency is held back.

Check the following:
- ESXi power policy: A Low Power or Custom policy that lowers frequency is a cause if the host speed remains below base. High Performance prevents this scaling.
- BIOS power profile and C-state settings: A BIOS profile that lowers frequency or puts cores to sleep can override the ESXi power policy.
- Hyper-Threading: If on, two busy threads of one core each run slower than one thread alone.

Next, open the ESXi host is slow flow to check what the affected VMs share and compare the host against its peers.

### mem-01-balloon, credit 1.00, 11.3 s, 6 calls

Grader: The answer concludes memory is slow, explains that the balloon forces guest paging while Memory Latency does not reflect it, and tells the user to check the memory limit, shares and reservation, and host memory pressure from other VMs' ballooned/swapped/compressed memory, which covers the key points. Missed: -

Yes, VM memory is slow.

The cause is likely a memory limit or host memory pressure. VM Memory Latency is low (0.1% vs 0.5% limit), but VM Memory Ballooned is 12% (red) and the Guest OS is paging. The balloon driver reclaims memory by forcing the Guest OS to page out, which slows the guest; however, this mechanism is not reflected in VM Memory Latency.

If the cause is a limit, remove the limit; if swap-in is present, power off and on the VM in regular maintenance to delete the swap file.

To identify the cause, check:
- Swap-in rate and decompression rate: identifies the source of the wait.
- Memory limit: if VM Memory Consumed (the VM's footprint on ESXi) stays flat near the limit, the limit is the cause.
- Shares and reservation: determines if the VM is losing pages due to low priority.
- Host memory pressure: checks if other VMs are also ballooned, compressed, or swapped.
- Balloon driver: confirms if VMware Tools is running to allow ballooning.
- Remote memory across NUMA nodes: checked via esxtop (N%L) to see if the VM uses non-local memory.

If host memory pressure is identified, open the ESXi Memory slow flow to find why the host is reclaiming memory.

Check NVMe wait if the host uses memory tiering.

### sto-01-guest-only, credit 1.00, 7.7 s, 5 calls

Grader: The answer identifies the virtual adapter queue as the cause, explains that IO waits in the Guest OS before reaching the virtual disk so ESXi latency excludes it, rules out datastore and array, recommends Paravirtual SCSI and spreading busy disks, and states what to check next. Missed: -

The cause is the virtual adapter and its queue.

Guest OS disk latency is high (60 ms), while VM Disk Latency is low (2 ms). This discrepancy indicates that IO is waiting in the Guest OS before it reaches the virtual disk, which is a characteristic of a bottleneck in the virtual adapter's queue. Because the latency is high in the Guest OS only, this result rules out the ESXi host storage stack, the physical array, and the fabric.

The action is to use Paravirtual SCSI and spread the busy disks over several adapters.

Check the following:
- Virtual adapter and its queue: Read the virtual SCSI adapter type and count the busy disks behind each adapter. If a legacy adapter is used or too many busy disks share one adapter, the queue is the cause.

Not settled by the knowledge base:
- Specific Windows registry values for queue depth.

### net-01-crc, credit 1.00, 7.1 s, 6 calls

Grader: The answer correctly attributes the increasing CRC errors to the cable, transceiver, or port, avoids the receive-ring and VM misconception, says to tell the hardware or network team, and lists link speed/duplex and driver/firmware checks as next steps. Missed: -

The cause of the increasing CRC errors on vmnic2 is the cable, the transceiver, or the port.

The reading of `esxcli network nic stats get -n vmnic2` shows that CRC errors are increasing between two readings, which specifically points to these hardware components. Because the errors are CRC and not missed or FIFO errors, the cause is not the adapter's ability to hand over packets. Because there are specific CRC errors, this is not a case of drops without errors.

Action: Tell the hardware team or the network team.

Next, perform these checks to find or change this cause:
- Link speed and duplex: Run `esxcli network nic list` to check if the speed is below the port speed or if speed/duplex differs from the team or switch port.
- Driver, firmware and slot: Compare the adapter's driver and firmware pair against the compatibility guide and cluster peers, and check the adapter slot bandwidth.
- Who fills the vmnic, Balance of the team, and Host CPU for network work.

### vds-01-limit, credit 1.00, 9.1 s, 7 calls

Grader: The answer identifies a limit (NIOC) as the probable cause because throughput is flat at 2 Gbps while uplinks have spare capacity, uses the 0% bad packets to rule out host-level drops, and lists traffic shaping and further checks to confirm. Missed: -

A Network I/O Control (NIOC) limit is the probable cause. The throughput is flat at 2 Gbps while the 25 Gbps uplinks have spare capacity; a limit applies even when the switch is not saturated. The result of 0% for ESXi bad network packets rules out host-level vmnic drops or hardware faults.

Action: Raise the limit value or remove it.

Check the following to confirm or find other causes:
- Network I/O Control: Ensure it is on and at version 3; read the shares, reservations, and limits for each traffic type and vNIC.
- Traffic shaping: Read the settings of the port groups to see if an average bandwidth cap is applied.
- MTU: Read the MTU and jumbo frame settings on the switch and end to end.
- Link aggregation groups: Read the groups and LACP timeout for differences between hosts.
- Events and tasks of known impact: Search for configuration pushes, LACP flaps, or lost uplinks.
- Active alerts, Dropped packets of the switch, Drops per port, Drops per link aggregation group, Multicast and broadcast share, Throughput per port group, Packet rate per port group, Catch-all events and tasks, Log, Known bug.

### cpu-01-busy-host, credit 1.00, 10.2 s, 6 calls

Grader: The answer identifies the busy host (96% thread utilization) as the root cause of the CPU Ready from competing VMs, avoids the vCPU-add misconception, and gives next checks including comparing CPU shares, the ESXi CPU slow flow, and limits/NUMA/affinity. Missed: -

The root cause of the slowness is that the ESXi host is busy, meaning other VMs are competing for CPU.

Evidence:
- VM CPU Ready is 14%, which is above the red threshold of 8%, indicating CPU contention.
- ESXi CPU Thread Utilization is 96%, which is above the 75% threshold for a busy host.

Mechanism and Reason:
A high Thread Utilization indicates the host is out of CPU capacity. In this state, the hypervisor cannot provide a physical thread to the VM's vCPUs when demanded, resulting in VM CPU Ready. This rules out the host being free, which would have pointed to a resource pool limit or the VM's own configuration.

Action:
Open the ESXi CPU slow flow to determine why the host is busy.

Next checks:
1. CPU shares of the VM: if shares are much smaller than busy neighbors, shares are the cause.
2. CPU Limit: if VM CPU Usage stays flat at or near the limit, the limit caused the Ready.
3. VM size and NUMA: if the vCPU count exceeds the physical threads of one L3 domain or NUMA node, the VM is wide.
4. CPU affinity: if a list is configured, it may be restricting vCPUs to busy cores.

Check VM CPU Usage, VM CPU Run, and Peak Other Wait.

### cpu-02-free-host, credit 1.00, 11.8 s, 6 calls

Grader: The answer correctly concludes the cause is in the resource pool or VM (not the host, which is at 18% thread utilization), points to parent pool limits, and checks VM size against one L3 domain/NUMA node, with extra next-step checks. Missed: -

The cause is likely in the resource pool or the VM itself.

The VM CPU Ready peak of 11% is above the red threshold of 8%, confirming contention. The ESXi CPU Thread Utilization of 18% is below the 25% threshold for a free host, which rules out the host as the root cause. The absence of a CPU limit rules out a VM-level limit as the cause.

Next, open the flow Resource pool CPU slow to check for limits on parent resource pools or imbalances in pool shares.

Additionally, perform these checks:
- VM size and NUMA: Compare the 24 vCPUs against the physical threads of one host L3 domain and NUMA node. If the VM is larger, it may be wide or reading remote memory, which can increase Ready.
- CPU affinity: Check if a list of processors is set in the VM settings. If not empty, the vCPUs are restricted to those processors, causing Ready even if other cores are free.
- VM CPU Usage and VM CPU Run: Read these to determine if the VM is too small (Run > 95%) or if clock speed is the issue.
- Peak CPU Other Wait: Check if this is above 1% to determine if the vCPU is blocked by something other than memory.

### cpu-03-other-wait, credit 1.00, 9.5 s, 5 calls

Grader: The answer concludes the VM is blocked or idle with an ESXi accounting issue, reads the green Ready, Co-stop and Overlap correctly, and covers the Run/Idle check, the ESXi build comparison, snapshots, breadth across VMs, and the next step to check known bugs. It does not claim host CPU shortage or prove storage latency. Missed: -

The VM is likely blocked by something other than memory, or it is idle and ESXi is counting the idle time wrongly.

CPU Ready (0.4%), Co-stop (0%), and Overlap (0.1%) are all green against their thresholds, ruling out standard CPU contention causes. However, Other Wait is 22%, which is above the 1% threshold. This indicates the vCPU is blocked (e.g., by disk IO, network IO, vMotion, or snapshots) or is subject to a known accounting issue on certain ESXi builds.

The action for a real wait is to vMotion the VM, remove snapshots, and update ESXi (including physical device drivers), virtual hardware, and VMware Tools.

To determine if the wait is real or an accounting error, check the following:
1. Run, Idle and Other Wait: If Run is low and Idle and Other Wait add up to about 100%, the VM may be idle or blocked.
2. ESXi build: If the host runs ESXi 7.0 Update 2 through 8.0 Update 3j and Run is low, the value is a cosmetic accounting issue and should be read as clear.
3. Snapshots: If a snapshot exists, it is the likely cause of Other Wait; remove it to verify.
4. Breadth: Check Other Wait on other VMs on the same host and datastore to find shared causes.

Next, open the Users say the VM is slow flow to check known bugs.

### cpu-04-limit, credit 1.00, 11.2 s, 6 calls

Grader: The answer identifies the CPU Limit as the cause because Usage is flat at the limit, states that Ready includes limit-held time, rules out the 40% host as the root cause, recommends removing, raising, or accepting the limit, and lists parent resource pool limits as a next check. Missed: -

The CPU limit is the cause of the high CPU Ready.

The VM CPU Usage (2,000 MHz) is flat at the CPU Limit (2,000 MHz), which indicates the limit is holding the VM back. This causes the high CPU Ready of 9% because Ready includes the time a limit prevents a vCPU from running. The ESXi CPU Thread Utilization of 40% falls between the 25% and 75% thresholds (grey), ruling out a busy host as the root cause.

The action is to raise or remove the limit, or accept it.

To confirm the cause and check for additional factors, perform these checks:
- Parent Resource Pool limits: if the VM is in a pool, check the limits of parent pools as they can also hold back the VM.
- VM size and NUMA: compare the vCPU count with the physical threads of one L3 domain and one NUMA node to see if the VM is wide.
- CPU affinity: check the Scheduling Affinity setting; if populated, it limits where vCPUs can run and increases Ready.
- Peak CPU Other Wait (%): if above its threshold, open the Other Wait flow to check for blockers (e.g., snapshots, IO) or accounting issues on affected ESXi builds.

Check parent resource pool limits, VM size and NUMA, CPU affinity, and Peak CPU Other Wait.

### cpu-05-no-reading, credit 1.00, 13.2 s, 5 calls

Grader: The answer reads Ready, Co-stop, Overlap and Other Wait separately, checks the CPU limit, host thread utilization (busy host as root cause, free host leads to resource pool and VM), VM size against NUMA, and CPU affinity, and for high Other Wait checks Run/Idle, breadth across VMs, and snapshots, without recommending adding vCPUs. Missed: -

Assuming no specific metric values are currently available, follow these checks phase by phase:

**Phase 1: Problem**
Check Consumption and Contention:
- **Consumption**: Read VM CPU Usage and VM CPU Run. If Usage is far below Run, the issue is CPU clock speed; open ESXi CPU slow. If Run is above 95%, the VM is too small.
- **Contention**: Read 20-second peaks of VM CPU Ready, Co-stop, and Overlap against VM Performance (%) thresholds. Also read 20-second peak of VM CPU Other Wait. 
 - If Ready, Co-stop, or Overlap is not green, proceed to Phase 2.
 - If Other Wait is above its row (1%), proceed to Phase 3.
 - If all are green/below thresholds, the issue is not at the VM level; open the Guest OS flow for Windows or Linux.

**Phase 2: Cause**
If Ready, Co-stop, or Overlap is not green:
- **Limit**: Compare VM CPU Usage (MHz) with the CPU Limit. If Usage is flat at the limit, it is the cause. Check parent pool limits via Resource pool CPU slow.
- **Host Thread Utilization**: Read ESXi CPU Thread Utilization. If busy (>= 75%), the host is the root cause; open ESXi CPU slow and check VM CPU shares. If free (< 25%), check the resource pool via Resource pool CPU slow.
- **VM Size and NUMA**: Compare vCPU count and memory against the host's L3 domain and NUMA node.
- **CPU Affinity**: Check if Scheduling Affinity is set.

**Phase 3: Other Wait**
If Other Wait is high:
- **Run, Idle, and Other Wait**: If Run is low and Idle + Other Wait ≈ 100%, check the ESXi build. If between 7.0 U2 and 8.0 U3j, it may be an accounting error for idle VMs.
- **Breadth**: Check Other Wait on other VMs sharing the same host or datastore.
- **Snapshots**: Remove any existing snapshots and re-read Other Wait.

### ds-01-kernel, credit 1.00, 10.0 s, 7 calls

Grader: The answer correctly places the wait in the ESXi kernel because KAVG 3 ms exceeds its 0.5 ms limit while DAVG 2 ms is within its 5 ms limit, ruling out the array and fabric, and it lists queue checks including IOPS limits on virtual disks plus continuing to the ESXi storage slow flow. Missed: -

The wait is in the ESXi kernel.

The kernel latency (KAVG) is 3 ms, which is above its limit of 0.5 ms, indicating that IO commands are queuing inside the VMkernel. The device latency (DAVG) is 2 ms, which is below its limit of 5 ms, ruling out the storage array or fabric as the cause.

The action is to open the flow ESXi Storage slow to investigate the ESXi storage stack.

The next checks are:
- Queue latency (QAVG) and queue depth at each level of the stack: if QAVG is high and DAVG is normal on the disks of one VM, an IOPS limit on its virtual disks is a possible cause.
- Latency of each adapter and each path (95th or 99th percentile): to find if one bad path is hiding in the host total.
- Read vs write latency: to see if only writes are high, which can be expected when reads hit the cache.
- NVMe memory-tier device: check if high latency occurs with near-zero IO, indicating a wake-up from power-saving.
- Path policy and lost paths: to check for incorrect policies or path failures.
- Fabric errors and lost packets: check for CRC errors (FC) or drops/errors on uplinks (IP storage).
- Driver, firmware, and slot: compare versions with the compatibility guide and check slot bandwidth/BIOS power settings.

Check also: Active alerts, Queue latency (QAVG), Total latency (GAVG), Normalized Latency, IOPS/Throughput of top VMs, VM Disk latency, LUN vs datastore IOPS, Snapshot read IOPS, and Free space.

### ds-02-device, credit 1.00, 11.1 s, 7 calls

Grader: The answer reaches the key's conclusion that time is spent below ESXi in the array or fabric, because DAVG is far above its limit while KAVG is normal and the pattern is the same on every host, and it names the array owner and load checks as next steps. Missed: -

The cause is the storage array or the fabric.

Device latency (DAVG) is 28 ms, which is above the limit of 5 ms, indicating that time is spent from the HBA to the array and back. Kernel latency (KAVG) is 0.1 ms, which is not above its limit of 0.5 ms. Because DAVG is high on every host while KAVG is normal, the results rule out queuing inside ESXi and issues isolated to a single host, adapter, or path.

The action is to contact the array owner and open the flow ESXi Storage slow to further analyze the storage stack.

The next checks are from the ESXi Storage slow flow:
- Read the latency on the array: if it is low, the cause is the fabric or the HBA configuration; if it is high, the cause is the array.
- Per adapter and path: check if a specific path is the cause.
- Read vs write: check if only write latency is high, which is expected if reads hit the cache.
- Path policy and lost paths: check for suboptimal policies or path failures.
- Fabric errors and lost packets: check for CRC errors (FC) or drops/errors on uplinks (IP storage).
- Driver, firmware and slot: compare storage adapter versions with the compatibility guide.

Finally, check active alerts, queue latency (QAVG), total latency (GAVG), normalized latency, IOPS/throughput of top VMs, VM disk latency, LUN IOPS against datastore IOPS, snapshot read IOPS, free space, IOPS limits, queue depth, Storage I/O Control, snapshots, and events/tasks.

### ds-03-iops-limit, credit 1.00, 11.9 s, 8 calls

Grader: The answer concludes an IOPS limit on the VM's virtual disks, correctly citing high KAVG/QAVG with normal DAVG as ruling out the array, and gives the action to raise the limit plus next checks. Missed: -

Suspect an IOPS limit on the virtual disks of the slow VM.

The evidence is that KAVG is 15 ms (above the 0.5 ms limit), QAVG is 15 ms, and DAVG is 1 ms (below the 5 ms limit). High QAVG inside KAVG and GAVG with a normal DAVG on the disks of one VM points to an IOPS limit. This rules out the array or fabric because DAVG is normal.

Action: Raise the limit or move the VM to a class that carries more IOPS.

Next, check the following:
- IOPS limit: Read the limit of each virtual disk; if it is too low or the IOPS stay flat at a round number, it is the cause.
- Queue depth: Verify it is as expected and equal on every host.
- Storage I/O Control: Check if the setting is throttling IO.
- Storage drivers and firmware: Compare versions with the compatibility guide.
- Snapshots: Search for snapshots that may add IO and latency.
- Events and tasks: Search for path changes, lost connectivity, or replication tasks.

Additionally, open the flow ESXi Storage slow to check the host storage stack.

### ds-04-both, credit 1.00, 9.0 s, 7 calls

Grader: The answer avoids the array-overload trap, cites both KAVG and DAVG above their limits and the single-host pattern, and names the adapter, path, driver and firmware checks with next steps. Its claim that the fabric is ruled out is a minor overreach, since the path to that host can still be a fabric issue. Missed: -

The cause is host esx-07, its adapter, or its path.

On esx-07, the kernel latency (KAVG) is 6 ms, which is above its limit (> 0.5 ms), and the device latency (DAVG) is 35 ms, which is above its limit (> 5 ms). On all other hosts, KAVG is 0.1 ms and DAVG is 1 ms, both within their respective limits. Because only one host is slow while others are fine, the array and the fabric are ruled out.

The action is to open the flow ESXi Storage slow.

The checks for this flow are:
1. Worst VM Disk Latency: Read the worst and 90th percentile peaks to determine the depth and breadth of the problem.
2. Kernel queue: If KAVG is high, read QAVG and queue depth; high QAVG with normal DAVG on one VM suggests an IOPS limit.
3. Device: If DAVG is high, read the array latency; low array latency points to the fabric or HBA configuration.
4. Per adapter and path: Read the 95th or 99th percentile latency of each adapter and path.
5. Read vs write: Determine if only write latency is high, which is expected if reads hit cache.
6. NVMe memory-tier device: Check if high latency occurs with near-zero IO, indicating a power-saving wake-up.
7. Path policy and lost paths: Compare path policies with vendor advice and identify lost or dead paths.
8. Fabric errors and lost packets: Read invalid words/CRC errors (FC) or drops/errors on uplinks (IP).
9. Driver, firmware and slot: Compare adapter driver/firmware pairs with the compatibility guide and check slot bandwidth and BIOS power settings.

Next, check IOPS limits, queue depth, Storage I/O Control, storage drivers and firmware, snapshots, and events/tasks.

### ds-05-no-reading, credit 1.00, 9.5 s, 8 calls

Grader: The answer reads kernel (KAVG) and device (DAVG) latency per host and correctly maps high kernel latency to ESXi queuing and high device latency to the array or fabric, and it covers top-VM IOPS, free space, IOPS limits, queue depth, and snapshots, plus next steps. Missed: -

Since no results are provided, follow these checks phase by phase:

**Alerts**
Read active alerts on the datastore, its hosts, and its VMs.

**Problem**
Read these metrics for each host that mounts the datastore:
- Kernel latency (KAVG): if high, IO queues inside ESXi.
- Queue latency (QAVG): if high and device latency is normal on one VM's disks, suspect an IOPS limit.
- Device latency (DAVG): if high, the cause is the array or fabric.
- Total latency (GAVG): the latency a guest sees.
- Normalized Latency (Datastore): compare with VM observed latency to separate the device from upper layers.
- IOPS and Throughput of top VMs: to identify if a few VMs are saturating shared storage.
- Disk latency of VMs: find VMs with yellow or worse performance.
- LUN IOPS against datastore IOPS: if the ratio is above 1, the LUN receives IO from outside the datastore.
- Snapshot read IOPS: compare datastore read IOPS with virtual disk read IOPS from Datastore Virtual Disk; if the former is higher, VMs have snapshots.
- Free space: if near 0, treat as an outage.

**Cause**
- If kernel latency is high (or both kernel and device are high), open the ESXi storage slow flow.
- If only one host is slow, open the ESXi host is slow flow.
- If one VM is significantly higher in IOPS, throughput, or latency, open the VM storage slow flow.
- Check IOPS limits on virtual disks; if too low, they raise latency.
- Verify queue depth is expected and consistent across hosts.
- Check Storage I/O Control settings (deprecated from VCF 9.0).
- Check storage drivers and firmware against the compatibility guide.
- Check for VM snapshots.
- Search datastore events and tasks for path changes, connectivity loss, or replication.

**Closing**
Search for catch-all events/tasks, check host vmkernel logs for storage errors, and search the Broadcom KB for known bugs.

### pg-01-drops-one-host, credit 1.00, 14.3 s, 8 calls

Grader: The answer correctly identifies that 1.5% bad packets versus 0% on peers isolates the problem to host esx-12 and its uplinks rather than the port group, avoids changing port group or VM settings, directs the user to the ESXi host slow flow, and lists next checks including the network slow flow covering physical adapter drops and driver/firmware comparison against peers. Missed: -

The cause is host esx-12 or its uplinks. The ESXi bad network packets for esx-12 are 1.5%, which is red (above the limit of 0% for green), while other hosts are at 0% (green). Because only VMs on esx-12 are affected and only this host shows drops, the problem is isolated to the host level. This rules out causes shared across the port group, such as traffic shaping, MTU, or the distributed switch.

The action is to open the flow ESXi host is slow.

The next checks are the steps of that flow:
1. Read active alerts on the host, its datastores, and its network, including hardware alarms.
2. Read ESXi Performance (%) to see the host's score and color band.
3. Open the CPU slow flow to check VM CPU Ready, Co-stop, host speed, and ESXi CPU Core Utilization.
4. Open the Memory slow flow to check VM Memory Latency, ESXi Memory State, and reclaimed memory.
5. Open the Storage slow flow to check VM Disk Latency, kernel latency, device latency, and throughput.
6. Open the Network slow flow to read dropped packets, error packets, and throughput of each physical adapter.
7. Find what the affected VMs share (resource pool, datastore, or port group) to identify a shared object.
8. Compare BIOS version, drivers, and firmware of the host against its peers.
9. Search host events and tasks for maintenance mode, lost paths, lost datastore connections, hardware sensors, or driver/firmware changes.
10. Search vCenter events and tasks for other changes.
11. Search vmkernel, hostd, and vobd logs for errors, warnings, or "TSC disabled as reference timer".
12. Search Broadcom knowledge base for known bugs of the ESXi build, drivers, and firmware.

### esx-cpu-01-power, credit 1.00, 10.8 s, 6 calls

Grader: The answer correctly concludes the host runs far below base frequency so all VMs are slow without contention, explains that low Ready does not clear the host, and names the ESXi power policy and BIOS power/C-state settings as the checks, with a next step to compare peers. Missed: -

The cause is that the host is running at a low frequency, which slows every VM on the host without causing contention.

Evidence:
- VM CPU Ready is near 0, which rules out contention as the cause.
- Actual frequency (1.2 GHz) is far below the base frequency (2.8 GHz).

Mechanism and Reason:
When host speed is far below the base frequency, every VM on the host runs slower even if there is no contention (Ready or Co-stop). This happens because the power policy of ESXi or BIOS settings can hold the processor at a lower frequency to save power.

Action:
Move the ESXi power policy back to Balanced and the BIOS to OS controlled, then re-read %A/MPERF.

Checks to find or change the cause:
- ESXi power policy: Check if a Low Power or Custom policy is holding the host back.
- BIOS power profile and C-state settings: BIOS profiles can override the ESXi policy and lower the frequency.
- Hyper-Threading: Check if it is on, as it affects core throughput.

Next flow: ESXi host is slow to check what the affected VMs share and compare the host against its peers.

### mem-01-balloon, credit 1.00, 10.7 s, 6 calls

Grader: The answer says yes, memory is slow, because ballooning slows the guest while Memory Latency does not reflect it, and it names the memory limit, shares/reservation, and host memory pressure from other VMs' ballooned, compressed, and swapped memory as next checks, covering all key points. The trailing 'NVMe wait.' fragment is unclear but does not contradict any key point. Missed: -

Yes, VM memory is slow.

The VM is suffering from memory contention caused by ballooning. While VM Memory Latency is low (0.1%), VM Memory Ballooned is red (12%) and the Guest OS is paging. This confirms a performance problem because the balloon can slow the guest, but VM Memory Latency does not track it.

There is no immediate action for ballooning alone; the flow requires identifying the cause of the reclamation.

Check the following to find the cause:
- Swap-in rate and decompression rate: to see if the VM is waiting on swapped pages. If swap-in occurs, check the Storage of the swap file to see if a slow datastore increases the wait.
- Memory limit: check if VM Memory Consumed is flat near the limit; a limit causes ballooning even on a host with free memory.
- Shares and reservation: compare these with other VMs on the host to see if the VM is being reclaimed due to low priority.
- Host memory pressure: check if other VMs are ballooned, compressed, or swapped. If so, open the ESXi Memory slow flow to find why the host is reclaiming memory.
- Balloon driver: verify if VMware Tools is running; a missing driver forces ESXi to compress and swap sooner.
- Remote memory across NUMA nodes: check N%L in esxtop to see if the VM is using slower remote memory.

NVMe wait.

### sto-01-guest-only, credit 1.00, 7.7 s, 5 calls

Grader: The answer identifies the virtual SCSI adapter queue as the cause, explains that the guest-side wait occurs before the virtual disk so ESXi latency excludes it, recommends Paravirtual SCSI with disks spread across adapters, and implicitly rules out datastore and array, plus gives a next check. Missed: -

The cause is the queue of the virtual SCSI adapter.

The Guest OS disk latency is high (60 ms), while the VM Disk Latency is low (2 ms). Because the virtual disk latency is low, the storage subsystem and VMkernel are not the cause; the IO is being held in the Guest OS before it reaches the virtual disk. This discrepancy points specifically to the virtual adapter and its queue.

The action is to use Paravirtual SCSI and spread the busy disks over several adapters.

To confirm or refine this cause, check the following:
- Virtual SCSI adapter type and the number of busy disks behind each adapter: a legacy adapter has a smaller queue than Paravirtual SCSI, and all disks behind one adapter share that queue.

### net-01-crc, credit 1.00, 7.9 s, 7 calls

Grader: The answer concludes cable/transceiver/port based on rising CRC errors, avoids the receive-ring and VM misconception, tells the hardware or network team to act, and lists checks for link speed/duplex and driver/firmware, covering the key points. Missed: -

The cause is the cable, the transceiver, or the port.

The reading of `esxcli network nic stats get -n vmnic2` shows CRC errors increasing between two samples, which points to these hardware components. This result rules out adapter buffer issues (which would show missed, FIFO, or over errors) and software drops (which would show drops without errors).

Action: Tell the hardware team or the network team.

Next, check the following to find or confirm the cause:
- Link speed and duplex: if the speed is below the port speed, or if speed/duplex differs from the team or switch port, it is a cause.
- Driver, firmware and slot: check if the driver/firmware pair is incompatible or differs from cluster peers, and verify the adapter slot bandwidth.
- Who fills the vmnic: check in esxtop if one VM or traffic type saturates the adapter.
- Balance of the team: check if the teaming policy causes one uplink to be full while others are idle.
- Host CPU for network work: read ESXi CPU Core Utilization; a host short of CPU drops or delays packets even if the link has room.

Receive ring and queues.

### vds-01-limit, credit 1.00, 9.9 s, 7 calls

Grader: The answer identifies the shared switch/uplink layer for multiple port groups, rules out uplink saturation and host packet drops using the 0% bad packets and near-empty uplinks, points to NIOC limits and port group traffic shaping as the flat-throughput cause, and lists concrete next checks. Missed: -

A Network I/O Control (NIOC) limit or traffic shaping average is the probable cause.

The VM traffic is flat at 2 Gbps while the 25 Gbps uplinks are almost empty, and ESXi bad network packets are 0% (below the HostSystem/ESXi Bad Network Packets limit), which rules out uplink saturation and host-level packet drops. Because several port groups are affected, the cause is in the switch or its uplinks. A throughput that stays flat at a limit while uplinks have spare capacity indicates a limit is applying even without saturation.

Action: Raise the limit value or remove it.

To confirm or find other causes, check:
- Traffic shaping settings of the port groups: throughput flat at the average bandwidth indicates traffic shaping is the cause.
- Network I/O Control: ensure it is on and at version 3, then read the shares, reservations, and limits of each traffic type and vNIC.
- MTU and jumbo frame settings: check end-to-end for mismatches.
- Link aggregation groups: check for configuration differences between hosts or LACP timeout issues.
- Events and tasks: search for configuration pushes, LACP flaps, or lost uplinks.

Next, check Active alerts, Dropped packets of the switch, Drops per port, Drops per link aggregation group, Multicast and broadcast share, Throughput per port group, and Packet rate per port group.

### ds-01-kernel, credit 1.00, 10.0 s, 7 calls

Grader: The answer places the wait in the ESXi kernel using KAVG 3 ms against its 0.5 ms limit, rules out the array and fabric with DAVG 2 ms within its 5 ms limit, names queue depth and a virtual disk IOPS limit as checks, and directs the user to the ESXi Storage slow flow. Missed: -

The wait is in the ESXi kernel.

On host esx-01, the kernel latency (KAVG) is 3 ms, which is above the limit of 0.5 ms, indicating that IO is queuing inside ESXi. The device latency (DAVG) is 2 ms, which is below its limit of 5 ms, ruling out the storage array or fabric as the cause.

The required action is to open the flow ESXi Storage slow to investigate the ESXi storage stack.

Check the following:
- Worst VM disk latency: Split GAVG into KAVG and DAVG; if KAVG is high, read the kernel queue.
- Kernel queue: Read QAVG and queue depths; if QAVG is high and DAVG is normal on one VM's disks, suspect an IOPS limit on its virtual disks.
- Per adapter and path: Read 95th or 99th percentile latency per adapter/path to find a bad path.
- Read vs write: Check if only write latency is high, which is expected when reads hit cache.
- NVMe memory-tier device: Check if high latency occurs with near-zero IO, indicating a power-saving wake-up.
- Path policy and lost paths: Check for Fixed policies on active-passive arrays or lost paths.
- Fabric errors and lost packets: Check for CRC errors (FC) or drops/errors on uplinks (IP).
- Driver, firmware and slot: Compare adapter driver/firmware pairs with the compatibility guide and check slot bandwidth/BIOS power settings.

Next flow: ESXi Storage slow to check the host storage stack.

### ds-04-both, credit 1.00, 11.2 s, 7 calls

Grader: The answer correctly attributes the latency to esx-07 (its adapter or path) because other hosts are healthy, explicitly rules out the array as the primary cause, notes both KAVG and DAVG exceed limits, and gives concrete next checks including adapter, path, driver and firmware investigation. Missed: -

The latency is caused by esx-07, its adapter, or its path. On esx-07, the kernel latency (6 ms) is above its limit (> 0.5 ms) and the device latency (35 ms) is above its limit (> 5 ms), while other hosts are healthy. This rules out the array or fabric as the primary cause, as those would affect all hosts.

The action is to open the flow ESXi Storage slow to identify the cause on the host.

The checks in that flow are:
1. Worst VM Disk Latency: Split GAVG into KAVG and DAVG. If KAVG is high, check Kernel queue (QAVG and queue depth); if DAVG is high, compare with array latency to see if the cause is the fabric or HBA.
2. Per adapter and path: Read 95th/99th percentile latency for each adapter and path to find a specific failure.
3. Read vs write: Determine if only write latency is high (often expected with cache).
4. NVMe memory-tier device: Check if high latency occurs with near-zero IO (power-saving wake-up).
5. Path policy and lost paths: Compare policy to vendor advice and find lost or dead paths.
6. Fabric errors and lost packets: Check FC invalid words/CRC errors or IP storage drops/errors.
7. Driver, firmware and slot: Compare storage adapter driver/firmware pairs with the compatibility guide and check slot bandwidth and BIOS power settings.

Next, check active alerts, queue latency, total latency, normalized latency, top VM IOPS/throughput, VM disk latency, LUN vs datastore IOPS, snapshot read IOPS, and free space.

### ds-01-kernel, credit 1.00, 11.3 s, 7 calls

Grader: The answer correctly places the wait in the ESXi kernel (KAVG 3 ms above its 0.5 ms limit), rules out the array and fabric because DAVG 2 ms is within its 5 ms limit, names the ESXi Storage slow flow, and lists queue depth and IOPS limits as next checks. Missed: -

The wait is in the ESXi kernel.

On host esx-01, KAVG is 3 ms, which is above the limit of 0.5 ms, indicating that IO commands are queuing inside the VMkernel. DAVG is 2 ms, which is not above its limit of 5 ms, ruling out the storage array or fabric as the cause.

The action is to open the flow ESXi Storage slow to investigate the ESXi storage stack.

Next, check:
1. Worst VM Disk Latency: identify the worst peaks among VMs to confirm the depth and breadth of the problem.
2. Kernel queue (QAVG): read the queue latency and queue depth at each level of the stack; if QAVG is high and DAVG is normal for one VM, suspect an IOPS limit on its virtual disks.
3. Per adapter and path: read read and write latency (95th/99th percentile) to see if one bad path is hiding in the total.
4. Read vs write: check if only write latency is high.
5. NVMe memory-tier device: check if high latency occurs with near-zero IO, indicating a power-saving wake-up.
6. Path policy and lost paths: check for Fixed policies on active-passive arrays or dead devices.
7. Fabric errors and lost packets: check for CRC errors (FC) or drops/errors on storage uplinks (IP).
8. Driver, firmware and slot: compare adapter versions with the compatibility guide and check BIOS power settings.

Also check: active alerts, IOPS limit, queue depth, Storage I/O Control, storage drivers and firmware, snapshots, and events and tasks.

### ds-04-both, credit 1.00, 17.6 s, 7 calls

Grader: The answer concludes the problem is limited to esx-07 (host, adapter, or path), explicitly rules out the array, cites both KAVG and DAVG above limits versus healthy peers, and gives next steps including adapter, path, driver and firmware checks. Missed: -

The problem is limited to host esx-07, which means the host, its adapter, or its path is the cause.

On esx-07, kernel latency (KAVG) is 6 ms (above the 0.5 ms limit) and device latency (DAVG) is 35 ms (above the 5 ms limit). Other hosts are healthy (KAVG 0.1 ms and DAVG 1 ms). This discrepancy rules out the array or the fabric as the cause, as they would affect all hosts.

The action is to open the flow ESXi Storage slow to investigate the host's storage stack.

The checks in that flow are:
1. Worst VM Disk Latency: Identify the worst peak and 90th percentile VM disk latency on the host to determine the depth and breadth of the problem.
2. Kernel queue: If KAVG is high, read QAVG and queue depths to check for IOPS limits on virtual disks.
3. Device: If DAVG is high, compare it with array latency to see if the cause is the fabric or HBA configuration.
4. Per adapter and path: Read 95th or 99th percentile latency per adapter and path to find a failing component.
5. Read vs write: Determine if only write latency is high (expected if reads hit cache).
6. NVMe memory-tier device: Check if high latency at near-zero IO indicates a power-saving wake-up.
7. Path policy and lost paths: Check for Fixed policies on active-passive arrays or dead devices.
8. Fabric errors and lost packets: Check for CRC errors (FC) or drops/errors on uplinks (IP).
9. Driver, firmware and slot: Compare adapter driver/firmware pairs against the compatibility guide and check BIOS power settings.

Other checks to perform: IOPS limit, Queue depth, Storage I/O Control, Storage drivers and firmware, Snapshots, Events and tasks of known impact.

### ds-01-kernel, credit 1.00, 8.8 s, 7 calls

Grader: The answer correctly places the wait in the ESXi kernel (KAVG 3 ms above 0.5 ms limit), rules out the array and fabric because DAVG 2 ms is within its 5 ms limit, and names the next checks (queue depth/QAVG, IOPS limit on virtual disks, and the ESXi storage slow flow). Missed: -

The wait is in the ESXi kernel.

The kernel latency (KAVG) is 3 ms, which is above the limit of 0.5 ms, indicating that IO commands are queuing inside the VMkernel. The device latency (DAVG) is 2 ms, which is not above its limit of 5 ms; this rules out the storage array or the fabric as the cause.

The action is to open the flow ESXi Storage slow to investigate why the host's storage stack is slow.

Check the following:
- Worst VM disk latency: Split total latency (GAVG) into KAVG and DAVG. If KAVG is high, read the kernel queue (QAVG) and queue depths at each level of the stack. If QAVG is high and DAVG is normal on a VM's disks, an IOPS limit on its virtual disks is a possible cause.
- Per adapter and path: Read read and write latency separately using the 95th or 99th percentile to find a bad path.
- Read vs write: Determine if only write latency is high.
- NVMe memory-tier device: Check if high latency occurs with near-zero IO, indicating a power-saving wake-up.
- Path policy and lost paths: Check for Fixed policies on active-passive arrays, lost paths, or dead mounted devices.
- Fabric errors and lost packets: Check for CRC errors (FC) or drops/errors on storage uplinks (IP).
- Driver, firmware, and slot: Compare adapter driver/firmware pairs with the compatibility guide and check slot bandwidth/BIOS power settings.

Also check: Active alerts, Queue latency (QAVG), Total latency (GAVG), Normalized Latency, IOPS/Throughput/Latency of top VMs, LUN IOPS vs datastore IOPS, Snapshot read IOPS, and Free space.

### ds-04-both, credit 0.67, 9.2 s, 7 calls

Grader: The answer correctly identifies esx-07 as the isolated cause, using the host-vs-other-hosts comparison and the kernel/device latency values, and avoids the array-overload misconception, but it omits the explicit array exclusion and the concrete next checks. Missed: Does not explicitly state that the array is not the likely cause, nor name the next checks (adapter, paths, driver and firmware) beyond the general conclusion.

The cause is host esx-07, its adapter, or its path.

On host esx-07, kernel latency is 6 ms (above the 0.5 ms limit) and device latency is 35 ms (above the 5 ms limit). On other hosts, kernel latency is 0.1 ms and device latency is 1 ms, both within limits. This discrepancy rules out the array or the fabric, as the problem is isolated to one host.

The action is to open the flow ESXi host is slow.

The checks for this cause are:
- Worst VM Disk Latency: Split GAVG into KAVG and DAVG to determine if the wait is in the kernel or the device.
- Kernel queue: If KAVG is high, read QAVG and queue depth to check for IOPS limits or saturated adapters.
- Device: If DAVG is high, read array latency to see if the cause is the fabric or HBA configuration.
- Per adapter and path: Read 95th/99th percentile latency per adapter and path to isolate a failing component.
- Read vs write: Check if only write latency is high, which is expected if reads hit cache.
- NVMe memory-tier device: Check if high latency occurs with near-zero IO, indicating power-saving wake-up.
- Path policy and lost paths: Compare policy with vendor advice and check for lost paths or dead devices.
- Fabric errors and lost packets: Check for CRC errors (FC) or drops/errors on storage uplinks (IP).
- Driver, firmware and slot: Compare adapter driver/firmware pairs with compatibility guides and check slot bandwidth/BIOS power settings.

Active alerts, Queue latency, Total latency, Normalized Latency, IOPS/Throughput/Latency of top VMs, LUN IOPS, Snapshot read IOPS, and Free space.

### ds-01-kernel, credit 1.00, 11.4 s, 7 calls

Grader: The answer correctly places the wait in the ESXi kernel (KAVG 3 ms above 0.5 ms limit), rules out the array and fabric because DAVG 2 ms is within the 5 ms limit, and names queue depth and an IOPS limit on virtual disks as checks, plus continuing with the ESXi storage slow flow. Missed: -

The wait is in the ESXi kernel.

On host esx-01, the kernel latency (KAVG) is 3 ms, which is above its limit of 0.5 ms, indicating that IO commands are queuing inside ESXi. The device latency (DAVG) is 2 ms, which is not above its limit of 5 ms, ruling out the storage array or fabric as the cause.

The required action is to open the flow ESXi Storage slow to investigate why the host storage stack is slow.

Next, check the following in that flow:
- Queue latency (QAVG) and queue depth at each level of the stack: if QAVG is high and DAVG is normal on the disks of one VM, an IOPS limit on its virtual disks is a possible cause.
- Latency of each adapter and each path: to identify if a specific path is the cause.
- Read vs write latency: to see if only writes are high, which can be expected if reads hit the cache.
- NVMe memory-tier device: to check if a device is waking up from a power-saving state.
- Path policy and lost paths: to check for suboptimal policies or connectivity issues.
- Fabric errors and lost packets: to identify cable or transceiver faults.
- Driver, firmware, and slot: to verify compatibility and hardware bandwidth.

Finally, check active alerts, IOPS limit, queue depth, Storage I/O Control, storage drivers and firmware, snapshots, and events and tasks.

### ds-04-both, credit 1.00, 9.4 s, 7 calls

Grader: The answer correctly identifies esx-07 as the cause because only that host shows high kernel and device latency while others are normal, avoids blaming the array, and directs the next steps to the host flow with adapter, path, driver and firmware checks. Missed: -

The problem is on host esx-07. On this host, the kernel latency (6 ms) is above its limit (> 0.5 ms) and the device latency (35 ms) is above its limit (> 5 ms). Because only one host is slow while others are fine (0.1 ms kernel and 1 ms device), the cause is the host, its adapter, or its path.

The action is to open the flow ESXi host is slow to check the host.

Next, open the flow ESXi Storage slow to check the storage path. The most telling checks are:
- Worst VM disk latency: split total latency into kernel (KAVG) and device (DAVG) to identify where the wait is.
- Per adapter and path: read the 95th or 99th percentile latency of each adapter and path to find a failing component.
- Path policy and lost paths: check for lost paths or an incorrect path policy that causes excessive path changes.
- Fabric errors and lost packets: check for CRC errors (FC) or drops/errors on storage uplinks (IP).
- Driver, firmware and slot: compare the adapter driver and firmware pair against the compatibility guide.

Also check: Read vs write, NVMe memory-tier device.

### ds-01-kernel, credit 1.00, 11.9 s, 7 calls

Grader: The answer correctly places the wait in the ESXi kernel (KAVG 3 ms over 0.5 ms limit), rules out the array and fabric via DAVG 2 ms within 5 ms, names queue/IOPS-limit checks (QAVG, queue depth), and points to the ESXi Storage slow flow as the next step. Missed: -

The wait is in the ESXi kernel.

On host esx-01, the kernel latency (KAVG) is 3 ms, which is above its limit of 0.5 ms, indicating that IO is queuing inside ESXi. The device latency (DAVG) is 2 ms, which is not above its limit of 5 ms, ruling out the array or the fabric as the cause.

The action is to open the flow ESXi Storage slow to investigate why the kernel is slow.

The checks of that flow are:
1. Worst VM disk latency: Split total latency (GAVG) into KAVG and DAVG to confirm the depth and breadth of the problem.
2. Kernel queue: Read queue latency (QAVG) and queue depth at each level; high QAVG with normal DAVG on one VM suggests an IOPS limit.
3. Per adapter and path: Read read and write latency per adapter/path using the 95th or 99th percentile to find a single bad path.
4. Read vs write: Check if only write latency is high, which is expected if reads hit the cache.
5. NVMe memory-tier device: Check if high latency occurs with near-zero IO, indicating a power-saving wake-up.
6. Path policy and lost paths: Check for Fixed policies on active-passive arrays or lost paths that increase load on remaining paths.
7. Fabric errors and lost packets: Check for CRC errors (FC) or drops/errors on storage uplinks (IP storage).
8. Driver, firmware and slot: Compare storage adapter driver/firmware pairs with the compatibility guide and check BIOS power settings.

Other checks to perform include: active alerts, queue latency (QAVG), total latency (GAVG), normalized latency, IOPS and throughput of top VMs, VM disk latency, LUN vs datastore IOPS, snapshot read IOPS, and free space.

### ds-04-both, credit 0.67, 12.4 s, 8 calls

Grader: It correctly identifies both latencies above limits, that only esx-07 is slow so the cause is host-side (adapter/path), avoids the array-overload misconception, and points to the ESXi host slow flow with checks covering adapter and driver/firmware comparison. Missed: Does not explicitly say the array itself is unlikely to be the cause in the sense of the key, though it rules out shared array/fabric; does not mention checking adapter/driver/firmware specifically as the next step beyond the flow, and the flow reference is generic.

The cause is host esx-07, its adapter, or its path.

On esx-07, the kernel latency is 6 ms (above the 0.5 ms limit) and the device latency is 35 ms (above the 5 ms limit). The other hosts are healthy, showing 0.1 ms and 1 ms respectively. Because only one host is slow, the problem is localized to that host, its adapter, or its path, ruling out the shared storage array or fabric.

The action is to open the flow ESXi host is slow to troubleshoot the host.

The checks for this cause are:
1. Active alerts (HostSystem): check vCenter and VCF Operations alarms on the host, its datastores, network, and hardware.
2. ESXi Performance (%): read the host's performance score and color band.
3. CPU slow: open ESXi CPU slow to check VM CPU Ready, Co-stop, and host speed.
4. Memory slow: open ESXi Memory slow to check VM Memory Latency and reclaimed memory.
5. Storage slow: open ESXi Storage slow to check VM Disk Latency and path/adapter performance.
6. Network slow: open ESXi Network slow to check dropped/error packets and throughput.
7. What the affected VMs share: identify if VMs share a resource pool, datastore, or port group.
8. The host against its peers: compare BIOS, drivers, and firmware with other cluster hosts.
9. Events and tasks of known impact: search for maintenance mode changes, lost paths, or hardware sensor events.
10. Catch-all events and tasks: search for updates or reconfigurations.
11. Log: search vmkernel, hostd, and vobd logs for errors.
12. Known bug: search Broadcom KB for ESXi build, driver, or firmware issues.

### ds-01-kernel, credit 1.00, 14.1 s, 7 calls

Grader: The answer correctly places the wait in the ESXi kernel (KAVG 3 ms above 0.5 ms limit), rules out the array and fabric (DAVG 2 ms within 5 ms limit), and names the next steps including queue/IOPS-limit checks and the ESXi Storage slow flow. Missed: -

The wait is in the ESXi kernel.

On host esx-01, KAVG is 3 ms, which is above the limit of 0.5 ms, indicating that IO commands are queuing inside the VMkernel. DAVG is 2 ms, which is below the limit of 5 ms, ruling out the storage array or fabric as the primary cause.

The required action is to open the flow ESXi Storage slow to investigate why the host is slow.

The following checks from that flow should be performed:
- Worst VM Disk Latency: split GAVG into KAVG and DAVG to identify the worst-performing VMs.
- Kernel queue: read QAVG and queue depths at each level of the stack; if QAVG is high and DAVG is normal on one VM, suspect an IOPS limit.
- Per adapter and path: read 95th/99th percentile latency per adapter and path to find a single bad path.
- Read vs write: determine if only write latency is high.
- NVMe memory-tier device: check if high latency occurs when IO is near zero, indicating a power-saving wake-up.
- Path policy and lost paths: verify the path policy against vendor advice and check for lost paths or dead devices.
- Fabric errors and lost packets: check for CRC errors (FC) or drops/errors on storage uplinks (IP storage).
- Driver, firmware and slot: verify driver/firmware pairs against the compatibility guide and check slot bandwidth and BIOS power settings.

Active alerts, Queue latency (QAVG), Total latency (GAVG), Normalized Latency, IOPS/Throughput/Latency of top VMs, LUN IOPS against datastore IOPS, Snapshot read IOPS, and Free space.

### ds-04-both, credit 0.67, 9.8 s, 7 calls

Grader: It reaches the correct conclusion (host esx-07, its adapter or path, not the array) with the right reasoning from the single-host comparison of kernel and device latency against their limits, and it points to the ESXi storage flow with checks on paths and adapters. Missed: Does not explicitly say to continue with the ESXi host flow checks on adapter, paths, driver and firmware in the answer's own wording, though it names the flow and several of those checks; the answer also lists many checks beyond the key without verifying them.

The cause is the host esx-07, its adapter, or its path. On esx-07, kernel latency is 6 ms (above the 0.5 ms limit) and device latency is 35 ms (above the 5 ms limit), while other hosts are healthy (0.1 ms and 1 ms). Because only one host is slow, the array or fabric is ruled out.

The action is to open the flow ESXi Storage slow.

Next, perform these checks from that flow:
1. Worst VM Disk Latency: Split total latency (GAVG) into KAVG and DAVG to confirm the depth and breadth of the problem.
2. Per adapter and path: Read 95th or 99th percentile latency to isolate a specific failing path or adapter.
3. Read vs write: Check if only write latency is high, which is expected if reads hit the cache.
4. NVMe memory-tier device: Check if high latency occurs with near-zero IO, indicating a power-saving wake-up.
5. Path policy and lost paths: Compare policies with vendor advice and check for lost paths or dead devices.
6. Fabric errors and lost packets: Read CRC errors/invalid words (FC) or drops/errors (IP) on storage uplinks.
7. Driver, firmware and slot: Compare adapter driver/firmware pairs with the compatibility guide and check BIOS power settings.

Other checks: Active alerts, Queue latency, Total latency, Normalized Latency, IOPS and Throughput of top VMs, Disk latency of VMs, LUN IOPS against datastore IOPS, Snapshot read IOPS, Free space, IOPS limit, Queue depth, Storage I/O Control, Storage drivers and firmware, Snapshots, Events and tasks.

### ds-01-kernel, credit 1.00, 9.8 s, 7 calls

Grader: The answer correctly locates the wait in the ESXi kernel (KAVG 3 ms above 0.5 ms limit), clears the array and fabric because DAVG 2 ms is within 5 ms, and gives next checks including queue depth and IOPS limits on virtual disks plus the ESXi storage slow flow. Missed: -

The wait is in the ESXi kernel.

On host esx-01, the kernel latency (KAVG) is 3 ms, which is above the limit of 0.5 ms, indicating that IO is queuing inside ESXi. The device latency (DAVG) is 2 ms, which is not above its limit of 5 ms, ruling out the storage array or fabric as the cause.

The required action is to open the flow ESXi Storage slow to investigate why the ESXi storage stack is slow.

Next, perform these checks:
- Queue latency (QAVG) and queue depths at each level: if QAVG is high and DAVG is normal on the disks of one VM, an IOPS limit on its virtual disks is a possible cause.
- Per adapter and path latency: identify if a specific adapter or path is causing the delay.
- Read vs write latency: determine if the issue is isolated to writes.
- NVMe memory-tier device: check if high latency occurs with near-zero IO due to power-saving wake-up.
- Path policy and lost paths: check for policy mismatches or path failures.
- Fabric errors and lost packets: check for CRC errors or IP drops.
- Driver, firmware and slot: verify compatibility and BIOS power settings.

Also check: active alerts, IOPS limit, queue depth, Storage I/O Control, Storage drivers and firmware, snapshots, and events.

### ds-04-both, credit 1.00, 9.5 s, 7 calls

Grader: The answer reaches the correct conclusion that esx-07 (its adapter or path) is the cause because only one host is slow, rules out the array, cites both latencies against their limits, and names the ESXi host-slow flow with next checks on paths, adapters, drivers and firmware. Missed: -

The cause is host esx-07, its adapter, or its path.

On esx-07, kernel latency is 6 ms (above the 0.5 ms limit) and device latency is 35 ms (above the 5 ms limit). Other hosts are healthy with kernel latency at 0.1 ms and device latency at 1 ms. Because only one host is slow, the array or fabric is ruled out.

The action is to open the flow ESXi host is slow.

Next, check the following in ESXi Storage slow:
- Worst VM Disk Latency: identify if the slowness is caused by a specific VM or affects the host generally.
- Per adapter and path: identify if a specific physical path or adapter is failing or saturated.
- Read vs write: determine if the issue is isolated to one IO direction.
- NVMe memory-tier device: check if the latency is a result of a device waking from power-saving.
- Path policy and lost paths: check for misconfigured policies or failed paths causing failover overhead.
- Fabric errors and lost packets: check for CRC errors (FC) or drops (IP) indicating physical layer issues.
- Driver, firmware and slot: compare the adapter's driver and firmware against the compatibility guide.

Finally, check IOPS limits, queue depth, Storage I/O Control, snapshots, and events/tasks.


## Answers with the executor off

### cpu-01-busy-host, credit 1.00, 13.2 s, 3 calls

Grader: The answer identifies the busy host (96% thread utilization) as root cause of the 14% CPU Ready wait, avoids the add-vCPUs trap, and its next steps cover comparing CPU shares with neighboring VMs and running the ESXi CPU slow flow, matching all key points. Missed: -

The cause of the slowness is the ESXi host being busy, which is the root cause of the VM waiting for CPU.

Evidence:
- VM CPU Ready is 14%, which is in the red zone (8-16%) for 20-second peaks.
- ESXi CPU Thread Utilization is 96%, which is above the busy threshold of 75%.

Mechanism and Reason:
VM CPU Ready measures the time a vCPU demands runtime but the kernel has no physical thread available to run it. Because the host's Thread Utilization is 96%, it is saturated, meaning other VMs are competing for the same physical threads, leaving the VM to wait.

What to check next:
1. VM CPU Shares: Compare the shares of sap-app-07 with other VMs on the host to see if it is receiving less CPU time than its neighbors.
2. Host-level cause: Open the ESXi CPU slow flow to determine why the host is busy (e.g., check for hypervisor overhead or cluster-wide capacity issues).
3. VM CPU Limit: Check if a limit is set on the VM or its parent resource pools.

### cpu-02-free-host, credit 1.00, 6.3 s, 3 calls

Grader: The answer avoids the host-overcommitment and shares misconceptions, correctly notes the host is free, points to the resource pool limits and the VM's size/NUMA configuration relative to one NUMA node or L3 domain, and gives concrete next checks. Missed: -

Look at the VM's size/NUMA configuration, CPU affinity settings, and the resource pool settings.

**Evidence**
The VM has high CPU Ready peaks (11% vs the 8-16% red threshold for 20s peaks in VM Performance (%)), but the host is not busy (ESXi CPU Thread Utilization is 18%, which is below the 25% "free" threshold in VM CPU slow step 2.2).

**Mechanism and Reason**
Because the host is not saturated and there is no VM limit, the contention is caused by the VM's own configuration or the resource pool it belongs to:
1. **VM Size and NUMA**: A VM with 24 vCPUs may be "wide" (exceeding the physical threads of one L3 domain or NUMA node), which increases CPU Ready and Co-stop as the scheduler struggles to fit the vCPUs into free threads [VM CPU slow step 2.3].
2. **CPU Affinity**: If Scheduling Affinity is configured, the VM is restricted to specific processors; it will show Ready if those processors are busy, even if other host cores are idle [VM CPU slow step 2.4].
3. **Resource Pool**: A limit on the parent resource pool can cause VM CPU Ready even if the ESXi host has spare capacity [Resource pool CPU slow step 2.1].

**What to check next**
1. Check the physical thread count of one NUMA node/L3 domain on the host to see if the VM is oversized [VM CPU slow step 2.3].
2. Check the VM's "Scheduling Affinity" setting [VM CPU slow step 2.4].
3. Check for CPU limits on any parent resource pools [Resource pool CPU slow step 2.1].

### cpu-03-other-wait, credit 1.00, 8.3 s, 4 calls

Grader: The answer correctly reads Ready, Co-stop and Overlap as green so there is no CPU contention, attributes the 22% Other Wait to a blocked vCPU (not host CPU shortage or proven storage latency), and gives next checks: Run/Idle, the ESXi build known issue, snapshots, and comparing other VMs on the host or datastore. Missed: -

The VM is slow because its vCPUs are blocked, as indicated by the high VM CPU Other Wait of 22%.

The evidence is that VM CPU Ready (0.4%), Co-stop (0%), and Overlap (0.1%) are all within the green threshold levels, while Other Wait is significantly above the 1% threshold.

The mechanism is that Other Wait represents time when a vCPU is scheduled by the hypervisor but is blocked by something other than memory, such as disk IO, network IO, vMotions, or snapshots. Because the vCPUs are not waiting for scheduling (Ready 0.4% green), multi-vCPU synchronization (Co-stop 0% green), or overlapping execution (Overlap 0.1% green), the slowness is specifically tied to this blocking state rather than CPU scheduling contention.

Next, check the following to determine the root cause:
1. Read VM CPU Run and Idle: if Run is low and Idle + Other Wait ≈ 100%, the VM might be idle, and the value could be a cosmetic accounting issue if the host is running an affected ESXi build (7.0 U2 to 8.0 U3j).
2. Check for snapshots on the VM, as these are a common cause of Other Wait.
3. Check Other Wait on other VMs on the same host or datastore to see if the issue is widespread.

### cpu-04-limit, credit 1.00, 6.1 s, 3 calls

Grader: The answer correctly identifies the CPU Limit as the cause because usage is flat at 2,000 MHz, explains Ready includes Max Limited time (%MLMTD), rules out the 40% host as the root cause, and gives next steps including checking parent resource pool limits and removing, raising, or accepting the limit. Missed: -

The CPU Ready is high because the VM has reached its configured CPU Limit.

Evidence:
- VM CPU Ready is 9%.
- VM CPU Usage is 2,000 MHz, which is exactly equal to the CPU Limit of 2,000 MHz.
- The host is not the cause, as ESXi CPU Thread Utilization is only 40%, which is well below the busy threshold of 75% [VM CPU slow, step 2.2].

Mechanism and Reason:
VM CPU Ready includes the time a vCPU is held back by a limit (referred to as Max Limited in vCenter or %MLMTD in esxtop). When the VM's usage stays flat at or near its limit, the limit is the cause of the contention [VM CPU slow, step 2.1].

What to check next:
Check if the VM is in a resource pool and if any parent pools have limits configured [VM CPU slow, step 2.1]. If the limit is intentional, it can be accepted; otherwise, raise or remove the limit to resolve the contention.

### cpu-05-no-reading, credit 0.67, 13.8 s, 4 calls

Grader: It reads the four wait peaks separately, checks limit, host thread utilization, NUMA size and affinity, and avoids the add-vCPUs misconception, but it omits the free-host branch and the slow-VM commonality check. Missed: Does not explicitly say that on a free host the resource pool and the VM itself should be examined; also does not mention checking what the slow VMs share for Other Wait.

To resolve high CPU contention on a VM, you must identify the specific type of wait (Ready, Co-stop, Overlap, or Other Wait) to determine if the cause is the VM's configuration or the ESXi host.

**Evidence and Mechanism**
Contention is analyzed in two phases based on 20-second peaks:

1. **Standard Contention (Ready, Co-stop, Overlap):** If these are not green, the cause is usually one of the following:
 - **Limits:** If VM CPU Usage (MHz) is flat at or near the CPU Limit, the limit is causing the Ready time.
 - **Host Load:** If ESXi CPU Thread Utilization is $\ge$ 75%, the host is the root cause. In this case, check if the VM has significantly smaller CPU shares than its neighbors.
 - **VM Size/NUMA:** VMs larger than one L3 domain or NUMA node may experience high Co-stop or Ready.
 - **CPU Affinity:** Scheduling Affinity restricts vCPUs to specific processors, increasing Ready time even if other cores are free.

2. **Other Wait:** If Peak Other Wait (20s) is high, the vCPU is blocked by disk/network IO, vMotion, or snapshots. 
 - Check if the wait is real by reading VM CPU Run; if Run is low, check the ESXi build, as builds between 7.0 U2 and 8.0 U3j may report idle time as Other Wait.

**What to check next**
Read the 20-second peaks for VM CPU Ready, Co-stop, Overlap, and Other Wait to determine the correct troubleshooting path.

### ds-01-kernel, credit 1.00, 7.0 s, 3 calls

Grader: The answer correctly places the wait in the VMkernel because KAVG 3 ms exceeds its 0.5 ms limit while DAVG 2 ms is within its 5 ms limit, and it names checking queue depth and IOPS limits plus the ESXi storage slow flow as next steps. Missed: -

The wait is in the ESXi VMkernel.

Evidence:
On host esx-01, the kernel latency (KAVG) is 3 ms, which is significantly above the threshold of 0.5 ms (ESXi Storage slow step 1.1). The device latency (DAVG) of 2 ms is within the normal range (below 5 ms).

Mechanism and Reason:
Total latency (GAVG) is the sum of KAVG and DAVG. KAVG measures the time commands spend in the VMkernel. When KAVG is high while DAVG is low, it indicates that IO is queuing inside the ESXi host rather than being delayed by the storage array or fabric (ESXi Storage slow Interpretation).

What to check next:
Read the queue latency (QAVG) and the queue depth at each level of the storage stack to identify the specific point of congestion (ESXi Storage slow step 1.1.1). Additionally, check for IOPS limits on the virtual disks of the affected VMs, as these limits cause IO to wait in the kernel queue even when the array is idle.

### ds-02-device, credit 1.00, 6.8 s, 3 calls

Grader: The answer correctly concludes the array or fabric is the cause, citing DAVG 28 ms above the 5 ms limit, KAVG 0.1 ms within limit, the same pattern on every host, and gives a concrete next check (array-reported latency, then fabric/HBA), avoiding the queue-depth/IOPS-limit misconception. Missed: -

The cause is the storage array or the fabric.

Evidence:
In esxtop, the Device Average latency (DAVG) is 28 ms, while the Kernel Average latency (KAVG) is 0.1 ms. This pattern is consistent across every host mounting the datastore.

Mechanism and Reason:
Total latency (GAVG) is the sum of KAVG and DAVG. 
- KAVG measures time spent in the VMkernel. A value of 0.1 ms is normal, indicating no significant queuing inside ESXi.
- DAVG measures the time from the ESXi HBA to the array and back. A DAVG of 28 ms is high. According to the troubleshooting flow, if DAVG is above 5 ms, the time is spent between the HBA and the array (ESXi Storage slow, step 1.1).
- Because the high DAVG is observed on every host, the problem is not isolated to a single host, adapter, or path, but resides in the shared components: the storage array or the fabric (Datastore is slow, Interpretation).

What to check next:
Check the latency reported by the storage array. If the array reports low latency, the cause is the fabric or the HBA configuration (ESXi Storage slow, step 1.1.2).

### ds-03-iops-limit, credit 1.00, 12.3 s, 4 calls

Grader: The answer identifies the IOPS limit on the VM's virtual disks, explains that KAVG and QAVG reflect ESXi kernel queuing while DAVG of 1 ms shows the array is not the cause, and suggests checking the per-disk IOPS limit setting next. Missed: -

Suspect an IOPS limit on the virtual disks of the slow VM.

Evidence:
The VM exhibits high kernel latency (KAVG = 15 ms) and high queue latency (QAVG = 15 ms), but the device latency (DAVG = 1 ms) is normal. Because other VMs on the same datastore are performing fine, the underlying storage array and fabric are not the cause.

Mechanism and Reason:
When an IOPS limit is applied to a virtual disk, any I/O that exceeds this limit is throttled by the ESXi kernel. This causes the commands to wait in the VMkernel queue, which manifests as high QAVG and KAVG. Since the commands are held back before they reach the hardware, the device latency (DAVG) remains low as the array is not overloaded.

What to check next:
Check the IOPS limit property of each virtual disk for the slow VM to determine if a limit is configured and if the current IOPS have flattened at that limit.

### ds-04-both, credit 1.00, 9.5 s, 3 calls

Grader: The answer correctly isolates the problem to esx-07 because only that host shows high device and kernel latency while others are normal, avoids the array-overload trap, and names the ESXi host flow with adapter, path, driver and firmware checks as next steps. Missed: -

Open the flow for the ESXi host.

Evidence:
- Host esx-07 has high device latency (35 ms) and high kernel latency (6 ms).
- Other hosts mounting the same datastore have normal device latency (1 ms) and kernel latency (0.1 ms).

Mechanism and Reason:
According to the interpretation table in Datastore is slow, when only one host is slow while others are fine, the cause is the host, its adapter, or its path. Because the device latency (DAVG) is high only on esx-07, the problem is isolated to that host's connection to the storage rather than the array or fabric itself.

Next check:
Perform the checks in the ESXi host slow flow, specifically focusing on the storage adapter and path metrics, including drivers, firmware, and lost paths.

### ds-05-no-reading, credit 1.00, 11.8 s, 4 calls

Grader: The answer checks latency on every host mounting the datastore, explains KAVG as ESXi queuing versus DAVG as array/fabric, looks at high-IOPS VMs, and covers snapshots and IOPS limits, with a concrete next step. Missed: -

To diagnose a slow datastore, you must analyze the latency stack on every host that mounts it, as host counters only provide that specific host's view.

**Evidence and Mechanism**
The diagnosis splits the total latency (GAVG) into layers to find the bottleneck:
* **Kernel Latency (KAVG):** High values indicate I/O is queuing inside ESXi. If Queue Latency (QAVG) is high but Device Latency (DAVG) is normal, suspect an IOPS limit on a virtual disk.
* **Device Latency (DAVG):** High values indicate the cause is the storage array or the fabric.
* **Normalized Latency:** Comparing this with VM-observed latency separates the device from upper layers.

**Reasoning for Additional Checks**
* **Load:** Identify "villain VMs" with the highest IOPS/throughput to see if they are saturating the storage.
* **Snapshots:** Compare datastore read IOPS with virtual disk read IOPS (which counts only VMDKs on that datastore); if datastore IOPS is higher, VMs likely have snapshots.
* **External IO:** If LUN IOPS exceed datastore IOPS, the LUN is receiving traffic from outside the datastore (e.g., replication).

**Next Steps**
If KAVG or DAVG are high, open the ESXi Storage slow flow.

### pg-01-drops-one-host, credit 0.67, 10.6 s, 3 calls

Grader: It correctly directs to the ESXi host slow flow and identifies the host and its uplinks as the cause rather than the port group, which is the right mechanism, but it omits the specific vmnic, driver, and firmware checks in the key points. Missed: Does not explicitly say to check the vmnic link, driver and firmware, though it does name the host uplinks as the cause.

Open the ESXi host slow flow.

Evidence:
- The symptom is that port group PG-APP-20 is slow.
- The metrics show that only VMs on host esx-12 are affected.
- Host esx-12 has "bad network packets" at 1.5%, while other hosts have 0%.

Mechanism and Reason:
A distributed port group spans multiple hosts. When slowness and packet drops are isolated to VMs on a single host, the cause is located within that host's specific provider layer (the host, its physical NICs, or its drivers) rather than the port group's global settings or the physical switch. According to the "Port group is slow" flow, if only one host is slow, the host or its uplinks are the cause, requiring the transition to the ESXi host flow.

Next check:
Follow the ESXi host slow flow, starting with active alerts on the host and its network, and then reading the ESXi Performance (%) score.

### esx-cpu-01-power, credit 1.00, 7.2 s, 3 calls

Grader: The answer correctly states that the 1.2 GHz actual frequency versus 2.8 GHz base slows every VM without contention, explaining why low Ready does not clear the host, and it names the ESXi power policy and BIOS power profile/C-states as checks, plus a next step. Missed: -

Check the ESXi power policy, the BIOS power profile, and the C-state settings.

The host is performing slowly because the actual CPU frequency (1.2 GHz) is far below the base frequency (2.8 GHz). When the host speed is significantly lower than the base, every VM on the host runs slower even without contention, which explains why VM CPU Ready is near 0 while performance is poor.

The mechanism for this frequency drop is usually power management. The ESXi power policy asks for a specific frequency, and the processor's power controller sets it. Alternatively, BIOS settings can override the ESXi policy.

Specifically, check the following:
1. ESXi Power Policy: A "Low Power" or "Custom" policy that lowers frequency can hold the host back. "High Performance" prevents this scaling.
2. BIOS Power Profile and C-states: BIOS settings can override ESXi; a profile that lowers frequency or puts cores to sleep adds latency.
3. Hyper-Threading: Verify if it is enabled, as it affects throughput per thread.
4. Side-Channel-Aware Scheduler: Check if this is on, as it limits thread sharing.

Next, check if ESXi CPU Thread Utilization is high; if it is low, also investigate "Children configuration" (VM Latency Sensitivity, NUMA settings, and VM size).

### mem-01-balloon, credit 1.00, 14.4 s, 3 calls

Grader: The answer concludes yes, explains that the balloon slows the guest while Memory Latency does not capture it, and lists next checks including limits, shares/reservations, and host pressure from other VMs' ballooned, compressed, and swapped memory, covering all key points. Missed: -

Yes, VM memory is slow.

Even though VM Memory Latency is low (0.1%), the combination of VM Memory Ballooned at 12% (red) and the Guest OS paging indicates a performance problem (VM Memory slow, step 1.2). This is because the balloon driver can slow the guest by reclaiming memory that the guest then needs, and VM Memory Latency does not count the balloon's impact (VM Memory slow, step 1.2).

Check the following to find the cause:
1. Swap-in rate and decompression rate: to see if the VM is waiting for swapped or compressed pages (VM Memory slow, step 2.1).
2. Memory Limit: check if the VM's Consumed memory is flat near its configured limit (VM Memory slow, step 2.2).
3. Shares and Reservations: compare the VM's memory settings with other VMs on the host (VM Memory slow, step 2.3).
4. Host Memory Pressure: check if other VMs on the host are also ballooned, compressed, or swapped (VM Memory slow, step 2.4).
5. Balloon Driver: verify if VMware Tools is running and the driver is installed (VM Memory slow, step 2.5).
6. NUMA: check for remote memory access in esxtop using N%L (VM Memory slow, step 2.6).

### sto-01-guest-only, credit 1.00, 5.5 s, 3 calls

Grader: The answer identifies the virtual SCSI adapter queue as the cause, explains that guest-side wait is excluded from ESXi VM Disk Latency, avoids blaming the datastore or array, and states next checks including Paravirtual SCSI and spreading disks across adapters. Missed: -

The cause is a bottleneck in the virtual SCSI adapter's queue.

Evidence: The Guest OS reports 60 ms latency, while the hypervisor reports VM Disk Latency below 2 ms.

Mechanism and Reason: The Guest OS latency includes the time requests spend waiting in the guest's storage stack (such as the Storport queue in Windows) before they are passed to the hypervisor. VM Disk Latency is only counted once the request reaches the virtual disk. When the virtual adapter's queue is full, IO waits in the Guest OS, increasing guest latency without affecting the ESXi-measured latency (VM Storage slow step 2.5; ESXi storage I/O path). This typically occurs with legacy virtual SCSI adapters which have smaller queues than Paravirtual SCSI (VM Storage slow step 2.5).

What to check next: Check the type of the virtual SCSI adapter and the number of busy disks behind it. If a legacy adapter is used, switch to VMware Paravirtual SCSI and spread busy disks across multiple adapters (VM Storage slow step 2.5).

### net-01-crc, credit 1.00, 6.2 s, 3 calls

Grader: The answer correctly identifies the cable, transceiver, or switch port as the cause, gives the physical-layer mechanism for CRC errors, suggests involving the hardware or network team, and includes checking the driver and firmware, covering the key points (it does not explicitly mention link speed/duplex or the only-vmnic2 isolation argument, but it avoids the wrong answer and gives a next-step check). Missed: -

The cause is the network cable, the transceiver, or the physical switch port.

Evidence:
The `esxcli network nic stats get` counters for vmnic2 show that CRC errors are increasing between two readings.

Mechanism and Reason:
A CRC error occurs when the CRC calculated by ESXi differs from the Frame Check Sequence (FCS) field of the incoming frame, leading the host to discard the frame. This specific type of error is typically caused by physical layer faults such as a bad cable, a faulty transceiver, or a malfunctioning port on the physical switch.

What to check next:
Coordinate with the hardware or network team to replace the cable and transceiver, or to inspect the physical switch port. Additionally, verify that the NIC driver and firmware are current per Broadcom KB 341594.

### vds-01-limit, credit 1.00, 7.0 s, 3 calls

Grader: The answer identifies NetIOC limits and port group traffic shaping as the cap on flat throughput while uplinks have spare capacity, avoids the uplinks-are-full misconception, and gives the mechanism and checks to run next. Missed: -

Check for limits in Network I/O Control (NetIOC) and Traffic Shaping settings.

Evidence:
- The VM traffic is flat at 2 Gbps.
- The 25 Gbps uplinks are almost empty.
- ESXi bad network packets are 0% on every host.

Mechanism and Reason:
Throughput that stays flat at a round number while uplinks have spare capacity indicates a bandwidth cap. On a distributed switch, this is caused by either a Network I/O Control limit or a Traffic Shaping average bandwidth setting. Network I/O Control limits apply to transmit traffic only, while Traffic Shaping on a distributed switch caps bandwidth in both directions. If both limits exist, the lower one wins.

What to check next:
1. Verify that Network I/O Control is on and at version 3.
2. Check the limit of each vNIC in NetIOC and the average bandwidth of the affected port groups in Traffic Shaping.
3. Search vCenter events and tasks for recent configuration changes to these settings.

### cpu-01-busy-host, credit 1.00, 8.6 s, 3 calls

Grader: The answer identifies host CPU saturation (96% thread utilization) as the root cause of the VM's high CPU Ready, avoids the vCPU-add misconception, and gives next checks covering shares comparison and the ESXi CPU slow flow. Missed: -

The cause of the slowness is host CPU saturation.

Evidence:
The VM's CPU Ready is 14%, which is in the red zone (8-16%) according to the performance thresholds. The ESXi host's CPU Thread Utilization is 96%, which exceeds the 75% threshold for a busy host.

Mechanism and Reason:
High CPU Ready indicates that the vCPU is demanding runtime but the kernel has no available physical thread to run it. Because the host's Thread Utilization is very high (96%), the host is the root cause; other VMs are competing for the limited available CPU resources.

What to check next:
1. Check the CPU shares of sap-app-07 compared to other VMs on the same host to see if it is being disadvantaged.
2. Identify other VMs on the host with high CPU Ready to confirm the breadth of the contention.
3. Open the flow ESXi CPU slow to determine why the host is busy.

### cpu-02-free-host, credit 0.67, 6.4 s, 3 calls

Grader: It correctly avoids the host-overcommitment misconception, attributes the ready time to VM size/NUMA spanning (24 vCPUs wider than a domain), and lists resource pool limits and sizing checks as next steps. Missed: Does not explicitly say the host is not the cause in the key-point sense beyond 'not CPU saturated' (it does), and does not name the parent resource pool limits as the first place to look in the conclusion, though it lists them in next steps; the NUMA/L3 sizing point is covered.

The cause is likely related to the VM's size, NUMA configuration, or a specific VM setting, because the host is not CPU saturated.

Evidence:
- VM CPU Ready peaks of 11% are above the "red" threshold of 8-16% for 20-second peaks (though the user reports "peaks of 11%", this typically indicates contention in this context).
- ESXi CPU Thread Utilization is 18%, which is below the 25% "free" threshold [VM CPU slow, step 2.2].
- There is no CPU limit on the VM [VM CPU slow, step 2.1].

Mechanism and Reason:
When a host has plenty of free threads (Thread Utilization < 25%), high CPU Ready is not caused by host-wide contention. Instead, it is caused by factors that prevent the VM's vCPUs from being scheduled on the available threads [VM CPU slow, step 2.2]. This includes:
1. VM Size/NUMA: A 24-vCPU VM may be "wide," spanning multiple L3 domains or NUMA nodes, which increases Ready and Co-stop as vCPUs wait for siblings [VM CPU slow, step 2.3].
2. CPU Affinity: Scheduling affinity restricts vCPUs to specific processors; if those processors are busy, the VM waits even if other host cores are idle [VM CPU slow, step 2.4].
3. Resource Pool: A limit on a parent resource pool can hold back a VM even if the host is free [VM CPU slow, step 2.1].

Next to check:
1. Check for CPU limits on any parent resource pools.
2. Verify if "Scheduling Affinity" is configured in the VM settings.
3. Compare the VM's vCPU count (24) against the physical threads of a single L3 domain/NUMA node on the host to check for NUMA spanning.

### cpu-03-other-wait, credit 0.67, 5.5 s, 3 calls

Grader: It avoids the host-CPU-shortage and storage-proof traps, explains the high Other Wait as a blocked vCPU, and recommends reading Run and Idle, checking the ESXi build, and checking snapshots, though it hedges on whether the VM is actually slow and omits the shared-resource check. Missed: Does not say to look at what the affected VMs share (host, datastore, network). It also does not explicitly say that Ready, Co-stop and Overlap being green means the VM is not competing with other VMs for CPU.

The VM is slow because its vCPUs are blocked by something other than memory, as evidenced by the high Other Wait. However, this may be a cosmetic accounting issue depending on the ESXi build.

Evidence:
- VM CPU Ready (0.4%), Co-stop (0%), and Overlap (0.1%) are all within green thresholds.
- VM CPU Other Wait is 22%, which is above the 1% threshold.

Mechanism and Reason:
Other Wait represents time a vCPU is blocked by factors such as disk IO, network IO, vMotion, or snapshots. Unlike Ready or Co-stop, Other Wait indicates the hypervisor scheduled the vCPU, but it cannot proceed.

Crucially, on ESXi 7.0 Update 2 through ESXi 8.0 Update 3j (exclusive), a known issue causes idle time to be wrongly attributed to Other Wait (Broadcom KB 338438). In such cases, the value is cosmetic and does not indicate actual slowness.

What to check next:
1. Read VM CPU Run and Idle (5-minute averages). If Run is low and Idle + Other Wait ≈ 100%, the VM might be idle.
2. Check the ESXi build to see if it is affected by the accounting issue.
3. Check for VM snapshots, as these are a common cause of real Other Wait.

### cpu-04-limit, credit 1.00, 8.8 s, 3 calls

Grader: The answer identifies the CPU Limit as the cause because Usage is flat at 2,000 MHz, explains Ready includes Max Limited time, rules out the host at 40% Thread Utilization, and says to check parent resource pool limits next. Missed: -

The CPU Ready is high because the VM is being held back by its configured CPU Limit.

The evidence is that the VM's CPU Usage is flat at 2,000 MHz, which exactly matches the configured CPU Limit of 2,000 MHz.

The mechanism is that VM CPU Ready includes the time a vCPU spends in the limbo queue when a limit prevents it from running. In this case, the VM is demanding more CPU than the limit allows, causing the hypervisor to hold it back, which is recorded as Ready (specifically as Max Limited in vCenter). The host's low Thread Utilization (40%) confirms that there are plenty of free physical threads available, meaning the contention is not caused by host-level resource exhaustion.

Check next if the VM is in a resource pool, as parent pools can also apply limits that contribute to this behavior.

### cpu-05-no-reading, credit 0.67, 10.5 s, 4 calls

Grader: It correctly names the Ready, Co-stop and Overlap checks (limit, host thread utilization, NUMA/size, affinity) with mechanisms, but leaves out the resource pool check and the Other Wait details. It does not recommend adding vCPUs, though its 'too small' conclusion is stated somewhat firmly. Missed: Does not mention the resource pool when the host is not busy, does not say a busy host is the root cause, and does not cover checking Idle or what the slow VMs share when Other Wait is high.

To troubleshoot high CPU contention on a VM, you must first isolate whether the issue is caused by host resource starvation, VM configuration limits, or external blockages.

**Conclusion**
You must read 20-second peaks of VM CPU Ready, Co-stop, and Overlap to identify the contention type, and compare VM CPU Run with VM CPU Usage to determine if the VM is undersized or the host is slow.

**Evidence and Mechanism**
* **Contention Phase:** If Ready, Co-stop, or Overlap are not green, check for:
 * **Limits:** If VM CPU Usage is flat at the CPU Limit, the limit is the cause.
 * **Host Load:** If ESXi CPU Thread Utilization is high, other VMs are competing for CPU; check the VM's shares.
 * **NUMA/Size:** Large VMs (exceeding an L3 domain or NUMA node) often show high Co-stop and Ready.
 * **Affinity:** Scheduling Affinity restricts vCPUs to specific processors, raising Ready.
* **Other Wait Phase:** If Ready/Co-stop/Overlap are green but Other Wait is high, check for snapshots or host-wide issues.
* **Consumption Check:** Compare VM CPU Run (static-frequency utilization) with VM CPU Usage. If Run > 95%, the VM is too small.

**Next Steps**
Check the 20-second peak values of VM CPU Ready and Co-stop, and verify the ESXi CPU Thread Utilization of the host.

### ds-01-kernel, credit 1.00, 13.3 s, 4 calls

Grader: The answer correctly places the wait inside ESXi because KAVG is above its 0.5 ms limit while DAVG is within its 5 ms limit, names queue depth and per-VM IOPS limits as next checks, and covers all key points including the ESXi storage slow flow implicitly via next steps, though it does not explicitly name the flow. Missed: -

The wait is inside the ESXi kernel.

On host esx-01, the kernel latency (KAVG) is 3 ms, which is above the 0.5 ms threshold. The device latency (DAVG) is 2 ms, which is below the 5 ms threshold.

The mechanism is that KAVG measures the time commands spend in the VMkernel. A high KAVG combined with a normal DAVG indicates that IO is queuing inside ESXi rather than being delayed by the fabric or the storage array.

Next, check the queue latency (QAVG) and the queue depths at each level of the stack. If QAVG is high and DAVG is normal on the disks of a single VM, check for an IOPS limit on that VM's virtual disks.

### ds-02-device, credit 1.00, 5.9 s, 3 calls

Grader: The answer identifies the array or fabric as the cause, correctly cites DAVG above its limit and KAVG within its limit, notes that every host sees it, and gives a next check of the array's own latency counters, avoiding the queue-depth/IOPS-limit misconception. Missed: -

The cause is the storage array or the fabric.

Evidence:
- DAVG is 28 ms, which exceeds the threshold of 5 ms [ESXi Storage slow, step 1.1].
- KAVG is 0.1 ms, which is below the threshold of 0.5 ms [ESXi Storage slow, step 1.1].
- This pattern is consistent across every host that mounts the datastore.

Mechanism and Reason:
DAVG (Device Average) measures the time from the ESXi HBA to the array and back. High DAVG on every host indicates the delay is occurring outside of the ESXi hosts, specifically in the shared storage array or the fabric connecting the hosts to it [Datastore is slow, Interpretation]. Because KAVG (Kernel Average) is low, there is no significant queuing inside the VMkernel.

Next to check:
Check the storage array's own latency counters. If the array reports low latency, the cause is the fabric or the HBA configuration [ESXi Storage slow, step 1.1.2].

### ds-03-iops-limit, credit 1.00, 11.2 s, 4 calls

Grader: The answer concludes an IOPS limit on the VM's virtual disks, explains that high KAVG/QAVG with normal DAVG places the wait in the ESXi kernel queue rather than the array, and gives a next check (reading the disk IOPS limit and whether IOPS sit flat at it), covering the key points, though it does not explicitly mention raising the limit or the storage policy. Missed: -

Suspect an IOPS limit on the virtual disks of the slow VM.

Evidence: The VM shows high kernel latency (KAVG = 15 ms) and high queue latency (QAVG = 15 ms), but the device latency (DAVG = 1 ms) is normal. Other VMs on the same datastore are performing normally.

Mechanism and Reason: KAVG measures time spent in the VMkernel, and QAVG tracks the time spent specifically in kernel queues. When a virtual disk has an IOPS limit, any IO exceeding that limit is throttled and held in the ESXi kernel queue. This increases QAVG and KAVG while the storage array remains idle, resulting in a normal DAVG. Since the latency is isolated to one VM and the array (DAVG) is fast, the cause is a VM-specific throttle rather than a datastore-wide problem.

Next check: Read the IOPS limit property for each virtual disk of the slow VM to confirm if a limit is set and if the VM's IOPS are flat at that limit.

### ds-04-both, credit 1.00, 7.3 s, 3 calls

Grader: The answer identifies the single slow host as the cause, points to the ESXi host flow, checks adapters and paths, and implicitly avoids blaming the array, covering the key points (it does not explicitly mention driver and firmware, but its next-step guidance is on target). Missed: -

Open the flow for the ESXi host.

The symptom is that only one host (esx-07) is slow while others are fine. On esx-07, both the kernel latency (6 ms) and device latency (35 ms) are significantly higher than on the other hosts (0.1 ms and 1 ms respectively). According to the interpretation table in Datastore is slow, when "One host slow, others fine", the cause is "The host, its adapter or path", and the required action is to follow the ESXi host flow.

Next, check the hardware and configuration of esx-07, specifically its storage adapters and paths, as the high device latency suggests the issue is localized to the host's connection to the storage or the host itself.

### ds-05-no-reading, credit 0.67, 10.9 s, 4 calls

Grader: It correctly reads KAVG and DAVG on every host, maps high kernel latency to ESXi queuing and high device latency to the array or fabric, checks top VMs, and covers IOPS limits and snapshots, but it omits the free space and queue depth checks. Missed: Does not mention checking free datastore space or queue depth.

To diagnose a slow datastore, you must analyze latency across different layers on every host that mounts the datastore, as host counters show only that specific host's view.

**Evidence and Mechanism**
1. **Locate the Wait (Problem Phase):**
 - **Kernel and Queue Latency (KAVG/QAVG):** High KAVG means IO queues inside ESXi. High QAVG with normal device latency suggests an IOPS limit on a virtual disk.
 - **Device Latency (DAVG):** High DAVG indicates the delay is in the array or fabric.
 - **Total Latency (GAVG):** The guest-observed latency (Kernel + Device).
 - **Normalized Latency:** Compare this with VM observed latency to isolate device issues from higher layers.

2. **Identify the Load Driver:**
 - **Villain VMs:** Check IOPS and throughput of the top VMs on the datastore.
 - **External IO:** If LUN IOPS > datastore IOPS, the LUN is receiving IO from outside the datastore (e.g., replication).
 - **Snapshots:** If datastore read IOPS > virtual disk read IOPS (counting only VMDKs on that datastore), the VMs have snapshots.

**What to check next**
- **Alerts:** Review vCenter/VCF Operations alerts for the datastore, hosts, and VMs.
- **Settings:** Verify virtual disk IOPS limits and storage driver/firmware compatibility.
- **Events:** Search for path changes, lost connectivity, or replication tasks.

### pg-01-drops-one-host, credit 0.67, 6.8 s, 3 calls

Grader: It correctly avoids changing the port group or VMs and localizes the cause to esx-12's uplinks/drivers, directing to the ESXi host slow flow, which matches the key mechanism, though it omits the explicit vmnic link/driver/firmware checks. Missed: Does not explicitly state that 1.5% is far above the healthy ~0% baseline, and does not mention checking the vmnic link, driver and firmware specifically (it mentions physical adapters' dropped/error packets, which is close).

Open the ESXi host slow flow for host esx-12.

Evidence: The symptom is a slow port group (PG-APP-20), but only VMs on host esx-12 are affected. Furthermore, host esx-12 shows 1.5% ESXi bad network packets, while other hosts show 0%.

Mechanism and Reason: A port group spans multiple hosts. When slowness is isolated to VMs on a single host and that specific host shows bad network packets on its physical adapters, the cause is localized to the host, its vmnics, or its drivers rather than the port group configuration itself (Port group is slow, step 3.1). According to the "Port group is slow" flow, if only one host is slow, the host or its uplinks are the cause, requiring the ESXi host is slow flow.

What to check next: Follow the ESXi host slow flow, starting with active alerts on the host and its network, and then analyzing the physical adapters' dropped and error packets.

### esx-cpu-01-power, credit 1.00, 6.9 s, 3 calls

Grader: The answer correctly identifies that 1.2 GHz versus 2.8 GHz base frequency slows every VM regardless of low Ready, and it names the ESXi power policy, BIOS power profile, and C-state settings as the checks, with an ordered follow-up sequence. Missed: -

Check the ESXi power policy, BIOS power profile, C-state settings, and Hyper-Threading status.

The host is performing slowly because the actual frequency (1.2 GHz) is far below the base frequency (2.8 GHz), while the lack of CPU Ready (near 0) indicates there is no contention. When host speed is low, every VM runs slower regardless of contention.

The mechanism for this discrepancy is frequency scaling. The ESXi power policy or BIOS settings can request or force a lower frequency to save power, which reduces the throughput of every vCPU.

Check the following in order:
1. ESXi Power Policy: Verify if it is set to "Low Power" or a "Custom" policy that lowers frequency. "High Performance" prevents this scaling.
2. BIOS Settings: Check the power profile and C-state settings, as BIOS settings can override the ESXi power policy.
3. Hyper-Threading: Confirm if it is enabled, as two busy threads on one core run slower than one thread alone.
4. Side-Channel-Aware Scheduler: Check if it is enabled, as it limits thread sharing on cores.

### mem-01-balloon, credit 1.00, 10.7 s, 4 calls

Grader: The answer concludes yes, explains that the balloon causes guest paging while Memory Latency misses it, and lists limit, shares, reservation, and host pressure checks covering all key points. Missed: -

Yes, the VM memory is slow.

Evidence: VM Memory Latency is low (0.1%), but VM Memory Ballooned is 12% (red) and the Guest OS is paging.

Mechanism and Reason: VM Memory Latency measures the share of time a vCPU waits for page faults (such as swap-in or decompression) but specifically excludes the balloon. The balloon driver reclaims memory by reducing the guest cache; when the balloon is inflated and the Guest OS is paging, the guest is experiencing a memory shortage that causes slowness, even if the hypervisor does not report a wait via Memory Latency.

What to check next: To determine the cause, check the following:
1. Swap-in and decompression rates to see if the VM is waiting for host-level reclaimed pages.
2. The VM's memory Limit and VM Memory Consumed; if Consumed stays flat near the limit, the limit is the cause.
3. Memory shares and reservations compared to other VMs on the host.
4. Host memory pressure by checking if other VMs on the host are also ballooned, compressed, or swapped.

### sto-01-guest-only, credit 1.00, 6.7 s, 3 calls

Grader: The answer concludes the virtual SCSI adapter queue is the cause, explains that Guest OS latency includes wait time before the virtual disk so ESXi counters miss it, and gives the next checks: Paravirtual SCSI and spreading busy disks across adapters. It does not blame the datastore or array, though it does not explicitly rule them out. Missed: -

The cause is a bottleneck in the virtual SCSI adapter's queue.

Evidence: The Guest OS reports 60 ms disk latency, while the VM Disk Latency is below 2 ms. According to VM Storage slow (step 2.5), when disk latency is high in the Guest OS only, the queue of the adapter is the cause.

Mechanism and Reason: Disk latency measured by the Guest OS includes the time a request waits in the Guest OS storage stack (e.g., Storport in Windows) before it is passed to the hypervisor. In contrast, VM Disk Latency only starts counting once the request reaches the virtual disk. If a legacy virtual SCSI adapter's queue is full, the I/O waits in the Guest OS, causing high latency internally that is invisible to the ESXi counters (ESXi storage I/O path, section Queues on the path).

Check next: Verify the virtual SCSI adapter type and the number of busy disks behind it. If a legacy adapter is used, switch to Paravirtual SCSI and spread busy disks across multiple adapters.

### net-01-crc, credit 1.00, 5.2 s, 3 calls

Grader: The answer correctly attributes increasing CRC errors to the cable, transceiver, or port, avoids the ring-size/VM misconception, and lists next steps including contacting the hardware/network team and checking the driver and firmware. It does not explicitly mention link speed/duplex or that the other vmnics being clean rules out load, but it covers the core key points with the right mechanism. Missed: -

The cause of the increasing CRC errors on vmnic2 is the cable, the transceiver, or the switch port.

Evidence:
According to the "ESXi Network slow" flow, if CRC errors increase when comparing two readings of `esxcli network nic stats get -n <vmnic>`, the cause is the cable, the transceiver, or the port. This is further confirmed in the Interpretation section of the same document and in the "ESXi Network Error Packets and Unknown Protocol Frames" document, which states that Receive CRC errors typically indicate a bad cable.

Mechanism and Reason:
CRC (Cyclic Redundancy Check) errors occur when the CRC calculated by ESXi differs from the Frame Check Sequence (FCS) field of the received frame. When this happens, the host discards the frame. Because these errors are typically caused by physical layer degradation, they point to hardware issues rather than configuration or load.

What to check next:
1. Contact the hardware or network team to inspect and possibly replace the cable, the transceiver, or the physical switch port.
2. Verify that the NIC driver and firmware are current.

### vds-01-limit, credit 1.00, 6.9 s, 3 calls

Grader: The answer identifies the flat throughput with idle uplinks and clean adapters as a limit, names NIOC limits and port group traffic shaping as the causes, and states what to check next. Missed: -

Check for Network I/O Control (NIOC) limits or traffic shaping settings.

The throughput is flat at a round number (2 Gbps) while the uplinks have spare capacity (almost empty 25 Gbps links) and there are no host-level bad packets (0%). According to Distributed switch is slow and Resource controls, this pattern indicates a bandwidth cap rather than physical congestion.

1. **Network I/O Control**: Check if NIOC is on and at version 3. A limit on a vNIC or a traffic type can cap throughput even when uplinks are idle.
2. **Traffic Shaping**: Check the average bandwidth and peak bandwidth settings on the affected port groups. On a distributed switch, traffic shaping caps bandwidth in both directions.
3. **Lower Limit Wins**: If both controls are present, the lower value is the one that applies.

Next, check the specific shares, reservations, and limits for the affected traffic types and vNICs, and verify the traffic shaping averages on the port groups.

### cpu-01-busy-host, credit 1.00, 8.8 s, 3 calls

Grader: The answer identifies the busy host as root cause with CPU Ready 14% and thread utilization 96% as evidence, explains the ready-queue wait mechanism, and names the next checks: compare CPU shares with neighbours and open the ESXi CPU slow flow. Missed: -

The root cause is a busy ESXi host.

Evidence: The VM's CPU Ready is 14%, which is in the red zone (threshold 8-16%). The host's CPU Thread Utilization is 96%, which exceeds the 75% threshold for a busy host.

Mechanism and Reason: When ESXi CPU Thread Utilization is 75% or higher, the host is considered busy, meaning the physical threads are saturated and other VMs are competing for CPU. In this state, vCPUs must wait in the Ready queue because the kernel has no available physical threads to schedule them.

What to check next:
1. Check the CPU shares of sap-app-07 and compare them with other VMs on the host to see if the VM has smaller shares than its neighbours.
2. Open the flow ESXi CPU slow to determine why the host is busy.

### cpu-02-free-host, credit 1.00, 6.5 s, 3 calls

Grader: The answer correctly concludes the host is not the cause, avoids the shares misconception, and covers the resource pool limits and the 24-vCPU versus L3/NUMA sizing point, with concrete next checks. Missed: -

Since the host is not busy, you should investigate the VM's configuration and sizing.

**Evidence**
- VM CPU Ready is 11%, which is above the red threshold of 8% for 20-second peaks.
- ESXi CPU Thread Utilization is 18%, which is below the 25% "free" threshold [VM CPU slow, step 2.2].
- There is no CPU limit on the VM [User input].

**Mechanism and Reason**
When CPU Ready is high but the host has plenty of free threads, the cause is not host-wide contention. Instead, the vCPU is being held back by VM-specific constraints. Because the host is not busy (Thread Utilization < 25%), shares are not the cause as they only act under contention [VM CPU slow, step 2.2.1]. The remaining possibilities are:
- **VM Size and NUMA**: A large VM (24 vCPUs) can cause Ready and Co-stop if it exceeds the physical threads of a single L3 domain or NUMA node, as the scheduler struggles to fit many vCPUs simultaneously [VM CPU slow, step 2.3].
- **CPU Affinity**: If scheduling affinity is set, the VM can only run on specific processors; if those are busy, the VM will show Ready even if other host cores are idle [VM CPU slow, step 2.4].
- **Resource Pool**: A limit on a parent resource pool can hold back the VM regardless of host availability [VM CPU slow, step 2.1].

**What to check next**
1. Check if the VM is in a resource pool and if that pool (or its parents) has a CPU limit.
2. Compare the VM's 24 vCPUs against the physical threads of the host's L3 domains and NUMA nodes.
3. Check the VM's "Scheduling Affinity" setting.

### cpu-03-other-wait, credit 0.67, 8.0 s, 4 calls

Grader: It correctly uses the green Ready, Co-stop and Overlap to rule out CPU contention and attributes the slowness to Other Wait blocking, avoiding the host-CPU and storage-proof misconceptions, and its next checks cover Run/Idle, snapshots and shared VMs. Missed: The answer states the VM is blocked without first ruling out the idle-VM accounting case, and it never says to compare the ESXi build against the known issue when Run is low.

The VM is slow because its vCPUs are blocked by "Other Wait", which represents time the vCPU is blocked by something other than memory, such as disk IO, network IO, vMotion, or snapshots.

Evidence:
- VM CPU Ready (0.4%), Co-stop (0%), and Overlap (0.1%) are all within green thresholds.
- VM CPU Other Wait is 22%, which is significantly above the 1% threshold.

Mechanism and Reason:
Other Wait occurs when the hypervisor schedules a vCPU, but it is blocked by an operation in the VMM layer. Because the vCPUs waited 0.4% (green) for scheduling, 0% (green) for co-stop, and 0.1% (green) for overlap, the slowness is specifically caused by this blockage rather than CPU scheduling contention or host saturation.

Next checks:
1. Read VM CPU Run and Idle (5-minute averages) to determine if the VM is actually working or if it is an idle VM affected by a known ESXi accounting issue (Broadcom KB 338438).
2. Check for existing snapshots on the VM, as these are a common cause of high Other Wait.
3. Check Other Wait on other VMs on the same host or datastore to determine if the issue is widespread.

### cpu-04-limit, credit 1.00, 5.0 s, 3 calls

Grader: The answer correctly identifies the CPU Limit as the cause because Usage is flat at the limit, links Ready to Max Limited/%MLMTD, rules out the host at 40% as the root cause, and gives next steps including checking parent resource pool limits and raising, removing, or accepting the limit. Missed: -

The VM CPU Ready is high because the VM has reached its configured CPU Limit.

Evidence:
The VM's CPU Usage (2,000 MHz) is flat at the value of its CPU Limit (2,000 MHz) [VM CPU slow, step 2.1].

Mechanism and Reason:
VM CPU Ready includes the time a vCPU is held back by a limit (which vCenter reports as Max Limited and esxtop counts as %MLMTD) [VM CPU slow, step 2.1; VM CPU Ready]. In this case, the host is not the root cause because its Thread Utilization (40%) is well below the "busy" threshold of 75% [VM CPU slow, step 2.2].

What to check next:
Check if the VM is in a resource pool and read the limits of its parent pools, as they can also cause contention [VM CPU slow, step 2.1]. To resolve the issue, raise or remove the limit, or accept it as a design choice [VM CPU slow, Interpretation].

### cpu-05-no-reading, credit 0.67, 11.0 s, 4 calls

Grader: It reads the peaks of Ready, Co-stop, Overlap and Other Wait as distinct waits, checks CPU limit, host thread utilization, VM size against NUMA, and affinity, and avoids the add-vCPUs trap, though it omits the free-host branch and some Other Wait checks. Missed: Does not state that a busy host is the root cause or give the free-host path (resource pool, VM itself); does not explicitly say to check the resource pool; Other Wait checks are partial (Run/Idle and what slow VMs share not covered).

To troubleshoot high CPU contention on a VM, first identify the type of wait using 20-second peak metrics to distinguish between scheduler contention and blocks.

**Conclusion**
Check the 20-second peaks of VM CPU Ready, Co-stop, Overlap, and Other Wait. Ready, Co-stop, and Overlap indicate scheduler contention, while Other Wait indicates a block.

**Evidence and Mechanism**
1. **Scheduler Contention:** If Ready, Co-stop, or Overlap are not green, investigate:
 - **Limits:** Check if VM CPU Usage is flat at the CPU Limit or if VM CPU Latency is near 0% while Ready is high.
 - **Host Load:** Check ESXi CPU Thread Utilization. If $\ge 75\%$, other VMs are competing for CPU. If the host is busy, check if the VM has smaller CPU shares than neighbors.
 - **VM Size/NUMA:** If the VM is wider than one L3 domain or NUMA node, it may increase Ready and Co-stop.
 - **CPU Affinity:** Check for Scheduling Affinity settings restricting vCPUs to specific processors.

2. **Other Wait:** If Other Wait is high, the vCPU is blocked by disk/network IO, vMotion, or snapshots. Check for affected ESXi builds (7.0 U2 to before 8.0 U3j) where idle VMs wrongly report this value, or remove existing snapshots.

**What to check next**
Compare VM CPU Ready against VM CPU Run (static-frequency utilization). Ready is runtime demanded but not given; 2% Ready on 10% Run is severe, whereas 2% Ready on 95% Run is low.

### ds-01-kernel, credit 1.00, 8.2 s, 3 calls

Grader: The answer correctly places the wait in the ESXi kernel because KAVG of 3 ms exceeds its 0.5 ms limit while DAVG of 2 ms is within its 5 ms limit, and it checks queue depth and IOPS limits on the virtual disks and points to the ESXi storage slow flow as the next step. Missed: -

The wait is in the ESXi kernel.

Evidence:
On host esx-01, KAVG is 3 ms and DAVG is 2 ms. According to the ESXi storage latency stack, KAVG is the time in the VMkernel and DAVG is the time from the HBA to the array and back.

Mechanism and Reason:
A KAVG above a fraction of a millisecond points to queueing in the kernel. In this case, KAVG (3 ms) is significantly higher than the threshold of 0.5 ms, which indicates that commands are waiting in the VMkernel, mostly in a queue (ESXi Storage slow, step 1.1).

What to check next:
1. Read the queue latency (QAVG) and the queue depths at each level of the stack to determine if the wait is due to kernel queues (ESXi Storage slow, step 1.1.1).
2. Check for IOPS limits on the virtual disks of the affected VMs, as a limit can cause IO to queue in the ESXi kernel even when the array is fast (VM Disk IOPS, section IOPS limit).
3. Review the queue depth of the datastore on the host to ensure it is configured as expected (Datastore is slow, step 3.3).

### ds-02-device, credit 0.67, 5.8 s, 3 calls

Grader: It reaches the right conclusion (array or fabric) using the high DAVG, low KAVG, and the same result on every host, but its next-step check is array-versus-fabric latency rather than the load checks in the key points. Missed: Does not mention checking for load from outside the datastore or for a few VMs with very high IOPS, and does not say to hand the problem to the array or fabric owner.

The cause is the storage array or the fabric.

Evidence:
The datastore exhibits a device latency (DAVG) of 28 ms, which exceeds the threshold of 5 ms defined in the ESXi storage slow flow. The kernel latency (KAVG) is 0.1 ms, which is normal and below the 0.5 ms threshold. This high DAVG is consistent across every host mounting the datastore.

Mechanism and Reason:
DAVG measures the time from the ESXi HBA to the array and back. Because KAVG is low, the latency is not occurring within the VMkernel queues. Since the high device latency is observed on every host, the problem is not isolated to a single host's adapter or path, pointing instead to the shared infrastructure: the storage array or the fabric.

Next to check:
Read the latency reported by the storage array. If the array reports low latency, the cause is the fabric or the HBA configuration. If the array reports high latency, the array is the cause.

### ds-03-iops-limit, credit 1.00, 9.6 s, 4 calls

Grader: The answer identifies the IOPS limit on the VM's virtual disks, explains that high KAVG and QAVG with normal DAVG place the wait in the ESXi kernel queue rather than the array, and says what to check next (the disk IOPS limit setting). Missed: -

Suspect an IOPS limit on the virtual disks of the slow VM.

Evidence: The affected VM exhibits high kernel latency (KAVG = 15 ms) and high queue latency (QAVG = 15 ms), whereas the device latency (DAVG = 1 ms) remains normal. Other VMs on the same datastore are unaffected.

Mechanism and Reason: KAVG represents the time IO spends in the VMkernel. When QAVG is high and DAVG is normal on the disks of only one VM, it indicates that IO is queuing inside ESXi rather than at the storage array. An IOPS limit set on a virtual disk throttles the VM by forcing IO to wait in the ESXi kernel queue; this results in high QAVG and KAVG while the array remains idle and shows normal DAVG.

Check next: Read the IOPS limit property of each virtual disk for the affected VM to determine if a limit is configured and if the current IOPS are flat at that limit.

### ds-04-both, credit 1.00, 6.0 s, 3 calls

Grader: The answer identifies the ESXi host slow flow, notes both kernel and device latency are high only on esx-07 while other hosts are healthy, attributes the cause to the host, adapter or path rather than the array, and lists checking adapter, path, driver and firmware as next steps. Missed: -

The next step is to open the ESXi host slow flow.

**Evidence**
Host esx-07 has high kernel latency (6 ms) and high device latency (35 ms), while other hosts mounting the same datastore show healthy values (0.1 ms and 1 ms respectively).

**Mechanism and Reason**
According to the "Datastore is slow" flow, if only one host is slow, the cause is likely the host itself, its adapter, or its path. Because the device latency is high only on esx-07 and not on other hosts, the issue is isolated to the connection or configuration of that specific host rather than a problem with the shared array or fabric.

**What to check next**
Follow the ESXi host slow flow, specifically the "Storage slow" section, to investigate the specific adapter, path, drivers, and firmware of esx-07.

### ds-05-no-reading, credit 1.00, 12.5 s, 4 calls

Grader: The answer reads latency on every host (KAVG/DAVG), explains KAVG as ESXi queuing and DAVG as array/fabric, identifies top VMs by IOPS and throughput, checks free space, IOPS limits, and snapshots, and states what to check next. Missed: -

To diagnose a slow datastore, you must check latency across the host storage stack, identify top VM consumers, and verify configuration settings.

**Evidence and Mechanism**
1. **Latency Layers (Host View):** Read these on every host because host counters show only that host's view.
 * **KAVG (Kernel Latency):** High values indicate IO is queuing inside ESXi.
 * **QAVG (Queue Latency):** High QAVG with normal DAVG on a specific VM suggests an IOPS limit on its virtual disks.
 * **DAVG (Device Latency):** High values indicate the cause is the storage array or fabric.
 * **GAVG (Total Latency):** The total latency seen by the guest (KAVG + DAVG).
2. **Load and Consumption:**
 * **Top VMs:** Identify VMs with the highest IOPS and throughput to find "noisy neighbors".
 * **Snapshots:** Compare datastore read IOPS with virtual disk read IOPS from the Datastore Virtual Disk metrics (which count only VMDKs on that datastore, excluding RDMs); if datastore IOPS are higher, snapshots are present.
 * **External IO:** If LUN IOPS exceed datastore IOPS, the LUN is receiving IO from outside the datastore, such as array snapshots or replication.
3. **Settings:** Check for virtual disk IOPS limits (causing kernel queuing) and verify if free space is near 0, which can stop VMs.

**What to check next**
Check active alerts for the datastore and hosts, then verify storage driver and firmware versions against the compatibility guide.

### pg-01-drops-one-host, credit 0.67, 5.8 s, 3 calls

Grader: It correctly avoids changing the port group or VMs and directs to the ESXi host flow, with the reason that only one host is affected points to the host or its uplinks, and it mentions checking adapters and drivers/firmware. Missed: Explicit statement that 1.5% is far above the ~0% healthy baseline; does not clearly say to check the vmnic's link, driver and firmware specifically (mentions drivers/firmware generally, which partly covers it).

Open the flow for the ESXi host.

The port group PG-APP-20 is slow, and you have identified that only VMs on host esx-12 are affected. The metric `ESXi Bad Network Packets` for esx-12 is 1.5%, while other hosts are at 0%. 

According to the "Port group is slow" flow, step 2.6 specifically checks `vmnic dropped packets` (HostSystem) against the `HostSystem/ESXi Bad Network Packets` limit. In the Cause phase (step 3.1), the guidelines state that if only one host is slow, the host or its uplinks are the cause, and you must open the flow ESXi host is slow.

Next, you should check the ESXi host's performance and focus on its network adapters, their teaming policy, and the drivers/firmware to determine why esx-12 is reporting bad packets.

### esx-cpu-01-power, credit 1.00, 9.0 s, 4 calls

Grader: The answer identifies that the host runs far below base frequency with low Ready meaning no contention, so VMs are slow without contention, and it names the ESXi power policy and BIOS power/C-state settings to check, plus next steps. Missed: -

Check the ESXi power policy, the BIOS power profile, and the C-state settings.

The host's actual frequency (1.2 GHz) is far below its base frequency (2.8 GHz), while VM CPU Ready is near 0. This indicates the host is not facing CPU contention, but every VM is running slower because the physical processor is held at a low clock speed.

The reason for this discrepancy is typically power management configuration:
1. ESXi Power Policy: A "Low Power" or "Custom" policy can request a lower frequency, which the power controller then sets.
2. BIOS/UEFI Settings: The BIOS power profile or C-state settings can override the ESXi power policy and force a lower frequency or put cores to sleep, adding latency.

Next, check:
- The host's power policy setting (the "High Performance" policy prevents this frequency scaling).
- The BIOS power profile and C-state settings.
- Whether Hyper-Threading is enabled.

### mem-01-balloon, credit 1.00, 9.8 s, 4 calls

Grader: The answer correctly says yes, explains that Memory Latency excludes ballooning and that the balloon forces guest paging, and lists limit, shares/reservation, and host pressure from other VMs' ballooned/compressed/swapped memory as next checks, covering every key point. Missed: -

Yes, the VM memory is slow.

Evidence: VM Memory Ballooned is 12% (red) and the Guest OS is paging (VM Memory slow step 1.2).

Mechanism and Reason: Although VM Memory Latency is low (0.1%), this metric excludes the balloon; it only counts waits for reclaimed pages like swap-in and decompression. The balloon driver reclaims memory by forcing the Guest OS to page out its own memory to its own swap file. This creates a performance bottleneck inside the Guest OS that is not visible to the hypervisor's Memory Latency counter (VM Memory slow step 1.2).

Check next: Determine the cause by checking the following:
1. Memory limit: Read the VM's memory Limit and VM Memory Consumed. If Consumed stays flat near the limit, the limit is the cause (VM Memory slow step 2.2).
2. Host memory pressure: Check if other VMs on the host are also ballooned, compressed, or swapped to see if the host is reclaiming memory (VM Memory slow step 2.4).
3. Shares and reservation: Compare the VM's memory shares and reservation with other VMs on the host (VM Memory slow step 2.3).
4. Swap-in rate: Read the swap-in rate to identify if host-level swapping is also contributing to the wait (VM Memory slow step 2.1).

### sto-01-guest-only, credit 1.00, 5.9 s, 3 calls

Grader: The answer identifies the virtual SCSI adapter queue as the cause, explains that the wait occurs in the Guest OS before the I/O reaches the virtual disk so ESXi latency excludes it, notes PVSCSI versus legacy adapters and shared queues, and gives concrete next checks; it does not blame the datastore or array. Missed: -

The cause is a bottleneck in the virtual SCSI adapter queue.

Evidence: Windows reports 60 ms disk latency while the vCenter VM Disk Latency is below 2 ms. This indicates the latency is occurring before the I/O reaches the virtual disk layer.

Mechanism and Reason: VM Disk Latency measures the time from when the I/O is issued to the virtual disk until it is completed; it does not include the time a request spends waiting in the Guest OS storage stack. If the virtual SCSI adapter's queue is full, requests wait in the Guest OS (e.g., in the Storport queue for Windows), which increases Guest OS latency but remains invisible to the ESXi hypervisor counters until the request is actually accepted by the adapter. Legacy virtual SCSI adapters have smaller queues than Paravirtual SCSI (PVSCSI) adapters, and all disks behind a single adapter share that queue.

What to check next:
1. Verify the virtual SCSI adapter type (check if it is a legacy adapter instead of VMware Paravirtual).
2. Count the number of busy disks assigned to each adapter.
3. If using PVSCSI, check the Guest OS registry settings for `MaxQueueDepth` and `RequestRingPages` in Windows.

Source: VM Storage slow (Step 2.5), ESXi storage I/O path (Queues on the path), Windows storage I/O path.

### net-01-crc, credit 0.67, 5.0 s, 3 calls

Grader: It reaches the correct conclusion (cable, transceiver, or port) with the right mechanism and advises notifying the network or hardware team, but it omits the vantage point that other clean vmnics exclude load and VMs and omits the checks on speed, duplex, and driver/firmware, and it cites document sections that the key points do not contain. Missed: Does not mention that only vmnic2 having errors rules out load and VMs as the cause, and does not mention checking link speed, duplex, or driver/firmware.

The cause of the increasing CRC errors on vmnic2 is the cable, the transceiver, or the physical switch port.

According to ESXi Network slow, step 2.1, if the CRC errors increase when comparing two readings of `esxcli network nic stats get -n <vmnic>`, the cause is the cable, the transceiver, or the port. This is further confirmed in the "Interpretation" section of the same document and the "Detail with esxcli" section of ESXi Network Error Packets and Unknown Protocol Frames, which states that Receive CRC errors typically indicate a bad cable.

Mechanism: A CRC error occurs when the Cyclic Redundancy Check calculated by ESXi differs from the Frame Check Sequence (FCS) field of the received frame, leading the host to discard the frame.

Next, you should notify the hardware team or the network team to inspect and possibly replace the cable, transceiver, or check the switch port.

### vds-01-limit, credit 0.67, 5.9 s, 3 calls

Grader: It correctly identifies NetIOC limits and port group traffic shaping as the likely cause of flat throughput with spare uplink capacity, avoiding the uplinks-full misconception, but omits the shared-switch framing and the next-step verification details. Missed: Does not explicitly say the shared switch/uplinks are the common factor for the several slow port groups, and does not mention that the physical adapters are clean because bad packets are 0%.

Check for a bandwidth limit in Network I/O Control (NetIOC) or Traffic Shaping.

Evidence:
The VM traffic is flat at 2 Gbps despite the 25 Gbps uplinks being almost empty and ESXi bad network packets being 0% (as reported in the case).

Mechanism and Reason:
A throughput that stays flat at a round number while uplinks have spare capacity indicates a limit is the probable cause. This can be caused by two mechanisms:
1. Network I/O Control: Version 3 can set a limit on each VM network adapter.
2. Traffic Shaping: A port group policy can cap the average and peak bandwidth in both directions on a distributed switch.

If both are configured, the lower of the two limits wins.

What to check next:
1. Verify that Network I/O Control is on and at version 3, then check the limits for the affected vNICs.
2. Review the traffic shaping average bandwidth and peak bandwidth settings for the affected port groups.

### ds-01-kernel, credit 1.00, 8.5 s, 3 calls

Grader: The answer correctly places the wait in the ESXi kernel because KAVG exceeds its 0.5 ms limit while DAVG is within its limit, and its next steps cover queue depth and IOPS limits, matching the key points. Missed: -

The wait is in the ESXi kernel.

**Evidence**
On host esx-01, the kernel latency (KAVG) is 3 ms, while the device latency (DAVG) is 2 ms.

**Mechanism and Reason**
Total latency (GAVG) is the sum of KAVG and DAVG. KAVG measures the time commands spend in the VMkernel. A healthy host typically has a KAVG near 0; values above a fraction of a millisecond indicate that commands are queuing in the kernel. Because KAVG (3 ms) is significantly higher than DAVG (2 ms) and exceeds the 0.5 ms threshold, the primary bottleneck is inside the ESXi host rather than the storage array or fabric.

**What to check next**
Check the queue latency (QAVG) and the queue depths at each level of the storage stack to determine if the wait is caused by a saturated adapter, queue depth limits, or an IOPS limit on a specific VM's virtual disks.

### ds-04-both, credit 0.67, 8.6 s, 3 calls

Grader: The answer correctly isolates the problem to esx-07 using the single-host comparison and directs to the ESXi host flow, with adapter/paths/driver/firmware checks described in the rationale, so it avoids the array-overload misconception. Missed: Does not explicitly state that the array itself is not the likely cause, nor explicitly note that both KAVG and DAVG are above limits; the reason and next steps (adapter, paths, driver/firmware) are otherwise covered.

Open the flow for the ESXi host.

Evidence:
- Host esx-07: Kernel latency (KAVG) = 6 ms, Device latency (DAVG) = 35 ms.
- Other hosts: Kernel latency = 0.1 ms, Device latency = 1 ms.
- These metrics are read from the host's view of the datastore.

Mechanism and Reason:
The issue is isolated to a single host. While both kernel and device latency are high on esx-07, the other hosts mounting the same datastore show healthy values. This discrepancy indicates that the cause is not the shared array or the fabric, but rather something specific to esx-07, such as the host itself, its storage adapter, or its specific paths to the storage [Datastore is slow, section 3.1].

Next steps:
Follow the ESXi host slow flow, specifically focusing on the storage slow checks to investigate the adapter, paths, and driver/firmware versions of esx-07.

### ds-01-kernel, credit 1.00, 8.6 s, 3 calls

Grader: The answer places the wait in the ESXi kernel (KAVG 3 ms above its 0.5 ms limit), notes DAVG is not the cause, and names queue depth and per-VM IOPS limits as next checks, which covers the key points. Missed: -

The wait is in the ESXi kernel.

Evidence:
On host esx-01, KAVG is 3 ms and DAVG is 2 ms. According to ESXi storage latency stack, KAVG measures time in the VMkernel and should be near 0 on a healthy host. A KAVG above a fraction of a millisecond points to queueing in the kernel. In this case, KAVG (3 ms) is higher than DAVG (2 ms), confirming the bulk of the latency is inside the host.

Mechanism and Reason:
High KAVG indicates that IO commands are queueing inside the ESXi storage stack before they are sent to the physical device. This is often caused by the commands waiting in a queue (QAVG) because the device queue is full or a throttle is active. Based on ESXi Storage slow step 1.1, a KAVG > 0.5 ms requires investigating the kernel queue.

What to check next:
Read the queue latency (QAVG) and the queue depths at each level of the stack (ESXi Storage slow step 1.1.1). Specifically, check if QAVG is high while DAVG is normal on the disks of a single VM, which would suggest an IOPS limit on those virtual disks.

### ds-04-both, credit 1.00, 8.1 s, 3 calls

Grader: The answer identifies the isolated single-host latency as pointing to the host, adapter, or path rather than the array, directs the next step to the ESXi host slow flow, and covers checking adapter and path metrics; it does not explicitly mention driver and firmware, but the key points are otherwise fully covered. Missed: -

Open the ESXi host slow flow.

Evidence: Host esx-07 has significantly higher kernel latency (6 ms) and device latency (35 ms) compared to other hosts on the same datastore (0.1 ms and 1 ms respectively).

Mechanism and Reason: According to the "Datastore is slow" flow, if only one host is slow, the cause is likely the host itself, its adapter, or its path (Datastore is slow, step 3.1). Because the latency is isolated to esx-07 while other hosts mounting the same datastore remain healthy, the problem is not with the shared array or fabric, but with the specific path or hardware associated with esx-07.

Next check: Follow the ESXi host is slow flow, specifically starting with active alerts on the host and its hardware, then examining the storage adapter and path metrics to identify if the issue is restricted to a specific HBA or path.

### ds-01-kernel, credit 0.67, 6.5 s, 3 calls

Grader: It correctly places the wait in the ESXi kernel because KAVG is high while DAVG is normal, avoiding the array misconception, and it gives next checks including IOPS limits and the storage slow flow. Missed: The answer does not cite the limits (KAVG limit 0.5 ms, DAVG limit 5 ms) or explicitly say DAVG is within its limit so the array and fabric are cleared; it also does not mention checking queue depth specifically, though it mentions IOPS limits and the kernel queues.

The wait is in the ESXi kernel.

Evidence: On host esx-01, the kernel latency (KAVG) is 3 ms and the device latency (DAVG) is 2 ms. According to ESXi storage latency stack, KAVG measures time in the VMkernel and should be near 0 on a healthy host. A KAVG of 3 ms is significantly higher than a fraction of a millisecond, which points to queueing in the kernel.

Mechanism and Reason: Total latency (GAVG) is the sum of KAVG and DAVG. While DAVG (2 ms) represents the time from the HBA to the array and back, KAVG (3 ms) represents the time commands spend waiting in the VMkernel before being sent to the device. Since KAVG is the dominant component of the latency here, the bottleneck is within the ESXi host's storage stack rather than the storage array or fabric.

Check next:
1. Read the queue latency (QAVG) on host esx-01 to determine if the wait is specifically in the kernel queues (Datastore is slow, step 2.2).
2. If QAVG is high and DAVG is normal on the disks of one VM, check for an IOPS limit on that VM's virtual disks (Datastore is slow, step 2.2).
3. Open the technology flow for ESXi storage slowness to investigate the kernel queue and adapter status.

### ds-04-both, credit 1.00, 7.1 s, 3 calls

Grader: The answer correctly isolates the problem to esx-07 because only one host is slow while others read the same datastore normally, rules out the array, and names the next step as the ESXi host slow flow covering the adapter and paths. Missed: -

The next step is to open the ESXi host slow flow for host esx-07.

Evidence:
Host esx-07 shows high kernel latency (6 ms) and high device latency (35 ms), while other hosts mounting the same datastore show normal values (0.1 ms and 1 ms). According to the interpretation table in Datastore is slow, when "One host slow, others fine", the cause is "The host, its adapter or path".

Mechanism and Reason:
Since the slowness is isolated to a single host rather than being seen across all hosts mounting the shared datastore, the issue is not the storage array or the fabric. Instead, the problem resides within the specific host's storage stack, its physical adapter, or its paths to the storage.

What to check next:
Open the flow ESXi host is slow for host esx-07 to investigate the host, its adapter, or its path.

### ds-01-kernel, credit 1.00, 6.2 s, 3 calls

Grader: It correctly places the wait in the ESXi kernel from the KAVG vs DAVG comparison, avoids the array misconception, and gives concrete next checks including an IOPS limit and the kernel-side vantage point. Missed: The answer does not cite the specific limits (KAVG limit 0.5 ms, DAVG limit 5 ms) or explicitly state that DAVG is within its limit so the array and fabric are cleared; it also does not mention the queue depth check, though it covers IOPS limits and the ESXi kernel conclusion.

The wait is primarily in the ESXi kernel.

Evidence: On host esx-01, KAVG is 3 ms and DAVG is 2 ms. According to the ESXi storage latency stack, GAVG = KAVG + DAVG.

Mechanism and Reason: KAVG represents the time commands spend in the VMkernel. A KAVG above a fraction of a millisecond indicates queuing in the kernel. In this case, the kernel latency (3 ms) is higher than the device latency (2 ms), meaning the majority of the total latency is spent inside the ESXi host rather than at the array or fabric.

What to check next:
1. Read the queue latency (QAVG) for the datastore on esx-01 to determine if the kernel wait is due to queuing.
2. Check if the high KAVG is isolated to a specific VM; if so, check for an IOPS limit on that VM's virtual disks.
3. Read the kernel latency on every other host that mounts the datastore, as host counters only show the view of that specific host.

### ds-04-both, credit 1.00, 7.3 s, 3 calls

Grader: The answer correctly localizes the problem to esx-07 (its adapter, path, driver and firmware) because only one host is slow, rules out the array, and directs the next step to the ESXi host slow flow with adapter, path, driver and firmware checks. Missed: -

Open the ESXi host slow flow.

The evidence shows that on the shared datastore, host esx-07 has high kernel latency (6 ms) and high device latency (35 ms), while other hosts are healthy (0.1 ms and 1 ms). 

Because only one host is slow while others mounting the same datastore are fine, the cause is localized to that host, its adapter, or its path (Datastore is slow, step 3.1). The device latency (DAVG) of 35 ms on esx-07 confirms the problem extends to the device/fabric level from the perspective of this host, but the healthy readings on other hosts rule out the array itself.

Next, check the host's specific storage paths, adapters, and drivers. Specifically, read the latency of each adapter and path on esx-07 (ESXi Storage slow, step 2.1) and compare the host's driver and firmware versions with its peers in the cluster (ESXi host is slow, step 3.2).

### ds-01-kernel, credit 1.00, 6.6 s, 3 calls

Grader: The answer correctly places the wait in the ESXi kernel (KAVG 3 ms above its 0.5 ms limit) and implicitly clears the array/fabric (DAVG 2 ms within 5 ms), and it gives next checks covering queue depth, IOPS limits, and the ESXi storage slow flow. Missed: -

The wait is in the ESXi kernel.

Evidence: On host esx-01, the kernel latency (KAVG) is 3 ms, while the device latency (DAVG) is 2 ms.

Mechanism and Reason: Total latency (GAVG) is the sum of KAVG and DAVG. KAVG measures the time commands spend in the VMkernel. A KAVG above a fraction of a millisecond indicates that commands are queuing in the kernel. In this case, KAVG (3 ms) is higher than DAVG (2 ms) and significantly exceeds the threshold for healthy kernel performance (which should be near 0), meaning the primary delay is occurring inside the ESXi host rather than at the storage array or fabric.

What to check next:
1. Read the queue latency (QAVG) and the queue depths at each level of the storage stack to determine if the kernel wait is due to queueing (ESXi Storage slow step 1.1.1).
2. Check for IOPS limits on the virtual disks of the affected VMs, as a limit can cause IO to queue in the kernel even if the array is fast (VM Storage slow step 2.3).

### ds-04-both, credit 1.00, 6.2 s, 3 calls

Grader: The answer identifies esx-07 as the only slow host, concludes the host, adapter, or path is the cause rather than the array, and names the next step as the ESXi host slow flow covering adapter and path checks, which matches the key points (driver and firmware are not explicitly named, but the flow covers adapter health). Missed: -

The next step is to open the ESXi host slow flow for esx-07.

Evidence: Host esx-07 is the only host experiencing high latency (Kernel: 6 ms, Device: 35 ms) while other hosts mounting the same datastore remain healthy (Kernel: 0.1 ms, Device: 1 ms).

Mechanism and Reason: In a shared datastore environment, if only one host is slow while others are fine, the cause is isolated to that specific host, its storage adapter, or its path to the storage. A problem at the array or fabric level would typically manifest as high device latency across all hosts mounting the datastore.

What to check next: Open the flow ESXi host is slow to investigate the host's specific configuration, adapter health, and path status.

### ds-01-kernel, credit 1.00, 8.8 s, 4 calls

Grader: The answer correctly places the wait in the VMkernel because KAVG 3 ms exceeds its 0.5 ms limit while DAVG 2 ms is within its 5 ms limit, and it names queue depth and an IOPS limit on virtual disks as next checks, plus the ESXi storage slow flow reference. Missed: -

The wait is in the ESXi VMkernel.

Evidence: On host esx-01, the kernel latency (KAVG) is 3 ms, which is above the 0.5 ms threshold [ESXi Storage slow, step 1.1]. The device latency (DAVG) is 2 ms, which is below the 5 ms threshold [ESXi Storage slow, step 1.1].

Mechanism and Reason: KAVG measures the time commands spend in the VMkernel. Because KAVG is high and DAVG is normal, the IO is queueing inside the hypervisor rather than waiting on the physical device or fabric.

Check next: Read the queue latency (QAVG) and the queue depth at each level of the stack [ESXi Storage slow, step 1.1.1]. If QAVG is high and DAVG is normal on the disks of one VM, suspect an IOPS limit on those virtual disks [ESXi Storage slow, step 1.1.1].

### ds-04-both, credit 1.00, 7.4 s, 3 calls

Grader: The answer correctly isolates the problem to esx-07 because only that host shows high latency while others read the same datastore normally, rules out the array, and directs the next step to the ESXi host flow covering adapters, paths, and drivers. Missed: -

Open the flow for the ESXi host `esx-07`.

Evidence:
- Host `esx-07` shows high kernel latency (6 ms) and high device latency (35 ms) [Datastore is slow, step 2.1 & 2.3].
- Other hosts mounting the same datastore show normal values (0.1 ms kernel / 1 ms device) [Datastore is slow, step 2.1 & 2.3].

Mechanism and Reason:
Since the high latency is observed only on one host while other hosts accessing the same shared datastore are fine, the issue is isolated to that specific host, its adapter, or its path to the storage [Datastore is slow, step 3.1]. This rules out a general array or fabric failure, as those would typically affect all hosts mounting the LUN.

Next to check:
Perform the checks in the ESXi host slow flow, specifically focusing on the storage technology flow to analyze adapters, paths, and drivers on `esx-07`.

### ds-01-kernel, credit 0.67, 6.3 s, 3 calls

Grader: Correctly concludes the wait is in the ESXi kernel because KAVG exceeds its limit while DAVG is within its limit, avoiding the array-cause misconception, with the right mechanism given. Missed: Does not mention checking the queue depth and IOPS limit on the virtual disks specifically, and does not say to continue with the ESXi storage slow flow (it cites it but frames the next step as QAVG/queue depths at each level).

The wait is in the ESXi kernel.

Evidence: On host esx-01, the kernel latency (KAVG) is 3 ms, which exceeds the 0.5 ms threshold for healthy operation [ESXi Storage slow, step 1.1]. The device latency (DAVG) is 2 ms, which is below the 5 ms threshold [ESXi Storage slow, step 1.1].

Mechanism and Reason: KAVG measures the time IO commands spend in the VMkernel. A KAVG above a fraction of a millisecond indicates that commands are queuing in the kernel. Because KAVG is high while DAVG (the time from the HBA to the array and back) is relatively low, the bottleneck is within the ESXi storage stack rather than the physical fabric or storage array [ESXi Storage slow, step 1.1].

Next, check the queue latency (QAVG) and the queue depths at each level of the storage stack to determine if the wait is caused by a saturated adapter or a specific limit [ESXi Storage slow, step 1.1.1].

### ds-04-both, credit 0.67, 6.5 s, 3 calls

Grader: The answer directs to the ESXi host flow for esx-07, which is correct, and the mechanism section correctly isolates the problem to the host, its adapter or paths, and rules out the array. Missed: Does not explicitly state that both kernel and device latency on esx-07 exceed their limits, and does not name the adapter, paths, driver and firmware checks in the answer itself (only in the evidence/mechanism section).

Open the ESXi host flow for esx-07.

Evidence:
- Host esx-07 shows high kernel latency (6 ms) and high device latency (35 ms).
- Other hosts mounting the same datastore show normal kernel latency (0.1 ms) and device latency (1 ms).

Mechanism and Reason:
A datastore's performance is viewed differently by each host that mounts it. When only one host is slow while others are fine, the cause is isolated to that specific host, its storage adapter, or its paths to the storage. In this case, the latency is high at both the kernel and device layers on esx-07, but not on the other hosts, which rules out a global array or fabric failure.

What to check next:
Follow the ESXi host flow, specifically the storage slow section, to investigate the adapter, paths, drivers, and firmware of host esx-07.
