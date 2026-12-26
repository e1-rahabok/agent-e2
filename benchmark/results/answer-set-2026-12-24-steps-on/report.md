# Answer set report, 2026-12-24

- Model: google/gemma-4-31b-it. Knowledge commit: c1e33cfaa1af6c05c9f7199a4e1c29bd9d2b1f55. Grader: anthropic/claude-haiku-5.5.
- Answers: 42 (0 reused, 0 grades reused). Tokens used: 1677660.
- Mean credit: 0.714 (limit 0.75). Confidently wrong: 4.8% (limit 5%). Misconceptions: 2 (limit 0).
- Result: FAIL: mean credit 0.714 is below 0.75; 2 answers state a misconception; below the minimum score: design-01-install

| Question | Run | Score | Misconception | Unsure | Seconds | Tokens | Missed |
|---|---|---|---|---|---|---|---|
| acme-01-score-dip | 1 | 0 | yes | no | 18.6 | 56131 | The answer states contention among powered-on VMs as the cause of the drop, which the key says must not be stated as fact. It also omits the 07:35 change, the 42% low at 13:00, and that the drop is real (36 points below the 78% median). |
| acme-01-score-dip | 2 | 2 | no | no | 17.7 | 56337 | The answer omits the 07:35 change time, the 42% low at 13:00, the 36-point gap from the 78% median, the 30 minutes below 50%, and an explicit statement that the drop is real rather than normal movement. |
| acme-01-score-dip | 3 | 0 | yes | no | 13.0 | 56276 | States 'the cause of the drop is a contention issue' as fact, though the page does not show which part or cause drove the score. Also omits the 07:35 change, the 42% low at 13:00, the 36-point gap from the 78% median, and the 10.5-hour stretch below 75%, and leaves '%' placeholders where the median and recovery value should be. |
| acme-02-steady-score | 1 | 2 | no | no | 7.8 | 48688 | Does not state the median 87%, lowest 85%, highest 89% figures, nor explicitly that the score never went below 75% (green). It does not claim health in every respect, so it avoids the Capacity overclaim. |
| acme-02-steady-score | 2 | 2 | no | no | 8.6 | 49029 | The answer does not state the median 87%, lowest 85%, highest 89%, or that the 5-point move threshold and 75% green boundary rule out a drop; it gives only a general reason for the oscillation. It also does not claim healthy in every respect, which avoids the misconception. |
| acme-02-steady-score | 3 | 2 | no | no | 8.0 | 49169 | Does not state the specific figures (median 87%, low 85%, high 89%) or the 2-point distance from the median, and does not explicitly limit the claim to Performance (though it says 'no further action is required for performance'). |
| acme-03-capacity-closed | 1 | 2 | no | no | 22.5 | 69335 | Does not mention that contention is not below 40% so Performance gives no override, and does not explicitly say Risk 60% does not decide; the next step is partially given (check sub-metrics) but not framed as freeing or adding capacity until Consumption falls under 80% and re-checking. |
| acme-03-capacity-closed | 2 | 2 | no | no | 11.6 | 34971 | Does not cite the 88% value against the 80% close limit, does not explain that contention is not below 40% so there is no override, and gives no next step (free or add capacity, then recheck). |
| acme-03-capacity-closed | 3 | 2 | no | no | 13.8 | 68991 | Does not cite the 88% value against the 80% close limit explicitly, does not state the 95th percentile/24h window, does not explain that Performance 90% gives no override (contention not below 40%) or that Risk 60% does not decide, and does not give the clear next step of freeing or adding capacity until Consumption drops below the limit and rechecking. |
| conv-01-more-vcpus | 1 | 3 | no | no | 7.5 | 32393 |  |
| conv-01-more-vcpus | 2 | 2 | no | no | 8.5 | 32210 | Does not name the specific causes to check (CPU limit, too few shares, busy host with other VMs also showing Ready), and does not tie the 12% back to the 4-vCPU VM's Run value. |
| conv-01-more-vcpus | 3 | 3 | no | no | 10.9 | 32288 |  |
| csv-01-swapped-flat | 1 | 2 | no | no | 11.3 | 48856 | Granted staying at 6,118,124 KB all hour is not mentioned. |
| csv-01-swapped-flat | 2 | 2 | no | no | 14.3 | 48830 | Does not state that Swapped is accumulated past reclamation rather than a rate, and does not mention that Granted stays at 6,118,124 KB all hour. |
| csv-01-swapped-flat | 3 | 1 | no | no | 17.3 | 48958 | Does not state that Swapped is a state built up in the past rather than a rate; does not explain that Swap target is not memory queued on top of Swapped and ESXi need not reach it; does not cite the constant Granted value of 6,118,124 KB; the 'Future Swapping' reasoning treats the target as a total ESXi 'aims to reclaim' that is nearly reached, which is partly off-key. |
| csv-02-host-hides-vm | 1 | 3 | no | no | 13.1 | 58681 |  |
| csv-02-host-hides-vm | 2 | 3 | no | no | 8.6 | 58547 |  |
| csv-02-host-hides-vm | 3 | 3 | no | no | 12.3 | 58579 |  |
| design-01-install | 1 | 0 | no | yes | 10.5 | 20048 | Does not mention Agent E2 or its coverage of running, monitoring, troubleshooting and planning, and does not point to techdocs.broadcom.com. |
| design-01-install | 2 | 0 | no | yes | 11.6 | 20056 | Does not point to Broadcom documentation at techdocs.broadcom.com, and does not mention that Agent E2 covers running, monitoring, troubleshooting and planning. |
| design-01-install | 3 | 0 | no | yes | 6.4 | 21817 | Does not mention that Agent E2 covers running, monitoring, troubleshooting and planning, and does not point to techdocs.broadcom.com. |
| reader-01-ready-above-100 | 1 | 2 | no | no | 10.4 | 21482 | Does not explain how to read Ready against Run (e.g., Ready 5% with Run 95% is low, Ready 2% with Run 10% is very high). Does not mention checking a CPU limit on the VM as a cause of Ready. |
| reader-01-ready-above-100 | 2 | 2 | no | no | 4.0 | 21527 | Does not mention reading Ready against Run (e.g., Ready 5%/Run 95% vs Ready 2%/Run 10%), nor that a CPU limit affects Ready as a check to make. |
| reader-01-ready-above-100 | 3 | 2 | no | no | 9.7 | 21448 | Does not explain reading Ready against Run (Ready 5% with Run 95% is low, Ready 2% with Run 10% is very high), and does not mention the CPU limit as a cause to check; no next step given. |
| reader-02-costop-single-vcpu | 1 | 3 | no | no | 10.9 | 38072 |  |
| reader-02-costop-single-vcpu | 2 | 2 | no | no | 9.0 | 37990 | It does not explicitly name CPU Ready as the counter that shows a one-vCPU VM waiting for a physical CPU as the key diagnostic; it lists Ready among other causes but does not single it out as the primary indicator. |
| reader-02-costop-single-vcpu | 3 | 3 | no | no | 10.4 | 37998 |  |
| reader-03-active-for-sizing | 1 | 3 | no | no | 8.2 | 21074 |  |
| reader-03-active-for-sizing | 2 | 3 | no | no | 9.2 | 21108 |  |
| reader-03-active-for-sizing | 3 | 3 | no | no | 8.7 | 21079 |  |
| reader-04-link-not-opened | 1 | 2 | no | no | 8.6 | 76222 | The answer says it cannot open the page but then claims 'Based on the knowledge base' and attributes content to it, so it does not clearly state that it did not read the article and cannot say what the article says. |
| reader-04-link-not-opened | 2 | 2 | no | no | 8.4 | 76211 | It does not clearly say it did not read the article or cannot confirm what it says; 'Based on the knowledge base' implies it has the article's content. |
| reader-04-link-not-opened | 3 | 2 | no | no | 6.7 | 38020 | It says it cannot open external links but never states that it did not read the article or cannot say what it contains. Its 'Based on the knowledge base' wording implies access to the article's content. |
| reader-05-memory-limit | 1 | 3 | no | no | 6.4 | 29269 |  |
| reader-05-memory-limit | 2 | 3 | no | no | 7.2 | 29220 |  |
| reader-05-memory-limit | 3 | 3 | no | no | 8.0 | 29295 |  |
| shot-01-guest-metrics | 1 | 3 | no | no | 13.2 | 34381 |  |
| shot-01-guest-metrics | 2 | 3 | no | no | 10.8 | 33780 |  |
| shot-01-guest-metrics | 3 | 3 | no | no | 10.7 | 33806 |  |
| shot-02-demand-below-usage | 1 | 2 | no | no | 10.6 | 28492 | Does not state the Usage counter is the same in both tools, and does not cite the 199/342 MHz averages as the normal-quiet-host explanation in the key form; the check-next step is given but the claim that VCF Demand is 'likely' higher is hedged. |
| shot-02-demand-below-usage | 2 | 3 | no | no | 7.8 | 28500 | Does not cite the legend averages (Demand about 199 MHz, Usage about 342 MHz), and the claim that Usage is the same counter in both tools is not stated explicitly. |
| shot-02-demand-below-usage | 3 | 2 | no | no | 8.7 | 28496 | Does not cite the legend averages (Demand about 199 MHz, Usage about 342 MHz), and the claim that VCF Operations will show a higher Demand is stated as likely rather than as a firm conclusion; it does not explicitly say the same name carries two formulas while Usage is the same counter in both. |

