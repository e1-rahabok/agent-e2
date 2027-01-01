# <Object>: performance health check

<!-- The shape is in project/knowledge-rules/flow-standard.md, section The performance health check of an object. The same page states what an arrow and a step number mean. -->

## Purpose
- Prevents slowness of one <object>. No user complains and no problem is known.
- It is the performance check of `<object>-health-check`, which covers the other pillars.
- If users say that it is slow, open `<slow flow id>`, which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 <score>"]
    S13["1.3 <technology> problem"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the score"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 <setting>"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 -->|performance alert| T["<slow flow title>"]
  S12 -->|not green| T
  S13 -->|problem| T
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Say that the object is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked.

### 1. Rule out a problem
Read only the first phase of each technology flow, and do not open the flows that it names. If a step finds a problem, open the slow flow once. Then do phases 2 to 4 of this flow.

1.1 Active alerts (<object>).
   - If an alert is about performance, open the flow → `<slow flow id>`.

1.2 <Score> (<object>).
   - If it is not green, open the flow → `<slow flow id>`.

1.3 <Technology> problem (<object>).
   - Read phase 1 of `<technology flow id>`, the phase Problem. It names the readings and their limits.
   - If a reading leads to the next phase of that flow, there is a problem. Open the flow → `<slow flow id>`.

### 2. Early signs
Do this phase in every case. Where no limit is named, report the trend and give no number as a limit.

2.1 Trend of the score (<object>).
   - Compare the present value of <score> with the median of a longer period, by the row <row>.

### 3. Settings
Do this phase in every case.

3.1 <Setting> (<object>).
   - Read <setting>.
   - If <condition>, it is a finding. Advise the VMware admin to <change>. See `<file that explains it>`.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check, and the last month on a first check.

4.1 vCenter tasks (<object>).
   - Search the vCenter tasks for <changes>, and for every task that ended in error.

4.2 vCenter events (<object>).
   - Search the vCenter events for <what can happen to the object>, and for an event that repeats. Leave out <the harmless events>.

4.3 Logs (<object>).
   - Search <the log of the object, or of the components that act for it> for errors and warnings that are new or more frequent. A hit is unlikely.

4.4 Known bugs (<object>).
   - Search the Broadcom knowledge base for performance bugs of <versions>.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.

## Misconceptions
- Wrong choice of step or reading of the check → correct choice. Only a line that fixes a wrong step choice in this check.

## Metadata
```yaml
id: vsphere/object-types/<object>/<object>-performance-health-check
retriever_guide: health-check
scope: vsphere
technology: [cpu, memory, storage, network]
pillar: [performance]
product: [vsphere, vcf-operations]
object: [<ManagedObjectType>]
steps: []                          # phase: rule-out, early-sign, setting, change
internal_derive: []                # the files that the steps link
related: [<slow flow id>, <object>-health-check]
source:
  document: <document name, version, revision>
  path: <heading path and pages>
corrections: []
review_notes: []
status: draft
```
