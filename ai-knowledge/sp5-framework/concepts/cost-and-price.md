# Cost and price

## Definition
- Cost is what enterprise IT spends on infrastructure: hosts, licences, network, staff, support and data centre. It belongs to the infrastructure.
- Price is what IT charges a tenant (a line of business) for a workload, for example a VM. It belongs to the workload.
- Cost does not set the price. Public cloud sets the price a tenant compares against, and an application team does not care whether the infrastructure team makes a loss, as long as the price is lower.
- Both are inputs the reader supplies: a quote, a contract, a salary, a public cloud price. Agent E2 holds the method and the ratios, and holds no price of a vendor.
- A saving is potential: the difference between two estimates, public cloud and private cloud. It is no cash and no return on investment.

## Mechanism
- The public cloud price is the ceiling and the fair comparison from the tenant's side. Take the actual multi-year agreement with the provider when there is one, for a VM of the same size.
- Customers usually aim at half the public cloud price or lower; a small saving does not satisfy them ([`sp5-framework/concepts/iaas-business`](iaas-business.md), section VM as a Service).
- Public cloud prices vary in a straight line with vCPU, memory and disk. The size of the unit VM does not change the comparison; use a common size so that the unit prices split cleanly into CPU, memory and disk.
- The cost of one VM follows from the VMs a host holds. The VMs per host follow from the usable threads and memory of the host, the overcommit of the class and the size of the VM ([`sp5-framework/capacity/host-spec-from-class-of-service`](../capacity/host-spec-from-class-of-service.md), [`sp5-framework/capacity/overcommit`](../capacity/overcommit.md)).
- The usable capacity of a host is below its physical capacity: the hypervisor share and the buffer are taken out of each host first ([`sp5-framework/capacity/supply`](../capacity/supply.md), section Usable capacity). HA is counted once, as whole hosts added to the purchase, and is not taken out of the host again.
- CPU and memory each give a count of VMs per host; the smaller count binds, because the host is full when the first resource is.
- The cost of a host over the planning years has six parts:
  - Licence: VCF 9 is licensed per physical core, with a minimum of 16 cores per CPU; the licence counts cores, and capacity counts threads.
  - Hardware: the server and its storage.
  - Network: the host's share of the top-of-rack switches.
  - Staff: the host's share of the fully loaded cost of the administrators, which is more than salary.
  - Support and install: vendor support for the years, rack and install.
  - Data centre: rack, power and cooling.
- Hardware often lasts longer than the planning years. The comparison counts the whole cost over the period and puts no resale or remaining value on the host.
- A host is the unit of purchase, so the hosts to buy are the VMs divided by the VMs per host, rounded up, plus the hosts kept for HA in each cluster. These are the only HA allowance in the method.
- The cost of a host is split into CPU, memory and disk shares. The shares are a choice: set them so that the private unit prices stay comparable with the public cloud split.
- The unit cost does not depend on the price or the overcommit; it is the host cost per year divided by the sellable threads, GB of DRAM or TB of disk.
- The price per class is set from the Gold price: Silver at half of Gold, Bronze at a third ([`sp5-framework/concepts/class-of-service`](class-of-service.md)). The ratios follow the CPU overcommit of the class.
- A price must exceed the cost and stay below the public cloud price. The market and the class set it inside that range.
- No profit or buffer is added to the price: the provider may not sell all the sellable capacity, and may also exceed the planned overcommit.
- A class can cost more per VM than the class above it when its expected peak use sets the VMs per host before its overcommit does ([`sp5-framework/capacity/host-spec-from-class-of-service`](../capacity/host-spec-from-class-of-service.md), section Reading the example).
- Price a large VM progressively, so that sizing small is worth it ([`sp5-framework/concepts/class-of-service`](class-of-service.md), section Planning example).

## Formula
```text
licensed cores = sockets × maximum(cores per socket, 16)
VMs per host = minimum(VMs the CPU holds, VMs the memory holds)
hosts to buy = rounded up(VMs ÷ VMs per host) + hosts kept for HA
cost of a host over the years = licence + hardware + network + staff + support and install + data centre
cost of one VM for a year = cost of a host over the years ÷ years ÷ VMs per host
price of a class = price of Gold × the class price ratio
potential saving = public cloud cost − private cloud cost
potential saving per year = potential saving ÷ years
potential saving in % = potential saving ÷ public cloud cost
```
- The saving is on the total cost, because vendors sell by agreement for the whole estate, and per year, because both sides are paid in advance for the year. It is not per VM, per month or per hour.

## Comparison exclusions
- Guest OS, security software and applications: assumed the same on both sides.
- Network egress charges of the public cloud: leaving them out understates the saving.
- Disaster recovery: it needs twice the resource on both sides, so it does not change the comparison.
- Pay-per-use flexibility: private cloud suits the steady part of a load, and public cloud the part that rises and falls. The comparison prices the steady part.
- Other charges of the public cloud that the private cloud already includes, such as on-site support and VCF features, and the commitment discount: both are inputs the reader supplies.
- What a host is worth after the period.
- Kubernetes: a managed cluster has its own price on each side.
- Memory tiering: Agent E2 plans on DRAM only ([`sp5-framework/capacity/overcommit`](../capacity/overcommit.md), section Per resource).

## Misconceptions
- "The price is the cost plus a margin" → public cloud sets the price. The cost shows whether the price covers it, and a price below cost needs a larger saving elsewhere or a smaller offer.
- "A saving of 20% is a good result" → customers usually aim at half the public cloud price. A small saving does not beat the risk and effort of running it.
- "Return on investment of 10%" → infrastructure is an expense and brings no return. The figure to report is a potential saving against the public cloud.
- "The saving is per VM" → it is on the total, because the vendors sell by agreement for the estate.
- "A bigger host always costs less per VM" → the licence counts cores with a floor of 16 per CPU, and the VMs per host stop at the first limit, CPU or memory. Check which one binds.
- "Public cloud is cheaper because it bills by the hour" → an hour costs more than in a private cloud; the private cloud wins on the steady part of a load that is held for years.

## Metadata
```yaml
id: sp5-framework/concepts/cost-and-price
retriever_guide: how-it-works
scope: sp5-framework
technology:
- system
pillar:
- value
- capacity
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
- HostSystem
- ClusterComputeResource
internal_derive:
- sp5-framework/concepts/class-of-service
- sp5-framework/concepts/iaas-business
- sp5-framework/capacity/host-spec-from-class-of-service
- sp5-framework/capacity/overcommit
related:
- sp5-framework/concepts/class-of-service
- sp5-framework/concepts/iaas-business
- sp5-framework/capacity/host-spec-from-class-of-service
- sp5-framework/capacity/overcommit
- sp5-framework/capacity/class-of-service-planning
- sp5-framework/capacity/supply
source:
  document: Knowledge base; Broadcom KB 313548, core counting for VCF licensing (no update date shown, read 2026-11-15)
  path: 'Your Private Cloud > Is your IaaS cheaper than public cloud?; Service Level Agreement > Price & SLA. KB 313548, Key Licensing Rule: a minimum of 16 physical cores for each CPU'
corrections: []
review_notes:
- 'To check: the CPU, memory and disk shares of the cost are a choice, not a rule; confirm that the method states them as a choice. No source gives a default.'
- 'To check: the licence line (minimum of 16 cores for each CPU) against the current Broadcom KB 313548 before status reviewed.'
status: draft
```