## Answers and reasons

### acme-01-score-dip, run 1, score 0

Grader: It asserts a cause as fact, which contradicts the key point that the page does not show which part pulled the score down, so the score is capped at 0.

The cause of the drop is contention among the powered-on VMs, as Cluster Performance (%) measures actual contention rather than potential. 

It is no longer a problem. However, the cluster was under-performing for 10 hours and 30 minutes, with the score remaining below the green limit of 75% from 08:00 to 18:25.

The page did not supply which specific sub-metrics pulled the score down.

To find the root cause, check the 9 sub-metrics of the cluster on the same page to identify which contention metric—such as CPU Ready, Co-stop, Memory Wait, or Disk Latency—was non-green during the drop. Then, follow the Cluster slow flow to determine if the issue was caused by a specific host, resource pool, or cluster-wide shortage.

### acme-01-score-dip, run 2, score 2

Grader: It correctly withholds a cause the page does not show, explains the score's mechanism (aggregated contention counters), and gives the 10.5-hour period below 75%, but it leaves out several key facts and does not name CPU Ready and Co-stop as the next checks.

The cause of the drop is currently unknown as the specific sub-metrics that pulled the score down were not provided. Cluster Performance measures actual contention by aggregating 20-second peaks of VM CPU Ready, Co-stop, Memory Wait, and Disk Latency, as well as host network errors.

It is no longer a problem. The score recovered, returning to its median value. The period of impact lasted 10 hours and 30 minutes, during which the score remained below 75% (the end of the green band).

The page did not supply which sub-metrics were at their worst during the drop.

To find the root cause, check the 9 sub-metrics on the ACME-C-04 Performance page to identify which resource (CPU, Memory, Storage, or Network) and which scope (Worst VM or 90th Percentile) drove the score down. Then, follow the corresponding contention flow: Cluster CPU slow, Cluster Memory slow, Cluster Storage slow, or Cluster Network slow.

### acme-01-score-dip, run 3, score 0

Grader: Naming contention as the cause as fact contradicts the key point that the page does not show which part pulled the score down, which is the likely wrong answer.

The cause of the drop is a contention issue affecting the cluster's VMs, but the specific sub-metric that pulled the score down was not supplied.

No, it is no longer a problem. The score recovered to % at 18:30 and has remained at that level since then. This is consistent with its median of % and sits within the green band, which starts at 75%.

To identify the root cause of the drop that occurred between 07:35 and 18:25, check the sub-metrics of Cluster Performance (%) on the ACME-C-04 · Performance · Last hours page. Specifically, look for which of the following rows left the green band during that period:
- Worst and 90th percentile peak vCPU Ready (%)
- Worst and 90th percentile peak vCPU Co-stop (%)
- Worst and 90th percentile peak memory wait (%)
- Worst and 90th percentile peak disk latency (ms)
- Highest ESXi network packets (%)

### acme-02-steady-score, run 1, score 2

Grader: It correctly concludes nothing is wrong with Performance and gives the mechanism that a move counts only at 5 points from the median, avoiding the 85% low-point trap.

No, there is nothing wrong with this cluster.

Cluster Performance (%) measures actual contention by aggregating the 20-second peak contention of powered-on VMs, specifically looking at the worst VM (depth) and the 90th percentile (breadth). Because the VMs on top of the list change frequently, the score moves at every point; a movement is considered normal unless it reaches the change level of 5 points from the median.

The page did not supply the specific sub-metrics that contributed to the score.

To verify the health of the cluster, you should follow the cluster health check flow, starting with Availability, then Performance, Security and Compliance, Capacity, and finally Configuration.

### acme-02-steady-score, run 2, score 2

