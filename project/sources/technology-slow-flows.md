# Technology slow flows: causes from vendor documents and field articles

- Release: vSphere 9.1 (VCF 9.1.1). A claim about another release names it.
- Date: 2026-12-22

## Purpose and how to review
- This note supports the 14 troubleshooting flows named "Object Technology slow": VM, ESXi host and cluster for CPU, memory, storage and network, and resource pool for CPU and memory.
- Written by Claude in its own words. Each claim has a tag, and the tag has a link in the section Evidence.
- Three kinds of evidence, stated on each entry:
  - Read: Claude read the page. Vendor documents and two field blogs.
  - Search summary: a Broadcom knowledge base article behind a sign-in. Claude read only the summary that a search engine returned on 2026-12-22. It is a lead, and the article must be opened before the claim is trusted.
  - No tag: Claude's own judgment, for the author to accept or correct.
- A number from a source is reported here and is not a threshold of the knowledge base. The section Numbers that differ lists them against the catalog.
- To review fastest: read the section Points for the author's review first.

## Points for the author's review
- The order of the cause steps in the five new flows is Claude's judgment. No source gives an order.
- A resource pool has no storage flow and no network flow: a pool controls CPU and memory only [E11].
- Every claim that rests on a search summary needs the article opened once by someone with a Broadcom sign-in.
- The vendor documentation still gives 4 ms and 15 ms for kernel and device latency. The flows keep the catalog values.
- Two sources disagree on DRS and the network. The vSphere 9.1 documents say DRS counts network bandwidth since vSphere 7.0 [E22] [E10]. The summary of one article says it counts CPU and memory only [E48]. The flows follow the documents.

## Memory: causes at the VM
- A limit on the VM: the host has free memory, and the VM still shows high balloon or swap. The vendor reads this as a VM, or its resource pool, at its limit [E2].
- One article describes the same pattern as constant swap activity on a host in the High memory state with low utilization. Swapped pages do not all come back at once after the limit is removed [E34].
- Balloon driver: VMware Tools installs it. Without it, ESXi goes to compression and swap sooner, and an absence of ballooning proves nothing [E2] [E19].
- Some ballooning is normal. Swapped or compressed memory above zero is a sign of stronger pressure [E19].
- Guest swap: if the balloon grows and the Guest OS starts to page, the balloon has begun to hurt. Guest paging also happens when the VM is simply too small [E19].
- A reservation far above active memory stops ESXi from reclaiming idle memory for others [E2].
- Reservation equal to the working set avoids most host swapping. The effect on pages already swapped is gradual until a power cycle [E20].
- Swap file on slow storage makes each swap-in a long wait. The vendor's order is local SSD, remote SSD, then the fastest storage left [E20]. Swap files do not belong on a thin-provisioned LUN [E3].
- NUMA: esxtop shows the share of local memory as N%L [E6]. One field blog treats less than 80% as poor locality [E55].
- CPU hot-add removes the virtual NUMA topology on hardware version 19 and older, so a wide VM can read remote memory [E35].

## Memory: causes at the ESXi host
- The host lacks memory when the active memory of its VMs together exceeds what it has. Active memory, with ballooning and swapping, shows it better than consumed memory [E2].
- The host reclaims in this order: page sharing, balloon, compression, swap to host cache, regular swap. Regular swap of active pages is the step that hurts most [E19].
- Idle memory tax: ESXi charges more for idle memory than for memory in use, so a VM with much idle memory loses it first. The default rate is 75%, and a change is rarely right [E7].
- Large reservations: VMs whose reservations take nearly all host memory can leave the VMkernel short [E36].
- Memory tiering: the vendor advises active memory at or below 50% of DRAM for most workloads, and a read latency of the NVMe device below 200 microseconds [E21].
- Failing DIMM: correctable error storms and page retirement show in vmkernel.log, and can slow or hang a host before it fails [E37].
- Management agents: a memory leak or an exhausted memory group of an agent shows as an admission failure in vmkernel.log. The host then disconnects or stops answering, which can look like slowness [E38].

