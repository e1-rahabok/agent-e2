# Guest OS Processor counters (Windows PerfMon)

## Layer
- Guest OS layer: Windows, running on the VM. The VM is a virtual motherboard; it cannot see inside the Guest OS.
- VMware Tools collects this counter inside the Guest OS and vCenter and VCF Operations store it on the VirtualMachine object. That is a data path, not ownership: the counter belongs to the Guest OS.
- Relevance for operations: Guest OS performance troubleshooting: kernel and driver work (Privileged, DPC, Interrupt Time) and power states. Not a VM capacity counter: Windows does not account the time its vCPU is frozen ([`vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu`](../../../vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu.md), section Windows vs Linux accounting of the freeze).

## Time-based
| Counter | Meaning |
|---|---|
| % Processor Time, % Idle Time | Add up to 100%. |
| % Priority Time | Part of Processor Time spent by elevated-priority threads. |
| % User Time, % Privileged Time | Add up to % Processor Time. A thread switches modes on system calls without a context switch. The split is of little use. |
| % DPC Time | Deferred procedure calls, part of Privileged Time; lower priority than interrupts. High: Windows busy with higher-priority work. Can occur at low CPU with driver or application issues; CPU 0 often higher. |
| % Interrupt Time | Interrupts (clock every 10 ms, network, input). High values hurt performance. |
| % C1, C2, C3 Time | Time in each power level (C0 highest power, C3 lowest). May not add up to Idle Time. |

## Driver work: the Microsoft limits
- While a deferred procedure call (DPC) runs on a processor, no thread runs on that processor. Other DPCs of that processor can wait too. One slow driver can therefore block an application while the average CPU of the VM is low.
- Guideline for driver writers: one DPC runs for at most 100 microseconds.
- % DPC Time: investigate when % Processor Time stays above 85% and % DPC Time stays above 15%. Short spikes are normal. Read each processor: one processor at 100% with more than 50% DPC Time is a case that an average hides.
- % Interrupt Time: above 30% is high, and above 50% is very high. Both can mean a hardware or driver problem.
- These limits are Microsoft's, for Windows in general. They are not written for a VM.

## Rate-based
| Counter | Meaning |
|---|---|
| C1, C2, C3 Transitions/sec | Frequency of entering each level. High on all three: inconsistent speed. |
| DPC Rate, Interrupts/sec | Inputs to the time counters. |
| System Calls/sec | User-to-kernel transitions (Ring 3 to Ring 0). High together with Privileged Time above 30%: too much OS work. Above 20,000 per core is high; usually below 2,000. Not collected by VMware Tools. |

## Misconceptions
- "Privileged Time high means a CPU shortage" → it means kernel or driver work.

## Metadata
```yaml
id: guest-os/cpu/metrics/processor-time
retriever_guide: metric-meaning
scope: guest-os
technology:
- cpu
pillar:
- performance
- capacity
product:
- windows
- vcf-operations
layer:
- guest-os
metric_class: consumption
internal_derive:
- guest-os/cpu/windows-cpu-scheduling
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- vsphere/architecture/vm-vs-guest-os
same_name: []
same_meaning: []
related:
- guest-os/cpu/windows-cpu-scheduling
source:
  document: Knowledge base; Microsoft Learn, Guidelines for Writing DPC Routines, and Troubleshoot issues using Performance Monitor (fetched 2026-12-24)
  path: 'MS Windows > CPU; DPC Time. Driver work: https://learn.microsoft.com/windows-hardware/drivers/kernel/guidelines-for-writing-dpc-routines, https://learn.microsoft.com/en-us/troubleshoot/windows-server/support-tools/troubleshoot-issues-performance-monitor'
corrections: []
review_notes: []
status: draft
```