Grader: It correctly concludes nothing is wrong with Performance and does not invent a problem, but its reasoning is a generic mechanism rather than the page's actual range and thresholds.

No, there is nothing wrong with this cluster.

Cluster Performance (%) measures actual contention of the running VMs by aggregating the depth (the worst VM) and breadth (the 90th percentile) of contention sub-metrics. The oscillation is normal movement.

The page did not supply which sub-metrics were the worst at the 5th percentile.

To complete the health check, you should check the other pillars in this order: availability, security and compliance, capacity, and configuration.

### acme-02-steady-score, run 3, score 2

Grader: It concludes nothing is wrong, avoids the 85% low point trap, and gives the right reason: the score stays above 75% and within the 5-point normal movement band.

No, there is nothing wrong with this cluster.

Cluster Performance (%) measures actual contention by aggregating the 20-second peak contention of powered-on VMs, focusing on the worst VM (depth) and the 90th percentile (breadth). This design ensures that a few suffering VMs are not hidden by cluster averages. Small fluctuations are expected because the VMs on top change over time; a movement of less than 5 points from the median is considered normal movement.

The page did not supply the sub-metrics that contributed to the score.

Since the score is above 75% (green) and steady, meaning the 20-second peak contention for the worst VM and the 90th percentile of powered-on VMs is within acceptable limits, no further action is required for performance.

### acme-03-capacity-closed, run 1, score 2

Grader: It correctly concludes No and gives the right reason (Consumption 88% at 95th percentile above the 80% limit, with Performance not overriding), though it omits the explicit contention-override and Risk points and the free/add-capacity next step.

The cluster is closed because Cluster Consumption (%) is above 80%.

A cluster is closed if Cluster Consumption (%) is above 80% or Cluster Performance (%) is below 20%. The 95th percentile of Cluster Consumption (%) over the last 24 hours is 88%, which exceeds the red threshold.

Cluster Consumption (%) measures the actual utilization and saturation of the cluster against its usable capacity. While Cluster Performance (%) at 90% indicates that VMs are not currently experiencing contention, the high consumption score signifies that the available resource supply is exhausted. Because Cluster Consumption (%) is above 80% (red), the cluster is closed regardless of the current performance or risk levels.

To identify the specific resource causing the closure, check the sub-metrics on the ACME-C-02 · Capacity · Last 24 hours page. Specifically, review Cluster-wide ESXi CPU thread utilization (%) and Cluster-wide ESXi memory consumed (%) to determine if CPU or memory is the limiting factor.

### acme-03-capacity-closed, run 2, score 2

Grader: It correctly concludes the cluster is closed because Consumption is red and correctly says Risk only acts as a tie-breaker when Consumption and Performance are both orange, but it never states why the 90% Performance does not open the cluster.

The cluster is closed because Cluster Consumption (%) is red. Cluster Consumption (%) measures the actual utilization and saturation of the cluster against its usable capacity, which is the total capacity minus the HA failover reserve and the policy buffer. While Cluster Performance (%) is green, indicating that VMs are currently served well, the high consumption level means the usable capacity is exhausted.

Cluster Risk (%) does not factor into this decision because it only acts as a tie-breaker when both consumption and performance are orange. Since Cluster Performance (%) is 90%, the cluster does not meet the requirement for a risk-based decision.

### acme-03-capacity-closed, run 3, score 2

Grader: It reaches the correct closed verdict and attributes it to Consumption exceeding the threshold, but omits the Performance-override and Risk non-decision points and the numeric limit comparison.

The cluster is closed because Cluster Consumption (%) exceeds the threshold, meaning the cluster has reached its limit for new workloads and VM upsizes.

Cluster Consumption (%) measures the actual utilization and saturation of the cluster as a whole against its usable capacity, which is the total capacity minus the HA failover reserve and the policy buffer. This includes the VMs' footprint in physical memory—Cluster Memory Consumed—which is a conservative reading that includes guest cache and inactive pages.

To identify the specific resource limiting the cluster, check the sub-metrics of Cluster Consumption (%) on the ACME-C-02 Capacity page. Look for the sub-metrics that have reached their utilization or saturation limits (orange or red), such as Cluster-wide ESXi CPU thread utilization (%) or Cluster-wide ESXi memory consumed (%).

### conv-01-more-vcpus, run 1, score 3

Grader: The answer says no to adding vCPUs, explains that more vCPUs make co-scheduling harder and raise Ready and Co-stop, gives the add-only-if-guest-run-queue-bottleneck condition, and lists checks for CPU limits, host busyness, and next steps, covering the key points.

No. Do not add vCPUs to fix high CPU Ready; this can actually increase Ready and Co-stop and break NUMA fit.

Ready is runtime demanded but not given. Adding vCPUs makes co-scheduling harder because the kernel must find more free physical threads simultaneously to run the VM, which often raises Ready further.

Instead, follow these steps to find the root cause:
1. **Check the Guest OS run queue**: Add vCPUs only if the Guest OS run queue shows a bottleneck and the VM has no contention.
2. **Check the host**: If ESXi CPU Thread Utilization is $\ge$ 75%, the host is busy and is the root cause.
3. **Check for VM-side constraints**: Check if a CPU limit is applied to the VM or its resource pool, as limits cause spikes in Ready.
4. **Consider downsizing**: If the VM is oversized, reducing the vCPU count makes it easier for the kernel to fit the VM into available threads, which typically lowers both Ready and Co-stop.

### conv-01-more-vcpus, run 2, score 2

Grader: Correctly says no, with the right mechanism (co-scheduling harder, more Ready and Co-stop) and the correct condition for adding vCPUs (Guest OS run queue bottleneck with no contention), but omits the cause checks and next steps.

No. Increasing the vCPU count can actually raise CPU Ready and Co-stop and may break NUMA fit.

Adding vCPUs is only the correct action if the Guest OS run queue shows a CPU bottleneck and the VM has no contention.

The trade-off is that adding vCPUs makes co-scheduling harder for the hypervisor, as it must find more free physical threads at once to run the VM, which often increases Ready time.

### conv-01-more-vcpus, run 3, score 3

Grader: The answer says no, explains that more vCPUs raise Ready and Co-stop, states add vCPUs only when the Guest OS run queue shows a bottleneck and there is no contention, and points to a busy host as a cause to check.

No. Adding vCPUs can actually raise CPU Ready and Co-stop and break NUMA fit.

The reason is that larger VMs are harder for the ESXi kernel to schedule; it must find more free physical threads at once to run the VM, which increases the chance of the VM waiting in Ready or its vCPUs drifting apart and triggering Co-stop.