## Memory: causes at the cluster
- DRS balances for the VMs' execution efficiency, shown as the DRS Score. An even spread of memory is not its goal [E8]. An uneven cluster with no waiting VM needs no action [E39].
- DRS can balance on consumed memory if the cluster option Memory Metric for Load Balancing is set [E8].
- Reasons DRS leaves a hot host hot: a conservative migration threshold, VM and host rules, VMs that are incompatible with the other hosts, vMotion not set up, a migration that costs more than it gains [E9]. VM overrides set to Manual or Disabled do the same [E40].
- A VM with a passthrough device or a very large reservation may fit on no other host [E41].
- VMs with 3D graphics or vGPU reserve memory that DRS counts and the consumed memory view does not show, so DRS and the screen disagree [E39] [E42].
- Reservations that commit the whole cluster stop DRS from moving VMs. The vendor advises to leave at least 10% unreserved [E1].
- A failed host removes its memory: a cluster can turn overcommitted (yellow) after it [E9].
- Hosts with different memory sizes: the smaller host runs short first under the same VMs, and a large VM fits on fewer hosts. This follows from the size and has no source of its own.
- Hosts that keep the VM swap files in different places: the swap-in time then depends on the host. The location is a setting of the cluster or of each host [E3], and slow storage makes the wait long [E20].
- Large VMs limit DRS. DRS counts the total memory of a VM when it judges its demand, so oversized VMs also hurt the balance [E22].

## Memory: causes at the resource pool
- A limit on the pool or on a parent pool: the VMs balloon or swap while the hosts have free memory [E2].
- Shares are divided at the pool level first, then among the VMs in it. A low-shares pool with few VMs can give each VM more than a high-shares pool with many VMs [E56].
- Pools and VMs side by side at one level compete as equals, so each VM added next to a pool shrinks the pool's part. Commit to one kind of child at each level [E57].
- Shares matter only under contention [E56].
- A pool reservation is not handed to each VM in equal parts. It goes to the VMs that use their memory, by their entitlement. A reservation on a VM is different: the VM keeps memory it once used, also when idle [E58].
- After a host failure, a VM restarted by HA lands in the root pool first, without the pool's reservation, until DRS runs [E58]. The article is from 2010: check it against the current release.
- Expandable reservation is on by default. One child pool can take all the spare reservation of the parent and leave its sibling without any [E11].
- A power-on fails, and the VM is not slow, when the pool and its parents have no reservation left [E11].

## Storage: causes at the VM
- Snapshots: during consolidation the VM is paused for short periods, and heavy IO or slow storage makes the pauses longer. The pause is written in the VM's log as a "stunned" line [E43].
- An IOPS limit set on a virtual disk caps it [E24].
- Virtual adapter: legacy virtual SCSI adapters have a queue depth of 32, and PVSCSI has 64 by default. A small queue makes IO wait in the Guest OS [E25].
- Several busy virtual disks behind one virtual adapter share its queue. The vendor advises more virtual disks and up to four adapters for busy VMs on vSAN [E25].
- Partition not aligned: each IO touches more blocks than needed [E26].
- Low memory in the Guest OS raises IO: less cache, more paging. More guest memory can cut the IO [E12].
- Encryption of virtual disks costs CPU. It matters only when CPU is short or the IO rate is very high [E24].

