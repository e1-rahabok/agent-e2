# Host power management (ESX)

## Purpose
- Reduces the power consumption of powered-on ESX hosts.
- Different from Distributed Power Management (DPM). DPM powers off hosts that are not in use (Performance Best Practices for vSphere 9.1, p. 80; [`vsphere/object-types/cluster/concepts/dpm`](../../../object-types/cluster/concepts/dpm.md)).
- Host power management and DPM can be used together for best power saving.

## Policies
| Policy | Behaviour | Performance effect |
|---|---|---|
| High Performance | No power saving features | Maximum performance when all or most cores are fully loaded. Less optimal when many cores are unused or lightly used. The effect is more pronounced on recent CPUs. |
| Balanced (default) | Reduces power and keeps usage flexibility | Typically little or no performance reduction. When some CPUs are idle part of the time, active CPUs can enter faster Turbo Boost states than High Performance allows, which can increase performance. |
| Low Power | Reduces power aggressively | Risk of reduced performance |
| Custom | Starts as Balanced. Individual parameters can be changed. | Depends on the parameters chosen. |

- Custom parameters: vSphere 9.1 documentation, vSphere Resource Management > Configure Custom Policy Parameters for the ESX Host Power Management (p. 1832).
- With Intel HWP enabled, the policies give hints to the hardware for the same energy and performance trade-offs (vSphere 9.1 documentation, Host Power Management Policies in ESX, p. 1831).

## Latency-sensitive workloads
- The Balanced policy can slightly reduce performance of latency-sensitive workloads.
- In those cases, High Performance gives the full hardware performance.

## Verify technology availability (9.1 p. 32)
1. In the vSphere Client, select the host.
2. Select the Configure tab.
3. Under Hardware, select Overview. Scroll to the bottom.
4. Look for Power Management. The Technology field lists the available technologies.
- ACPI C-states: ESX manages deeper C-states (C2 or below). If not listed, ESX does not use deeper C-states.
- ACPI P-states: ESX uses software-based P-state management to control active frequencies.
- ACPI CPPC: ESX uses Intel hardware-based P-state management (HWP), configured per the power policy.
- Neither ACPI P-states nor ACPI CPPC listed: the firmware has not given P-state control to ESX. The BIOS then controls P-states.
- For the best power savings: one P-state technology (ACPI P-states or ACPI CPPC) plus ACPI C-states.
- Missing technologies do not cause problems. The system can use more power than necessary.

## Intel Hardware P-States (HWP)
- ESX 9.0 and later support HWP on fourth-generation and later Intel Xeon Scalable processors, starting with Sapphire Rapids. This is also called ACPI CPPC.
- Before ESX 9.0, ESX managed P-states directly. ESX 9.0 and later still manage P-states directly on Intel Xeon processors before fourth generation, and on AMD processors.
- ESX attempts to enable HWP at boot. ESX gives hints to the processor based on the power policy. The CPU microcode tracks load and sets frequencies at core and package level.
- Conditions: HWP must not be disabled in the BIOS, and the BIOS must allow frequency control by the OS. When these are met, ESX 9.0 and later enable HWP by default.

## BIOS power management settings (pp. 21-22)
- Set power management in the BIOS to "OS Controlled Mode", "OS Controlled EPB", or an equivalent setting (9.1 p. 22).
- Effect: ESX controls the CPU power-saving features. This applies even when those features are not used.
- C1E:
  - a hardware-managed state. ESX puts the CPU into C1. The CPU hardware can deepen the state to C1E on its own criteria.
  - Typically reduces power consumption with little or no performance impact.
  - Exception: a few multithreaded workloads highly sensitive to I/O latency (Performance Best Practices for vSphere 9.1 names financial platforms, and media and entertainment). C-states including C1E can reduce their performance. Deactivating them in the BIOS can improve performance.
- Deeper C-states (typically C3 and/or C6):
  - managed by software. They give further power savings.
  - For the best performance per watt, activate all C-states in the BIOS.
  - This leaves the choice of use to ESX host power management.
- Turbo Boost or Turbo Core activated: C1E and deep halt states (C3, C6) can sometimes increase performance of lightly threaded workloads, which leave hardware threads idle.
- Results vary between processor vendors and generations.

- Intel Granite Rapids C-state recommendations by workload: see [`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md).
- A profile that lowers the frequency or puts cores to sleep adds latency.
- A host with Low Power, or a policy that its peers do not have, runs its VMs slower with no Ready and no Co-stop, so the score stays green.
- A BIOS power profile that is not OS controlled means ESXi cannot manage the power, and the profile can hold the CPU at a low frequency.

## Power cap of the management controller
- The server's management controller can force the lowest clock, for example after a lost power supply (Broadcom KB 434870, 431738). No setting in ESXi shows it; read the controller's event log and power cap.

## Misconceptions
- "Deactivate C-states for better performance everywhere" → Performance Best Practices for vSphere 9.1 names only a few latency-sensitive multithreaded workloads that gain from it. Activating all C-states gives the best performance per watt.
- "Balanced always lowers performance" → typically it has little or no effect. On systems with idle CPUs it can raise performance through Turbo Boost.
- "Low Power is a safe default" → Low Power reduces power aggressively, at the risk of reduced performance.

## Metadata
```yaml
id: vsphere/technology/cpu/configuration/host-power-management
retriever_guide: what-to-set
scope: vsphere
technology:
- cpu
pillar:
- performance
- value
product:
- vsphere
object:
- HostSystem
internal_derive: []
related:
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/technology/cpu/concepts/numa
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/object-types/cluster/concepts/dpm
- vsphere/technology/cpu/concepts/power-states
- vsphere/technology/cpu/concepts/cpu-frequency
source:
  document: Performance Best Practices for VMware vSphere 9.1 (revision 20260624); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: ESX CPU Considerations > Host Power Management in ESX (pp. 31-32); Power Management BIOS Settings (pp. 22-23); Intel Hardware P-States (p. 12); VMware Distributed Power Management (DPM) (p. 80). vSphere 9.1, vSphere Resource Management > Host Power Management Policies in ESX, Table 304 CPU Power Management Policies (p. 1831), Configure Custom Policy Parameters (p. 1832)
corrections: []
review_notes:
- 'To check: Section ''Power cap of the management controller'': read only as a search summary of Broadcom KB 434870 (https://knowledge.broadcom.com/external/article/434870) and 431738 (https://knowledge.broadcom.com/external/article/431738).'
status: draft
```
