# Proposal: place of the check Am I alone

For the author. Not indexed. The reasons behind the new place rule of [R-E2-103](requirements/flow-structure.md), the way the check judges "alone" and the place of its text (Question 5). The specification pull requests that hold this file write the rule; they change no flow. Builds start with the CPU flows.

## Findings of the review

- The check sits inside phase 1, Problem, as step 1.2.1 of [VM CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md). Whether a VM has a problem does not depend on its siblings, so the check does not belong to the phase that measures the problem.
- Step 1.1 (Consumption) has no arrow to the check. Only step 1.2 has one, labelled "a counter is not green".
- "Alone" is not a threshold. Problems come in ranges, so the reading is grey. The current text counts "several siblings above the row" and gives four own-cause cases joined by "or".
- If the siblings are affected, the cues move to what they share: a common parent, or common settings. The current text names only the parent.

All four points are right on the merged flows. The reason for today's place: the CPU review proposed it, and the author approved the proposal in the batch of all proposals. It follows the first rule of R-E2-103, "one step reads the counters, so the check is its follow-up". That rule treats the check as part of reading the problem.

## Proposal in one view

- The check becomes the one step of its own phase, "2. Am I alone?", between Problem and Cause. ESXi CPU slow and VM Memory slow already have this shape.
- Every Problem step that finds a contention or speed effect has an arrow to that phase. A consumption, size or placement finding has none.
- The phase reads the siblings as a spread, not as a count, and gives one of six readings. Each reading has a defined hand-off.
- A reading never switches off the object's own Cause phase on its own: "alone" does not clear the parent, and "not alone" does not clear the object.

## Question 1: where the check sits

- **A. Keep and add arrows.** The check stays a follow-up of the step that reads the counter (1.2.1), plus an arrow from 1.1.
  - For: smallest change.
  - Against: the check stays in phase 1, so point 1 stays unanswered.
- **B. Own phase between Problem and Cause (recommended).** Phase 2 "Am I alone?" holds the one step 2.1. Cause is phase 3.
  - For: Problem only measures. The branch has its own box in the chart. ESXi CPU slow has this shape today.
  - Against: every step after phase 1 is renumbered in three more CPU flows, and in each file that cites those numbers.
- **C. First step of the Cause phase.** As in the Level 2 flows.
  - For: one phase fewer.
  - Against: the Cause phase of a Level 3 flow runs only on an own cause, while its first step would run always. The two rules clash.
- **D. Own phase in the Level 2 flows too.** Datastore, port group and VM insufficient resources get a phase between Problem and Cause.
  - For: one shape everywhere.
  - Against: it changes the four-phase order of every Level 2 flow ([flow-standard.md](knowledge-rules/flow-standard.md), rule 3) for no gain, since their check already follows the problem steps.

Recommendation: B for the Level 3 flows (technology flows and the Guest OS flows), and the Level 2 flows keep 3.1 or 2.1 as merged. Reason: B answers point 1 directly and costs the least among options that do.

What leads in under B:

- Every step of phase 1 that finds a contention or speed effect gets an arrow to phase 2. A step that finds nothing, or hands off before any sibling reading is meaningful, gets none.
- A result about the size or placement of this object, such as a wide VM or remote memory, may still go straight to the Cause step that reads it. These readings differ between siblings by design, so a comparison proves nothing. The flow lists each such arrow.
- The phase condition names each step that leads in, as VM Memory slow does today.

## Question 2: which Problem steps lead in

R-E2-103 excludes consumption (VM CPU Run, Usage below Run) from the counters of the check. The author asked that step 1.1 lead to the check, and then ruled on the Run reading.

Rule of the Triple See Method: a parent changes the contention of its children and never their consumption. An ESXi host cannot raise VM CPU Run. So a consumption reading is never compared with siblings to find a parent cause.

Result for step 1.1 of VM CPU slow:

