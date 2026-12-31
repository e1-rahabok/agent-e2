# <Object type> is slow

<!-- A Level 2 flow of an object type (R-E2-105; project/knowledge-rules/flow-standard.md, rule 3). Seven section names in one order: Alerts, Guest OS, Performance (%), Metrics, Scope, Configuration, Events, logs and known bugs. Leave out a section that has no step for the object, and number the rest with no gap. Guest OS is the VM's. Scope is every object's but a VM's and a distributed switch's. Configuration is every object's but a VM folder's. Metrics is every object's but a VM folder's. Performance (%) is every object's but a resource pool's, a datastore's, a port group's and a distributed switch's. The rules check fails a name, an order or a gap that differs. Every section runs in every case, so no arrow joins two sections. -->

## Symptom
- What is observed, on which object, and what sends a reader to this flow instead of the flow of its parent or its children.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Score["2. Performance (%)"]
    S21["2.1 <Object> Performance (%)"]
  end
  subgraph Metrics["3. Metrics"]
    S31["3.1 Check CPU of the <object>"]
    S32["3.2 <Metric that is no technology's>"]
  end
  subgraph Scope["4. Scope"]
    S41["4.1 Am I alone?"]
  end
  subgraph Config["5. Configuration"]
    S51["5.1 <Setting>"]
  end
  subgraph Events["6. Events, logs and known bugs"]
    S61["6.1 Events and tasks of known impact"]
    S62["6.2 Catch-all events and tasks"]
    S63["6.3 Log"]
    S64["6.4 Known bugs"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S41 ~~~ S51 ~~~ S61 ~~~ S62 ~~~ S63 ~~~ S64
  click LS31 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/<technology flow id>.md" "<Object> CPU slow" _blank
  S31 -->|always| LS31(["Details: <Object> CPU slow"])
  class LS31 detail
```

## Checks
Steps of one section, such as 3.1 and 3.2, are independent: do them together. A longer number is a follow-up: 6.1.1 follows 6.1 only.

### 1. Alerts

1.1 Active alerts (<object>).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the object and the objects it depends on.

### 2. Performance (%)
Do this phase in every case.

2.1 <Object> Performance (%) (<object>).
   - Read the score and its colour band. It does not end the flow.

### 3. Metrics
Do this phase in every case.

3.1 CPU slow (<object>).
   - Open the flow → [`<technology flow id>`](<relative path>).

### 4. Scope
Do this phase in every case.

4.1 Am I alone? (<object>).
   - Reading, the group test and the six readings: [`sp5-framework/performance/am-i-alone`](<relative path>/sp5-framework/performance/am-i-alone.md).
   - The check is the first step of this section (R-E2-103).

### 5. Configuration
Do this phase in every case.

5.1 <Setting> (<object>).
   - Read <setting>.

### 6. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps of R-E2-059: the catch-all events and tasks, the log and the known bugs. Every object but a VM follows this order. The log source, the search words and the bugs to look for are the object's own, and an object with no log of its own names the log that records its changes. VM slow closes in the order of R-E2-066.

6.1 Events and tasks of known impact (<object>).
   - One step for each search whose impact is documented.

6.2 Catch-all events and tasks (<object>).
   - VCF changes whose impact an expert must read.

6.3 Log (<object>).
   - The log of the object, or the log that records its changes.

6.4 Known bugs (<object>).
   - Search the Broadcom knowledge base.

<!-- The `steps` data: phase `entry` for Alerts and Guest OS, `problem` for Performance (%) and Metrics, `cause` for Scope, Configuration and the known events and tasks, `closing` for the catch-all events and tasks, the log and the known bugs. The technology flows return to the first step of the section after Metrics that holds a cause: Scope where the object has one, otherwise Configuration (R-E2-068). Run python3 project/tools/flow_numbers.py --write, then python3 project/tools/rules_check.py. -->

## Metadata
```yaml
id: vsphere/object-types/<object>/<object>-slow
retriever_guide: troubleshooting
scope: vsphere
technology: [cpu, memory, storage, network]
pillar: [performance]
product: [vsphere]
object: [<ObjectType>]
steps: []                          # one entry for each step, by the phases above
internal_derive: []
related: []
source:
  document: <document name, version, revision>
  path: <heading path and pages>
corrections: []
review_notes: []
status: draft
```
