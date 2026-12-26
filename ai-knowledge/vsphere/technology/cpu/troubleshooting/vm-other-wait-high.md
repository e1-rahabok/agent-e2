# VM CPU Other Wait is high

## Symptom
- The 20-second peak of VM CPU Other Wait is above the row flow-vm-cpu-other-wait in `catalog/thresholds-performance`.
- Entered from [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), step 1.2, which reads Other Wait beside Ready, Co-stop and Overlap.
- Other Wait is not in VM Performance (%), because an idle VM can show it with no real wait. So this flow first tells a blocked VM from an idle VM.

## Flow
```mermaid
flowchart TD
  S1[1. Run, Idle and Other Wait] -->|Run low| S2[2. ESXi build: known accounting issue]
  S1 -->|Run not low| S3[3. Several VMs affected?]
  S2 -->|affected build| TV[VM CPU slow]
  S2 -->|other build| S3
  S3 --> S4[4. Snapshots?]
  S4 --> E4[Actions, then a support request]
  E4 --> TV
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
```

## Checks, in order
1. Run, Idle and Other Wait (VirtualMachine).
   - Read VM CPU Run, VM CPU Idle and VM CPU Other Wait of the slow period as 5-minute averages. See [`vsphere/technology/cpu/metrics/virtual-motherboard/idle`](../metrics/virtual-motherboard/idle.md).
   - Reason: the 20-second peaks of different metrics can come from different moments, so their sum means nothing. See [`vcf-operations/features/peak-20-second-metrics`](../../../../vcf-operations/features/peak-20-second-metrics.md), section Limitations.
   - No source gives a number for a low Run. Read the sum: Run is low when Idle and Other Wait together fill nearly all of the time.
   - If Run is low, and Idle and Other Wait add up to about 100%, the VM can be idle or blocked. → step 2.
   - Reason: the states of a vCPU always add up to 100%, so a low Run alone does not prove that the VM is idle.
   - If Run is not low, the VM works and its vCPUs are blocked for the time of Other Wait. → step 3.
2. Known accounting issue (VirtualMachine, HostSystem).
   - Read the ESXi build of the host that ran the VM. Compare it with the affected builds: ESXi 7.0 Update 2 and later, before ESXi 8.0 Update 3j (Broadcom KB 338438, legacy 85393). See [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../metrics/virtual-motherboard/other-wait.md), section Known issue.
   - If the build is affected, ESXi counts idle time as Other Wait, and the value is no evidence of a wait. Return to step 1.2 of the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), and read Other Wait as clear there. An update to ESXi 8.0 Update 3j or later removes the wrong value.
   - If the build is not affected, the wait is real. → step 3.
   - If the host runs ESXi 9, no affected build is documented here. Do not clear the VM on this step. → step 3.
3. Breadth (VirtualMachine).
   - Read Other Wait of the other VMs on the same host and the same datastore.
   - If several VMs are affected, find what they share: the host, the datastore or the versions.
   - Go to → step 4.
4. Snapshots (VirtualMachine).
   - Look for snapshots on the VM, and for a snapshot that a backup left behind. See [`vsphere/technology/storage/concepts/snapshot-impact`](../../storage/concepts/snapshot-impact.md).
   - If the VM has a snapshot, it is the likely cause. Remove it, then read Other Wait again.
   - If Other Wait stays high, or the VM has no snapshot, do the actions in the section Interpretation.

When this flow ends, return to [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), step 1.2, which opened it.
- If Ready, Co-stop or Overlap is not green there, continue at its phase 2, whatever this flow found.
- If the three are green and step 2 of this flow found an affected build, Other Wait is clear too. There is no issue at the VM level, so continue with the Guest OS flow that step 1.2 of VM CPU slow names.
- If the three are green and the wait is real, continue at the last line of VM CPU slow, which returns to VM slow.

## Order rationale
- Run and Idle first: they separate a VM that works from a VM that is idle or blocked.
- The ESXi build second, and only for a low Run: the known issue is about idle VMs.
- Breadth before one VM: what affected VMs share points to the cause.
- Snapshots before the actions: they are a common cause, and a configuration that can be removed now.

## Interpretation
- Actions, for a real wait:
  - vMotion the VM.
  - Remove snapshots.
  - Update ESXi (including physical device drivers), virtual hardware and VMware Tools (virtual device drivers) to the latest build.
  - Still high: open a support request with Broadcom. Finding the root cause takes low-level debug data (stats vmx, schedtraces, vprobes).

## Misconceptions
- "Other Wait means storage latency" → no correlation found with disk latency or outstanding IO.
- "Other Wait is high, so the VM waits" → on an affected ESXi build, an idle VM shows it by accounting.
- "Run is low, so Other Wait is only accounting" → a blocked VM has a low Run too. Compare the ESXi build.

## Metadata
```yaml
id: vsphere/technology/cpu/troubleshooting/vm-other-wait-high
retriever_guide: troubleshooting
scope: vsphere
technology:
- cpu
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
internal_derive:
- vsphere/technology/cpu/metrics/virtual-motherboard/other-wait
- vsphere/technology/cpu/metrics/virtual-motherboard/idle
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vcf-operations/features/peak-20-second-metrics
related:
- vsphere/technology/cpu/metrics/virtual-motherboard/wait
- sp5-framework/performance/performance-management
source:
  document: Knowledge base; Broadcom KB 338438
  path: CPU > VM > Wait Metrics > Other Wait; KB 338438 (legacy 85393), Symptoms, Cause, Resolution
corrections: []
review_notes:
- 'To check: ESXi 9 in Broadcom KB 338438 (https://knowledge.broadcom.com/external/article/338438) and in KB 435899, a similar rise of %VMWAIT on ESXi 8.0 (https://knowledge.broadcom.com/external/article/435899). Both were read only as a search summary, which names no fixed build and no ESXi 9 build.'
- 'To check: the title. A symptom sub-flow of VM CPU slow (Other Wait). Not renamed on 2026-12-22: VM CPU slow is taken by the flow it hands off from.'
status: draft
```
