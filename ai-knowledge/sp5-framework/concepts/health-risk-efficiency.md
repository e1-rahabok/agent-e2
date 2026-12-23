# Health, risk and efficiency

## Limits of one health score
- IT uses the word health everywhere and rarely defines it. Trying to cover everything makes the definition too broad.
- What counts as healthy depends on the object, the aspect and the scope. A score that covers everything drops when anything is imperfect, so it reads low while the environment runs well.
- The same holds outside IT. A person can be physically fit and still ill in another sense; a country can be a strong economy and weak in some of its provinces. A health statement needs its aspect and its scope.
- So there is no single health score. The definition of health (present health, risk, efficiency, below) is separate from the action of checking it: the health check runs availability, performance and security on one object and reads capacity as future health, with configuration as the drill-down ([`sp5-framework/concepts/health-check`](health-check.md)).
- Health maps to the pillars of operations and splits into three metrics: health, risk and efficiency. Health and risk are read at present time, efficiency in the future time.
- Inventory is left out: it describes the environment, not its health.
![Environment: inventory. Health: performance, availability, security. Risk: capacity, configuration, compliance. Efficiency: cost, sustainability](images/health-risk-efficiency-pillar-grouping-diagram.png)
- The author's drawing of 2026-12-23 sets two times. Health at present time holds Health (availability, performance) and Risk (security, compliance). Health in the future time holds Efficiency (capacity, value). The image above is older and differs: it puts capacity under risk.

## Health at present time
- Two groups, asked in this order: Health, then Risk. The three questions of the health check: is it up, is it fast, is it safe.
- Health: problems that happened or are still going on.
  - Availability (is it up?): workloads (VMs, Kubernetes) and infrastructure (VCF appliances, ESXi). Crashes and unscheduled downtime. The data comes mostly from logs, not metrics.
  - Performance (is it fast?): actual slowness (contention) and its main cause (very high consumption), as a trend over time. Read the KPI.
- An environment can be 100% available and still slow: availability and performance are measured separately.

## Risk
- Risk is the third question, is it safe: security and compliance.
- Risk belongs to the present time although it concerns the future, because operations management must anticipate and prevent. With reaction only, there is no management. Risk is called out as its own group to show the clear and present danger.
- No problem has happened yet, but one becomes likely if nothing is done. A security exposure is not a breach: an actual incident (unauthorized access, suspicious commands on ESXi consoles) is a problem of present health.
- Compliance: verifiable configuration baselines against policy and regulation, read in the present.
- Configuration (incorrect, outdated, complex or suboptimal settings, versions out of support) is read inside each pillar and feeds risk. Fix the most urgent first.
- Example: a vSphere cluster without HA. While all hosts run, availability is 100% and performance is fine, but one host failure takes VMs down.

## Health in the future time
- Efficiency, the group of the future time: capacity and value.
- Capacity: will supply meet the demand to come. Rightsizing, reclamation and capacity planning (what-if, commitments), read as a trend: how much capacity is left, and should workloads be rebalanced? Capacity reads performance: a system that struggles with its current load has a practical capacity of 0.
- Value: cost and price of the service.

## Efficiency
- No problem and no risk; the same service could cost less. Efficiency covers cost, complexity, capacity footprint and application performance.
- Efficiency is about running the current design well. A wrong architecture can still be run efficiently; fixing it is a design question.
- Ways to raise it, by object:
  - hardware refresh: more performance and capacity at the same price;
  - removing waste: oversized VMs, idle VMs, unused instances, unmapped disk space, orphaned files;
  - cost: compare with other cloud providers; IaaS is a commodity.
- Sustainability (green operations) belongs here: less waste means less power.

## Inventory over time
- Not part of health, but read next to it. Watch how the counts change over time and whether that matches the plan.

## Misconceptions
- "One health score for the whole environment" → health needs an aspect and a scope; a broad score is low while everything runs well.
- "The health check order must match the health grouping" → the grouping defines health; the check is an action in its own order (availability, performance, safe, then capacity).
- "The health score is low, so something is broken" → a broad score drops on risk and inefficiency too. Read health, risk and efficiency separately.
- "Security findings mean we are under attack" → a finding of exposure is risk. An actual incident is a problem of health.
- "Everything is up and fast, so the environment is healthy" → health is fine; risk (no HA, outdated versions, exposure) and the capacity trend can still be high.
- "No HA, but nothing failed, so availability is fine" → availability today is 100%; the missing HA is a risk.
- "Availability is 100%, so performance is fine" → up is not fast.
- "Availability is monitored from metrics" → crashes and unscheduled downtime show mostly in logs.
- "Efficiency work can wait until there is a problem" → efficiency is the work done when there is no problem and no risk.

## Metadata
```yaml
id: sp5-framework/concepts/health-risk-efficiency
retriever_guide: how-it-works
scope: sp5-framework
technology:
- system
pillar:
- availability
- performance
- security
- capacity
- value
product:
- vsphere
- vcf-operations
- kubernetes
object:
- ClusterComputeResource
- VirtualMachine
- HostSystem
internal_derive:
- sp5-framework/concepts/overview
related:
- sp5-framework/concepts/health-check
- sp5-framework/outputs/alerts-and-insights
- sp5-framework/concepts/monitoring-vs-troubleshooting
- sp5-framework/concepts/proactive-operations
- sp5-framework/capacity/rightsizing
images:
  - path: images/health-risk-efficiency-pillar-grouping-diagram.png
    product: [vsphere, vcf-operations]
    object: [ClusterComputeResource]
    topic: 'Pillars grouped as environment, health, risk and efficiency'
    image_type: diagram
source:
  document: Knowledge base
  path: 'Your Private Cloud > SP5 Framework > Health'
corrections: []
review_notes:
- "Image health-risk-efficiency-pillar-grouping-diagram: shows the older grouping (capacity under risk, security under health). Redraw it from the author's drawing of 2026-12-23: Health (availability, performance), Risk (security, compliance), Efficiency (capacity, value)."
- "Configuration: the drawing of 2026-12-23 does not place it. It is read inside each pillar and feeds risk; confirm with the author."
status: draft
```
