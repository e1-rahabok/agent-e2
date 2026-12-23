# Known log entries of the performance troubleshooting flows

- Release: vSphere 9.1 (VCF 9.1.1). A claim about another release names it.
- Date: 2026-12-23

## Purpose and how to review
- This note feeds the step "Known logs" of the Level 2 flows. A known log entry has a documented impact, so the flow can give a remediation. An entry that is not here is an unknown one, and the flow presents it to the VMware admin.
- Collected from the research of 2026-12-22 in [technology-slow-flows.md](technology-slow-flows.md), section Log lines, and from the log files of [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md). Nothing here is new research.
- Each entry has a status:
  - Lead: the Broadcom article is behind a sign-in. Claude read only the summary that a search engine returned on 2026-12-22. Someone with a sign-in must open the article before the remediation is trusted.
  - Read: Claude read the vendor page.
- Remediation: only what a source states. "To supply" means no source gave one, and the author supplies it. No remediation is invented.
- To review fastest: read the column Remediation, and fill each "To supply".

## VM slow
- `vmware.log` of the VM: A "stunned" line during snapshot removal [E1]. Meaning: The VM paused during snapshot consolidation. Heavy IO or slow storage lengthens the pause. Remediation: To supply. Status: lead.
- `vmkernel.log` of the host: `performance has deteriorated` with the average and the new latency of a device [E2]. Meaning: A storage device has become slower. ESXi reports the slowness and does not cause it. Remediation: To supply. Status: lead.
- `vmkernel.log` of the host: Packet larger than the MTU of the virtual adapter, vmxnet3, 6.7 Update 2 and later [E3]. Meaning: The packet is dropped. Remediation: To supply. Status: lead.
- `vmkernel.log` of the host: `MemSchedAdmit` admission failure [E4]. Meaning: A memory admission check failed. Remediation: To supply. Status: lead.

## ESXi host slow
- `vmkernel.log`: `performance has deteriorated`, closed by `performance has improved` [E2]. Meaning: The latency of a device is about 30 times its average, or has doubled since the last line. Remediation: To supply. Status: lead.
- `vmkernel.log`: Device status `D:0x28` (queue full) and `D:0x8` (busy) [E5]. Meaning: The device queue is full or the device is busy. Remediation: To supply. Status: lead.
- `vmkernel.log`: `RESERVATION CONFLICT` with `D:0x18` [E5] [E6]. Meaning: A SCSI reservation by another host blocks the command. Remediation: To supply. Status: lead.
- `vmkernel.log`: `state in doubt` [E7]. Meaning: A command got no answer in time. Remediation: To supply. Status: lead.
- `vmkernel.log`: `H:0x0 D:0x2 P:0x0 Valid sense data: 0x5 0x25 0x0` [E8]. Meaning: The device is permanently lost. Remediation: To supply. Status: read.
- `vmkernel.log`: A transmit queue "stuck, resetting the device" [E9]. Meaning: An adapter transmit queue is stuck. Link flaps and stuck queues follow a mismatch of driver and firmware. Remediation: Match the driver and the firmware of the adapter [E9]. Status: lead.
- `vmkernel.log`: Memory error lines of a DIMM, correctable error storms, page retirement [E10]. Meaning: A failing DIMM can slow or hang a host before it fails. Remediation: To supply. Status: lead.
- `vmkernel.log`: `MemSchedAdmit` admission failure of a management agent [E4]. Meaning: The agent leaks memory or has exhausted its memory group. The host disconnects or stops answering. Remediation: To supply. Status: lead.
- `vobd.log`: `vob.net.vmnic.linkstate.down` [E9]. Meaning: An adapter link went down. Remediation: To supply. Status: lead.
- `vobd.log`: The observations behind the storage entries above [E9] [E11]. Meaning: Datastore heartbeat and path events. Remediation: To supply. Status: lead.
- `hostd.log, vpxa.log`: None collected. Remediation: To supply.

