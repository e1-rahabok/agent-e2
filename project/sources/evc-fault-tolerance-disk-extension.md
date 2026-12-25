# EVC, Fault Tolerance and disk extension as causes of a slow VM

- Release: vSphere 9.1 (VCF 9.1.1). A claim about another release names it.
- Date: 2026-12-24

## Purpose and how to review
- This note supports the steps Fault Tolerance and Known vCenter events and tasks of VM slow, and the step EVC mode of Cluster is slow.
- Written by Claude in its own words. Each claim has a tag, and the tag has a link in the section Evidence. A claim with no tag is Claude's own reasoning.
- Evidence marked Read: Claude read the page. Evidence marked Search summary: Claude read only the summary that a search engine returned, because the Broadcom article did not load. It is a lead.

## EVC mode
- EVC makes all the hosts of a cluster show the same CPU features to the VMs, also when their CPUs differ [E1].
- The EVC mode cannot hold more features than the host with the smallest feature set in the cluster has [E1].
- EVC hides CPU features only. A VM still gets the higher clock speed and the larger core count of a newer host [E1].
- A VM can have an EVC mode of its own. It overrides the mode of the cluster, and it cannot be newer than the mode of the cluster. It can be changed only when the VM is powered off [E2].
- For a powered-off VM, the pane Configure, VMware EVC of the VM always shows the EVC status that is set on the VM itself. For a powered-on VM with no EVC mode of its own, the same pane shows the inherited mode [E2].
- A VM fails to power on when its own EVC mode is newer than the mode of its cluster [E2].
- A VM with no EVC mode of its own takes the mode of its cluster or its host at power-on [E2].
- A running VM keeps its EVC mode when the mode of the cluster is raised. The VM gets the new features only after it is powered off and on. A restart of the Guest OS, or a suspend and resume, is not enough [E3] [E4].
- The vSphere Client shows the EVC mode of each VM in the column EVC CPU Mode of the VMs tab of a cluster or a host [E4].
- For a powered-on VM outside an EVC cluster and with no EVC mode of its own, the column shows the mode of the host. The column is empty for a powered-off VM with no EVC mode of its own [E4].
- The vSphere API has the newest mode of a host in `summary.maxEVCModeKey`: the most capable EVC mode that its hardware and software support [E15]. The VCF vCommunity Adapter publishes it as `vCommunity|Configuration|Max EVC` [E16]. No page that Claude read shows this mode in the vSphere Client.
- The vSphere API has `runtime.minRequiredEVCModeKey` for a VM: the EVC mode with the fewest features that could admit the VM. The reference calls it a general indicator of the CPU features in use, because the VM can hide more features [E15].
- Raising the mode of a cluster needs no power-off of the running VMs. Lowering it does [E3].
- VMware measured the effect once, on ESXi 5.1 with an Intel Westmere host. AES encryption was about three times faster with the Westmere mode than with the older modes, which hide AES-NI. Video encoding lost a little in the oldest mode. The other workloads (a database, Java, XML parsing) showed no loss [E5].
- The test is old and does not cover the features of newer CPUs. Which software of today loses most is not in this source.

## Fault Tolerance
- The Primary VM runs on one host, and its Secondary VM runs on another host as a copy that is kept in step all the time [E6].
- When the Secondary VM gets too little CPU, storage bandwidth or logging bandwidth, ESXi slows the Primary VM so that the Secondary VM can keep up [E7] [E8].
- The sign: the Primary VM runs slowly while its own host is lightly loaded and has idle CPU time. The host of the Secondary VM is then the one to read [E8].
- Fault Tolerance adds packet latency, in the order of milliseconds. A logging network under 10 Gbps, or one with a high latency, adds more [E9].
- The first synchronization copies memory and disks while the VM runs. It can fill the vMotion network for a short time and raise CPU use. It runs when Fault Tolerance is turned on or resumed, when the VM is powered on, and after a failover [E7].
- DRS does not balance VMs with Fault Tolerance, unless they use legacy Fault Tolerance, so some hosts can hold too many of them [E9].
- Vendor remedies: move the Secondary VM to a host with less load, turn Fault Tolerance off and on to place its disks on another datastore, or set a CPU reservation on the Primary VM, which applies to both VMs [E9].
- Performance Best Practices advises care above four VMs with Fault Tolerance, or above eight of their vCPUs, on one host [E7].

