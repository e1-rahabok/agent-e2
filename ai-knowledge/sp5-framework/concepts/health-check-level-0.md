# Health check Level 0: the starting line

## Definition
- Level 0 is the starting line of every health check. It sits above the pillars: it names the two aspects of health and the four questions that cover them, in the order they are asked. Level 1 (one map for each pillar) and Level 2 (one flow for each object) come after it.
- The author's words for the whole diagram: "There are 2 aspects of health. The present time, and the future. Real and Risk. Actual and Potential. You need to manage both as you need to be proactive."
- Arrow: from the question you ask first to the one you ask next. The label on the arrow from Present Health to Future Health is the author's: Risk.
- Present Health holds three questions in a fixed order: is it up, is it fast, is it safe. Future Health holds one: capacity. The order is the order of [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks.
- Claude's reading, for the author to confirm: the three questions under Present Health are availability, performance and security, and Capacity is the pillar of Future Health. Configuration and Compliance, which [`sp5-framework/concepts/health-risk-efficiency`](health-risk-efficiency.md) also puts under risk, are not drawn here because the author's drawing does not show them. Efficiency is not drawn either.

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
The chart boxes show only the name. The author's words for each box are here, unchanged.

| Box | The author's words |
|---|---|
| Present Health | No text of its own in the drawing. The sentence over the whole drawing, "There are 2 aspects of health. The present time, and the future. Real and Risk. Actual and Potential. You need to manage both as you need to be proactive.", is quoted in Definition. Claude's reading: Present Health is the real, actual aspect. |
| Future Health | "Just because all is good today, doesn't mean it will be good tomorrow. Is there a risk?" |
| Is it up? | "This is the basic. If system is down, you do not have performance or security problem. The hacker cannot enter your company as your gateway is dead." |
| Is it fast? | "Just because a system is up, does not mean it's performing. Performance troubleshooting is different to availability troubleshooting. Performance uses 3 types of metrics (contention as primary, consumption as secondary, and context as informational)" |
| Is it safe? | "Just because it's up and running well, doesn't mean it's secure. While you may not be hacked yet, it's a real and present danger." |
| Capacity | "Is it sufficiently resourced for future, as demand can change faster than supply." |

## Next flow of each box
- Is it up?: availability flows ([`sp5-framework/concepts/health-check`](health-check.md), Availability checks).
- Is it fast?: the Level 1 map of the performance pillar, [`sp5-framework/performance/performance-level-1`](../performance/performance-level-1.md).
- Is it safe?: the security checks of the health check; no map yet.
- Capacity: [`sp5-framework/capacity/capacity-management`](../capacity/README.md).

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
- "Definition, Claude's reading: confirm that Present Health is availability, performance and security, and that Configuration, Compliance and Efficiency stay out of Level 0."
status: draft
```