- Usage below Run (lost speed): leads in. It is a speed effect of the host, so siblings can share it. The check reads the same finding on the other VMs of the host. Not alone: ESXi CPU slow, as merged. Alone: ESXi CPU slow stays open too, because alone does not clear the host.
- Run above 95% (vCPUs full): does not lead in. It shows the demand of this VM, whatever its siblings show. The hand-off stays as merged: "Does this VM need more vCPUs?".
- Remote memory or a wide VM: does not lead in. It is the placement or size of this VM. The arrow to the Cause step VM size and NUMA stays as merged.
- Step 1.2 (Contention): leads in, as today.

So the lead-in rule is: a Problem step leads to the check when it finds a contention or speed effect that a parent can cause. A consumption, size or placement finding does not. This keeps the exclusion of R-E2-103 and adds the speed finding of step 1.1, which the exclusion text already allows for "a reading that opens the parent's flow".


## Question 3: how "not alone" is judged

The current step counts siblings above a row. The proposal replaces the count with a reading of a spread. The text of the step gives no count and no percentage.

The model does these five things, in order:

1. Take the same counter, with the same row and the same period, for every sibling. Leave out an idle sibling: counter green and consumption low. A blocked sibling stays in.
2. Place each sibling, and this object, on the levels of the row: green, first level, second level or worse. A sibling just under the line and one far over it differ.
3. Decide whether the affected siblings form a group (the test below).
4. Look for what the affected siblings share and the unaffected ones do not:
   - first a parent: host, pool, datastore, port group, cluster, as R-E2-103 lists them;
   - then a setting that a Cause step of this flow reads: limit, shares, size, affinity, policy, version. The Cause step then reads that setting on all affected siblings, not on this object only;
   - then the time: the same start and the same shape in the slow period.
5. Give one reading from the list below.

### The test for a group

A share of the siblings cannot define a group. Two of three is 67% and small. Fifty of 1,000 is 5% and may be normal. Other fields reach the same result:

- Outlier tests compare a unit with the spread of the others, using the median and the median absolute deviation, which a few extreme values do not distort. The usual cut is a modified z-score of 3.5. An ordinary z-score cannot flag anything in a set of fewer than 12 values ([Oracle documentation](https://docs.oracle.com/en/cloud/saas/freeform/ffuuu/insights_metrics_MODIFIED_Z_SCORE.html), [R package documentation of the Iglewicz and Hoaglin test](https://rdrr.io/github/fosterlab/modern/man/iglewicz_hoaglin.html)).
- Cluster detection in public health asks whether a count exceeds what the background rate gives by chance, and whether the cases concentrate in one place or time. It names the "small numbers problem": a count from a small set is unstable ([review in PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC2838429)). The scan statistic searches for the window with the strongest concentration, and daily runs raise false alarms unless the bar is stricter ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3018432)).

The proposal takes three tests from them. A group needs all three:

1. **Excess over the background.** The background is the share of non-idle siblings of this type that are above the first level of the row on a normal day of this fleet. A group has more affected siblings than the background gives by chance. Examples with a background of 5%:
   - 2 of 3: a chance of about 0.7%. Unusual.
   - 3 of 10: about 1%. Unusual. 2 of 10: about 9%. Not unusual.
   - 10 of 100: about 3%. Unusual.
   - 50 of 1,000: about 52%. Normal, so no group. At a background of 1% the same 50 are far beyond chance.
2. **Concentration.** The affected siblings sit under one parent or one sub-parent, or share one setting, more than the unaffected ones do. Fifty affected VMs spread evenly over all hosts are no group of the host. Forty on one host of 60 VMs are.
3. **Same time.** They start within the same window of the slow period.

