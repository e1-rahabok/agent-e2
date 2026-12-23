# Log files of vSphere

## Definition
- Each log file belongs to one component. The component that ran the operation writes the line, so the search starts at the file of that component.
- A vSphere object that is not a process (cluster, datastore, port group, resource pool, folder, distributed switch) has no log of its own. Its lines sit in the files of the components that act for it.
- The files below are those named by the closing log step of the slow flows of each object, and by the log step of the technology flows.

## Files
| File | Where | What it holds | Source |
|---|---|---|---|
| `vmkernel.log` | ESXi host, `/var/log/vmkernel.log` | VMkernel activity related to the VMs and the host | vSphere 9.0 documentation, ESX Log File Locations; Broadcom KB 306962 |
| `vmkwarning.log` | ESXi host, `/var/log/vmkwarning.log` | The warning lines of the VMkernel | vSphere 9.0 documentation, ESX Log File Locations |
| `hostd.log` | ESXi host, `/var/log/hostd.log` | The host agent that manages the host and its VMs: tasks and events of the host, requests from vCenter and the vSphere Client | vSphere 9.0 documentation, ESX Log File Locations; Broadcom KB 306962 |
| `vpxa.log` | ESXi host, `/var/log/vpxa.log` | The agent that talks to vCenter Server, on a managed host | vSphere 9.0 documentation, ESX Log File Locations |
| `vobd.log` | ESXi host, `/var/log/vobd.log` | VMkernel Observations (VOB): events the VMkernel raises, with an event ID such as `esx.problem.scratch.partition.full` | Broadcom KB 306962; Broadcom KB 415804; vSAN monitoring documentation, 6.7 |
| `fdm.log` | ESXi host, in `/var/log` (KB 318936 gives `/var/run/log`) | The vSphere HA agent (FDM): election of the master, heartbeats, isolation, restarts. On a cluster, read the master host first | Broadcom KB 324992; Broadcom KB 318936 |
| `vmware.log` | The VM's own directory on its datastore, with the `.vmx` file; older files `vmware-1.log`, `vmware-2.log` | Power events, failures, VMware Tools, time sync, virtual hardware changes, vMotion, clones. Not removed when the host restarts | vSphere 9.0 documentation, ESX Log File Locations; Broadcom KB 316550 |
| `vpxd.log` | vCenter Server Appliance, `/var/log/vmware/vpxd/vpxd.log` | The main vCenter Server log: client and web service connections, internal tasks and events, traffic with the vpxa agent of the hosts | Broadcom KB 312194 |

## Mechanism
- Search order by object: the host objects read `vmkernel.log`, `hostd.log` and `vobd.log` on the host; a VM adds its `vmware.log`; the objects of vCenter (cluster, resource pool, folder, distributed switch) read `vpxd.log`, and the cluster adds `fdm.log` of its hosts; a datastore or a port group reads the `vmkernel.log` of the hosts that use it.
- A path in `/var/log` and a path in `/var/run/log` both appear in vendor text for the same file. Read the path on the build in front of you.
- The vSphere 8.0 syslog format differs from 7.0 (Broadcom KB 421596). Search for the event ID or the object name, not for a fixed line layout.

## Misconceptions
- "A datastore, cluster or folder has a log" → none of them is a process. Its lines are in `vmkernel.log`, `vpxd.log` or `fdm.log` of the components that act for it.
- "`vmware.log` is on the ESXi host with the other logs" → it is in the directory of the VM on its datastore.
- "vCenter Server logs a VM's run" → `vpxd.log` records the operations vCenter issued; the VM's run is in `vmware.log` and `vmkernel.log`.

## Metadata
```yaml
id: vsphere/architecture/log-files
retriever_guide: how-it-works
scope: vsphere
technology:
- system
pillar:
- performance
product:
- vsphere
object:
- HostSystem
- VirtualMachine
- VCenterServer
internal_derive: []
related:
- vsphere/architecture/tasks-and-events
- vsphere/architecture/kernel-worlds
source:
  document: Knowledge base; vSphere 9.0 documentation, ESX Log File Locations (techdocs.broadcom.com); Broadcom KB articles 306962, 312194, 316550, 318936, 324992, 415804, 421596
  path: ESX Log File Locations (https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-0/vsphere-security/securing-esxi-hosts/managing-esxi-log-files/esxi-log-file-locations.html)
corrections: []
review_notes:
- 'To check: the description of vmkernel.log is the 9.0 page text, "activities related to virtual machines and ESXi". KB 306962 may list more (devices, drivers, VM start); it was not readable.'
- 'To check: the rows vobd.log, fdm.log and vpxd.log rest on Broadcom KB articles 306962, 318936, 324992 and 312194, read as search summaries on 2026-12-22. The articles need a Broadcom sign-in, so the pages were not read in full. They name no vSphere 9.1 revision. The vSphere 9.0 documentation page names none of the three files. Read the articles with a sign-in, and add the revision date.'
status: draft
```