## Cluster slow
- `vpxd.log` of the vCenter Server: The start of each migration that DRS recommends [E12]. Meaning: DRS moved a VM. Remediation: None needed: it is information. Status: lead.
- `vpxd.log` of the vCenter Server: A `drmLogger` line when the automation level of a cluster changes [E12]. Meaning: DRS automation changed. Remediation: None needed: it is information. Status: lead.
- `fdm.log` of the hosts: None collected: election, heartbeats, isolation, restarts. Remediation: To supply.
- `The hosts' logs`: Every entry of ESXi host slow, read on each host.

## Resource pool slow
- `vpxd.log` of the vCenter Server: None collected. Remediation: To supply.

## Datastore slow
- `vmkernel.log` of the hosts: The storage entries of ESXi host slow: `performance has deteriorated`, `D:0x28`, `D:0x8`, `RESERVATION CONFLICT`, `state in doubt`, device lost. Meaning: See ESXi host slow. Remediation: See ESXi host slow. Status: lead.
- `vobd.log` of the hosts: Datastore heartbeat and path events [E11]. Remediation: To supply. Status: lead.

## Distributed port group slow and distributed switch slow
- `vmkernel.log` of the hosts: A transmit queue "stuck, resetting the device"; a packet larger than the MTU [E3] [E9]. Meaning: See ESXi host slow. Remediation: See ESXi host slow. Status: lead.
- `vobd.log` of the hosts: `vob.net.vmnic.linkstate.down` [E9]. Meaning: An adapter link went down. Remediation: To supply. Status: lead.

## VM folder slow
- `vpxd.log` of the vCenter Server: None collected. A folder has no log of its own. Remediation: To supply.

## Gaps for the author
- Every "To supply" in the column Remediation.
- Entries for the files with none collected: hostd.log, vpxa.log, fdm.log, and vpxd.log for resource pool and folder.
- The articles behind a Broadcom sign-in that need a first read: E1 to E12 are leads.

## Evidence
- E1: Search summary. Broadcom KB 323397 and KB 417644, pauses during snapshot removal. https://knowledge.broadcom.com/external/article/323397 and https://knowledge.broadcom.com/external/article/417644
- E2: Search summary. Broadcom KB 318927, device performance has deteriorated. https://knowledge.broadcom.com/external/article/318927
- E3: Search summary. Broadcom KB 317479, packet drops on vmxnet3 when the packet is longer than the MTU. https://knowledge.broadcom.com/external/article/317479
- E4: Search summary. Broadcom KB 318439 and KB 318664, memory admission failures of agents. https://knowledge.broadcom.com/external/article/318439 and https://knowledge.broadcom.com/external/article/318664
- E5: Search summary. Broadcom KB 311232, Controlling LUN queue depth throttling in VMware ESXi. https://knowledge.broadcom.com/external/article/311232
- E6: Search summary. Broadcom KB 411299, VM performance degradation due to unremoved datastore backed by slow FC storage device. https://knowledge.broadcom.com/external/article/411299
- E7: Search summary. Broadcom KB 1022026 (legacy number), commands in doubt. https://knowledge.broadcom.com/external/article?legacyId=1022026
- E8: Read. vSphere 9.1 documentation, p. 1361 to 1364 (lost devices, all paths down). The PDF is the one cited as E1 in technology-slow-flows.md.
- E9: Search summary. Broadcom KB 324499, KB 387420, KB 436585, KB 450960 and KB 415809, adapter link flaps and resets. https://knowledge.broadcom.com/external/article/324499 and https://knowledge.broadcom.com/external/article/387420 and https://knowledge.broadcom.com/external/article/436585 and https://knowledge.broadcom.com/external/article/450960 and https://knowledge.broadcom.com/external/article/415809
- E10: Search summary. Broadcom KB 434881 and KB 441951, correctable memory errors. https://knowledge.broadcom.com/external/article/434881 and https://knowledge.broadcom.com/external/article/441951
- E11: Search summary. Broadcom KB 395904, KB 410368 and KB 399152, datastore heartbeat and path events. https://knowledge.broadcom.com/external/article/395904 and https://knowledge.broadcom.com/external/article/410368 and https://knowledge.broadcom.com/external/article/399152
- E12: Search summary. Broadcom KB 411915, KB 386904 and KB 312194, DRS lines in vpxd.log. https://knowledge.broadcom.com/external/article/411915 and https://knowledge.broadcom.com/external/article/386904 and https://knowledge.broadcom.com/external/article/312194