## Storage: causes at the ESXi host
- Kernel latency high: VMs send more than the configuration supports. The vendor names queue depth and CPU use as the first two checks [E12].
- Device latency high: the array, or the fabric between, is the likely cause [E12].
- Queue latency above zero: the load is more than the device takes [E12].
- Path policy: Fixed on an active-passive array can make hosts pull the LUN back and forth between controllers. The path changes all the time and access slows [E28].
- One adapter is full: use several paths or links when the IO of the host passes what one adapter carries [E12].
- Adapter speed: mixed Fibre Channel speeds end to end, or an adapter in a slot with too little bandwidth, lower the ceiling [E29].
- Queue throttling: when the array answers busy or queue full, ESXi can cut the queue depth of the LUN by half and raise it again later [E44].
- IP storage: lost packets cost far more than their number suggests, because the recovery is slow [E29]. Delayed acknowledgement makes it worse on some arrays [E28].
- Fibre Channel errors: rising invalid word and checksum counters on an adapter point to a cable, a transceiver or a port [E45].
- Power management: C-states and low power modes add latency to small IO [E24].
- A lost path or a device that disappears: ESXi retries for 140 seconds by default when all paths are down, and the host can turn slow or unresponsive in that time [E33].
- A dead or slow LUN still mounted can slow other datastores on the same host [E46].

## Storage: causes at the cluster
- Many hosts on one datastore or one array: too many LUNs or hosts together fill the queue of the array, while no single host looks busy [E24].
- Hosts need the same queue settings. A host without throttling takes the slots that the others give up [E44].
- Locks: a datastore that falls back from hardware-assisted locking to SCSI reservations locks the whole device for each metadata change. Every host waits. `esxcli storage vmfs lockmode list` shows the mode of each datastore [E4].
- Path or zoning differences between hosts: with an active-passive array, a host that does not reach every storage processor can cause path thrashing after a VM moves to it [E5].
- Array background work, backup and replication at fixed hours: the latency repeats at the same time each day [E47].
- Datastore cluster: if most datastores in it are slow at peak, the cluster has no spare IO left. A new datastore helps only if it brings new disks [E27].
- vSAN: pause frames and dropped packets on the vSAN network cut its performance [E25]. A vendor blog reports 32% fewer IOPS at 2% packet loss [E59].
- The storage, VMs and hosts of a vSAN cluster should be spread evenly [E25].

## Network: causes at the VM
- Transmit drops, a full physical adapter: a bottleneck on the way out. The vendor lists too few network shares, packets that are too large or too small, and too little CPU in the host or the VM [E13].
- Transmit drops, a firewall rule: an NSX Distributed Firewall rule that rejects a packet adds to the VM's dropped packets with no fault in the network [E49].
- Transmit drops that are not real: a counter fault reports small drops on distributed switch ports. The article names 8.0.3 P08 and 9.0.2 as the fixed releases [E50].
- Traffic shaping: average and peak bandwidth cap a port group. A distributed switch shapes both directions, a standard switch only outbound [E14].
- Network I/O Control: it acts on transmit only. Its limits hold even when the adapter has spare capacity [E30].
- Receive drops: the receive ring in the Guest OS is full because its CPU does not empty it in time, or because the ring is small [E31] [E51].
- Adapter type: VMXNET3 is the advised type [E13].
- Packet larger than the MTU of the virtual adapter: the packet is dropped, and vmkernel.log says so on 6.7 Update 2 and later [E52].
- Virtual interrupt coalescing saves CPU and adds latency, from hundreds of microseconds to a few milliseconds [E30].
- Duplicate MAC address: two VMs on one network lose packets at random [E15].
- Two VMs that talk much: on one host and one virtual switch their traffic is not limited by the wire [E31].

## Network: causes at the ESXi host
- The physical adapter is full: compare each adapter with its link speed. VMs, vMotion, vSAN and NFS share it, and one can slow the others [E30].
- Link at the wrong speed or duplex: an adapter can come up at a lower speed than its port allows [E13]. `esxcli network nic list` shows the speed of each link [E17].
- Receive ring of the physical adapter: missed and FIFO errors mean the adapter cannot hand over packets fast enough at its ring size. The counters reset only at a reboot, so read them twice and use the difference [E53].
- Receive discards per queue: short bursts, or a busy host CPU, fill one queue while the others are empty [E54].
- Teaming: with route based on physical load, the distributed switch tests the uplinks every 30 seconds, and moves the busiest port off an uplink whose load exceeds 75 percent. The other policies do not look at load, so one uplink can be full beside an idle one [E16].
- IP hash without a matching EtherChannel on the physical switch: packets can go missing, and one port is overloaded [E16].
- Host CPU: the processor can be the limit of network throughput [E30].
- Many broadcast or multicast packets to several VMs: SplitRx mode spreads the work [E30].
- Adapter slot: too little slot bandwidth, or a slot on another NUMA node than the busy VMs [E32].
- Link flaps: ESXi can take an adapter down by itself when the link changes too often, 60 times a minute by default [E60].
- Driver and firmware that do not match: link flaps and stuck transmit queues are reported for several adapter families [E60].
- `pktcap-uw --capture Drop` shows where in the host a packet was dropped and why: a firewall rule, a VLAN mismatch, a checksum fault or the physical adapter [E17].