In a set of more than five, most siblings is tested first, on the levels of the row alone: more than half of the siblings that count are above the first level. It needs no history, and it is the costliest case to miss, so no spread test can hide it. Where the background is unknown, the fallback places the siblings on the levels of the row and takes two or more siblings at a level above that of most others as an excess. The deviation from the median is not used: it is 0 when most siblings sit at one level. In a large set the concentration test carries the group: two or more affected siblings among hundreds are a group only when they sit under one sub-parent or share one setting more than the others do.

Small sets (up to 5 non-idle siblings) give a weak reading whatever share is affected, so this rule wins over "most siblings" (3 of 5 is a weak group), and the flow says that the sample is small. With a shared parent, the parent's flow opens and the own Cause phase runs too: a wrong reading costs one flow, and a missed shared cause costs hours. With a shared setting and no shared parent, the reading is the group with a shared setting, and the parent's flow stays closed.

Readings and what each leads to:

- **Alone:** no sibling above the first level, or no group by the test.
  - Hand-off: none. Own Cause phase: runs.
- **Weak group:** a small set, with excess and a shared parent.
  - Hand-off: the shared parent's flow. Own Cause phase: runs too.
- **Outlier in a group:** a group by the test, and this object is clearly worse (a higher level, or far above the median of the group).
  - Hand-off: the shared parent's flow. Own Cause phase: runs too, since two causes can be true.
- **Group with a shared parent:** a group by the test, under one parent or sub-parent.
  - Hand-off: that parent's flow. Own Cause phase: runs when the parent's flow finds no cause, or a cause that does not explain this object's level.
- **Group with a shared setting:** a group by the test that differs from the rest in a setting.
  - Hand-off: none. Own Cause phase: runs, and the Cause step that reads the setting also reads it on the affected siblings.
- **Most siblings:** in a set of more than five, more than half of the siblings that count are above the first level.
  - Hand-off: the shared parent's flow. Own Cause phase: runs only when the parent's flow finds no cause.

Changes against today:

- "Clearly worse" no longer chooses between a hand-off and an own cause. It lets both run.
- A shared setting is a new reading. Today the step knows only a parent.
- The test replaces the word "several". A set is a group by excess over the background, concentration and time. A small set is a weak group.
- Timing is a new cue. It matters most when a problem with one start time reaches several children.

Open question for the author: where does the background rate come from? It is Q-E2-279 in [author-questions.md](author-questions.md). The recommendation is the history of the same row in VCF Operations over the previous weeks, with the level fallback when the history is short.


## Question 4: what the change costs

Scope of the rollout, as the author asked: the CPU flows first, other areas later.

### CPU files that change

- [VM CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md)
  - Today: the check is 1.2.1. Phases: 1 Problem, 2 Cause, 3 Other Wait.
  - After: phase 2 "Am I alone?" with step 2.1. Cause becomes phase 3 and Other Wait phase 4. Arrows from 1.1 and 1.2. The step text is rewritten for the six readings.
- [ESXi CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md)
  - Today: phase 2 already holds the check. It reads Ready, Co-Stop, Overlap, Other Wait and speed on the other hosts.
  - After: phase numbers stay. Step 2.1 gets the six readings. Its entry condition and the arrow from step 1.2 (Host speed) stay.
- [Resource pool CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md)
  - Today: the check is 1.1.1. Cause is phase 2.
  - After: phase 2 "Am I alone?" with step 2.1. Cause becomes phase 3.
- [Guest OS CPU queue high](../ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md)
  - Today: the check is 1.1.1. Step 1.2 follows it. Cause is phase 2.
  - After: phase 2 "Am I alone?" with step 2.1. Per vCPU time (1.2) stays in phase 1, because it measures the problem. Cause becomes phase 3.

### CPU files that stay as merged

- [Cluster CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md): the cluster has no parent, so it has no check.
- Every other step of the four files above keeps its text, except the cited step numbers and the arrows named above. Step 3.1.1 of VM CPU slow (ESXi build, in review in the Other Wait build check) keeps its text and becomes 4.1.1.
- Decision trees and the VM slow flow: no change. VM slow opens VM CPU slow and cites no number of it.
- The hand-offs of each flow keep their targets. No flow gains or loses a hand-off, except the new reading "group with a shared setting", which has none.

