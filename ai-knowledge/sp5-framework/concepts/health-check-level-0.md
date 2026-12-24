# Health check Level 0: the starting line

## Definition
- Health has two times, present and future. Manage both to be proactive.
- Level 0 is the concept map of health. It names no task and no actor. It sits above the pillars; Level 1 maps the objects of one pillar, and Level 2 holds one troubleshooting flow for each object.
- Present Health, now: reality, the actual state. Three questions, asked in this order: 1. Is it up? Availability Management. 2. Is it fast? Performance Management. 3. Is it safe? Security and Compliance Management.
- Future Health, in the future: risk, the potential. One question: Will it be enough? Capacity Management.
- Arrow: one arrow, from Present Health to Future Health.
- Is it safe? stays under Present Health: see the Note.
- The order and the reason for each step are in [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks; this file does not restate them.
- Configuration is not drawn: it is the fifth check of a health check, below the drawing ([`sp5-framework/concepts/health-check`](health-check.md)).
- Release 1.0 checks performance and capacity on every object, and availability on the cluster only. Security and compliance are a future phase.

## Diagram
```mermaid
flowchart LR
  subgraph PH["Present Health"]
    direction TB
    N["Now"]
    RA["Reality.<br>Actual."]
    ST["1. Is it up? Availability Management.<br>2. Is it fast? Performance Management.<br>3. Is it safe? Security and Compliance Management."]
    N --- RA --- ST
  end
  subgraph FH["Future Health"]
    direction TB
    T["Future"]
    RP["Risk.<br>Potential."]
    CA["Will it be enough?<br>Capacity Management."]
    T --- RP --- CA
  end
  PH ==> FH
  classDef note fill:none,stroke:none
  class RA,RP note
```

## Relationships
| ID | From | To | Label |
|---|---|---|---|
| `present-future` | Present Health | Future Health | none |

## Columns
The drawing has two columns. The table gives the time and the state of each.

| Column | Time | State |
|---|---|---|
| Present Health | Now | Reality. Actual. |
| Future Health | Future | Risk. Potential. |

## Steps
The steps of each column, in drawing order. The table gives the pillar and the meaning of each.

| Column | Step | Question | Management | Meaning |
|---|---|---|---|---|
| Present Health | 1 | Is it up? | Availability Management | The basic check. A system that is down has no performance or security problem, and an attacker cannot enter through a dead gateway. It also covers a full system: with 0% capacity writes fail and the system goes down. |
| Present Health | 2 | Is it fast? | Performance Management | Up does not mean performing. It is troubleshot differently from availability. It reads contention first, then consumption, then context: configuration, known bug and log. Contention is measured here only. |
| Present Health | 3 | Is it safe? | Security and Compliance Management | Running well does not mean safe. Not hacked yet is still a danger. |
| Future Health | none | Will it be enough? | Capacity Management | Demand can change faster than supply. Good today does not mean good tomorrow. Capacity reads performance: a system that struggles with its current load cannot take more, so its practical capacity is 0. |

## Note
Risk is associated with the present despite being in the future as we want to be proactive. The acid test that operations management exist is you are able to anticipate and prevent. If you are just reactive, there is no management.

## Next flow of each step
- Present Health: the Health section of the Book, [`sp5-framework/concepts/health-check`](health-check.md).
- Future Health: the Health section of the Book, [`sp5-framework/concepts/health-check`](health-check.md).
- Is it up?: the Availability pillar, [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks, step Is it up.
- Is it fast?: the Performance pillar, [`sp5-framework/performance/performance-level-1`](../performance/performance-level-1.md).
- Is it safe?: the Security pillar, [`sp5-framework/concepts/health-check`](health-check.md), section Order of checks, step Is it safe. A future phase in release 1.0.
- Will it be enough?: the Capacity pillar, [`sp5-framework/capacity/capacity-management`](../capacity/README.md).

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
- {id: capacity, name: "Will it be enough?", type: null}
relationships:
- {id: present-future, from: present, to: future, question: "", host_only: false}
internal_derive:
- sp5-framework/concepts/health-check
related:
- sp5-framework/performance/performance-level-1
- sp5-framework/capacity/capacity-management
source:
  document: Knowledge base
  path: 'Health.drawio'
corrections: []
review_notes:
- "The drawing writes 'Is is up?'; the file reads 'Is it up?'. Confirm with the owner of the drawing."
- "The drawing does not place Configuration. It is the fifth check of a health check, after capacity."
status: draft
```