## Network: causes at the cluster
- Load on few hosts: several VMs with heavy traffic sit on one host and fill its adapter, while other hosts have room. DRS has counted network bandwidth since vSphere 7.0, and the cluster option Network Congestion sets how hard it balances it [E22] [E10]. An article reports packet loss from such a pile-up all the same, and gives a rule that keeps the VMs apart as the remedy [E48].
- All hosts full: DRS has no better host to offer, and it shows as a low DRS Score [E22].
- MTU mismatch between hosts, virtual switch and physical switch: small packets pass, large packets are lost. vMotion and vSAN then stall while a normal ping works [E61]. The test is a ping of full size with the do-not-fragment option.
- The distributed switch health check finds VLAN, MTU and teaming mismatches with the physical switch. It tests only the port of the access switch, and it is turned off after use [E18].
- Top-of-rack switch: more traffic from the hosts than its uplinks carry. Delay comes first, then drops, then slow recovery by the sender [E59].
- A drop in a physical switch is not in any vSphere counter. The error counters of the switch show it [E62].
- vMotion tries to use all the bandwidth it finds [E23]. On a shared adapter, shares in Network I/O Control stop one traffic type from starving the others [E30].
- A burst of vMotion, for example a host entering maintenance mode, slows the other traffic for its duration.
- Two uplinks in different racks: traffic between hosts of one cluster crosses the spine [E59].

## CPU: open points of the four existing flows
- The steps of the CPU flows do not change. This section only fills their open points: events and search terms.
- Events worth a search: a VM moved by DRS, a host in or out of maintenance mode, a change of a limit, shares or reservation, a change of the power policy.
- Search terms that returned articles on 2026-12-22 [E63]:
  - VM: "CPU ready high I/O workload", "sched.cpu.affinity", "co-stop snapshot", "latency sensitivity upgrade".
  - Host: "CPU usage high Turbo Boost Hyperthreading counter", "imbalanced CPU AMD EPYC", "power management latency".
  - Cluster: "intermittent VM performance differences in a cluster".
- A VM whose vCPU count equals the physical cores of its host shows latency of its own [E63].
- The host CPU usage counter can read high while no VM waits, because Turbo Boost and Hyperthreading change what it counts [E63].

## Events
- Slowness rarely leaves an event. Each event below marks a fault that also causes slowness.
- `esx.problem.vmfs.heartbeat.timedout`: a host lost its heartbeat on a datastore. A recovered event soon after is a short storage stall. No recovery is worse [E64].
- `esx.problem.storage.redundancy.degraded`: a path to a device is lost, and others remain [E64].
- `esx.problem.net.vmnic.linkstate.flapping`: an adapter link goes up and down [E60].
- `vob.net.vmnic.linkstate.down`, in vobd.log: an adapter link went down [E60].
- Alarm "Network uplink redundancy lost": the team is down to one adapter [E60].
- For memory, no event was found that marks ballooning or swapping. The search did not return one.