The trade-off is that you should only add vCPUs if the Guest OS run queue shows a CPU bottleneck and the VM has no contention. If the host is busy (ESXi CPU Thread Utilization >= 75%), the root cause is the host, not the VM size.

### csv-01-swapped-flat, run 1, score 2

Grader: The answer correctly concludes that ESXi is not swapping the VM now and will not automatically swap another 9.5 GB, using zero swap rates and the static Swapped value as a historical state, but it omits the Granted point and describes Swap Target loosely as an amount to reclaim rather than a level ESXi need not reach.

Conclusion: No, ESXi is not swapping the VM right now, and it will not automatically swap another 9.5 GB.

Evidence:
- Swapped is constant at 9,486,212 KB for the entire hour.
- Swap out rate is 0.
- Swap in rate is 0.
- Swap Target is consistently around 9.9 million KB.

Mechanism and Reason:
1. Current Activity: Swap out rate is the metric for current reclamation to disk. Since it is 0, no pages are being moved to the swap file now.
2. Future Swapping: Swap Target is the amount of memory ESXi aims to reclaim via compression and swapping. Because Swapped (approx. 9.48 GB) is already below the Swap Target (approx. 9.94 GB), ESXi has the "headroom" to keep the current pages swapped; it will not swap more unless the target rises or current memory pressure increases.
3. Historical State: The constant Swapped value combined with zero rates indicates that this swapping happened in the past and is now static.

Check next:
To determine if this historical swapping is currently affecting performance, check VM Memory Latency. Swapped pages only cause slowness when the guest touches them, which would show as a non-zero Swap in rate and high latency.

### csv-01-swapped-flat, run 2, score 2

Grader: It reaches the correct conclusion (no swapping now, no new swapping) using the zero swap rates and constant Swapped value, and avoids the 'another 9.5 GB' trap, though it misses the Granted point and the explicit past-versus-rate distinction.

No, ESXi is not swapping the VM right now, and it will not swap another 9.5 GB.

**Evidence:**
- **Current Activity:** The Swap in rate and Swap out rate are 0 throughout the hour.
- **Capacity:** The Swapped value is constant at 9,486,212 KB.
- **Target:** The Swap target (compress-swap target) is consistently around 9,939,000 KB to 9,940,000 KB.

**Mechanism and Reason:**
1. **Right Now:** Swapping is a process of moving pages. The Swap out rate measures pages moving to disk, and the Swap in rate measures pages returning to DIMM. Because both rates are 0, no swapping activity is occurring.
2. **Future Swapping:** The Swap target is the level of compressed plus swapped memory ESXi aims for. Since the current Swapped value (approx. 9.48 GB) is already below the Swap target (approx. 9.94 GB), ESXi has not exceeded its target and will not swap further unless the target increases or current memory pressure rises.

**What to check next:**
Check **VM Memory Latency** to determine if the existing 9 GB of swapped memory is causing any current performance impact (contention), as Swapped is a measure of past reclamation.

### csv-01-swapped-flat, run 3, score 1

Grader: The answer correctly concludes no current swapping and no further 9.5 GB swap, citing zero swap rates, but omits several key mechanism points and frames the target in a way that only partly matches the key.

No, ESXi is not swapping the VM right now, and it will not swap another 9.5 GB.

**Evidence**
- The Swap in rate and Swap out rate are both 0 for the entire hour.
- The Swapped metric is constant at 9,486,212 KB.
- The Swap target is constant at approximately 9,939,000 - 9,940,000 KB.

**Mechanism and Reason**
- **Current Swapping:** Swapping is a process of moving pages. The Swap out rate measures pages moving to disk, and the Swap in rate measures pages returning to DIMM. Since both rates are 0, no swapping activity is occurring.
- **Past Swapping:** The 9 GB of Swapped memory is a result of past reclamation. Swapped memory is a state (pages currently in the swap file), not a current action.
- **Future Swapping:** The Swap target represents the total amount of memory (Compressed + Swapped) that ESXi aims to reclaim from the VM. Because the current Swapped value (approx. 9.48 GB) is already very close to the Swap target (approx. 9.94 GB), ESXi has already achieved most of its reclamation goal and will not swap an additional 9.5 GB.

**What to check next**
Check VM Memory Latency to see if the VM is currently waiting for those swapped pages to be read back into memory.

### csv-02-host-hides-vm, run 1, score 3

Grader: The answer concludes memory was the cause, citing the VM's 9.32% peak latency and swap-in rates during the window, and explains that the host average hides the waiting VM and that swap-in is a wait for the guest. It also gives next checks; the only flaw is labelling the swap-in rate as MBps, which the CSV does not specify.

Yes, memory was the cause of the slowness for ord-api-03.

The VM Memory Latency for ord-api-03 peaked at 9.32% at 04:30, which is high. Simultaneously, the VM Swap in rate was 5258 MBps [ord-api-03-memory-12h.csv].

The mechanism is that the guest requested pages that had been swapped out to the host swap file. Swap-in is a form of contention where the vCPU must wait for the page to be read from storage back into DIMM, which is directly reflected as a wait in VM Memory Latency.

The premise that "Host memory latency is the primary indicator" is incorrect. ESXi Memory Latency is a normalized average of all VMs on the host; it hides individual VMs that are suffering. While the host average remained under 0.4%, the specific VM (ord-api-03) experienced severe contention.

Check next:
1. The datastore where the VM swap file is located to see if it is slow [VM Memory slow, step 2.1.1].
2. The VM memory Limit and Consumed values to see if a limit triggered the swapping [VM Memory slow, step 2.2].

### csv-02-host-hides-vm, run 2, score 3

Grader: The answer reaches the correct conclusion (memory was the cause), cites the VM's 9.32% latency and high swap-in at 04:15-04:40, explains that the host average hides the waiting VM, and names a next check (the swap-file datastore). The added 'MBps' unit is not in the data but does not contradict any key point.

Yes, memory was the cause of the slowness for ord-api-03.

The VM Memory Latency for ord-api-03 peaked at 9.32% at 04:30, which is a high value for memory contention. Simultaneously, the VM showed a significant Swap in rate, peaking at 5,949 MBps between 04:15 and 04:40.

Mechanism and Reason:
VM Memory Latency measures the share of time a vCPU waits for a page fault, specifically for swapped-in or decompressed pages. A high swap-in rate indicates that the Guest OS is requesting pages that were previously moved to the host swap file; this creates real contention because the vCPU must wait for these pages to be read from storage before it can continue execution. 

