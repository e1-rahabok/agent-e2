# Present health and future health

## Limits of one health score
- IT uses the word health everywhere and rarely defines it. Trying to cover everything makes the definition too broad.
- What counts as healthy depends on the object, the aspect and the scope. A score that covers everything drops when anything is imperfect, so it reads low while the environment runs well.
- The same holds outside IT. A person can be physically fit and still ill in another sense; a country can be a strong economy and weak in some of its provinces. A health statement needs its aspect and its scope.
- So there is no single health score. The definition of health (present health and future health, below) is separate from the action of checking it: the health check runs availability, performance and security on one object and reads capacity as future health, with configuration as the drill-down ([`sp5-framework/concepts/health-check`](health-check.md)).
- Health has two times, present and future, and maps to the pillars of operations. Present health is reality, the actual state: is it up (availability), is it fast (performance), is it safe (security and compliance). Future health is risk, the potential: will it be enough (capacity).
- Inventory is left out: it describes the environment, not its health.
![Present Health (now): reality, actual. 1 Is it up? Availability Management. 2 Is it fast? Performance Management. 3 Is it safe? Security and Compliance Management. Future Health (future): risk, potential. Will it be enough? Capacity Management. An arrow runs from now to future](images/present-future-health-diagram.png)
- The author's drawing sets two times, now and future.

## Present health
- Reality, the actual state. Three questions, asked in this order: is it up, is it fast, is it safe.
- Is it up? Availability management: workloads (VMs, Kubernetes) and infrastructure (VCF appliances, ESXi). Crashes and unscheduled downtime. The data comes mostly from logs, not metrics.
- Is it fast? Performance management: actual slowness (contention) and its main cause (very high consumption), as a trend over time. Read the KPI.
- An environment can be 100% available and still slow: availability and performance are measured separately.
- Is it safe? Security and compliance management. No problem has happened yet, but one becomes likely if nothing is done. An exposure is not a breach: an actual incident (unauthorized access, suspicious commands on ESXi consoles) has already happened.
- Compliance: verifiable configuration baselines against policy and regulation, read in the present.
- Risk belongs to the present time although it concerns the future: operations management must anticipate and prevent.
- Configuration (incorrect, outdated, complex or suboptimal settings, versions out of support) is read inside each pillar and feeds safety. Fix the most urgent first.
- Example: a vSphere cluster without HA. While all hosts run, availability is 100% and performance is fine, but one host failure takes VMs down.

## Future health
- Risk, the potential. One question: will it be enough? Capacity management.
- Capacity: will supply meet the demand to come. Rightsizing, reclamation and capacity planning (what-if, commitments), read as a trend: how much capacity is left, and should workloads be rebalanced? Capacity reads performance: a system that struggles with its current load has a practical capacity of 0.

## Efficiency
- Efficiency is the work done when there is no problem and no risk: the same service could cost less. It covers cost, complexity, capacity footprint and application performance.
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
- "The health check order must match the health definition" → the definition sets present and future; the check is an action in its own order (availability, performance, safe, then capacity).
- "The health score is low, so something is broken" → a broad score drops on exposure and inefficiency too. Read present health and future health separately.
- "Security findings mean we are under attack" → a finding of exposure is a question of safety. An actual incident is a problem that has happened.
- "Everything is up and fast, so the environment is healthy" → present health is fine; safety (no HA, outdated versions, exposure) and the capacity trend can still be a problem.
- "No HA, but nothing failed, so availability is fine" → availability today is 100%; the missing HA is an exposure, a question of safety.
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
  - path: images/present-future-health-diagram.png
    product: [vsphere, vcf-operations]
    object: [ClusterComputeResource]
    topic: 'Present health and future health, as the author drew them'
    image_type: diagram
source:
  document: Knowledge base
  path: 'Your Private Cloud > SP5 Framework > Health'
corrections: []
review_notes:
- "Configuration: the drawing does not place it. It is read inside each pillar and feeds safety; confirm with the author."
- "Efficiency section: the drawing has no efficiency group; the section is kept as a concept. Confirm whether cost stays in it."
status: draft
```