### Other files that follow

- [flow-structure.md](requirements/flow-structure.md), R-E2-103: place rule, the consumption exclusion, the six readings. Written first, before any flow changes.
- [flow-standard.md](knowledge-rules/flow-standard.md) rule 8, the template [troubleshooting.md](templates/troubleshooting.md), and this plan's [sibling-check-plan.md](sibling-check-plan.md).
- `rules_check.py`, function `sibling_step_problems`: a Level 3 flow needs the check in a phase of its own, unless it is on the list `sibling_follow_up` of `rules_check_values.yaml`. The list holds the 12 flows not yet moved, and each batch removes its flows. A listed flow whose check is already in its own phase fails until it is removed. Windows slow and Linux slow stay on the list for good. A Level 2 flow needs the check as the first step of its cause phase.
- `test_other_wait.py` and its fixture `fixtures_vm_cpu_slow_chart.txt`: paths from 1.2 to phases 2 and 3 become paths through 2.1.
- Flows that cite a renumbered step of a CPU flow: the three CPU flows above, [VM needs more vCPUs](../ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md), and any file that `rules_check.py` finds with a missing step. The builder lists them from the check, not from this file.

### Order of the CPU rollout

1. Specification pull request: R-E2-103, flow-standard.md, the template, `rules_check.py` and its test. No flow changes. QA reads it.
2. After the Other Wait build check (pull request 810) merges: one build pull request for the four CPU flows and the files that cite them. VM CPU slow and the build check change the same step, so they do not run in parallel.
3. QA runs the scenarios on the four flows, then the CPU batch is final.
4. Later batches, one pull request each: storage, network, Guest OS (Guest OS memory pressure, Windows slow, Linux slow), memory. The Level 2 flows (datastore slow, port group slow, VM starved in a DRS cluster) change only the step text. They have no entry on the list, so QA reads them by hand. Windows slow and Linux slow stay as follow-ups, with new step text only.

Count across the 27 troubleshooting flows (17 have the check today):

| Group | Files | Change under B |
|---|---|---|
| CPU Level 3 with the check | 4 | built first |
| Memory, storage, network Level 3 | 7 (1 already in its own phase) | 6 follow-ups move to an own phase; 1 gets new step text only |
| Guest OS (Windows slow, Linux slow, memory pressure) | 3 | 1 moves (memory pressure); 2 change text only |
| Level 2 (datastore, port group, VM insufficient resources) | 3 | step text only |
| No check (cluster, distributed switch, folder, health checks, trees) | 10 | none |

### Retrieval check

- Today's main, BM25 only: 255 of 291 questions complete, reading set recall 96%, main file missing in 0 of 291. The workspace floor is 255 of 291 and 1001 of 1044 needed files found.
- Expected effect: small. A flow that is not read whole gives matching steps of its Checks section (R-E2-097). Moving the check into its own phase changes where the lines sit and adds a phase title that two flows already have, so no new vocabulary enters. The step text grows by the readings table.
- Each batch runs the check before and after, and reports both. A drop below the floor stops that batch.

## Question 5: where the reading text lives

Finding: the CPU build (agent-e2 pull request 812) put the group test and the six readings into the "Am I alone?" step of each flow. The step grew by about 200 tokens in each of the four flows, and the retrieval check fell from 255 to 252 of 291 questions and from 1,001 to 997 of 1,044 needed files, below the floor of 255 and 1,001. The reading set of the CPU questions is full: 31,800 to 32,000 of 32,000 tokens, so what one file adds pushes the last file of the last tier out. The questions lost were 0260, 0261 (Guest OS CPU queue high), 0377 (VM CPU slow and ESXi CPU slow) and 0438 (Resource pool CPU slow). The same text would be copied 13 more times in the other batches, and a question that reads two flows (0377, 0438) would carry it twice.