## Disk extension
- Extending a virtual disk stuns the VM. The stun is longer for an eager zeroed thick disk [E10]. The documentation calls that stun significant [E11].
- No vendor document that Claude found gives a duration or a limit for this stun.
- In a user forum, administrators of ESXi 6.0 reported a VM that hung for 5 to 30 seconds when an eager zeroed thick disk grew by 30 GB, and for minutes at 100 GB [E12]. A later patch of 6.0 changed that behaviour, so the numbers are no guide for 9.1.
- `vmware.log` of the VM records a stun as `Checkpoint_Unstun: vm stopped for <number> us`, in microseconds. The articles show the line for snapshots [E13] and for a hot add of CPU or memory [E14]. No source shows it for a disk extension.
- The stun is a part of the task, so it is not longer than the task. When the log has no line, the duration of the task is the upper limit.

## Threshold of the disk extension stun
- The knowledge base investigates a vMotion stun above 1 second, and expects one under 200 ms ([`vsphere/object-types/vm/vmotion`](../../ai-knowledge/vsphere/object-types/vm/vmotion.md)).
- The catalog row for the disk extension takes the same 1 second. Reason: in both cases no guest instruction runs, so the users see the same freeze.
- One article calls a stun under 1 second normal for a snapshot [E13]. It agrees with the value and is not about a disk extension.
- The value waits for the author's field experience: Q-E2-274 in [author-questions.md](../author-questions.md).

## Not used in the flows
- Broadcom KB 330027, on an older Intel EVC mode and an extra security mitigation: a search summary, not about all EVC modes. Someone with a Broadcom sign-in must open it first. https://knowledge.broadcom.com/external/article/330027

## Evidence
- E1: Read. vSphere 9.1 documentation (PDF built 2026-11-02), p. 649 to 650. https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html (PDF: `project/sources/vmware-vsphere-9-1.pdf`)
- E2: Read. vSphere 9.1 documentation, p. 654 to 655. Same PDF as E1.
- E3: Read. vSphere 9.1 documentation, p. 652. Same PDF as E1.
- E4: Read. vSphere 9.1 documentation, p. 656 to 657. https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1/vcenter-and-host-management/migrating-virtual-machines/cpu-compatibility-and-evc/determine-evc-modes-for-virtual-machines.html
- E5: Read. VMware, Impact of Enhanced vMotion Compatibility on Application Performance (white paper, ESXi 5.1). https://vmware.com/docs/vmware-vsphere-evc-performance-white-paper (section Conclusion: "about a three times gain")
- E6: Read. vSphere 9.1 documentation, p. 1996. Same PDF as E1.
- E7: Read. Performance Best Practices for VMware vSphere 9.1 (revision 20260624), p. 84 to 85. PDF: `project/sources/vsphere-esxi-vcenter-server-91-performance-best-practices.pdf`
- E8: Read. vSphere 9.1 documentation, p. 2008. Same PDF as E1.
- E9: Read. vSphere 9.1 documentation, p. 2009. Same PDF as E1.
- E10: Read. vSphere 9.1 documentation, p. 969. The 7.0 page has the same sentence. https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/7-0/vsphere-virtual-machine-administration/configuring-virtual-machine-hardwarevm-admin/virtual-disk-configurationvm-admin/change-the-virtual-disk-configurationvm-admin.html
- E11: Read. vSphere 9.1 documentation, p. 1530. Same PDF as E1.
- E12: Read through a page summary. Broadcom Community, expansion of eager zeroed virtual disks in 6.0. https://community.broadcom.com/vmware-cloud-foundation/discussion/expansion-of-eager-zeroed-vdisks-in-60-vm-hangs-for-minutes-because-of-zeroed-blocks
- E13: Search summary. Broadcom KB 452032, normal and excessive snapshot stun times. https://knowledge.broadcom.com/external/article/452032
- E14: Search summary. Broadcom KB 432796, stun when CPU or memory is added to a running VM. https://knowledge.broadcom.com/external/article/432796
- E15: Read. vSphere API reference in the Python package pyVmomi 9.1.2.0, types `vim.host.Summary` and `vim.vm.RuntimeInfo`. https://pypi.org/project/pyvmomi/9.1.2.0/
- E16: Read. VCF vCommunity Adapter, metrics and properties. https://github.com/e1-rahabok/PCM-Adapter/blob/main/docs/reference/metrics-and-properties.md