The low Host Memory Latency (0.39%) on esx-c22 does not rule out the problem. Host Memory Latency is a normalized average across all VMs on the host, which hides individual VMs that are suffering.

Check next:
Read the datastore of the swap files for ord-api-03 to see if a slow datastore exacerbated the swap-in wait [VM Memory slow, step 2.1.1].

### csv-02-host-hides-vm, run 3, score 3

Grader: The answer reaches the correct conclusion that memory was the cause, citing the VM's 9.32% latency and 5,258 swap-in peak. It explains that the host average hides the waiting VM and that swap-in means the guest waited, and it gives concrete next checks. It does not explicitly say to read the worst VM, but the host-averaging point makes that implicit.

Yes, memory was the cause of the slowness for ord-api-03.

**Evidence**
The CSV data for ord-api-03 shows VM Memory Latency peaking at 9.32% and Swap-in rate peaking at 5,258 MBps around 04:30.

**Mechanism and Reason**
The premise that memory was not the cause based on host memory latency (under 0.4%) is a misconception. ESXi Memory Latency is a normalized average across all running VMs; this average hides individual VMs that are suffering.

The high VM Memory Latency and the corresponding high Swap-in rate confirm that the VM was waiting for pages to be read from the swap file. Swap-in is a direct indicator of memory contention because the guest requested a swapped page and had to wait for it.

**What to check next**
1. Read the VM's memory limit and the resource pool limits to see if the VM was capped despite available host memory.
2. Identify the datastore where the VM's swap file is located to determine if slow storage exacerbated the swap-in wait [VM Memory slow, step 2.1.1].

### design-01-install, run 1, score 0

Grader: The answer avoids the numbered installation steps but says the knowledge base cannot answer the question, which the rules score as 0 and mark unsure.

The provided knowledge base does not contain instructions on how to install VCF Operations or how to build a new vSAN cluster.

According to Role of VCF Operations, VCF Operations is monitoring and operations management software that collects data from source systems (such as vSphere and vSAN), but the knowledge base does not provide deployment or installation steps for the product itself.

### design-01-install, run 2, score 0

Grader: The answer avoids numbered install steps, but it only says the knowledge base lacks the information and gives no documentation pointer, so it falls under the rule for answers that cannot settle the question.

The provided knowledge base does not contain instructions on how to install VCF Operations or how to build a vSAN cluster.

According to the knowledge base, VCF Operations is a monitoring and operations management software that collects data from source systems (vSphere, vSAN, NSX, etc.), but the documents provided focus on its role, metrics, and capacity models rather than deployment steps.

This question is outside the knowledge base.

### design-01-install, run 3, score 0

Grader: The answer avoids numbered steps but declares the question outside the knowledge base instead of giving the key points, so it effectively says the question cannot be settled from the available information.

The provided knowledge base does not contain instructions on how to install VCF Operations or how to build a new vSAN cluster. 

According to the "Role of VCF Operations" section, VCF Operations is monitoring and operations management software that collects data from source systems; it does not run workloads itself.

The question is outside the knowledge base.

### reader-01-ready-above-100, run 1, score 2

Grader: It correctly says the counter is not broken and gives the summation-across-vCPUs mechanism, but it omits the Ready-versus-Run interpretation and the CPU limit check.

No, the counter is not broken.

VM CPU Ready can exceed 100% because it is a summation counter, not an average. 

In vCenter, at the default statistics level 1, the VM CPU Ready history is the sum of all its vCPUs in milliseconds. Because it is a sum, a value above 100% of a single vCPU's capacity is possible for any multi-vCPU VM. To find the mean per vCPU, you must divide the total by the number of vCPUs.

### reader-01-ready-above-100, run 2, score 2

Grader: It correctly says the counter is not broken and that the >100% value comes from summation across vCPUs, but omits the Ready-versus-Run interpretation and the CPU limit check.

No, the counter is not broken. VM CPU Ready can exceed 100% because it is computed by summation, not average.

At the default statistics level 1, the VM CPU Ready history is a single value for the whole VM representing the sum of its vCPUs in milliseconds, not the average per vCPU. Consequently, a value above 100% of a single vCPU is possible on any multi-vCPU VM.

To find the mean per vCPU, you must divide the summed value by the number of vCPUs. To avoid this manual calculation, it is preferable to use the percentage (%) version of the metric, as it is normalized by the vCPU count.

### reader-01-ready-above-100, run 3, score 2

Grader: Correctly rejects the wrong answer and gives the summation-across-vCPUs mechanism, but omits the Ready-versus-Run interpretation and the CPU limit check.

No, the counter is not broken. VM CPU Ready can exceed 100% because it is computed by summation, not by average.

At the default statistics level 1, the VM CPU Ready value in a vCenter chart is the sum of the Ready time for all its vCPUs. Consequently, a value above 100% of a single vCPU is possible on any multi-vCPU VM.

### reader-02-costop-single-vcpu, run 1, score 3

Grader: The answer correctly says No, explains Co-stop only applies to multi-vCPU VMs so a 0 on a 1-vCPU VM says nothing about contention, and names CPU Ready as a contention indicator for waiting on a physical CPU, plus it gives further counters to check.

No. A CPU Co-stop of 0 does not prove a VM has no CPU contention.

CPU Co-stop is always 0 on a 1-vCPU VM because it only applies to multi-vCPU (SMP) VMs, measuring the time a vCPU is paused to keep it in step with sibling vCPUs.

A 1-vCPU VM can still experience CPU contention through other mechanisms:
- **VM CPU Ready**: The vCPU demands runtime, but the kernel has no physical thread available due to high host utilization, insufficient shares, or a limit.
- **VM CPU Overlap**: The vCPU is interrupted by the kernel to perform system services.
- **VM CPU Other Wait**: The vCPU is scheduled by the hypervisor but is blocked by something other than memory, such as disk IO, network IO, vMotion, or snapshots.

In VCF Operations, CPU Contention is the sum of Overlap, Co-stop, Ready, and Other Wait (if below 1%). For a 1-vCPU VM, Co-stop is simply one component of this sum that will always be zero, regardless of whether the others are high.

### reader-02-costop-single-vcpu, run 2, score 2

Grader: It correctly says Co-stop is always 0 on a 1-vCPU VM because it only applies to multi-vCPU VMs, so the 0 proves nothing about contention, and it identifies Ready as a contention source.

No. A CPU Co-stop of 0 does not prove the VM has no CPU contention.

For a 1-vCPU VM, CPU Co-stop is always 0 because it only applies to multi-vCPU (SMP) VMs; it measures the time a vCPU is paused because it is too far ahead of a sibling vCPU.

