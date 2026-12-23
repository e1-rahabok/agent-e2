# Health check Level 0: the starting line

## Definition
- There are 2 aspects of health, the present time and the future. Manage both to be proactive.
- Level 0 is the concept map of health. It names no task and no actor. It sits above the pillars; Level 1 maps the objects of one pillar, and Level 2 holds one troubleshooting flow for each object.
- Present Health has three questions, asked in this order: is it up, is it fast, is it safe. Future Health has one: capacity. Capacity always sits under Future Health, in the efficiency group. It is not a fourth step after safe. The order and the reason for each step are in [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks; this file does not restate them.
- Arrow: one meaning, reading order, from a box to the box read next. Present Health leads to the Health group, which leads to Is it up? and Is it fast?; Is it fast? leads to the Risk group, which leads to Is it safe?. Future Health leads to the Efficiency group, which leads to Capacity, which leads to Value. No arrow runs from Is it safe? to Capacity. The one label is Risk, on the arrow from Present Health to Future Health: a good state today does not mean a good state tomorrow.
- Mapping to pillars: Is it up? is availability, Is it fast? is performance, Is it safe? is risk, which is security with compliance, Capacity is capacity and Value is cost and price of the service; both sit in the Efficiency group. Configuration is not drawn: it is read inside each pillar ([`sp5-framework/concepts/health-check`](health-check.md)).
- Risk belongs to the present time although it concerns the future: operations management must anticipate and prevent. So Is it safe? stays under Present Health. Present Health holds two groups, Health (availability, performance) and Risk (security, compliance), drawn as boxes in the chain; Future Health holds Efficiency (capacity, value), drawn as a box above its two pillars.
- Release 1.0 checks performance and capacity on every object, and availability on the cluster only. Security and compliance are a future phase.

## Diagram
```mermaid
%%{init: {"themeVariables": {"edgeLabelBackground": "#ffffff"}, "themeCSS": ".edgeLabel rect, .edgeLabel .labelBkg {fill: #ffffff !important; background-color: #ffffff !important; opacity: 1 !important;}"}}%%
block-beta
  columns 3
  present["<b>Present Health</b>"] space future["<b>Future Health</b>"]
  space space space
  health["<b>Health</b>"] space efficiency["<b>Efficiency</b>"]
  space space space
  up["<b>Is it up?</b>"] space capacity["<b>Capacity</b>"]
  space space space
  fast["<b>Is it fast?</b>"] space value["<b>Value</b>"]
  space space space
  risk["<b>Risk</b>"] space:2
  space space space
  safe["<b>Is it safe?</b>"] space:2
  present -- "Risk" --> future
  present --> health
  health --> up
  up --> fast
  fast --> risk
  risk --> safe
  future --> efficiency
  efficiency --> capacity
  capacity --> value
  classDef blue fill:#e3edf9,stroke:#2a62b0,stroke-width:2px,color:#10264a
  class present,future,health,risk,efficiency,up,fast,safe,capacity,value blue
```

## Relationships
| ID | From | To | Label |
|---|---|---|---|
| `present-future` | Present Health | Future Health | Risk |
| `present-health` | Present Health | Health | none |
| `health-up` | Health | Is it up? | none |
| `up-fast` | Is it up? | Is it fast? | none |
| `fast-risk` | Is it fast? | Risk | none |
| `risk-safe` | Risk | Is it safe? | none |
| `future-efficiency` | Future Health | Efficiency | none |
| `efficiency-capacity` | Efficiency | Capacity | none |
| `capacity-value` | Capacity | Value | none |

## Boxes
The chart boxes show only the name. The table gives the pillar, the question and the meaning of each box.

| Box | Pillar | Question | Meaning |
|---|---|---|---|
| Present Health | none | Is the environment healthy now? | The real, actual state at this time. |
| Future Health | none | Is there enough for the future? | Good today does not mean good tomorrow. It holds Efficiency: capacity and value. |
| Health | none | Is there a problem now? | The group of problems that happened or are still going on: availability and performance. |
| Risk | none | Is a problem likely if nothing is done? | The group of exposure with no incident yet: security and compliance. It belongs to the present time although it concerns the future, because operations management must anticipate and prevent. |
| Efficiency | none | Could the same service run better or cost less? | The group of the future time: capacity and value. It is the work done when there is no problem and no risk. |
| Is it up? | Availability | Is the system up? | The basic check. A system that is down has no performance or security problem, and an attacker cannot enter through a dead gateway. It also covers a full system: with 0% capacity writes fail and the system goes down. |
| Is it fast? | Performance | Is the system performing? | Up does not mean performing. It is troubleshot differently from availability. It reads contention first, then consumption, then context: configuration, known bug and log. Contention is measured here only. |
| Is it safe? | Security | Is the system safe? | Running well does not mean safe. Safe is the question of risk: security and compliance. Not hacked yet is still a danger, and it is called out as the clear and present danger. |
| Value | Value | What do the service cost and the price? | Cost and price of the service, compared with other providers. Part of Efficiency, with Capacity. |
| Capacity | Capacity | Is there enough resource for the future? | Demand can change faster than supply. Capacity reads performance: a system that struggles with its current load cannot take more, so its practical capacity is 0. It sits under Future Health, in the Efficiency group. |

## Next flow of each box
- Present Health: the Health section of the Book, [`sp5-framework/concepts/health-check`](health-check.md).
- Future Health: the Health section of the Book, [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md).
- Is it up?: the Availability pillar, [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks, step Is it up.
- Is it fast?: the Performance pillar, [`sp5-framework/performance/performance-level-1`](../performance/performance-level-1.md).
- Is it safe?: the Security pillar, [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks, step Is it safe. A future phase in release 1.0.
- Health: the Availability and Performance pillars below, [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md), section Health at present time.
- Risk: [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md), section Risk.
- Efficiency: [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md), sections Health in the future time and Efficiency.
- Value: [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md), section Health in the future time.
- Capacity: the Capacity pillar, [`sp5-framework/capacity/capacity-management`](../capacity/README.md).

## Metadata
```yaml
id: sp5-framework/concepts/health-check-level-0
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
object: []
nodes:
- {id: present, name: "Present Health", type: null}
- {id: future, name: "Future Health", type: null}
- {id: health, name: "Health", type: null}
- {id: risk, name: "Risk", type: null}
- {id: efficiency, name: "Efficiency", type: null}
- {id: value, name: "Value", type: null}
- {id: up, name: "Is it up?", type: null}
- {id: fast, name: "Is it fast?", type: null}
- {id: safe, name: "Is it safe?", type: null}
- {id: capacity, name: "Capacity", type: null}
relationships:
- {id: present-future, from: present, to: future, question: "Risk", host_only: false}
- {id: present-health, from: present, to: health, question: "", host_only: false}
- {id: health-up, from: health, to: up, question: "", host_only: false}
- {id: up-fast, from: up, to: fast, question: "", host_only: false}
- {id: fast-risk, from: fast, to: risk, question: "", host_only: false}
- {id: risk-safe, from: risk, to: safe, question: "", host_only: false}
- {id: future-efficiency, from: future, to: efficiency, question: "", host_only: false}
- {id: efficiency-capacity, from: efficiency, to: capacity, question: "", host_only: false}
- {id: capacity-value, from: capacity, to: value, question: "", host_only: false}
internal_derive:
- sp5-framework/concepts/health-check
- sp5-framework/concepts/health-risk-efficiency
related:
- sp5-framework/performance/performance-level-1
- sp5-framework/capacity/capacity-management
source:
  document: Knowledge base
  path: 'Health Check.drawio, 2026-12-22'
corrections: []
review_notes:
- "Boxes table, Pillar and Question columns, Definition line on no task and no actor, and the gloss on the Risk arrow: confirm the wording with the owner of the drawing."
- "Definition, mapping to pillars: confirm that Present Health is availability, performance and security (compliance included), and that Configuration and Efficiency stay out of Level 0."
status: draft
```
