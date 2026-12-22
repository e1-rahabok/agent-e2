# Health check Level 0: the starting line

## Definition
- Author's words: there are 2 aspects of health, the present time and the future. Real and Risk. Actual and Potential. Manage both to be proactive.
- Level 0 is the concept map of health. It names no task and no actor (Claude's reading). It sits above the pillars; Level 1 maps the objects of one pillar, and Level 2 holds one troubleshooting flow for each object.
- Present Health has three questions, asked in this order: is it up, is it fast, is it safe. Future Health has one: capacity. The order matches [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks.
- Arrow: from one question to the next one asked. The one label is Risk, on the arrow from Present Health to Future Health: the author's box text reads "just because all is good today, doesn't mean it will be good tomorrow".
- Mapping to pillars (Claude's reading, to confirm): Is it up? is availability, Is it fast? is performance, Is it safe? is security, Capacity is capacity. Configuration, Compliance and Efficiency are not drawn; [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md) places the first two under risk.

## Diagram
```mermaid
%%{init: {"themeCSS": ".edgeLabel, .edgeLabel p, .edgeLabel span, .labelBkg {background-color: transparent !important;} .edgeLabel rect {fill: transparent !important; opacity: 0 !important;}"}}%%
flowchart TD
  present["<b>Present Health</b>"]:::blue
  future["<b>Future Health</b>"]:::blue
  up["<b>Is it up?</b>"]:::blue
  fast["<b>Is it fast?</b>"]:::blue
  safe["<b>Is it safe?</b>"]:::blue
  capacity["<b>Capacity</b>"]:::blue
  present -->|"Risk"| future
  present --> up
  up --> fast
  fast --> safe
  future --> capacity
  classDef blue fill:#e3edf9,stroke:#2a62b0,stroke-width:2px,color:#10264a
```

## Relationships
| ID | From | To | Label |
|---|---|---|---|
| `present-future` | Present Health | Future Health | Risk |
| `present-up` | Present Health | Is it up? | none |
| `up-fast` | Is it up? | Is it fast? | none |
| `fast-safe` | Is it fast? | Is it safe? | none |
| `future-capacity` | Future Health | Capacity | none |

## Boxes
The chart boxes show only the name. Meaning is the author's text of the box. The Pillar and Question columns are Claude's reading, to confirm with the author.

| Box | Pillar (Claude's reading) | Question (Claude's reading) | Meaning (author's text) |
|---|---|---|---|
| Present Health | none | Is the environment healthy now? | Real. Actual. The present time. |
| Future Health | none | Is there a risk? | Just because all is good today, it does not mean it will be good tomorrow. Is there a risk? Risk and potential. |
| Is it up? | Availability | Is the system up? | The basic check. A system that is down has no performance or security problem, and an attacker cannot enter through a dead gateway. |
| Is it fast? | Performance | Is the system performing? | Up does not mean performing. Performance troubleshooting differs from availability troubleshooting. Performance reads three metric types: contention (primary), consumption (secondary), context (informational). |
| Is it safe? | Security | Is the system secure? | Up and running well does not mean secure. Not being hacked yet is still a real and present danger. |
| Capacity | Capacity | Is there enough resource for the future? | Demand can change faster than supply. |

## Next flow of each box
All links below are Claude's proposal, pending the author's confirmation.
- Present Health: the Health section of the Book, [`sp5-framework/concepts/health-check`](health-check.md).
- Future Health: the Health section of the Book, [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md).
- Is it up?: the Availability pillar, [`sp5-framework/concepts/health-check`](health-check.md), section Availability checks.
- Is it fast?: the Performance pillar, [`sp5-framework/performance/performance-level-1`](../performance/performance-level-1.md).
- Is it safe?: the Security checks of [`sp5-framework/concepts/health-check`](health-check.md).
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
- {id: up, name: "Is it up?", type: null}
- {id: fast, name: "Is it fast?", type: null}
- {id: safe, name: "Is it safe?", type: null}
- {id: capacity, name: "Capacity", type: null}
relationships:
- {id: present-future, from: present, to: future, question: "Risk", host_only: false}
- {id: present-up, from: present, to: up, question: "", host_only: false}
- {id: up-fast, from: up, to: fast, question: "", host_only: false}
- {id: fast-safe, from: fast, to: safe, question: "", host_only: false}
- {id: future-capacity, from: future, to: capacity, question: "", host_only: false}
internal_derive:
- sp5-framework/concepts/health-check
- sp5-framework/concepts/health-risk-efficiency
related:
- sp5-framework/performance/performance-level-1
- sp5-framework/capacity/capacity-management
source:
  document: Knowledge base
  path: 'Health Check.drawio, the author, 2026-12-22'
corrections: []
review_notes:
- "Next flow of each box, all six links: Claude's proposal, pending the author's confirmation."
- "Boxes table, Pillar and Question columns, and Definition line on no task and no actor: Claude's reading, pending the author's confirmation."
- "Definition, mapping to pillars (Claude's reading): confirm that Present Health is availability, performance and security, and that Configuration, Compliance and Efficiency stay out of Level 0."
status: draft
```
