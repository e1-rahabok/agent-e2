# PART 4

Miscellaneous

Table of Contents

This part is the place for a variety of stuff. Some of them may grow into their own chapters or parts in the future. It also covers basic knowledge that maybe useful for those without computer science background.

**Chapters:**

<table><tbody><tr><td><strong>Super Metrics</strong></td><td>Co-authored by <a href="https://www.linkedin.com/in/petertymbel/">Peter Tymbel</a>.</td></tr><tr><td><strong>Automation</strong></td><td>By Thomas Kopton</td></tr><tr><td><strong>SDDC vs IaaS</strong></td><td></td></tr><tr><td><strong>Epilogue</strong></td><td>Personal sharing from me about the life of an infrastructure architect</td></tr></tbody></table>

## SDDC vs IaaS

What you architected is SDDC, but what you operate is IaaS. You buy system, you sell service.

This chapter provides an introduction to how IaaS management differ to the physical infrastructure management. It is placed at the end as this is now considered a basic knowledge. I still find it useful in explaining why the complexity goes up significantly. IDC actually predicts this back in 2012. The [link](http://www.apmdigest.com/idc-prediction-predictive-analytics-goes-mainstream-in-2012) from APM Digest website states that “operational complexity in virtualized, scale-out, and cloud environments and composite Web-based applications will drive demand” for a new type of tools that can “rapidly sort through hundreds of thousands of monitor variables, alerts and events”.

### VM, it is not what you think!

In this chapter, we will dive into why seemingly simple technology, an X86 machine virtualized, has a large ramification for the IT industry. In fact, it is turning a lot of things upside down and breaking down silos that have existed for decades in large IT organizations. We will cover the following topics:

- Why virtualization is not what we think it is

- Virtualization vs Partitioning

- A comparison between a physical server and a virtual machine

#### Journey into the Virtual World

It is the era of the cloud. Who does not know what a VM is? Even a business user who has never seen one knows what it is. It is just a physical server, virtualized. Nothing more.

Wise men say that small leaks sink the ship. We think that’s a good way to explain why IT departments who manage physical servers well struggle when the same servers were virtualized.

We can also use Pareto principle (80/20) rule. 80% of a VM is identical to physical server. But it’s the 20% differences that hit you. We will highlight some of this “20% portion”, focusing on areas that impact data center management.

The change caused by virtualization is much larger than the changes brought forward by previous technologies. In the past two or more decades, we transitioned from mainframes to the client/server-based model to the web-based model. These are commonly agreed upon as the main evolutions in IT architecture. However, all of these are just technological changes. It changes the architecture, yes, but it does not change the operation in a fundamental way. Both the client-server and web shifts did not talk about the "journey". There was no journey to the client-server based model. However, with virtualization, we talk about the virtualization journey. It is a journey because the changes are massive and involve a lot of people. That’s why the evolution toward multi-cloud operations is also called a journey.

Gartner correctly predicted the impact of virtualization in 2007. Two decades later we still have not completed the journey. Proving how pervasive the change is, here is the following summary on the article[^1] from Gartner:

<img src="/book-media/part-4/image61.png" style="width:2.94302in;height:2.86364in" />

Notice how Gartner talks about change in culture. So, virtualization has a cultural impact too. In fact, if your virtualization journey is not fast enough, look at your organization's structure and culture. Have you broken the silos? Do you empower your people to take risk and do things that have never been done before? Are you willing to flatten the organization chart?

The siloes that have served you well is likely your \#1 barrier to multi-cloud. The complexity of multi-cloud have made some customers repatriating workload back to private cloud.

So why exactly is virtualization causing such a fundamental shift? To understand this, we need to go back to the basics, which is what exactly virtualization is. It's pretty common that senior IT management have a misconception about what this actually is.

Take a look at the following comments. Have you seen them in your organization?

- "VM is just Physical Machine virtualized. Even VMware said the Guest OS is not aware it's virtualized and it does not run differently."

- "It is still about monitoring CPU, RAM, Disk, Network. No difference."

- "It is a technology change. Our management process does not have to change."

- "All of these VMs must still feed into our main Enterprise IT Management system. This is how we have run our business for decades and it works."

If only life was that simple, we would all be 100 percent virtualized and have no headaches! Virtualization has been around for decades, and yet most organizations have not mastered it. The proof of mastering if you have completed the journey and have reached the highest level of virtualization maturity model.

Although virtualization looks similar on the cover to a physical world, it is completely re-architected *under the hood*.

#### Virtual Machine vs Physical Machine

VM is not just a physical server virtualized. Yes, there is a P2V process. However, once it is virtualized, it takes on a new shape. That shape has many new and changed properties, and some old properties are no longer applicable or available. The following is an old screenshot, taken years ago. Can you spot properties that do not exist in physical server?

<img src="/book-media/part-4/image62.png" style="width:6.62in;height:3.15in" />

Let’s highlight some of the properties that do not exist in a physical server. I'll focus on those properties that have an impact on management, as management is the topic of this book.

<table><thead><tr class="header"><th style="text-align:center"><strong>Properties</strong></th><th style="text-align:center"><strong>Physical Server</strong></th><th style="text-align:center"><strong>VM</strong></th></tr></thead><tbody><tr class="odd"><td>BIOS</td><td><p>A unique BIOS for every brand and model. Even the same model (for example, HP DL 380 Generation 9) can have multiple versions of BIOS.</p><p>BIOS needs updates and management, often with physical access to a data center. This requires downtime.</p></td><td><p>This is standardized in a VM. There is only one type, which is the VMware motherboard. This is independent from the ESXi motherboard.</p><p>VM BIOS needs far less updates and management. The inventory management system no longer needs the BIOS management module.</p></td></tr><tr class="even"><td>Virtual HW</td><td>Not applicable</td><td><p>This is a new layer below BIOS.</p><p>It needs an update on every vSphere release. A data center management system needs to be aware of this as it requires a deep knowledge of vSphere. For example, to upgrade the Virtual Hardware, the VM has to be in the power-off stage.</p></td></tr><tr class="odd"><td>Drivers</td><td><p>Many drivers are loaded and bundled with the OS. Often, you need to get from respective hardware vendors for the latest drivers.</p><p>All these drivers need to be managed. This can be complex operation, as they vary from model to model and brand to brand. The management tool has rich functionalities, such as checking compatibility, rolling out drivers, rolling back if there is an issue, and so on.</p></td><td><p>Relatively fewer drivers are loaded with the Guest OS; some drivers are replaced by the ones provided by VMware Tools.</p><p>Even with NPIV, the VM does not need the FC HBA driver. VMware Tools needs to be managed, with vCenter being the most common management tool.</p></td></tr></tbody></table>

With all the above differences, how does it impact the hardware upgrade process?

<table><thead><tr class="header"><th style="text-align:center"><strong>Physical Server</strong></th><th style="text-align:center"><strong>VM</strong></th></tr></thead><tbody><tr class="odd"><td><p>Downtime required. It is done offline and is complex.</p><p>OS reinstallation and updates are required, hence it is a complex project in the physical world. Sometimes, a hardware upgrade is not even possible without upgrading the application.</p></td><td><p>It is done online and is simple. Virtualization decouples the application from hardware dependency.</p><p>A VM can be upgraded from a 5-year-old hardware to a new one, moving from the local SCSI disk to 40 Gb FCoE, from dual core to a 24-core CPU. So yes, MS-DOS can run on 100 Gb Ethernet accessing SSD storage via the PCIe lane. You just need to perform vMotion to the new hardware. As a result, the operation is drastically simplified.</p></td></tr></tbody></table>

##### Storage

In the preceding table, we compared the core properties of a physical server with a VM. Every server needs storage, so let’s compare the storage properties.

<table><thead><tr class="header"><th style="text-align:center">Physical Server</th><th style="text-align:center">VM</th></tr></thead><tbody><tr class="odd"><td><p>For servers connected to SAN, they can see the SAN and FC fabric. They need HBA drivers and have FC PCI cards, and have multipathing software installed.</p><p>Normally needs an advanced filesystem or volume manager to RAID local disk.</p></td><td><p>No VM is connected to FC fabric or the SAN. VM only sees the local disk. Even with N_Port ID Virtualization (NPIV) and physical RDM, the VM does not send FC frames. Multipathing is provided by vSphere, transparent to VM.</p><p>There is no need for RAID local disk. It is one virtual disk, not two. Availability is provided at the hardware layer.</p></td></tr><tr class="even"><td>Backup agent and backup LAN are needed in the majority of cases.</td><td>They are not needed in the majority of cases, as backup is done via vSphere VADP API. Agent is only required for application-level backup.</td></tr></tbody></table>

##### Network and Security

Big difference in storage. How about Network and Security?

In vSphere, a VM is connected to a distributed virtual switch. It is not directly connected to the physical NIC in your ESXi host. The ESXi host’s physical NICs become the virtual switch's uplinks instead. This means that the traditional top-of-rack (TOR) switch has been entirely virtualized. It runs completely as software. This means the management software needs to understand the distributed vSwitch and its features.

<table><thead><tr class="header"><th style="text-align:center"><strong>Physical Server</strong></th><th style="text-align:center"><strong>VM</strong></th></tr></thead><tbody><tr class="odd"><td>NIC teaming is common. Typically needs two cables per server.</td><td>NIC teaming provided by ESXi. VM is not aware and only sees one vNIC.</td></tr><tr class="even"><td>Guest OS is VLAN aware. It is configured inside the OS. Moving VLAN requires reconfiguration.</td><td><p>VLAN is generally provided by vSphere, and not done inside the Guest OS. This means VM can be moved from one VLAN to another with no downtime.</p><p>With network virtualization, VM is moving from VLAN to VXLAN.</p></td></tr><tr class="odd"><td>The AV agent is installed on Guest, and can be seen by the attacker.</td><td>An AV agent runs on the ESXi host as a VM (one per ESXi). It cannot be seen by the attacker from inside the Guest OS.</td></tr><tr class="even"><td>AV consumes OS resources. AV signature updates cause high storage throughput.</td><td>AV consumes minimal Guest OS resources as it is offloaded to the ESXi Agent VM. AV signature updates do not require high IOPS inside the Guest OS. The total IOPS is also lower at the ESXi host level as it is not done per VM.</td></tr></tbody></table>

##### Management

Lastly, let's take a look at the impact on management. As can be seen next, even the way we manage a server changes once it is converted into a VMs

<table><thead><tr class="header"><th style="text-align:center"><strong>Property</strong></th><th style="text-align:center"><strong>Physical Server</strong></th><th style="text-align:center"><strong>VM</strong></th></tr></thead><tbody><tr class="odd"><td>Approach on Monitoring</td><td><p>An agent is commonly deployed. It is typical for a server to have multiple agents.</p><p>In-Guest metrics are accurate as the OS can see the physical hardware.</p><p>A physical server has an average of 5 percent CPU utilization due to the multicore chip. As a result, there is no need to monitor it closely.</p></td><td><p>An agent is typically not deployed. Certain areas such as application and Guest OS monitoring are still best served by an agent.</p><p>The key in-Guest metrics are not accurate as Guest OS does not see the physical hardware.</p><p>A VM has an average of 50 percent CPU utilization as it is right sized. This is 10 times higher when compared with a physical server. As a result, there is a need to monitor closely, especially when physical resources are oversubscribed. Capacity management becomes a discipline in itself.</p></td></tr><tr class="even"><td>Approach on Availability</td><td><p>HA is provided by clusterware such as Microsoft Windows Server Failover Clusters (WSFC) and Veritas Cluster Server (VCS). Clusterware tends to be complex and expensive.</p><p>Cloning a physical server is a complex task and requires the boot drive to be on the SAN or LAN, which is not typical.</p><p>Snapshot is rarely done, due to cost and complexity. We find only very large IT departments practice physical server snapshot.</p></td><td><p>HA is a built-in core component of vSphere. From what we see, most clustered physical servers end up as just a single VM as vSphere HA is good enough.</p><p>Cloning can be done easily. It can even be done live. The drawback is that the clone becomes a new area of management.</p><p>Snapshot can be done easily. In fact, this is done every time as part of backup process. Snapshot also becomes a new area of management as they tend to be forgotten.</p></td></tr><tr class="odd"><td>Company Asset</td><td><p>The physical server is a company asset and it has book value in the accounting system. It needs proper asset management as components vary among servers.</p><p>Here, the annual stock-take process is required.</p></td><td><p>VM is not an asset as it has no accounting value. A VM is like a document. It is technically a folder with files in it.</p><p>Stock-take process is no longer required as the VM cannot exist outside vSphere.</p></td></tr></tbody></table>

### SDDC vs HDDC

We covered how a VM differs drastically to a physical server. Now let's take a look at the big picture, which is at the data center level. A data center consists of three major functions—compute, network, and storage. Security is not a function on its own, but a key property that each function has to deliver. We use the term compute to represent processing power namely CPU and Memory. In today’s data centers Compute is also used when referencing converged infrastructure, where the server and storage have physically converged into one box. The industry term for this is Hyper-Converged Infrastructure (HCI). You will see later in the book that this convergence impacts how you architect and operate SDDC.

VMware has moved to virtualize the network and storage functions as well, resulting in a data center that is fully virtualized and thus defined in the software. The software is the data center. This has resulted in the term SDDC. The book will make extensive comparison with the physical data center. For ease of reference, let’s call the physical data center Hardware-Defined Data Center (HDDC).

In SDDC, we no longer define the architecture in the physical layer. The physical layer is just there to provide resources. These resources are not aware of one another. The stickiness is reduced, and they become a commodity. In many cases, the hardware can even be replaced without incurring downtime to the VMs running on top.

The next diagram shows one possibility of a data center that is defined in the software. We have drawn the diagram to state a point, so don't take this as the best practice for SDDC architecture. In the diagram, there are many virtual data centers (we draw three due to space in the book). Each virtual data center has its own set of virtual infrastructure (server, storage, network and security). They are independent of one another.

A virtual data center is no longer contained in a single building bound by a physical boundary. Although long distance WAN bandwidth and latency are still limiting factors in 2021, the main thing here is you can architect your physical data centers as one or more logical data centers. You should be able to automatically, with just a few clicks in VMware Site Recovery Manager, move thousands of servers from data center A to data center B; alternatively, you can perform DR from four branch sites to a common HQ data center.

<img src="/book-media/part-4/image63.png" style="width:5.5in;height:3.63333in" />

In our example, the virtual data centers run on top of two physical data centers. Large enterprises will probably have more than that (whether it is outsourced or not is a different matter). The two physical data centers are completely independent. Their hardware is not dependent on one another.

- In the Compute function, there is no stretched cluster between 2 physical sites. Each site has its own vCenter. There is no need to protect vCenter with DR.

- In the Network function, there is no stretched VLAN between 2 physical sites. You do not have to worry about spanning tree or broadcast storm hitting multiple data centers. The physical sites can even be on a different network. Site 1 might be 10.10.x.x network, while Site 2 might be 20.20.x.x.

- In the Storage function, there is no array-based replication. Replication can be done independently from a storage protocol (FC, iSCSI, or NFS) and VMDK type (thick or thin). vSphere has built-in host-based replication via TCP/IP, named simply vSphere Replication. It can replicate individual VMs, and provides finer granularity than LUN-based replication. You might decide to keep the same storage vendor and protocol, but that's your choice, not something forced upon you.

We have drawn two vendors for each layer to show the message that hardware does not define the architecture. They are there to support the function of that layer (for example, Compute Function). So, you can have 10 vSphere clusters: 3 clusters could be Vendor A, and 7 clusters could be Vendor B.

We are taking the “shared-nothing architecture” approach. This is a good thing, because you contain the failure domain. [Ivan Pepelnjak](https://www.linkedin.com/in/ivanpepelnjak/), an authority on data center networking architecture, states [here](http://blog.ipspace.net/2012/10/if-something-can-fail-it-will.html) that “Interconnected things tend to fail at the same time.”

Let’s summarize the key differences between SDDC and HDDC. To highlight the differences, We’re assuming in this comparison the physical data center is 0% virtualized and the virtual data center is 100% virtualized. For the virtual data center, we’re assuming you have also adjusted your operation, because operating a virtual data center with a physical operation mindset results in a lot of frustration and suboptimal virtualization. This means your processes and organization chart have been adapted to a virtual data center.

#### Disaster Recovery 

As data center wide Disaster Recovery (DR) is the litmus test that defines whether your data center is HDDC or SDDC, let’s start with this.

<table><thead><tr><th style="text-align:center"><strong>HDDC</strong></th><th style="text-align:center"><strong>SDDC</strong></th></tr></thead><tbody><tr><td>Data center migration is a major and expensive project.</td><td>The entire Virtual DC can be replicated and migrated. We have a customer who performed long distance vMotion over 8 weekends, hence achieving data center migration with 0 downtime.</td></tr><tr><td>Architecturally, DR is done on a per-application basis. Every application has its own bespoke solution.</td><td>DR is provided as a <em>service</em> by the platform. It is one solution for all applications. This enables data center-wide DR.</td></tr><tr><td>The standby server on the DR site is required. This increases the cost. Because the server has to be compatible with the associated production server, this increases complexity in a large environment.</td><td>No need for a standby server. The vSphere cluster on the DR site typically runs the non-production workload, which can be suspended (hibernate mode) during DR. The DR site can be of a different server brand and CPU.</td></tr><tr><td>DR is a manual process, relying on a run book written manually. It also requires all hands on deck. An unavailability of key IT resources when disaster strikes can impact the organization's ability to recover.</td><td>The entire DR steps can be automated. Once management decides to trigger DR, all that needs to be done is to execute the right recovery process in VMware Site Recovery Manager (SRM). No manual intervention.</td></tr><tr><td>A complete DR dry run is rarely done, as it is time consuming and requires production to be down.</td><td>A DR dry run can be done frequently, as it does not impact the production system. This is made by possible by having a virtual network that isolate the VMs participating in DR dry run. As a result, the dry run can even be done on the day before the actual planned DR.</td></tr><tr><td>The report produced after a DR exercise is manually typed. It is not possible to prove that what is documented in the Microsoft Word or Excel document is what actually happened in the data center.</td><td>The report is automatically generated, with no human intervention. It timestamps every step, and provides a status whether it was successful or not. The report can be used as audit proof</td></tr></tbody></table>

#### Compute Function

<table><thead><tr class="header"><th style="text-align:center"><strong>HDDC</strong></th><th style="text-align:center"><strong>SDDC</strong></th></tr></thead><tbody><tr class="odd"><td>1,000 physical servers (just an example, so we can provide a comparison).</td><td>The number of VM will be more than 1,000. It may even reach 2,000 VMs . The number of VMs is higher for multiple reasons: VM sprawl; the physical server tends to run multiple applications or instances whereas VM runs only one; DR is much easier and hence, more VMs are protected.</td></tr><tr class="even"><td>Growth is relatively static and predictable, and normally it is just one way (adding more servers).</td><td>The number of VMs can go up and down due to dynamic provisioning.</td></tr><tr class="odd"><td>Downtime for hardware maintenance or a technology refresh is a common job in a large environment due to component failure.</td><td>Planned downtime is eliminated with vMotion and storage vMotion.</td></tr><tr class="even"><td>5% to 10% average CPU utilization, especially in the CPU with a high core count.</td><td>~50% utilization for both VM and ESXi.</td></tr><tr class="odd"><td>Racks of physical boxes, often with a top-of-rack access switch and UPS. The data center is a large consumer of power.</td><td>Rack space requirements shrink drastically as servers are consolidated and the infrastructure is converged. There is a drastic reduction in overall space and power, although power consumption per rack is higher.</td></tr><tr class="even"><td>Low complexity. Lots of repetitive work and coordination work, but not a lot of expertise required.</td><td>High complexity. Less quantity, but deep expertise required. A lot less number of people, but each one is an expert.</td></tr><tr class="odd"><td>Availability and performance monitored by management tools, which normally uses an agent. It is typical for a server to have many agents.</td><td>Availability and performance monitoring happens via vCenter Server, and it's agentless for the infrastructure. All other management tools get their data from vCenter Server, not individual ESXi or VM. Application-level monitoring is typically done using agents within the Guest OS.</td></tr><tr class="even"><td><p>The word cluster generally means two or more servers joined with a heartbeat and shared storage, which is typically SAN.</p><p>In another context, the word cluster means a single application using shared-nothing hardware. A typical example here is Hadoop cluster.</p></td><td>The word cluster has a different meaning. It's a group of ESXi hosts sharing the workload. Normally, 8 to 16 hosts, not 2 - 4.</td></tr><tr class="odd"><td>High Availability (HA) is provided by clusterware, such as Microsoft MSCS and Veritas. Every cluster pair needs a shared storage, which is typically SAN. Typically, one service needs two physical servers with a physical network heartbeat; hence, most servers are not clustered as the cost and complexity is high.</td><td>HA is provided by vSphere HA. All VMs are protected, not just a small percentage. The need for traditional clustering software has reduced, and a new kind of clustering software emerges. It has full awareness of virtualization, and integrates with vSphere using vSphere API.</td></tr><tr class="even"><td>Fault Tolerance is rarely used due to cost and complexity. You need specialized hardware to achieve it.</td><td>Fault tolerance is an on-demand feature as it is software-based. For example, you can temporarily turn it on during batch jobs run.</td></tr><tr class="odd"><td>Anti-Virus is installed on every server. Management is harder in a large environment.</td><td>Anti-Virus runs as an Agent VM per ESXi Host. It is agentless to the Guest OS and hence, is no longer visible by malware. A popular solution is Trend Micro Deep Security.</td></tr></tbody></table>

#### Storage Function

<table><thead><tr><th style="text-align:center"><strong>HDDC</strong></th><th style="text-align:center"><strong>SDDC</strong></th></tr></thead><tbody><tr><td>1,000 physical servers (just an example, so we can provide a comparison), where IOPS and capacity do not impact each another. A relatively static environment from a storage point of view because normally, only 10 percent of these machines are on SAN/NAS due to cost.</td><td>It can have thousands of interdependent VMs, which impact one another. A very dynamic environment where management becomes critical because almost all VMs are on a shared storage, including distributed storage.</td></tr><tr><td>Every server on SAN has its own dedicated LUN. Some data centers, such as databases, may have multiple LUNs.</td><td>Most VMs do not use RDM. They use VMDK and share the VMFS or NFS datastore. The VMDK files may reside in different datastores.</td></tr><tr><td>Storage migration is a major downtime, even within the same array. A lot of manual work is required.</td><td>Storage migration is live with storage vMotion. Intra-array is faster due to VAAI API.</td></tr><tr><td>Backup, especially in the x64 architecture, is done with backup agents. As SAN is relatively more expensive and SAN boot is complex at scale, backup is done via the backup LAN and with the agent installed. This creates its own problem as the backup agents have to be deployed, patched, upgraded, and managed.</td><td>The backup service is provided by the hypervisor. It is agentless as far as the VM is concerned. Most backup software use VMware VADP API to back up by taking snapshot. Windows Volume Shadow Services (VSS) provides application-consistent backups through quiesing application during backup execution. Non-VSS environments can use pre-post thaw scripts to stop necessary services prior to VM snapshot to provide crash-consistent backups of applications and underlying OS.</td></tr><tr><td>The backup process creates high disk I/O, impacting the application performance. Because the backup traffic is network intensive and carries sensitive data, an entire network is born for backup purposes.</td><td>Because backup is performed outside the VM, there is no performance impact on the application or Guest OS. There is also no security risk, as the Guest OS Admin cannot see the backup network.</td></tr><tr><td>Storage's QoS is taken care of by an array, although the array has no control over the demand of IOPS coming from servers.</td><td>Storage's QoS is taken care of by vSphere Storage I/O Control, which has full control over every VM.</td></tr></tbody></table>

#### Network Function

<table><thead><tr><th style="text-align:center"><strong>HDDC</strong></th><th style="text-align:center"><strong>SDDC</strong></th></tr></thead><tbody><tr><td>The access network is typically 1 GE, as it is sufficient for most servers. Typically, it is a top-of-rack entry-level switch.</td><td>The top-of-rack switch is generally replaced with the end-of-row distribution switch, as the access switch is completely virtualized. ESXi typically uses 25 GE x 2, plus an isolated ILO cable.</td></tr><tr><td>VLAN is normally used for segregation. This results in VLAN complexity.</td><td>VLAN is not required (traffic within the same VLAN can be controlled) for segregation by NSX.</td></tr><tr><td>Impacted by the spanning tree.</td><td>No Spanning Tree.</td></tr><tr><td>A switch must learn the MAC address as it comes with the server.</td><td>No need to learn the MAC address as it's given by vSphere.</td></tr><tr><td>Network QoS is provided by core switches.</td><td>Network QoS by vSphere and NSX.</td></tr><tr><td>DMZ Zone is physically separate. Separation is done at the IP layer. IDS/IPS deployment is normally limited in DMZ due to cost and complexity.</td><td>DMZ Zone is logically separate. Separation is not limited to IP and done at the hypervisor layer. IDS/IPS is deployed in all zones as it is also hypervisor-based.</td></tr><tr><td>No DR Test network is required. As a result, the same hostname cannot exist on DR Site, making a true DR Test <em>impossible</em> without shutting down production servers.</td><td>DR Test Network is required. The same hostname can exist on any site as a result. This means DR Test can be done anytime as it does not impact production.</td></tr><tr><td>Firewall is not part of the server. It is typically centrally located. It is not aware of the servers as it's completely independent from it.</td><td>Firewall becomes a built-in property of the VM. The firewall policy follows the VM. When a VM is vMotion-ed to another host, the policy <em>follows</em> it and is enforced by the hypervisor.</td></tr><tr><td>Firewall scales vertically and independently from the workload (demand from servers). This makes sizing difficult. IT ends up buying the biggest firewall they can afford, hence increasing the cost.</td><td>Firewall scales horizontally. It grows with demand, since it is deployed as part of the hypervisor (using NSX). Upfront cost is lower as there is no need to buy a pair of high-end firewall upfront.</td></tr><tr><td>Traffic has to be deliberately directed to the firewall. Without it, the traffic "escapes" the firewall.</td><td>All traffic passes the firewall as it's embedded into the VM and hypervisor. It cannot "escape" the firewall.</td></tr><tr><td>Firewall rules are typically based on the IP address. Changing the IP address equals changing the rules. This results in a database of long and complicated rules. After a while, the firewall admin dare not delete any rules as the database becomes huge and unmanageable.</td><td>Rules are not tied to the IP address or hostname. This makes rules much easier. For example, we can say that all VMs in the Contractor Desktop pool cannot talk to each other. This is just one rule. When a VM gets added to this pool, the rule is applied to it.</td></tr><tr><td>Load Balancer is typically centrally located. Just like the firewall, sizing becomes difficult and the cost goes higher.</td><td>Load Balancer is distributed. It scales with the demand. Adding hypervisor means adding load balancer capacity.</td></tr></tbody></table>

#### People & Process

How many people does it take to manage 1 rack worth of hardware?

Your answer is likely “not many.” After all, it is just 1 standard rack. The entire thing barely occupies a small server room.

If your entire data center can fit inside just a few racks of equipment, that makes a small operation. It is indeed a small operation in physical world. However, in SDDC, you can achieve 3000 VM per rack from performance point of view. We are using a standard 30:1 consolidation ratio, which is possible with the latest Intel or AMD. From networking viewpoint, [Ivan Pepelnjak](https://www.ipspace.net/About_Ivan_Pepelnjak) has in fact shared back in October 2014 that “2000 VMs can easily fit onto 40 servers”. He elaborates the calculation [here](http://blog.ipspace.net/2014/10/all-you-need-are-two-top-of-rack.html). He further [updates](http://blog.ipspace.net/2015/11/1000-vm-per-rack-is-perfectly-realistic.html) that in November 2015.

The above calculation takes into account your Infrastructure VM. Infrastructure functions that used to be provided by hardware (e.g. storage replication, firewall, load balancer) are now delivered as VM. You may run 100 of such VMs, depending on the type of services that your SDDC needs to provide.

<table><thead><tr><th style="text-align:center"><strong>HDDC</strong></th><th style="text-align:center"><strong>SDDC</strong></th></tr></thead><tbody><tr><td>There's a clear silo between the compute, storage, and network teams. In organizations where the IT team is big, the DR team, Windows team, and Linux team could also be separate teams. There is also a separation between the engineering, integration (projects), and operations (business as usual) teams. The team, in turn, needs layers of management. This results in rigidity in IT.</td><td>With virtualization, IT is taking the game to the next level. It's a lot more powerful than the previous architecture. When you take the game to the next level, the enemy is also stronger. In this case, the expertise required is deeper and the experience requirement is more extensive.</td></tr><tr><td>Relatively more headcount required in IT, with lower skills set.</td><td>Earlier, you may have needed 10 people to manage 1,000 physical servers. With virtualization, you might only need 3 people to manage 3000 VMs on 50 ESXi hosts. However, these 3 people have deeper expertise and longer experience than the 10 people combined.</td></tr><tr><td>DevOps is a concept that applies to developers or application team. It does not apply to Infrastructure team.</td><td>The IaaS team needs to have its own “DevOps” too. As the infrastructure becomes software, there is a need for continuous flow from Architect à Engineer à Implement à Operate à Upgrade</td></tr></tbody></table>

## Epilogue

### Rise of The Private Cloud Architect

I see myself as an Infrastructure Architect. After almost a decade in application world, I entered the weird and wonderful world of enterprise IT infrastructure, starting as a presale with [Sun Microsystems](https://en.wikipedia.org/wiki/Sun_Microsystems) in 2003. My job titles, roles and departments have changed many times since then, but fundamentally it’s about architecting enterprise infrastructure.

<img src="/book-media/part-4/image64.jpg" style="width:3.67407in;height:2.05012in" />

This is a story of the life of a VMware Admin that I shared as an impromptu presentation at our VMUG Singapore back in 2014 and it still resonates until today.

The restaurant business provides a good analogy to your IaaS business. You, the private cloud architect, are the Chef. In that end-user environment where you work, you are the expert in producing what your customers want. You architect and design a solid platform, where your customers can confidently run their VMs. If there is an issue, you often get involved, restoring their confidence in your creation. You are seen as the VMware expert, or the virtualization expert. Yes, you may engage VMware Professional Services or Support, but they are not employees of you company. You are the employee. As far as your customers concern, the buck stops at you.

You do not sell hardware nor software; you charge your customers per VM. In fact, to ensure that your customers order the right kind of VM, you need to charge per vCPU, per vRAM and per vDisk. The chargeback model is something that I very rarely see discussed. We tend to stay in technical discussions. We need to realise we are no longer just a System Builder. We are Service Provider. By not extending our circle of influence into how Application Teams should pay for our service, we created the issue we have today (Oversized VMs, dormant VMs, VM sprawl). We need to “step out from the kitchen” from time to time. We need to be like the Chef who steps out into the dining area, building relationships with his customers, explaining the reason behind his cooking.

As the Architect, we are the best person to determine how much to charge for these. We built this environment. We know the costs, and we know the capacity. Not convinced? Put it this way, would you rather someone else determine how much your creation is worth?

We all know that IT exists because of Business. It starts with the Business. Some of the issues we have are caused by unsuitable chargeback models and incorrect Service Tiering. The VM in Tier 1 (mission critical) platform cannot cost the same as the VM in Tier 3 (non-production). I’d make sure there is distinct difference in quality between Tier 1, Tier 2 and Tier 3, so it’s easy for business to choose.

Need a good example? Using the restaurant analogy, say you cook fried rice. It’s your dish. You need to determine the price of the fried rice. You also need to be able to justify why you have normal fried rice and special fried rice, and why the special one costs a lot more for the same amount of food.

To me, the Chargeback model and the Service Tiering serve as Key Drivers to our Architecture. I will not consider my architecture complete unless I include these 2 in my design. We are architecting to meet the business requirements, which are “defined” in the chargeback model (e.g. the business wants a \$100 VM per month, not a \$100K VM per month), and service tiering (e.g. the business wants 99.999% and 3% CPU Ready).

As shared, I see a chance for us to **step up** and **step out**.

- Step out of the kitchen and network with your customers (the Application team). Educate and fix the problem at the source.

- Step up from pure IT architecture to business architecture. Architect your pricing strategy and service tiering.

The good thing about pricing is…. your benchmark is already set.

Azure, AWS, Google, and many Service Providers have already set the benchmark. Your private cloud cannot be too far from it. Too low and you will likely make a loss (it’s almost impossible to beat their efficiency). Too high and you will get a complain. Another source of benchmark is to consider what it would cost to run the same applications on physical servers.

Is that all the opportunity for you?

No, you can collaborate with the Enterprise Architecture (EA) team, contributing your domain expertise. EA and Business Transformation Architect tend to look at the big picture. They are more business-centric and more strategic in their perspective.

<img src="/book-media/part-4/image65.png" style="width:5.05in;height:2.53in" alt="A diagram of a computer application AI-generated content may be incorrect." />

There are also departments such as security and operations. Reach out to them and collaborate.

I hope you enjoyed this perspective of your role.

Do share your life story with fellow vCommunity in various VMUG events.

### History of The Books

<img src="/book-media/part-4/image66.png" style="width:6.56806in;height:4.27292in" />

The book you’re reading has its origin on May 2008, when I joined VMware as the first Account SE for global accounts for Asia. Since all my customers had only started ESX adoption, I founded the user group in Singapore. In 2009 I founded the user group in Indonesia. As the community grew, I founded VCP Club so we could do deeper discussion.

In 2011, I was one of the first to pass the VCAP DCD exam globally as beta exam participants. In 2012 I began blogging. That knowledge from VCAP and articles from my blog set the foundation for my first book, which got published in 2014. It was ~250 pages. A good chunk of material was deferred to the second edition, hence the 2<sup>nd</sup> edition followed within 2 years. At ~500 pages, the scope was broadened and becomes less product-centric, a strategy that becomes clearer over the years.

I took a long break as the effort from writing 2 books as the 3 years of total duration were taxing, and I wanted to leapfrog the next edition. I continued blogging to gain deeper and broader knowledge. I still do a lot of researching and validating even until today, which is why the content evolves every year.

In 2019, I decided to revamp the book. It focused on overall operations management, while deepening on metrics. The 3<sup>rd</sup> edition was written in the open, meaning an update was released every month or so. After 2 years of writing, the book was finalized at ~750 pages.

In 2022, the chapters on vSphere Metrics became matured enough to be released as a separate book. My hope is we can evolve it to become VCF Metrics in the future.

The continuous release strategy worked well, and the book eventually resulted in 3 books. The goal change from operations management to operations transformation. With Broadcom’s focus on private cloud, the book changed accordingly.

[^1]: The link from Gartner no longer works, so I guess you gotta trust me now 😉