## Log lines
- vmkernel.log, storage: "performance has deteriorated" with the average and the new latency of a device. It is written when the latency is about 30 times the average or has doubled since the last line. "performance has improved" closes it. ESXi reports the slowness; it does not cause it [E65].
- vmkernel.log, storage: device status `D:0x28` (queue full), `D:0x8` (busy), and `RESERVATION CONFLICT` with `D:0x18` [E44] [E46].
- vmkernel.log, storage: "state in doubt" for a command that got no answer in time [E66].
- vmkernel.log, storage: `H:0x0 D:0x2 P:0x0 Valid sense data: 0x5 0x25 0x0` for a device that is permanently lost [E33].
- vmkernel.log, network: a transmit queue reported as "stuck, resetting the device" [E60].
- vmkernel.log, memory: `MemSchedAdmit` admission failures, and memory error lines of a DIMM [E37] [E38].
- vmware.log of the VM: the "stunned" line of a snapshot [E43].
- vpxd.log of the vCenter Server: the start of each migration that DRS recommends, and a `drmLogger` line when the automation level of a cluster changes [E71].
- vobd.log: the observations behind the events above [E60] [E64].

## Known bug search terms
- The list of bugs changes, so a flow gives the words to search and leaves the bugs out.
- The words are Claude's own. The tag names an article that a search with those words returned on 2026-12-22.
- Memory: "ballooning swapping free memory limit" [E34], "memory admission check failed" [E37] [E70], "DRS memory imbalance" [E39] [E40], "correctable ECC" [E37], with the ESXi build.
- Storage: "performance has deteriorated" [E65], "queue depth" [E44], "path failover latency" [E69], "snapshot consolidation stun" [E43], with the adapter driver and firmware versions.
- Network: "receive discards" [E54], "vmnic flapping" [E60], "vmxnet3 out of buffers" [E68], with the adapter driver and firmware versions.
- Cluster: "DRS load balancing issues VM overrides" [E40], "LUN queue depth throttling" [E44], "storage performance at set times of the day" [E47], "network packet loss DRS workload concentration" [E48], "MTU mismatch vMotion network" [E61], "packet loss top-of-rack switch" [E62].
- Resource pool: "resource pool limit", "parent resource pool are insufficient". One article ties the second to a wrong estimate of VM overhead after a power cycle [E67].

## Numbers that differ from the catalog
| Metric | Vendor documentation | Field blog | Knowledge base catalog |
|---|---|---|---|
| Kernel latency | above 4 ms is a problem, 0 to 1 ms is best [E12] | 2 ms [E55] | 0.5 ms |
| Device latency | above 15 ms is a problem [E12] | 25 ms [E55] | 5 ms |
| Queue latency | above 0 [E12] | queued commands, 1 [E55] | no row |
| Host memory usage | 94% or more all the time, or 6% free or less [E2] | none | the host memory state |
| VM ballooned | normal in small amounts [E19] | 1 MB [E55] | row Memory Ballooned |
| Dropped packets | any is a sign of a bottleneck [E13] | 1% [E55] | rows of dropped packets |

- The flows use the last column only.

## Not found
- A primary source for the order of the checks at any object.
- A vendor article that ties transmit drops of a VM to a full physical adapter with numbers.
- A vendor article on vMotion that fills a shared adapter.
- An event for ballooning or swapping.