Options:
- **A. Keep the text in every flow and shorten it.** For: no new file, no change to the reading plan. Against: the text is the same in 17 flows and goes stale in some of them; the saving is small, because the test needs about 400 tokens, and none of it can be cut without cutting the rule.
- **B. One shared file, linked from each step (recommended).** The file [`sp5-framework/performance/am-i-alone`](../ai-knowledge/sp5-framework/performance/am-i-alone.md) holds the test and the six readings. Each step keeps what differs in its object and links the file. The reading plan gives the file after the first flow whose step it reads. For: the text is written once, a question that reads several flows pays for it once, and the 13 later flows start with the short form. Against: a question that reads one flow pays about the same as with A, and the plan needs one new rule.
- **C. Put the test in the parent flows only.** For: no new file. Against: a child flow no longer says how to read the siblings, and a flow read by its steps loses the rule.

The shared file must be read whenever a step is read, or the step has no test. A link is not enough: the plan follows links only from some tiers (the mechanism tier from the flow, the named files and the top two hits; the related tier from the top hits, the named files and the claims) and within a count for each file, so a flow that the plan reached another way does not bring a file that it links. So the plan gives the file as the companion of the step (R-E2-103). The file is kept out of search and out of the related tier, because its words (group, siblings, share, setting) are common and a new file with them can take a place of the top hits that a file the question needs holds today.

What each consumer loses or gains:
- the model: reads the test once, in the same words, in every flow; loses nothing, as long as the plan gives the file; a flow read alone (such as in a link from an answer) shows its step without the test, and the step says where it is
- the author as reviewer: reads one file for the test and the flow's step for what is specific; the requirement stays the master and QA compares the two
- the code: `reading_plan.py` gains the companion rule, and `rules_check.py` gains the checks of T-E2-103f
- isvara.io: the file is a page of the knowledge base like any other, and the export carries it

Measure, on a scratch build of the four CPU flows with the file (not committed; the build is the builder's):

| Build | Questions complete (floor 255) | Needed files found (floor 1,001) |
|---|---|---|
| main | 255 | 1,001 |
| main with the file only | 255 | 1,001 |
| pull request 812 (text in each flow) | 252 | 997 |
| scratch, file of 651 tokens, steps cut | 255 | 1,000 |
| scratch, file of 512 tokens | 254 | 999 |
| scratch, file of 429 tokens | 254 | 999 |

Reading of the table: the shared form recovers questions 0260 and 0438 at once and brings the result next to the floor. It does not reach it by itself: the order of the files in the last tier changed with the wording of the flows, and question 0377 (needs ESXi host utilization and VM CPU ready, which sit at the end of the more tier) and question 0261 move in and out with it. So the builder must tune the wording of the steps against the check, and the requirement keeps the floor as the gate. The floor is not lowered, and no knowledge is cut: the steps keep every counter, hand-off and setting of the merged flows.

Order of the work after this pull request:
1. This pull request: R-E2-103, flow-standard.md rule 8, the template, `rules_check.py` with its values and test, the file itself, and this section. No flow changes. No harness code: the companion rule is the builder's.
2. Builder: the companion rule in `reading_plan.py` with T-E2-103g, then the CPU build rebased on it: the four flows with the short step, removed from `sibling_text_pending`.
3. QA runs T-E2-103c to T-E2-103h.
4. The other 13 flows move in their batches, each with the short step.

## Recommendation

- Accept B for the Level 3 flows, the lead-in rule of Question 2, and the group test and six readings of Question 3.
- Answer Q-E2-279: the source of the background rate. The recommendation is the history of the same row, with the level fallback.
- Build the CPU batch first, as in the order above.
- Write the group test and the six readings once, in the shared file of Question 5, and keep the step of each flow to what differs.
