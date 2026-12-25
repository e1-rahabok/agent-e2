# KPI design

## KPI definition
- KPI is strictly about performance: "performance" has a specific meaning in enterprise IT infrastructure.
- While capacity and availability can impact performance, they should not be mixed up. One name per pillar keeps monitoring unambiguous.
- A KPI is one metric that quantifies the true performance of an object.
- A KPI is a baseline, the standard expectation maintained with effort, not a target still to reach. Provider and consumer each have their own KPI. The ideal, an ESXi host at 100% while no VM sees contention, is not realistic.
- The KPIs per object (business application, Guest OS, VM, ESXi, cluster): [`sp5-framework/performance/performance-management`](README.md), section KPIs. Each KPI file lists its sub-metrics, its limits and what it leaves out.

## Reason for a KPI
- 5,000 VMs every 5 minutes over 24 hours is too many trend charts. One score per object makes monitoring at scale possible.

## One KPI per realm
- The VM and the Guest OS are separate realms ([`sp5-framework/concepts/realms-and-layers`](../concepts/realms-and-layers.md)): the VM is a virtual motherboard, and the hypervisor cannot see into the Guest OS that runs on it. So VM Performance (%) and Guest OS Performance (%) are two KPIs, not one.
- Pros: the direction of troubleshooting is clear; each score is higher (a single number dilutes less).
- Cons: twice the metrics; application teams see both as infrastructure and ask for one number.
- For the application team the two are one entity: report the VM Guest OS KPI (VM GOS KPI), the average of VM Performance (%) and Guest OS Performance (%). The tier score of a business application averages it over the VMs of the tier ([`sp5-framework/performance/business-application-kpi`](business-application-kpi.md)).
![Guest OS and VM metrics used in the KPIs](images/guest-os-and-vm-performance-kpi-metrics.png)

## Metric qualification
- A metric qualifies only if its values map to the 4 ranges (green, yellow, orange, red) for every object of the type. Otherwise it distorts the KPI.
- So most utilization metrics (disk IOPS, network throughput) are excluded: no universal mapping fits all objects.
- A consumer KPI reads only the consumer's own metrics. Provider metrics (ESXi, resource pool, datastore, cluster) are averages of their consumers: less visibility, and derivable from the consumer metrics. You troubleshoot VMs, not infrastructure.
- A provider KPI reads the contention of its consumers (section Depth and breadth), plus what only the provider sees, such as the host physical network.
- A metric whose threshold cannot be defended is left out ([`sp5-framework/concepts/modelling`](../concepts/modelling.md), section Setting thresholds).

## Depth and breadth
- A provider KPI (ESXi host, cluster) reads the contention of its consumers with two questions:
  - how deep? The worst VM: a problem that hits one VM hard;
  - how broad? The 90th percentile across the VMs: a problem that many VMs have.
- Aggregate directly from the VMs, not from hosts first: a two-level aggregation misrepresents the VM population.
- Breadth uses the 90th percentile: the average reacts too late; the 95th percentile suffers from host imbalance.
- The worst-VM rows have higher limits than the 90th-percentile rows: one VM with a limit in a large cluster is an outlier, not a cluster problem.
- Not the average of the VM KPIs: a cluster serves VMs, so guest contention matters little to it, and the host physical network matters to it but not to a VM.
- VM stats are 20-second peaks, not 5-minute averages, to catch short bursts: that makes the KPI a leading indicator.
- The line between a few VMs and a cluster-wide problem is 10% of the VMs, not a count: the breadth row reads the VM at position 90% of the count, rounded up, so it moves only when more than 10% wait. Of 100 VMs, 10 can be bad before it moves; of 20, 2 (a third is 15%); of 9 or fewer, none: the row is the worst VM.

