# Health check

## Definition
- A check of one object across every pillar: is it up, is it fast, is it safe (health at present time; safe is the question of risk), then capacity (health in the future time). The what: is the object healthy, at risk, or wasteful.
- Always on an object type: VM, ESXi host, cluster, datastore, vSAN cluster, VCF Operations itself. Never on a technology: CPU, memory, storage and network are parts of an object, read inside its health check (VM CPU contention is a step of the VM health check).
- The health check of an object never covers one pillar alone. Health is a property of the object; a pillar is one aspect of it. A capacity-only check misses a cluster that has room for 50 VMs and has lost HA; a performance-only check misses a host that runs fast on an unsupported version.
- Proactive: no complaint and no alert starts it. Two types: the check by the system, daily, not weekly; and the check by a human, a VMware System Admin, ideally twice a day (start of the working day, before leaving the office), who adds a weekly and a monthly cadence with a longer data range. A check also runs on request (before a change, after a migration, on an estate seen for the first time). Cadence: [`sp5-framework/concepts/proactive-operations`](proactive-operations.md).

## Parent and children
- The health of a parent includes the health of its children. A cluster is not healthy when its VMs wait, whatever the cluster totals say: Cluster Performance (%) and ESXi Performance (%) are built from the contention of their VMs, at the worst VM and the 90th percentile.
- The reverse holds too: a child inherits the problems of its parent. A host in all-paths-down to a datastore stalls the IO of every VM on that datastore.
- A realm boundary stops it. The Guest OS is a separate realm from the VM and the host: the hypervisor neither sees nor controls what runs inside Windows or Linux. A Guest OS that is slow from its own run queue, a thread lock or a memory leak in the application does not make the VM or the ESXi host unhealthy. Realms: [`vsphere/architecture/vm-vs-guest-os`](../../vsphere/architecture/vm-vs-guest-os.md).
- So the VM health check reads the virtual motherboard; the Guest OS gets its own check, as its own object.

## Superset of troubleshooting
- Troubleshooting starts from a known problem. A complaint, an alert or a failed health check step gives the object and the problem type (down or slow). The question is only why.
- A health check starts with no known problem. It must first find out whether there is one, on which pillar, on which object, and how bad. Only then does a failed step open its troubleshooting flow.
- So a health check contains troubleshooting: detection across every pillar, then troubleshooting for each step that fails.
- The availability, performance and security steps use the same order of checks as the reactive flows (down, slow, breached). Reactive enters one pillar directly; the health check walks the three present-health pillars and then reads capacity.
- Detection is the harder half. There is no symptom to anchor on, most metrics are fine, and the object count is large. KPIs and models (0-100%, colour coded) keep the check to about 5 minutes when nothing is wrong.
- Capacity, with the waste read inside it, is checked but never troubleshot: there is no incident to explain, only a plan to compare with.

