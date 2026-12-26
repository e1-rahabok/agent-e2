# Business application KPI

## Infrastructure team's role
- A Level 300 view: the business application is the application team's job, measured by transaction monitoring; the infrastructure team measures VMs, hosts and clusters. That leaves the most important question unanswered.
- The question the infrastructure team must answer is per application: is the infrastructure serving application X? A business owner complains about internet banking, not about a cluster.
- Troubleshooting eliminates layers ([`sp5-framework/concepts/realms-and-layers`](../concepts/realms-and-layers.md)). Each layer needs a KPI for the application, so the infrastructure layer needs the infrastructure slice of the application, not only a cluster KPI.
- Infrastructure metrics are horizontal: one KPI works for every application, with no agent and no per-software design. Transaction monitoring covers few applications and is built per application.
- vSphere objects do not map to applications. An application spans tiers, VMs, pods and clusters; a cluster serves many applications.
- Business leaders read IT by application: [`sp5-framework/outputs/it-leaders-dashboards`](../outputs/it-leaders-dashboards.md).

## Crown jewels
- Crown jewels: the critical business applications, strategic to the core business. They contribute directly to revenue, to reputation, or both. A small share of the VMs.
- Examples: an airline's ticketing and frequent flyer systems; a bank's internet banking and core banking; an online retailer's portal.
- Check them several times a day, at least twice. The application team watches its system all day; a morning check is too late ([`sp5-framework/concepts/proactive-operations`](../concepts/proactive-operations.md)).
- The question is whether the infrastructure causes the application's problem. Usually performance; sometimes availability or security.
- They always run in the Gold class of service ([`sp5-framework/concepts/class-of-service`](../concepts/class-of-service.md)).

## KPI structure
- Structure: application → tiers (web, application, database; or microservices, one pod set per function) → members (VMs, pods). In VCF Operations: [`vcf-operations/dashboards/business-applications`](../../vcf-operations/dashboards/business-applications.md).
- Member: its own KPI. For a VM it is the VM Guest OS KPI, the average of VM Performance (%) and Guest OS Performance (%), because the application runs in the Guest OS and the application team sees the VM and its Guest OS as one entity ([`sp5-framework/performance/performance-kpi-design`](performance-kpi-design.md), section One KPI per realm).
- Member without VMware Tools: the VM has no Guest OS Performance, so its VM Guest OS KPI is its VM Performance alone ([`vsphere/object-types/vm/vm-performance`](../../vsphere/object-types/vm/vm-performance.md)).
- Tier: the average of the KPIs of its members, so the average VM Guest OS KPI of its VMs. Members serve requests in parallel behind a load balancer, so one slow member slows only its share; a good load balancer spreads both load and failures.
- Spare members (4 or 5 web servers where 3 carry the load):
  - availability: count the spare; one member down does not reduce tier availability while the others carry the load;
  - performance: average all members, spare included; each serves its share of requests.
- Active and passive members (a database cluster): performance counts the active node only. The passive node serves no requests, so its good score would pull the tier up and hide a slow active node.
- Application: the worst of its Kubernetes namespaces and its VM tiers, so the lowest score among them. Tiers work in sequence, like a convoy: a request passes web, application and database, so the slowest part sets the pace. A Kubernetes namespace of the application counts as one more part, beside the VM tiers, because the highest value would let a good namespace hide a slow tier.

## VCF Operations gaps
- VCF Operations cannot tell an active node from a passive one, so it averages both. Until it can, read the active node alone, or exclude the passive node from the tier by hand.

## Misconceptions
- "Business applications are the application team's job; infrastructure measures clusters" → the infrastructure layer must prove, per application, that it serves it. A cluster KPI cannot say that.
- "Tier performance is the average VM Performance of its VMs" → it is the average VM Guest OS KPI, which also counts Guest OS Performance. A tier can be slow inside the Guest OS while every VM gets the resources it demands.
- "The tier is as slow as its worst VM" → members work in parallel; the tier is the average. The worst rule applies across tiers, not inside one.
- "Tier performance can leave out the spare member, since N+1 covers it" → the spare counts for availability only. For performance every member serves its share of requests and is averaged.
- "Average the tiers into one application score" → tiers are in sequence; one slow tier makes the application slow. Take the worst of the Kubernetes namespaces and the VM tiers.
- "The Kubernetes namespace scores 90%, so the application is fine" → a VM tier at 60% makes the application 60%. Take the worst of the two.
- "The database tier is healthy: the average of both nodes is green" → the passive node serves nothing and is idle; count the active node only.
- "Transaction monitoring covers it" → it covers few applications and has no infrastructure context; the infrastructure KPI works for all of them.

## Metadata
```yaml
id: sp5-framework/performance/business-application-kpi
retriever_guide: how-it-works
scope: sp5-framework
technology:
- system
pillar:
- performance
- availability
product:
- vsphere
- vcf-operations
- kubernetes
object:
- VirtualMachine
internal_derive:
- sp5-framework/concepts/realms-and-layers
- sp5-framework/performance/performance-kpi-design
- vsphere/object-types/vm/vm-performance
related:
- sp5-framework/concepts/purpose-driven-architecture
- sp5-framework/performance/kpi-vs-sla
- sp5-framework/concepts/proactive-operations
- sp5-framework/concepts/class-of-service
- vcf-operations/dashboards/business-applications
- sp5-framework/outputs/it-leaders-dashboards
source:
  document: Knowledge base
  path: 'Your Private Cloud > Purpose-Driven Architecture > Begin with The End in Mind: The Crown Jewel'
corrections: []
review_notes: []
status: draft
```