## Reading a KPI over time
- Two numbers each KPI has:
  - actual: volatile, per object (the VM's score);
  - baseline: steady, for many objects. One set of levels and one baseline for every object of a type: the KPI is never per class of service.
  - Daily KPI actual: the 1st percentile of the day's 288 scores (higher is better, so the worst end is the low end): the score that 99% of the intervals reach or exceed; the worst 2 intervals (10 minutes) are ignored. The 5th percentile (70 minutes ignored) is too lenient for large organisations. A percentile is named by its rank counted from the lowest value, so the name follows the direction of the metric: the same 1% cut is the 99th percentile of a metric where higher is worse. For capacity, the summary over time is part of each model.
- The class of service shows in the result, not in the baseline. Gold has less contention by design (less overcommit, more reservation and shares), so a Gold VM tends to score higher than a Silver VM. To check the promise, group the VMs per class and compare each group's KPI: Gold should score above Silver, Silver above Bronze ([`sp5-framework/performance/kpi-vs-sla`](kpi-vs-sla.md), section Two steps of maturity). The promise is relative, contention 1x, 2x, 3x ([`sp5-framework/capacity/class-of-service-planning`](../capacity/class-of-service-planning.md)), not a minimum KPI per class.
- A trend moves a little at every point, even on a quiet object: a provider KPI's depth and breadth rows follow whichever VM is on top, and a chart point holds the lowest score inside it. Small steps on a flat line are its normal movement, not events.
- A drop is a move of at least the KPI's change level (`catalog/thresholds-performance`, section `change`) from the median of the window: 5 points for a cluster or ESXi host KPI, 8 points for a VM or Guest OS KPI. Points of the score, not percent: a fall from 90% to 85% is 5 points, a relative fall of 5.6%. Smaller: the line is steady; say so first, before any cause. Explaining the lowest point of a steady line sends the engineer after a cause that does not exist. A steady line is not a healthy line: a line that stays low is a lasting problem, read as in section Is a value a problem.
- A VM's score moves more than a provider's, so its change level is larger. A VM KPI has no breadth row: its sub-metrics are the VM's own 20-second peaks, so one burst on one resource moves the whole score. A provider KPI holds a breadth row (the 90th percentile of its VMs) beside each depth row (the worst VM), and its worst-VM rows have wider limits; one VM's burst moves only the depth row, and only as far as its wider limits allow. The provider score does not ignore the outlier: it weighs it against the population.
- After a real drop: the sub-metric that moved at that time names the resource; then its flow.
- Cadence: daily, in a technical meeting; a month is far too late ([`sp5-framework/performance/kpi-vs-sla`](kpi-vs-sla.md)).

## Is a value a problem
- A colour is the label the limits give a value. "A problem because it is orange" restates the limit, since the limits set the colour from the value: it explains nothing. A KPI colour says even less than a sub-metric colour: a weighted average reads orange for one red among greens and for many yellows, two different problems ([`sp5-framework/concepts/modelling`](../concepts/modelling.md), section Three ways to combine the colours).
- Read a KPI value in this order:
  1. What the figure is. Beside a chart, the screen gives the value 95% of the window was better than: the 5th percentile on a score where higher is better, the 95th where higher is worse. Either way it lies near the worst end, with the worst 5% beyond it (72 minutes of a day).
  2. Against what the object does normally: the median of the window, and 75%, where green ends: a KPI of 75% or more is the baseline held ([`sp5-framework/concepts/modelling`](../concepts/modelling.md), section Scale 0-100%).
  3. What the VMs waited for: each sub-metric out of green, in its own unit, with what it costs a VM. Peak vCPU Ready 14.7% on the worst VM: its most delayed vCPU stood ready but unscheduled for about 3 of 20 seconds. Bad packets 0.43% on a host: about 4 in 1,000 packets dropped or errored; TCP resends them, and every VM on that host sees the delay.
  4. How broad: the depth row (worst VM) against the breadth row (90th percentile), section Depth and breadth. Depth out of green with breadth green: not cluster-wide, fewer than 10% of the VMs. Breadth out of green: at least 10% of the VMs waited that much or more. A row read on the highest host (bad packets): one host.
  5. How long: the time past each band limit and the longest unbroken stretch. Ten minutes at the worst point and a whole morning below green call for different action.
- Then the verdict, then the next step: the resource of the sub-metric that cost the most points, then its flow. The colour may follow a value as its label, never as its reason.
- The score proves that VMs waited. Whether an application suffered is read in its Guest OS and in the application (section One KPI per realm).

## Scoring
- Each metric maps to a score: green 100-75, yellow 75-50, orange 50-25, red 25-0.
- A score exactly on a limit is in the worse band: 75 is yellow, 50 is orange, 25 is red. For Cluster Risk and Cluster Consumption, where higher is worse, the same rule gives 25 yellow, 50 orange and 75 red.
- Five limits per metric: the values where the score is 100, 75, 50, 25 and 0. Inside a range the score falls in a straight line. Past the 0 limit it stays 0; before the best limit it stays 100. In the catalog each cell holds them as [best, green, yellow, orange, zero-at], the adapter's terms: a limit is where a colour band ends. Red is a range, not open ended: without the zero-at limit no score can be computed.
- Direction: lower is better for most metrics (CPU Ready), so the limits go up. Higher is better for a few (Guest OS free memory), so the limits go down. One calculation handles both.
- The best limit is not always 0. For ESXi CPU Imbalance it is 1, one running thread per running core, so every value up to 1 scores 100.
- Combine as a weighted average where a worse score weighs more:

```text
KPI = sum(score × weight) / sum(weight)
weight = 2 ^ ((100 - score) / 25)
```

- The weight is 1 at score 100, 2 at 75, 4 at 50, 8 at 25 and 16 at 0, and changes smoothly in between, so the KPI does not jump when a value crosses a range limit.
- Reason: with a plain average one red metric among nine healthy ones is hidden. Nine at 100 and one at 18.75: plain average about 91.9; weighted (9 × 100 + 18.75 × 9.51) / (9 + 9.51) ≈ 58.3.
- Why a weighted average and not the worst colour or a sum: [`sp5-framework/concepts/modelling`](../concepts/modelling.md), section Three ways to combine the colours.
- Values are rounded to two decimals before scoring, so the KPI matches the numbers the user sees. Noise below 0.005 counts as 0.
- Green given as a single value (for example 0%): only that value scores 100; any other value starts in yellow at 75.
- Excluded green: a metric whose green range says nothing about health (rare dropped packets, low utilization) is left out of the KPI while green, so it does not add a free 100. Once it leaves green it counts. The test reads the value against the green limit, not the weight. If every metric with data is excluded, the KPI is 100.
- Missing data: a metric with no data is left out, never counted as 0, because 0 usually means perfect. With no data at all, the KPI is not published.
- Limitation: because the weight grows as the score falls, a metric that gets worse can move the KPI the wrong way when other metrics are already worse. Example and effect: [`vsphere/object-types/cluster/models/cluster-risk`](../../vsphere/object-types/cluster/models/cluster-risk.md), section Sub-metric weight in Cluster Risk.
- The same scoring serves the capacity models (Cluster Consumption, Cluster Risk), which publish 100 minus the weighted average.
- Why four equal ranges, thresholds and validation: [`sp5-framework/concepts/modelling`](../concepts/modelling.md).

## Misconceptions
- "Add IOPS to the KPI" → no universal range; it masks real problems.
- "Put the datastore or ESXi metric in the VM KPI" → a provider metric is an average of VMs; the consumer KPI reads the consumer's own metrics.
- "The KPI target is higher for Gold" → the KPI has no class of service. Gold scores higher because it has less contention by design; compare the class groups.
- "Gold VMs must keep VM Performance above 99.5%" → no minimum KPI per class; the class promise is relative contention (1x, 2x, 3x), read by comparing class groups.
- "A KPI of 75% is a failure" → one 5-minute score of 75% on a development VM is acceptable; the KPI is not a contract with a penalty.
- "KPI means any key indicator, availability included" → KPI is performance only: the P is performance. Availability has KAI (key availability indicator); security, compliance included, has KSI (key security indicator). In daily speech users say availability KPI, business KPI or marketing KPI for any key indicator: translate by the pillar it measures.
- "Cluster Performance is the average of its VM KPIs" → a provider KPI reads depth (worst VM) and breadth (90th percentile) of VM contention, plus the host network.
- "It is orange, so it is a problem" → the limits set the colour from the value, so the colour restates the value. Say what the VMs waited for, how many and for how long (section Is a value a problem).
- "Average the daily KPI" → read the 1st percentile of the day's 288 scores (the score 99% of the intervals reach or exceed); an average hides the bad intervals.

## Metadata
```yaml
id: sp5-framework/performance/performance-kpi-design
retriever_guide: how-it-works
scope: sp5-framework
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- vcf-operations
object:
- VirtualMachine
- HostSystem
- ClusterComputeResource
internal_derive:
- sp5-framework/observability/thresholds
related:
- sp5-framework/performance/performance-management
- sp5-framework/performance/kpi-vs-sla
- sp5-framework/concepts/modelling
- sp5-framework/concepts/realms-and-layers
- vsphere/object-types/vm/vm-performance
- guest-os/system/guest-os-performance
- vsphere/object-types/esxi/esxi-performance
- vsphere/object-types/cluster/cluster-performance
- vcf-operations/features/peak-20-second-metrics
images:
  - path: images/guest-os-and-vm-performance-kpi-metrics.png
    product: [vcf-operations]
    object: [VirtualMachine]
    metric: ['VM Performance', 'Guest OS Performance']
    image_type: table
source:
  document: Knowledge base
  path: 'Consumer Objects > Performance: VM & Guest OS > Approach; Implementation'
corrections: []
review_notes: []
status: draft
```