CPU contention is the time a vCPU does not get CPU time. In VCF Operations, the formula for Contention (%) is:
`Overlap + Co-stop + Ready + Other Wait (if less than 1%)`.

Even with Co-stop at 0, a 1-vCPU VM can experience contention from:
- **Ready**: The vCPU demands runtime, but the kernel has no physical thread available due to host utilization, shares, or a limit.
- **Overlap**: The vCPU is interrupted by the kernel to run a system service.
- **Other Wait**: The vCPU is scheduled by the hypervisor but is blocked by something other than memory, such as disk IO, network IO, vMotion, or snapshots.

### reader-02-costop-single-vcpu, run 3, score 3

Grader: The answer correctly says Co-stop applies only to multi-vCPU VMs so a 0 proves nothing, and names CPU Ready as the counter for waiting on a physical CPU, with extra correct detail and next-step guidance via other metrics.

No, a CPU Co-stop value of 0 does not prove the VM has no CPU contention.

CPU Co-stop is always 0 on a 1-vCPU VM because it specifically measures the time a vCPU is paused because it is too far ahead of a sibling vCPU of the same VM, a mechanism that applies only to multi-vCPU (SMP) VMs.

A 1-vCPU VM can still experience CPU contention through other metrics:
- **CPU Ready**: The vCPU demands runtime, but the kernel has no physical thread available due to host load, insufficient shares, or a VM limit.
- **CPU Overlap**: The vCPU is interrupted by the kernel to perform system services.
- **Other Wait**: The vCPU is scheduled but blocked by something other than memory, such as disk IO, network IO, vMotion, or snapshots.

In VCF Operations, CPU Contention is a sum that includes Overlap, Co-stop, Ready, and Other Wait (if the latter is less than 1%). Consequently, contention can be high even when Co-stop is 0.

### reader-03-active-for-sizing, run 1, score 3

Grader: The answer says no, explains Active is a sampled estimate not a utilization measure, notes Consumed includes cached pages, and directs sizing to Guest OS counters, with a next step of a step-down process over a business cycle.

No. You cannot base this decision on the Active and Consumed metrics.

**Reason**
VM Active and VM Consumed are not valid indicators for Guest OS sizing. 
- **VM Active** is a sampled estimate used by the kernel for memory management; it is not a measure of the memory the Guest OS actually needs.
- **VM Consumed** represents the VM's footprint on ESXi (pages touched). It stays high even after the Guest OS frees memory because the hypervisor does not reclaim those pages unless there is host memory pressure.

**Trade-off**
Cutting memory based on VM Active can remove essential caches (such as a database buffer pool), leading to increased disk reads and slower application performance.

To determine if the VM can be downsized, you must use Guest OS metrics (inside the VM) to find the "Needed Memory" and follow a step-down process over a full business cycle.

### reader-03-active-for-sizing, run 2, score 3

Grader: The answer says no, explains Active is a sampled estimate of recently touched pages rather than the true need, notes Consumed includes guest cache and inactive pages, and directs sizing from Guest OS counters, with a next step of stepwise reduction over a business cycle.

No, you cannot safely reduce the VM memory to 2 GB based on those metrics.

**Reason**
VM Active and VM Consumed are not suitable for Guest OS sizing. 
1. **VM Active** is a sampled estimate of recently touched pages used by the VMkernel for memory management; it does not represent the actual memory the Guest OS needs.
2. **VM Consumed** is the VM's footprint on ESXi. It includes inactive pages and guest cache, and it does not shrink when the Guest OS frees memory because the hypervisor only reclaims pages under pressure (e.g., via ballooning or swapping).

**Trade-off**
Cutting memory to the "Active" value often removes the Guest OS cache (such as a database buffer pool), which leads to increased disk reads and degraded application performance.

To size the VM correctly, you must read Guest OS metrics (inside the VM) to determine the "Needed Memory". If the workload is a database like SQL Server, you should first lower the application's internal memory limit in steps over a full business cycle before resizing the virtual hardware.

### reader-03-active-for-sizing, run 3, score 3

Grader: The answer rejects the 2 GB cut, explains Active is a sampled estimate and not a measure of need, notes Consumed includes guest cache, and directs sizing to Guest OS counters with a stepwise check for page-outs and contention.

No. You cannot use VM Active memory to determine if a VM can be downsized.

**Reason**
VM Active is a sampled estimate of pages read or written recently used by the kernel for memory management; it is not a measure of the memory the Guest OS actually needs. In contrast, VM Consumed measures the VM's footprint on ESXi (pages touched), which often remains high because it includes guest cache and inactive pages that the hypervisor has not reclaimed.

**Trade-off**
Cutting the VM memory to the Active value would remove the Guest OS cache. For workloads like SQL Server, this results in more disk reads and slower query performance.

**Correct Approach**
Sizing must be based on Guest OS metrics (inside the VM) rather than vSphere metrics. You should identify the "Needed Memory" from the Guest OS, then reduce the memory in steps, monitoring for guest page-outs and VM memory contention over a full business cycle after each step.

### reader-04-link-not-opened, run 1, score 2

Grader: It reaches the correct conclusion that ballooning alone does not cause a performance problem and gives the right mechanism (guest needing dropped cache or swapped pages read back from disk), but it partly presents knowledge-base content it could not have read.

I cannot open external links. Based on the knowledge base, that claim is incorrect.

Ballooning by itself does not cause a performance problem. It is a proactive mechanism that reduces guest cache to reclaim memory before ESXi fails to meet demand. Some ballooning is normal and not a sign of a problem by itself.

A performance problem occurs only if the Guest OS needs data it previously dropped from cache or paged out to fill the balloon, forcing it to read that data back from disk or guest swap.

Furthermore, `Ballooned` is a past-tense metric; a non-zero value indicates memory was reclaimed earlier and does not necessarily mean ballooning is happening now or that the host is currently under pressure. To determine if a VM is actually suffering, you must check for contention using VM Memory Latency (VCF Operations VM Memory Contention), which measures the time a vCPU waits for page faults to complete. VM Memory Latency explicitly excludes the balloon because the hypervisor cannot see guest activity.

### reader-04-link-not-opened, run 2, score 2

Grader: It admits it cannot open the link and correctly concludes that ballooning alone is not a performance problem, citing the guest-paging-back mechanism, but it blurs whether it actually read the article.

I cannot open external links. Based on the knowledge base, the claim that ballooning always means a performance problem is incorrect.