## Performance: two flows for one object
- Troubleshooting (`<object>-slow`): a problem exists. The flow finds the one cause that explains it. A check that cannot explain the slowness does not belong there.
- Performance health check (`<object>-performance-health-check`): no problem is known. The flow reads the settings, the metrics, the tasks, the events and the logs that can cause a problem later. It is the performance check of the object's health check, and it does not replace the other four.
- It starts with the problem checks of troubleshooting, to rule out a problem. If one is not green, the slow flow of the object takes over the search for the cause. Then the preventive part runs: early signs, settings, then vCenter tasks, vCenter events, logs and known bugs.
- Order of its phases: the problem comes first, because an object that is slow now needs its cause and a list of settings delays it. The early signs come before the settings, because they show movement on this object and a setting shows only what is possible. The later phases run also when there is a problem, because the next problem does not wait for this one.
- One setting can stand in both flows with a different question. A CPU limit: did it cause this Ready (troubleshooting), or will it hurt when the load grows (health check)?
- VM: [`vsphere/object-types/vm/vm-performance-health-check`](../../vsphere/object-types/vm/vm-performance-health-check.md) and [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../vsphere/object-types/vm/troubleshooting/vm-slow.md).
- ESXi host: [`vsphere/object-types/esxi/esxi-performance-health-check`](../../vsphere/object-types/esxi/esxi-performance-health-check.md) and [`vsphere/object-types/esxi/esxi-slow`](../../vsphere/object-types/esxi/esxi-slow.md).
- vSphere cluster: [`vsphere/object-types/cluster/cluster-performance-health-check`](../../vsphere/object-types/cluster/cluster-performance-health-check.md) and [`vsphere/object-types/cluster/cluster-slow`](../../vsphere/object-types/cluster/cluster-slow.md).
- Resource pool: [`vsphere/object-types/resource-pool/resource-pool-performance-health-check`](../../vsphere/object-types/resource-pool/resource-pool-performance-health-check.md) and [`vsphere/object-types/resource-pool/resource-pool-slow`](../../vsphere/object-types/resource-pool/resource-pool-slow.md).
- Datastore: [`vsphere/object-types/datastore/datastore-performance-health-check`](../../vsphere/object-types/datastore/datastore-performance-health-check.md) and [`vsphere/object-types/datastore/datastore-slow`](../../vsphere/object-types/datastore/datastore-slow.md).
- Distributed port group: [`vsphere/object-types/distributed-port-group/port-group-performance-health-check`](../../vsphere/object-types/distributed-port-group/port-group-performance-health-check.md) and [`vsphere/object-types/distributed-port-group/port-group-slow`](../../vsphere/object-types/distributed-port-group/port-group-slow.md).
- Distributed switch: [`vsphere/object-types/distributed-switch/distributed-switch-performance-health-check`](../../vsphere/object-types/distributed-switch/distributed-switch-performance-health-check.md) and [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../../vsphere/object-types/distributed-switch/distributed-switch-slow.md).
- VM folder: [`vsphere/object-types/vm-folder/vm-folder-performance-health-check`](../../vsphere/object-types/vm-folder/vm-folder-performance-health-check.md) and [`vsphere/object-types/vm-folder/vm-folder-slow`](../../vsphere/object-types/vm-folder/vm-folder-slow.md).
- Windows: [`guest-os/system/ms-windows-performance-health-check`](../../guest-os/system/ms-windows-performance-health-check.md) and [`guest-os/system/troubleshooting/ms-windows-slow`](../../guest-os/system/troubleshooting/ms-windows-slow.md).
- Linux: [`guest-os/system/linux-os-performance-health-check`](../../guest-os/system/linux-os-performance-health-check.md) and [`guest-os/system/troubleshooting/linux-os-slow`](../../guest-os/system/troubleshooting/linux-os-slow.md).

## Order of checks
```mermaid
flowchart TD
  S0([Health check of one object]) --> A1
  subgraph PH["Health at present time"]
    A1["1. Is it up? Availability"] -->|up| P1["2. Is it fast? Performance"]
    P1 --> S1["3. Is it safe? Security and compliance"]
  end
  subgraph FH["Health in the future time: will it be enough?"]
    C1["4. Capacity"]
  end
  S1 --> C1
  C1 --> G1["5. Configuration"]
  A1 -->|down| X([Stop: report what failed])
  P1 -->|a step fails| T([Troubleshooting flow of that step])
  S1 -->|a step fails| T
  G1 --> D([Done])
```
- The chart is the full design. Release 1.0 checks performance and capacity on every object and availability on the cluster only (see Interpretation).
- Is it up? Availability first: a system that is down has no performance problem and cannot be attacked.
- Is it fast? Up does not mean fast. Contention belongs here, and only here.
- Is it safe? Running well does not mean safe. Safe is the question of security and compliance. Risk belongs to the present time although it concerns the future, because the check must anticipate and prevent; a check that only reacts is not management.
- Capacity sits under future health. It is not a fourth step after "safe". A healthy present does not mean a healthy future. Waste is read inside capacity.
- Capacity reads performance. If the object struggles to serve its current load, it cannot take more, so its practical capacity is 0. The contention itself is measured under Is it fast?; capacity does not measure it again.
- Capacity at 0% means writes fail and the object goes down. That failure is an availability failure and is found under Is it up?; it is not a reason to put capacity before the other steps.
- Within each pillar, the what before the why: establish the fact, then explain it.
- A health check always runs five checks, in this order: availability, performance, security and compliance, capacity, configuration. Cost, value and sustainability are not part of it: other teams run them separately.
- Configuration comes last. The first four checks already cover most configuration problems; the fifth holds the minor items left, for example the operating system setting of a VM that does not match its Guest OS. A failed check can also send you to the configuration of its object as the drill-down.

