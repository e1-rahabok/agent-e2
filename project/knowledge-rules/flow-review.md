# Flow review method

The reviewer of a flow follows this method for every step.

1. Before comparing the step with any file, write the cause chain from first principles: what happens, in which layer (VM monitor, VMkernel, Guest OS, application, hardware), and what ESXi can see of it.
2. Name the counter that moves, the layer that owns it, and the unit.
3. State what the step concludes when that counter is flat.
4. Ask: is this a wait, or a cause of a wait? Is it in the VM realm or the Guest OS realm? A host action that harms the guest is a cause, and the signal is the guest counter.
5. Only then compare with the knowledge files, the glossary and the vendor documents (current version, with its revision date). Where they disagree, say which wins and why.
6. Check the hand-offs: does each stop have a next flow, and does each "next flow" match the signal?
7. Check the actions: can the action be done as written, does it last, what does it cost, when does it take effect?
8. Check the scope of the step: does the check hold for this counter only, or also for the other counters, resources or objects? A check that holds for all of them moves up to the place that they share. Write the mechanism for each counter before the step stays under one of them.
9. Read the last changes of the step and why they were made: its commits, its pull requests and the author's words behind them. A proposal that reverses one of them says so and gives the evidence.
10. Output per flow: step, finding, evidence (file link or vendor URL), proposed change, confidence. Mark what is judgement and what is sourced.