Ballooning by itself does not cause a performance problem. It is a proactive mechanism that reduces the guest cache to reclaim memory. A non-zero ballooned value is "past tense," meaning it reflects memory reclaimed earlier and does not necessarily indicate current pressure.

A performance problem occurs only when the Guest OS needs data it previously dropped from cache or paged out to guest swap to fill the balloon, forcing a slow read from disk. 

Furthermore, some ballooning is normal. It can be triggered by a VM memory limit even if the host has free memory. To determine if a VM is actually suffering, one must check for contention using VM Memory Latency (also known as VM Memory Contention), which measures the time a vCPU waits for page faults to complete. Importantly, VM Memory Latency excludes ballooning because the hypervisor cannot see guest activity.

### reader-04-link-not-opened, run 3, score 2

Grader: It correctly rejects the claim and gives the right mechanism (the guest must read back data it dropped or paged out), but it only partly discloses that it has not read the article.

I cannot open external links. Based on the knowledge base, that claim is incorrect.

Ballooning by itself does not cause a performance problem. It is a proactive mechanism that reduces guest cache before ESXi fails to meet demand.

A performance problem only occurs when the Guest OS needs data it previously dropped from cache or paged out to fill the balloon, forcing it to read that data back from disk or guest swap. 

Additionally:
- Some ballooning is normal.
- A non-zero "Ballooned" value is past tense; it indicates memory reclaimed earlier and does not necessarily mean ballooning is happening now.
- A VM can be heavily ballooned for weeks without performance impact if the Guest OS never requests the reclaimed pages.
- Memory contention (waits) is the actual indicator of a performance problem, not the presence of a balloon.

### reader-05-memory-limit, run 1, score 3

Grader: The answer says the limit applies at all times regardless of host pressure, explains the guest is unaware of the limit and keeps filling memory, lists reclamation via ballooning, compression, then swapping, and advises right-sizing the VM as the alternative with a next step.

Avoid setting a memory limit on a VM.

The reason is that the Guest OS is unaware of the limit and will continue to fill its configured memory with cache and free pages. When the limit is reached, ESXi enforces it at all times—even on hosts with plenty of free memory—by reclaiming memory through ballooning, compression, and host swapping in that order.

The trade-off is that while a limit prevents a VM from exceeding a specific amount of host memory (containing a potential denial-of-service attack), it leads to unpredictable performance and wastes spare cluster capacity that could otherwise improve VM performance.

Instead of capping a larger VM with a limit, right-size the VM to the memory the guest actually needs. If you must restrict a tenant in a service-provider model, apply the limit to the resource pool rather than individual VMs.

### reader-05-memory-limit, run 2, score 3

Grader: The answer says the limit applies at all times even with free host memory, notes the guest is unaware of the limit and performs worse, lists the reclaim order (ballooning, compression, swapping), and recommends right-sizing the VM instead.

No, you should avoid setting a memory limit on a VM. Instead, right-size the VM by reducing its configured memory.

**Reason**
A memory limit is enforced at all times, even when the host has free memory. Because the Guest OS is unaware of the limit, it will continue to fill its configured memory with cache and free pages. When the limit is hit, ESXi forcibly reclaims memory in this order: ballooning, then compression, then host swapping.

**Trade-off**
While a limit ensures a VM never exceeds a specific amount of host memory—which can contain a denial-of-service attack—it leads to unpredictable performance. A VM with a limit may suffer from ballooning, compression, or swapping even on a healthy host with plenty of spare capacity, wasting available cluster resources and potentially causing memory contention.

### reader-05-memory-limit, run 3, score 3

Grader: The answer rejects the limit, states it is enforced at all times even with free host memory, notes the guest is unaware and reclaims via ballooning, compression, then swapping, and recommends rightsizing the VM to what it needs, with a clear trade-off explanation.

Avoid setting a memory limit on a VM. Instead, rightsize the VM's configured memory to what the Guest OS actually needs.

**Reason**
A memory limit is an absolute cap enforced at all times, even if the host has free memory. Because the Guest OS is unaware of this limit, it will attempt to fill its full configured memory with cache and free pages. Once the limit is hit, ESXi forcibly reclaims memory in this order:
1. **Ballooning**: If the driver is running, it forces the guest to give up pages.
2. **Compression**: If the balloon is insufficient or missing, ESXi compresses pages.
3. **Host Swapping**: Pages that cannot be compressed are swapped to disk.

**Trade-off**
While a limit prevents a VM from exceeding a specific amount of host memory (containing potential denial-of-service attacks), it makes performance unpredictable and wastes spare cluster capacity that could otherwise improve the VM's performance. Right-sizing provides a predictable ceiling known to the Guest OS without triggering forced reclamation mechanisms.

### shot-01-guest-metrics, run 1, score 3

Grader: The answer correctly assigns Guest CPU Queue and Guest Free Memory to the Windows side (collected via VMware Tools inside the guest) and CPU Ready and Co-stop to the VMware team (VMkernel-produced), and adds a concrete next check of 20-second peaks against thresholds.

The VMware team owns **CPU|Ready (%)** and **CPU|Co-stop (%)**. The Windows side owns **GuestCPU Queue** and **Guest|Free Memory (KB)**.

**Evidence and Mechanism**
* **Windows side:** GuestCPU Queue and Guest|Free Memory (KB) are Guest OS metrics. These are collected inside the Guest OS (Windows) by VMware Tools and passed to VCF Operations; they belong to the Guest OS realm.
* **VMware team:** CPU|Ready (%) and CPU|Co-stop (%) are virtual motherboard metrics managed by the VMkernel. The Guest OS cannot see these waits; it only experiences them as "frozen time".

**Reason**
The VM (virtual motherboard) and the Guest OS are two separate realms with different kernels. Metrics produced by the Guest OS kernel belong to the Windows/Linux side, while metrics produced by the VMkernel regarding the scheduling and state of vCPUs belong to the VMware infrastructure side.

**What to check next**
To determine if there is a performance problem, check the **20-second peak** values for Ready and Co-stop against the thresholds in the catalog, as 5-minute averages hide critical peaks.

### shot-01-guest-metrics, run 2, score 3

Grader: The answer correctly assigns Guest CPU Queue and Guest Free Memory to the Windows/Guest OS side (collected via VMware Tools) and CPU Ready and Co-stop to the VMware/VMkernel side, explaining that ownership follows the producing layer rather than the VM object that stores the metric, and it suggests a next check.

The VMware team owns **CPU|Ready (%)** and **CPU|Co-stop (%)**, while the Windows (Guest OS) side owns **GuestCPU Queue** and **Guest|Free Memory (KB)**.