## Evidence
- E1: Read. vSphere 9.1 documentation (PDF built 2026-11-02), p. 1824 to 1826 (limits, reservations, admission control) and p. 1887. https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html (PDF: `project/sources/vmware-vsphere-9-1.pdf`)
- E2: Read. vSphere 9.1 documentation, p. 2037, 2071 to 2074, 2121 to 2122 (memory charts and memory performance problems). Same PDF as E1.
- E3: Read. vSphere 9.1 documentation, p. 1874 to 1876 (swap space, swap file location). Same PDF as E1.
- E4: Read. vSphere 9.1 documentation, p. 1405 (VMFS locking mechanisms). Same PDF as E1.
- E5: Read. vSphere 9.1 documentation, p. 1308 (LUNs provisioned to all hosts, consistent paths). Same PDF as E1.
- E6: Read. vSphere 9.1 documentation, p. 2157 to 2164 (esxtop memory, disk and network panels). Same PDF as E1.
- E7: Read. vSphere 9.1 documentation, p. 599 (default of `Mem.IdleTax`), p. 1837 to 1845 (memory allocation and reclamation). Same PDF as E1.
- E8: Read. vSphere 9.1 documentation, p. 1896 (DRS migration threshold, DRS Score), p. 1900 (Memory Metric for Load Balancing). Same PDF as E1.
- E9: Read. vSphere 9.1 documentation, p. 1908 to 1910 (cluster validity) and p. 1949 to 1958 (DRS troubleshooting: load imbalance). Same PDF as E1.
- E10: Read. vSphere 9.1 documentation, p. 1894 (DRS considers host network saturation). Same PDF as E1.
- E11: Read. vSphere 9.1 documentation, p. 1891 to 1893 (resource pool admission control, expandable reservation). Same PDF as E1.
- E12: Read. vSphere 9.1 documentation, p. 2035, 2062 to 2065, 2122 to 2123 (disk charts and disk performance problems). Same PDF as E1.
- E13: Read. vSphere 9.1 documentation, p. 2123 to 2124 (network performance problems). Same PDF as E1.
- E14: Read. vSphere 9.1 documentation, p. 1170 (traffic shaping). Same PDF as E1.
- E15: Read. vSphere 9.1 documentation, Troubleshoot MAC Address Allocation, from p. 1275. Same PDF as E1.
- E16: Read. vSphere 9.1 documentation, p. 1161 and 1164 (load balancing algorithms). Same PDF as E1.
- E17: Read. vSphere 9.1 documentation, p. 1251 (`esxcli network nic list`) and p. 1254 to 1257 (`pktcap-uw`, dropped packets). Same PDF as E1.
- E18: Read. vSphere 9.1 documentation, p. 1265 to 1267 (distributed switch health check). Same PDF as E1.
- E19: Read. Performance Best Practices for VMware vSphere 9.1 (revision 20260624), p. 33 to 34 (memory overcommit). PDF: `project/sources/vsphere-esxi-vcenter-server-91-performance-best-practices.pdf`
- E20: Read. Performance Best Practices for VMware vSphere 9.1, p. 35 to 37 (swapping). Same PDF as E19.
- E21: Read. Performance Best Practices for VMware vSphere 9.1, p. 38 (memory tiering). Same PDF as E19.
- E22: Read. Performance Best Practices for VMware vSphere 9.1, p. 76 to 81 (DRS). Same PDF as E19.
- E23: Read. Performance Best Practices for VMware vSphere 9.1, p. 73 to 75 (vMotion). Same PDF as E19.
- E24: Read. Performance Best Practices for VMware vSphere 9.1, p. 43 to 45 (storage: limits, queue full, encryption, power management). Same PDF as E19.
- E25: Read. Performance Best Practices for VMware vSphere 9.1, p. 86 to 87 (vSAN). Same PDF as E19.
- E26: Read. Performance Best Practices for VMware vSphere 9.1, p. 41 (partition alignment). Same PDF as E19.
- E27: Read. Performance Best Practices for VMware vSphere 9.1, p. 82 (Storage DRS). Same PDF as E19.
- E28: Read. Performance Best Practices for VMware vSphere 9.1, p. 42 to 43 (path policy, delayed acknowledgement). Same PDF as E19.
- E29: Read. Performance Best Practices for VMware vSphere 9.1, p. 15 to 17 (storage hardware). Same PDF as E19.
- E30: Read. Performance Best Practices for VMware vSphere 9.1, p. 46 to 53 (networking). Same PDF as E19.
- E31: Read. Performance Best Practices for VMware vSphere 9.1, p. 62 to 64 (Guest OS networking). Same PDF as E19.
- E32: Read. Performance Best Practices for VMware vSphere 9.1, p. 19 (network hardware). Same PDF as E19.
- E33: Read. vSphere 9.1 documentation, p. 1361 to 1364 (lost devices, all paths down). Same PDF as E1.
- E34: Search summary. Broadcom KB 374743, ESXi reporting memory swap in and swap out rates despite overall low memory utilization. https://knowledge.broadcom.com/external/article/374743
- E35: Search summary. Broadcom KB 321931, vNUMA is disabled if vCPU hotplug is enabled. https://knowledge.broadcom.com/external/article/321931
- E36: Search summary. Broadcom KB 396565, Virtual machine becomes unresponsive due to host memory exhaustion. https://knowledge.broadcom.com/external/article/396565
- E37: Search summary. Broadcom KB 434881 and KB 441951, correctable memory errors. https://knowledge.broadcom.com/external/article/434881 and https://knowledge.broadcom.com/external/article/441951
- E38: Search summary. Broadcom KB 318439 and KB 318664, memory admission failures of agents. https://knowledge.broadcom.com/external/article/318439 and https://knowledge.broadcom.com/external/article/318664
- E39: Search summary. Broadcom KB 330129 and KB 403438, DRS and uneven load. https://knowledge.broadcom.com/external/article/330129 and https://knowledge.broadcom.com/external/article/403438
- E40: Search summary. Broadcom KB 398210, DRS load balancing issues due to cluster settings and VM overrides. https://knowledge.broadcom.com/external/article/398210
- E41: Read. vSphere 9.1 documentation, p. 1954 to 1956 (a VM does not receive enough CPU or memory), same PDF as E1. The same page for vSphere 7.0: https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/7-0/vsphere-resource-management/drs-troubleshooting-information/virtual-machine-problems/virtual-machine-does-not-receive-enough-cpu-or-memory-resources.html
- E42: Search summary. Broadcom KB 450369, DRS does not balance workloads in mixed GPU and non-GPU clusters. https://knowledge.broadcom.com/external/article/450369
- E43: Search summary. Broadcom KB 323397 and KB 417644, pauses during snapshot removal. https://knowledge.broadcom.com/external/article/323397 and https://knowledge.broadcom.com/external/article/417644
- E44: Search summary. Broadcom KB 311232, Controlling LUN queue depth throttling in VMware ESXi. https://knowledge.broadcom.com/external/article/311232
- E45: Search summary. Broadcom KB 413619, High VM latency due to Fibre Channel frame drops. https://knowledge.broadcom.com/external/article/413619
- E46: Search summary. Broadcom KB 411299, VM performance degradation due to unremoved datastore backed by slow FC storage device. https://knowledge.broadcom.com/external/article/411299
- E47: Search summary. Broadcom KB 394232, storage performance at set times of the day. https://knowledge.broadcom.com/external/article/394232
- E48: Search summary. Broadcom KB 453380, Addressing network packet loss due to DRS workload concentration. https://knowledge.broadcom.com/external/article/453380
- E49: Search summary. Broadcom KB 449113 and KB 322462, drops from the Distributed Firewall. https://knowledge.broadcom.com/external/article/449113 and https://knowledge.broadcom.com/external/article/322462
- E50: Search summary. Broadcom KB 414976, small packet drops reported incorrectly for a distributed switch port. https://knowledge.broadcom.com/external/article/414976
- E51: Search summary. Broadcom KB 440347 and KB 437897, VMXNET3 receive drops. https://knowledge.broadcom.com/external/article/440347 and https://knowledge.broadcom.com/external/article/437897
- E52: Search summary. Broadcom KB 317479, packet drops on vmxnet3 when the packet is longer than the MTU. https://knowledge.broadcom.com/external/article/317479
- E53: Search summary. Broadcom KB 341594, physical adapter counters. https://knowledge.broadcom.com/external/article/341594
- E54: Search summary. Broadcom KB 436088, receive packets dropped due to discards at queue level. https://knowledge.broadcom.com/external/article/436088
- E55: Read. Field blog, Yellow Bricks, ESXTOP thresholds. The author of the blog says the page is dated. https://www.yellow-bricks.com/esxtop/
- E56: Read. Field blog, Yellow Bricks, The Resource Pool Priority-Pie Paradox, 2010-02-22. https://www.yellow-bricks.com/2010/02/22/the-resource-pool-priority-pie-paradox/
- E57: Read. Field blog, Frank Denneman, Mixing resource pools and virtual machines on the same hierarchical level, 2012-05-09. https://frankdenneman.ai/2012-05-09-mixing-resource-pools-and-virtual-machines-on-the-same-hierarchical-level/
- E58: Read. Field blog, Frank Denneman, Resource pools memory reservations, 2010-05-18. https://frankdenneman.ai/2010-05-18-resource-pools-memory-reservations/
- E59: Read. VMware Cloud Foundation blog, vSAN Networking: Network Oversubscription, 2025-05-13. https://blogs.vmware.com/cloud-foundation/2025/05/13/vsan-networking-network-oversubscription/
- E60: Search summary. Broadcom KB 324499, KB 387420, KB 436585, KB 450960 and KB 415809, adapter link flaps and resets. https://knowledge.broadcom.com/external/article/324499 and https://knowledge.broadcom.com/external/article/387420 and https://knowledge.broadcom.com/external/article/436585 and https://knowledge.broadcom.com/external/article/450960 and https://knowledge.broadcom.com/external/article/415809
- E61: Search summary. Broadcom KB 417889 and KB 326539, MTU mismatch on the vMotion network. https://knowledge.broadcom.com/external/article/417889 and https://knowledge.broadcom.com/external/article/326539
- E62: Search summary. Broadcom KB 450176, packet loss traced to a top-of-rack switch. https://knowledge.broadcom.com/external/article/450176
- E63: Search summary. Broadcom KB 386180, KB 429627, KB 304570, KB 458374, KB 431027, KB 307072, KB 366987, KB 415578 and KB 430969, CPU articles. https://knowledge.broadcom.com/external/article/386180 and https://knowledge.broadcom.com/external/article/429627 and https://knowledge.broadcom.com/external/article/304570 and https://knowledge.broadcom.com/external/article/458374 and https://knowledge.broadcom.com/external/article/431027 and https://knowledge.broadcom.com/external/article/307072 and https://knowledge.broadcom.com/external/article/366987 and https://knowledge.broadcom.com/external/article/415578 and https://knowledge.broadcom.com/external/article/430969
- E64: Search summary. Broadcom KB 395904, KB 410368 and KB 399152, datastore heartbeat and path events. https://knowledge.broadcom.com/external/article/395904 and https://knowledge.broadcom.com/external/article/410368 and https://knowledge.broadcom.com/external/article/399152
- E65: Search summary. Broadcom KB 318927, device performance has deteriorated. https://knowledge.broadcom.com/external/article/318927
- E66: Search summary. Broadcom KB 1022026 (legacy number), commands in doubt. https://knowledge.broadcom.com/external/article?legacyId=1022026
- E67: Search summary. Broadcom KB 426967, frequent DRS warnings on the parent resource pool. https://knowledge.broadcom.com/external/article/426967
- E68: Search summary. Broadcom KB 437897, VMXNET3 "out of buffers" packet drops on Windows VMs in ESXi 8.0. https://knowledge.broadcom.com/external/article/437897
- E69: Search summary. Broadcom KB 445614, storage latency causes VM timeouts due to the ESXi Round Robin evaluation timer. https://knowledge.broadcom.com/external/article/445614
- E70: Search summary. Broadcom KB 317957, memory admission control issue for Storage IO Control. https://knowledge.broadcom.com/external/article/317957
- E71: Search summary. Broadcom KB 411915, KB 386904 and KB 312194, DRS lines in vpxd.log and the location of the vCenter Server log files. https://knowledge.broadcom.com/external/article/411915, https://knowledge.broadcom.com/external/article/386904 and https://knowledge.broadcom.com/external/article/312194