## Running the daily check
- Top down: clusters first, worst first; then the hosts of a failing cluster; then its VMs. A parent's verdict tells where to look next.
- Stop rule: an availability failure stops that object's check, because a down object has no performance or capacity to read. A performance failure opens its troubleshooting flow; the check then goes on to the other pillars. Capacity is read as health in the future time, once the object is up.
- Inside performance, the same order on every object: the KPI, the failing sub-metric, consumption, configuration.
- About 5 minutes when there is no problem.
- The VCF Operations dashboards for the daily check: after 1.0.

## Interpretation
- Two times, read separately: present health (availability, performance, security and compliance) and future health (capacity). Never one score (section Present health and Future health below).
- Each failed step names the KPI or model, its band, and the troubleshooting flow it opens.
- Release 1.0 checks performance and capacity on every object, and availability on the cluster only (cluster state and HA failover capacity). VM and ESXi availability, the availability flows and every security step (compliance included) are a future phase: state them as not checked.

## Health checks vs other flows
- Most questions in VCF operations are not health checks. Three kinds of question are answered by a flow, each with its own `retriever_guide`:
  - Health check (`<object>-health-check` files): is this object healthy? Starts from a schedule or a request, on one object type, every pillar. Its performance check is the `<object>-performance-health-check` file.
  - Troubleshooting (`troubleshooting/`): why is it down or slow? Starts from a known problem: a complaint, an alert, a failed health check step.
  - Decision tree (`decision-tree/`): can it, should it, how much? Starts from one operational question and ends in a choice to act, with its reason. Examples: can this cluster take more VMs ([`vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms`](../../vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms.md)), does this host have CPU headroom ([`vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom`](../../vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom.md)), should this VM be downsized ([`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md)).
- A health check may read the result of a decision tree as one of its steps: the cluster health check reads whether the cluster is closed. The decision tree is still not a health check.

## Object health checks
- VM: [`vsphere/object-types/vm/vm-health-check`](../../vsphere/object-types/vm/vm-health-check.md).
- ESXi host: [`vsphere/object-types/esxi/esxi-health-check`](../../vsphere/object-types/esxi/esxi-health-check.md).
- vSphere cluster: [`vsphere/object-types/cluster/cluster-health-check`](../../vsphere/object-types/cluster/cluster-health-check.md).

## Limits of one health score
- IT uses the word health everywhere and rarely defines it. Trying to cover everything makes the definition too broad.
- What counts as healthy depends on the object, the aspect and the scope. A score that covers everything drops when anything is imperfect, so it reads low while the environment runs well.
- The same holds outside IT. A person can be physically fit and still ill in another sense; a country can be a strong economy and weak in some of its provinces. A health statement needs its aspect and its scope.
- So there is no single health score. The definition of health (present health and future health, below) is separate from the action of checking it: the health check runs availability, performance, security and compliance, capacity and configuration on one object, and reads capacity as future health ([`sp5-framework/concepts/health-check`](health-check.md)).
- Health has two times, present and future, and maps to the pillars of operations. Present health is reality, the actual state: is it up (availability), is it fast (performance), is it safe (security and compliance). Future health is risk, the potential: will it be enough (capacity).
- Inventory is human context outside the five checks: it describes the environment and its movement over time, not its health. In the picture it sits under Supporting Information with Configuration.
![Health: what exactly is health, and why it is hard to define. Present health, in sequence with arrows between: Is it up? Availability. Is it fast? Performance. Is it safe? Security, Compliance. Future health: Will it be healthy? Capacity. A sequence arrow across the top reads The sequence of a Health Check. Each box has its description under it. Supporting Information: Configuration and Inventory](../../../images/present-future-health-diagram.drawio.svg)
- The drawing is an editable draw.io file: [`images/present-future-health-diagram.drawio.svg`](../../../images/present-future-health-diagram.drawio.svg). Four columns in order with arrows between them, the sequence of a Health Check across the top, a description under each box, then a Supporting Information panel with Configuration and Inventory. Position and grouping carry meaning, so no Mermaid chart is drawn for it.

## Present health
- Reality, the actual state. Three questions, asked in this order: is it up, is it fast, is it safe.
- Is it up? Availability management: workloads (VMs, Kubernetes) and infrastructure (VCF appliances, ESXi). Crashes and unscheduled downtime. The data comes mostly from logs, not metrics.
- Is it fast? Performance management: actual slowness (contention) and its main cause (very high consumption), as a trend over time. Read the KPI.
- An environment can be 100% available and still slow: availability and performance are measured separately.
- Is it safe? Security and compliance management. No problem has happened yet, but one becomes likely if nothing is done. An exposure is not a breach: an actual incident (unauthorized access, suspicious commands on ESXi consoles) has already happened.
- Compliance: verifiable configuration baselines against policy and regulation, read in the present.
- Risk belongs to the present time although it concerns the future: operations management must anticipate and prevent.
- Configuration (incorrect, outdated, complex or suboptimal settings, versions out of support) is the fifth check of a health check, and a failed earlier check can also send you to it. Fix the most urgent first.
- Example: a vSphere cluster without HA. While all hosts run, availability is 100% and performance is fine, but one host failure takes VMs down.

## Future health
- Risk, the potential. One question: will it be enough? Capacity management.
- Capacity: will supply meet the demand to come. Rightsizing, reclamation and capacity planning (what-if, commitments), read as a trend: how much capacity is left, and should workloads be rebalanced? Capacity reads performance: a system that struggles with its current load has a practical capacity of 0.
- Waste is read inside capacity: oversized VMs, idle VMs, unused instances, unmapped disk space and orphaned files are capacity that can be returned. Less waste also means less power.

## Inventory over time
- Not part of health, but read next to it. Watch how the counts change over time and whether that matches the plan.

## Order and content of the performance health check
- The phases run whatever phase 1 finds, because the next problem does not wait for this one.
- A list of settings first would delay the cause of an object that is slow now, so the problem comes first.
- The first phase of a technology flow reads only the readings that say if something is slow now. The slow flow finds where the cause is, so it opens also when the technology flow says that this object is not the cause.
- A sign shows movement on this object, and a setting shows only what is possible, so the signs come before the settings.
- A leading indicator is a reading that moves before anyone waits: no VM waits today, and the next peak can change that. vMotion counts, restarts by HA and a rising reading below its limit are such indicators.
- Almost all log lines are not useful. A line that is new, or that comes more often than before, is the report.
- What failed once can fail again under load, so a failure that is over is still a finding.
- The health check of a VM has no Guest OS step: the Guest OS is a separate realm with a check of its own.
- A green VM score leaves out CPU Other Wait and the receive drops, and one bad counter can hide in a green score.
- A VM or a host that is down has no performance problem, so availability comes first. A VM is sized when there is no problem, and consumption sizes the VM but does not show whether it suffers.
- Contention overrides utilization: a cluster that cannot serve its VMs has no capacity left, so capacity comes after performance.
- A folder health check reads what its VMs share. When a shared object gets slow, all those VMs get slow together, so the performance health check of that object comes first. A backup, a scan or a batch that starts on all VMs at once loads the shared objects together.
## Misconceptions
- "Run a capacity health check on this cluster" → there is no capacity health check. Name the operational question (can it take more VMs, how long until full) and answer it with its decision tree; say the other pillars were not checked.
- "A VM with a CPU limit is a slow VM" → a limit that the load does not reach slows nothing. The health check reports it as a risk; troubleshooting names it only when it explains the slowness.
- "Run a CPU health check" → a health check is on an object type, not a technology. Check the VM, host or cluster; CPU is a step inside it.
- "The application inside the VM is slow, so the ESXi host is unhealthy" → the Guest OS is a separate realm. Check host and VM contention; if both are green, the cause is inside the Guest OS.
- "Health check and troubleshooting are the same thing" → troubleshooting starts from a known problem and asks why; the health check first finds out whether there is a problem.
- "The VM is slow: run its health check" → a complaint is reactive. Start the troubleshooting flow ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../../vsphere/object-types/vm/troubleshooting/vm-slow.md)).
- "No alert fired, so the object is healthy" → alerts are guard rails for what humans miss; most risk and waste never raise one.
- "Performance is green, so the object is healthy" → availability, security and capacity are checked separately; up and fast today is not safe, and says nothing about capacity in the future.
- "One health score for the whole environment" → health needs an aspect and a scope; a broad score is low while everything runs well.
- "The health check order must match the health definition" → the definition sets present and future; the check is an action in its own order (availability, performance, safe, then capacity).
- "The health score is low, so something is broken" → a broad score drops on exposure and waste too. Read present health and future health separately.
- "Security findings mean we are under attack" → a finding of exposure is a question of safety. An actual incident is a problem that has happened.
- "Everything is up and fast, so the environment is healthy" → present health is fine; safety (no HA, outdated versions, exposure) and the capacity trend can still be a problem.
- "No HA, but nothing failed, so availability is fine" → availability today is 100%; the missing HA is an exposure, a question of safety.
- "Availability is 100%, so performance is fine" → up is not fast.
- "Availability is monitored from metrics" → crashes and unscheduled downtime show mostly in logs.

## Metadata
```yaml
id: sp5-framework/concepts/health-check
retriever_guide: how-it-works
scope: sp5-framework
technology:
- system
pillar:
- availability
- performance
- security
- capacity
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
- HostSystem
- ClusterComputeResource
internal_derive:
- sp5-framework/concepts/proactive-operations
- sp5-framework/concepts/monitoring-vs-troubleshooting
related:
- vsphere/object-types/cluster/cluster-health-check
- vsphere/object-types/vm/vm-health-check
- vsphere/object-types/vm/vm-performance-health-check
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/architecture/vm-vs-guest-os
- vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms
- vsphere/object-types/esxi/esxi-performance-health-check
- vsphere/object-types/cluster/cluster-performance-health-check
- vsphere/object-types/resource-pool/resource-pool-performance-health-check
- vsphere/object-types/datastore/datastore-performance-health-check
- vsphere/object-types/distributed-port-group/port-group-performance-health-check
- vsphere/object-types/distributed-switch/distributed-switch-performance-health-check
- vsphere/object-types/vm-folder/vm-folder-performance-health-check
- guest-os/system/ms-windows-performance-health-check
- guest-os/system/linux-os-performance-health-check
images:
  - path: ../../../images/present-future-health-diagram.drawio.svg
    product: [vsphere, vcf-operations]
    object: [ClusterComputeResource]
    topic: 'Present health and future health'
    image_type: diagram
source:
  document: Knowledge base
  path: 'Your Private Cloud > SP5 Framework > Health; Monitor | Troubleshoot; Proactive Operations'
corrections: []
review_notes:
- "Definition, Proactive: the two types are the author's answer of 2026-12-22. The author said the health check is not on-demand (2026-12-22). The on-request clause (before a change, after a migration, on an estate seen for the first time) is Claude's earlier reading, kept until the author rules whether it stays."
- "Definition, Proactive: that the weekly and monthly checks read a longer data range is Claude's reading, kept from the earlier text, pending the author."
status: draft
```