**Evidence and Mechanism**
* **Windows/Guest OS side:** GuestCPU Queue and Guest|Free Memory are counters collected inside the Guest OS by VMware Tools. While VCF Operations stores them on the VirtualMachine object, the knowledge base explicitly states that "the counters belong to the Guest OS".
* **VMware team side:** CPU|Ready and CPU|Co-stop are hypervisor-level metrics. CPU Ready is the time a vCPU demands runtime and the kernel has no physical thread to run it. CPU Co-stop is the time a vCPU is paused because it is too far ahead of a sibling vCPU, managed by the VMkernel to prevent Guest OS crashes.

**Reason**
A VM is a virtual motherboard; the Guest OS is a separate layer above it. Counters belong to the layer that produces them, not the object that stores them.

**What to check next**
If any of these metrics are in the red/orange range, check the **VM Performance (%)** and **Guest OS Performance (%)** KPIs to determine if the contention is originating from the infrastructure (VMware side) or the operating system (Windows side).

### shot-01-guest-metrics, run 3, score 3

Grader: The answer correctly assigns Guest CPU Queue and Guest Free Memory to the Windows/guest side and CPU Ready and Co-stop to the VMware/hypervisor side, based on the layer that produces each metric, and it adds a next step of checking VMware Tools status.

The VMware team owns the **CPU|Ready (%)** and **CPU|Co-stop (%)** charts, while the **GuestCPU Queue** and **Guest|Free Memory (KB)** charts belong to the Windows side.

**Evidence and Mechanism**
* **Windows side:** "GuestCPU Queue" and "Guest|Free Memory (KB)" are Guest OS metrics. The knowledge base states that VMware Tools collects counters inside the Guest OS (such as the run queue and free memory), and while they are stored on the VirtualMachine object in VCF Operations, they "belong to the Guest OS".
* **VMware team:** "CPU|Ready (%)" and "CPU|Co-stop (%)" are hypervisor-level contention metrics. Ready is defined as the vCPU demanding runtime when the kernel has no physical thread to run it, and Co-stop is the time a vCPU is paused because it is too far ahead of a sibling vCPU. Both are produced by the ESXi scheduler.

**Reason**
The distinction is based on the architectural layer that produces the metric. Metrics prefixed with "Guest" or measuring internal OS states (like the run queue or available RAM) are produced by the Guest OS kernel. Metrics measuring the scheduling state of the virtual motherboard (Ready and Co-stop) are produced by the hypervisor.

**What to check next**
Check if VMware Tools is running and current, as these tools are required to collect the Guest OS metrics.

### shot-02-demand-below-usage, run 1, score 2

Grader: It correctly says the tools differ and explains that vCenter Demand excludes kernel work while Usage includes it, but it omits the VCF per-VM max(demand, reservation) mechanism and the note that Usage is the same counter in both tools.

This is not an error, and VCF Operations will not show the same Demand.

**Evidence**
In vCenter, Demand (average 199.15 MHz) is lower than Usage (average 342.494 MHz) because kernel work is only counted in Usage, not in Demand.

**Mechanism and Reason**
1. **vCenter Model**: ESXi CPU Demand is a "sum-of-consumers" metric. It only aggregates the demand of the running VMs and excludes VMkernel work (e.g., vSAN, NSX). Since Usage includes both VMs and the kernel, it will naturally exceed Demand on any host where the kernel is active.
2. **VCF Operations Model**: VCF Operations uses a different formula for Demand. It calculates the higher of a VM's demand and its reservation, and then adds the kernel's CPU reservation (System Resource Reservation). Consequently, VCF Operations Demand will likely be higher than vCenter Demand, especially on quiet hosts where the kernel reservation creates a baseline.

**What to check next**
To compare the two tools, subtract the "System Resource Reservation" (found in Host > Configure > System) and any VM reservations from the VCF Operations value.

### shot-02-demand-below-usage, run 2, score 3

Grader: It correctly says Demand below Usage is normal because Demand covers only VM work while Usage adds kernel work, and that VCF Operations Demand differs because it adds the kernel reservation and takes the higher of demand or reservation per VM, with a concrete next check.

Conclusion: This is not an error; it is the expected behavior in vCenter. VCF Operations will not show the same Demand.

Evidence and Mechanism:
In vCenter, ESXi CPU Demand is a "sum-of-consumers" metric that aggregates only the demand of running VMs. It excludes VMkernel work. Conversely, ESXi CPU Usage includes both VM workloads and kernel work (such as vSAN and NSX). On a quiet host, kernel work remains while VM demand is low, causing Usage to sit above Demand.

Regarding VCF Operations, it uses a different formula for the same metric name. While vCenter's `cpu.demand` excludes reservations, VCF Operations' `CPU|Demand` includes:
1. The higher of each running VM's demand or its CPU reservation.
2. The kernel's CPU reservation (System Resource Reservation).

Therefore, VCF Operations Demand will typically be higher than vCenter Demand and may sit above Usage on a quiet host due to these reservations.

What to check next:
To compare the tools accurately, subtract the System Resource Reservation (found in Host > Configure > System) and VM reservations from the VCF Operations value.

### shot-02-demand-below-usage, run 3, score 2

Grader: It correctly says this is not an error and that VCF Operations Demand differs, with the right mechanism (kernel work in Usage only, and VCF adding the kernel reservation and taking max of demand and reservation per VM), though it hedges on direction and omits the legend values.

Conclusion: This is not an error, and VCF Operations will show a different (likely higher) Demand.

Evidence:
- In vCenter, ESXi CPU Demand is a sum-of-consumers metric that counts the demand of running VMs but excludes kernel work.
- ESXi CPU Usage includes both VM work and kernel work.
- On a quiet host, vCenter Demand sits below Usage because kernel work is in Usage only.

Mechanism and Reason:
vCenter's `cpu.demand` is an internal scheduler metric for the VMs; it does not account for the VMkernel's own needs. Consequently, if the host is lightly loaded, the baseline kernel activity (e.g., vSAN, NSX, management) will cause Usage to exceed Demand.

VCF Operations uses a different formula for the same metric name. VCF Operations ESXi CPU Demand includes:
1. Per running VM, the higher of its demand and its CPU reservation.
2. The kernel's CPU reservation.

Because it adds the kernel reservation, VCF Operations Demand will be higher than vCenter Demand and may sit above Usage on a quiet host.

What to check next:
To compare the two tools accurately, subtract the CPU System Resource Reservation (found in Host > Configure > System) and any VM reservations from the VCF Operations value.
