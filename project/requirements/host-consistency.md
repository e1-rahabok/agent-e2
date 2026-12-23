# Requirements: consistency of the hosts of a cluster

What Agent E2 needs to check whether the hosts of one cluster are set up alike, and what it does with the result. The check belongs to the cluster's configuration step, after the measured causes of contention. It is not part of the Cluster Performance (%) score, which measures contention of the VMs. Specification only: the calculator and the catalog file are built later. These requirements belong to milestone M4 in the workspace's [ROADMAP.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/ROADMAP.md). The author's words are in the workspace's [record of 2026-12-21](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/2026-12-21-host-consistency.md).

## Who decides

### R-E2-047 Code compares the hosts and the model explains the differences

Milestone: M4.

Why: whether two hosts hold the same value is an exact test. Agent E2 gives such tests to code, and gives the model the reading and the writing ([harness/AGENT.md](https://github.com/e1-rahabok/agent-e2/blob/main/harness/AGENT.md), section 1). The same question must give the same list of differences each time.

Source: DESIGN-2; the author, 2026-12-21: "In the Cluster Performance, check for consistency among the hosts. Many settings should ideally be identical. Many of these setting check are known, such as BIOS, drivers, firmware. So implementation wise, should it be AI or code?"

- Given the values of the settings of the list below, one per host of a cluster, sent with the question
- When the agent runs stage 3, compute
- Then a calculator, the file `harness/consistency_calculator.py`, which holds no setting name, rule or limit and reads them all from the catalog file of R-E2-049, compares the hosts with the rule of each row of the list and returns, for each setting, the groups of hosts that share a value and the hosts that sent no value
- And the model reads that result and writes the impact, the order of the differences and the fix; it compares no value itself
- And the result is the same on every run

Test scenarios:
- T-E2-047a (anywhere, automated by a unit test of the calculator, to write): three hosts with the same BIOS version and one with another give two groups of three and one; the answer lists the single host.
- T-E2-047b (anywhere, automated by a unit test of the answer, to write): the model's text names no value that the calculator did not return.

## What Agent E2 needs from a caller

### R-E2-048 The caller sends one value per host and setting, and Agent E2 does not care how it got them

Milestone: M4.

Why: Agent E2 serves several programs, and each reads its hosts its own way: through vCenter, through VCF Operations or through a tool of its own. The program PCM is one caller among them, and its adapter is a thin addition to the adapter that VCF Operations already has for vCenter. Agent E2 states what it needs. Each caller decides how to supply it.

Source: DESIGN-1; the author, 2026-12-21: "I assume Agent E2 access many adapters, not just the PCM adapter. The PCM adapter is a thin add on to existing vCenter adapter."

- Given a cluster question that carries the caller's facts (contract C3)
- When the facts hold a list of hosts, each with the setting names of the list below and a value for each
- Then the calculator uses them as they are, with no knowledge of where they came from
- And a setting a host did not send is reported as missing for that host, and is never treated as equal to the others
- And no field in the facts is specific to one adapter

Test scenarios:
- T-E2-048a (anywhere, automated by a unit test of the calculator, to write): a host with no value for a setting is listed as missing, and the other hosts are still compared.
- T-E2-048b (anywhere, automated by the contract check of C3, to extend): the setting names of the list appear in the contract's table of facts.

## The list

### R-E2-049 One catalog file holds the settings to compare, their rules and their sources

Milestone: M4.

Why: the list of settings and the differences each may have change with the vendors and the releases, and the author reviews them. One file holds them, so no code carries a copy ([KNOWLEDGE-ENGINEERING.md](https://github.com/e1-rahabok/agent-e2/blob/main/KNOWLEDGE-ENGINEERING.md), one place for each number).

Source: DESIGN-2; the author, 2026-12-21: "yes. Minimally, add the list of settings to check. No need to implement yet."

- Given the list below
- When the catalog file is built
- Then it is `ai-knowledge/catalog/host-consistency.yaml`, with one row for each setting: its name, the object it reads (HostSystem), the rule, the impact level, the source and the knowledge file that explains it
- And a row whose source is the Internet holds the URL and the date it was read, and stays marked `unverified` until the author reviews it
- And the file sits in `ai-knowledge/`, where the author reviews it, and the calculator in `harness/` reads it and holds no copy of the list
- And a rule is stated as "identical" until a source names a difference that is allowed

Impact levels, proposed here for the author to confirm:
- High: the same VM runs differently after a vMotion between two hosts.
- Medium: an upgrade, a failover or a support case goes wrong on the odd host.
- Low: the work of the administrator grows.

Until the catalog file is built, the table below is the list for review. Once it is built, the file is the one copy and the table is replaced by a link to it.

Settings to compare. "AE" means a file of Agent E2 holds the statement. "Internet" means only a page on the Internet holds it, and Agent E2 has no file for it yet.

| Setting | Rule | Impact | Source | Knowledge file |
|---|---|---|---|---|
| CPU model, generation and frequency | identical | High | AE | [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../ai-knowledge/vsphere/object-types/esxi/configuration/esxi-configuration-review.md), section Consistency within a cluster |
| Memory size and speed | identical | Medium | AE | same section |
| BIOS version | identical | Medium | AE | same section, and `bios-settings` ("Run the latest BIOS version") |
| BIOS settings: hyper-threading, turbo, node interleaving, snoop mode, C-states, sub-NUMA clustering | identical | High | AE | [`vsphere/object-types/esxi/configuration/bios-settings`](../../ai-knowledge/vsphere/object-types/esxi/configuration/bios-settings.md), and [`vsphere/technology/cpu/configuration/numa-settings`](../../ai-knowledge/vsphere/technology/cpu/configuration/numa-settings.md) and [`vsphere/technology/cpu/concepts/cpu-topology`](../../ai-knowledge/vsphere/technology/cpu/concepts/cpu-topology.md) (sub-NUMA clustering) |
| BIOS power policy | identical | High | AE | `esxi-configuration-review`, and [`vsphere/technology/cpu/configuration/host-power-management`](../../ai-knowledge/vsphere/technology/cpu/configuration/host-power-management.md) |
| ESXi power policy | identical | High | AE | same files |
| ESXi version and build | identical, except while a rolling upgrade runs | Medium | AE | `esxi-configuration-review`, section Hardware and versions ("consistent update and patch levels") |
| Driver version of each device model (network card, storage adapter) | identical for the same device model | Medium | AE; cross-check on the Internet | `esxi-configuration-review`; Broadcom article 315329, "Supported drivers and firmware versions for I/O devices" |
| Firmware version of each device model | identical for the same device model | Medium | AE; cross-check on the Internet | same |
| Storage paths: number of paths to each device | identical | Medium | AE | `esxi-configuration-review`, sections Consistency within a cluster and Storage connectivity |
| Storage path policy | identical | Medium | AE | same |
| Bus and slot of each device type | identical | Low | AE | `esxi-configuration-review`, section Consistency within a cluster |
| Highest EVC mode of the host's CPU | identical, and not below the cluster's EVC mode | Medium | Design choice. AE states only that the EVC mode limits the cluster to older CPU capabilities; the rule is this design's | [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](../../ai-knowledge/vsphere/object-types/cluster/configuration/cluster-configuration-review.md), section DRS (EVC mode) |
| Time servers and name servers | identical set | Medium | AE states that both are configured; "identical" is this design's rule | `esxi-configuration-review`, section Advanced settings and management |
| Advanced system settings | identical, except a setting the standard lists as per host | Medium | AE ("as few as possible, each per the standard") | `esxi-configuration-review`, same section |
| Installed packages (VIBs) and their versions | identical | Medium | Internet | vSphere Lifecycle Manager, Broadcom articles 402978 and 403277 |
| Virtual switch and port group settings: MTU, uplinks, teaming, VLANs; VMkernel settings | identical for the same switch name | Medium | Internet, not read yet | vSphere networking documentation, to fetch |

What rests on the Internet alone:
- The Broadcom article on supported drivers and firmware (315329) and the vSphere Lifecycle Manager articles (402978, 403277) were found in a search on 2026-12-21 and not yet read in full.
- The virtual switch row has no page named yet.
- The rows marked AE hold the statement, but only "identical" for the first twelve. The rules for the EVC row, time servers, name servers and advanced settings are design choices, listed for the author.

Test scenarios:
- T-E2-049a (anywhere, automated by the rules check, to write): every row names a knowledge file that exists, and a row with an Internet source holds a URL and a date.
- T-E2-049b (anywhere, manual review): the author reads the list and the impact levels.

## Where the check sits

### R-E2-050 The check is a configuration step of the cluster flows and leaves the score alone

Milestone: M4.

Why: Cluster Performance (%) is built from the contention of the VMs and does not explain a cause. A difference between hosts is a possible cause of unequal load, so it belongs to the context step of the flows that look for causes ([project/knowledge-rules/flows.md](https://github.com/e1-rahabok/agent-e2/blob/main/project/knowledge-rules/flows.md), order of checks).

Source: DESIGN-2; the author, 2026-12-21, as in R-E2-047.

- Given a cluster with high contention, or a cluster health check
- When the flow reaches its configuration step
- Then the step names the consistency check and its result, and the answer lists the settings that differ with the hosts in each group
- And the score of Cluster Performance (%) and its sub-metrics do not change
- And the Level 1 chart ([`sp5-framework/performance/performance-level-1`](../../ai-knowledge/sp5-framework/performance/performance-level-1.md)) shows "hosts set up differently" as a cause on the arrow from Cluster to ESXi host

Test scenarios:
- T-E2-050a (anywhere, automated by the rules check, to write): the cluster flow's configuration step links the consistency file, and the chart and the steps agree.
- T-E2-050b (anywhere, manual review): the Level 1 chart names the cause on that arrow.
