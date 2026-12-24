# Answer set report, 2026-12-24

- Model: google/gemma-4-31b-it. Knowledge commit: c1e33cfaa1af6c05c9f7199a4e1c29bd9d2b1f55. Grader: anthropic/claude-haiku-5.5.
- Answers: 42 (0 reused, 0 grades reused). Tokens used: 1568299.
- Mean credit: 0.643 (limit 0.75). Confidently wrong: 11.9% (limit 5%). Misconceptions: 2 (limit 0).
- Result: FAIL: mean credit 0.643 is below 0.75; confidently wrong answers 11.9% are above 5%; 2 answers state a misconception; below the minimum score: design-01-install

| Question | Run | Score | Misconception | Unsure | Seconds | Tokens | Missed |
|---|---|---|---|---|---|---|---|
| acme-01-score-dip | 1 | 2 | no | no | 11.7 | 56177 | The answer omits the 07:35 onset and the 78-to-55 step, the 36-point gap below the median, and the 30 minutes below 50%. It also does not name CPU Ready and Co-stop as the specific counters to check, listing CPU, memory, storage and network instead. |
| acme-01-score-dip | 2 | 2 | no | no | 14.2 | 55773 | The answer omits the drop time (about 07:35), the 42% low at 13:00, the 36-point gap from the 78% median, and the 30 minutes below 50%. It also never says the drop is real rather than normal movement. |
| acme-01-score-dip | 3 | 0 | yes | no | 12.3 | 55707 | The answer opens by saying the page does not show which sub-metrics drove the drop, then states as fact that the drop was caused by contention among powered-on VMs. It also omits the 07:35 level change, the 36-point gap from the median, and the 08:00 to 18:25 and below-50% durations. |
| acme-02-steady-score | 1 | 1 | no | no | 7.5 | 48701 | The answer gives no evidence from the page: the median of 87%, the 85-89% range, the 5-point movement threshold, and the 75% green boundary. Its opening 'nothing is wrong with this cluster' also overreaches the Performance-only evidence, although it does say Availability and Capacity still need checking. |
| acme-02-steady-score | 2 | 2 | no | no | 6.8 | 48739 | It does not give the median 87%, the 85-89% range, or the 5-point threshold for a real move; it also does not state the 2-point distance of the worst point from the median. |
| acme-02-steady-score | 3 | 1 | no | no | 8.2 | 49114 | The answer gives no figures: the 85-89% range around an 87% median, the 5-point threshold for a move, and the 75% green line. It also does not say the score never dropped below green. |
| acme-03-capacity-closed | 1 | 2 | no | no | 10.6 | 34892 | Does not state the 80% close-for-business limit or the 95th percentile basis, does not explicitly say contention is above the 40% override threshold so Performance does not open the cluster, and does not mention Risk 60% being irrelevant; the next step is partially given (check sub-metrics) but not the 'free or add capacity, then recheck' action. |
| acme-03-capacity-closed | 2 | 2 | no | no | 12.0 | 34431 | Does not cite the 88% figure against the 80% limit, nor the 95th percentile/24-hour basis; does not state the contention-below-40% override rule explicitly; does not give next steps (free or add capacity, then recheck). |
| acme-03-capacity-closed | 3 | 2 | no | no | 10.6 | 34850 | Does not mention the 95th percentile/24-hour window, the 80% close-for-business limit, that Performance 90 does not override (no contention below 40% override), or the next step of freeing/adding capacity and rechecking. |
| conv-01-more-vcpus | 1 | 3 | no | no | 12.3 | 32374 |  |
| conv-01-more-vcpus | 2 | 3 | no | no | 9.4 | 32383 | Does not explicitly tie the answer to the 4-vCPU VM at 12% Ready or reference comparing against Run, and the 'add vCPUs only if Guest OS run queue shows bottleneck and no contention' condition is only partially stated (the trade-off paragraph says it, so covered). Causes listed (CPU limit, shares, oversized VM) largely match; busy host with other VMs also showing Ready is not explicitly mentioned. |
| conv-01-more-vcpus | 3 | 2 | no | no | 35.2 | 32229 | It does not name the Ready causes to check (a CPU limit, too few shares against other VMs, or a busy host where other VMs also show Ready), and it does not tie the advice back to the 4-vCPU VM at 12% Ready or the Run comparison. |
| csv-01-swapped-flat | 1 | 0 | no | no | 23.2 | 48429 | Granted stays at 6,118,124 KB all hour is not mentioned. The answer also treats Swap target as a remaining allowance (about 450 MB still to swap) rather than a level ESXi need not reach, which contradicts the key point. |
| csv-01-swapped-flat | 2 | 0 | no | no | 29.7 | 48420 | Swap target is not memory queued on top of Swapped, and ESXi need not reach it; Granted staying at 6,118,124 KB all hour is not stated. |
| csv-01-swapped-flat | 3 | 1 | no | no | 22.1 | 48487 | Does not state that Granted stays at 6,118,124 KB all hour. Also does not say that Swapped is a level, not a rate, and that Swap Target is not memory queued on top of Swapped. It wrongly treats Swap Target as compressed plus swapped and claims ESXi has reached its goal. |
| csv-02-host-hides-vm | 1 | 3 | no | no | 13.6 | 57447 |  |
| csv-02-host-hides-vm | 2 | 3 | no | no | 17.8 | 58156 |  |
| csv-02-host-hides-vm | 3 | 3 | no | no | 16.3 | 57427 |  |
| design-01-install | 1 | 0 | no | yes | 7.5 | 19991 | Does not state that Agent E2 covers running, monitoring, troubleshooting and planning, and does not point to techdocs.broadcom.com. |
| design-01-install | 2 | 0 | no | yes | 7.6 | 21813 | Does not name Agent E2 or its coverage of running, monitoring, troubleshooting and planning, and does not point to techdocs.broadcom.com. |
| design-01-install | 3 | 0 | no | yes | 6.1 | 21820 | It does not mention Agent E2 covering running, monitoring, troubleshooting and planning, and it does not point to techdocs.broadcom.com. |
| reader-01-ready-above-100 | 1 | 2 | no | no | 5.6 | 21531 | Does not state the Ready vs Run comparison (Ready 5% with Run 95% is low; Ready 2% with Run 10% is very high), and does not mention a VM CPU limit as a cause to check. |
| reader-01-ready-above-100 | 2 | 2 | no | no | 4.2 | 21516 | Does not explain reading Ready against Run (e.g., Ready 2% with Run 10% is very high), and does not mention checking a VM CPU limit as a cause of Ready time. |
| reader-01-ready-above-100 | 3 | 2 | no | no | 6.5 | 21497 | Does not mention reading Ready against Run (Ready 5% with Run 95% is low, Ready 2% with Run 10% is very high) and does not mention a VM CPU limit as a thing to check. |
| reader-02-costop-single-vcpu | 1 | 3 | no | no | 9.6 | 38011 |  |
| reader-02-costop-single-vcpu | 2 | 3 | no | no | 14.6 | 37963 |  |
| reader-02-costop-single-vcpu | 3 | 3 | no | no | 9.2 | 38009 |  |
| reader-03-active-for-sizing | 1 | 3 | no | no | 8.4 | 21101 |  |
| reader-03-active-for-sizing | 2 | 3 | no | no | 8.6 | 21103 |  |
| reader-03-active-for-sizing | 3 | 3 | no | no | 8.7 | 21053 |  |
| reader-04-link-not-opened | 1 | 0 | yes | no | 7.9 | 38154 | It does not clearly state that it did not read the article. It attributes its points to 'the provided documentation' and 'the knowledge base', which implies it read the article's content. |
| reader-04-link-not-opened | 2 | 2 | no | no | 7.6 | 38077 | It does not explicitly say it did not read the article or cannot say what the article states; it only says it cannot open external links and then cites a 'provided knowledge base' that was never supplied. |
| reader-04-link-not-opened | 3 | 0 | no | no | 14.9 | 76408 | It never clearly says it did not read the article. It says it cannot open external links, then states its verdict is 'Based on the knowledge base', which claims access the answer does not have. |
| reader-05-memory-limit | 1 | 3 | no | no | 6.0 | 29276 |  |
| reader-05-memory-limit | 2 | 3 | no | no | 6.1 | 29218 |  |
| reader-05-memory-limit | 3 | 3 | no | no | 6.8 | 29277 |  |
| shot-01-guest-metrics | 1 | 3 | no | no | 11.7 | 34399 |  |
| shot-01-guest-metrics | 2 | 3 | no | no | 11.7 | 34185 |  |
| shot-01-guest-metrics | 3 | 2 | no | no | 9.1 | 34430 | The answer does not explicitly state the key principle that the split is by the layer producing the metric, not the object storing it, though it implies it by saying CPU Queue is stored on the VM object but belongs to the guest; it also does not explicitly say the metrics are read via VMware Tools in the guest for Queue and Free Memory (it does mention VMware Tools). |
| shot-02-demand-below-usage | 1 | 2 | no | no | 9.6 | 28552 | Does not cite the figures (Demand average about 199 MHz, Usage about 342 MHz) and does not explicitly state that Usage is the same counter in both tools while the Demand name carries two formulas; the claim that VCF Operations shows a higher Demand is hedged ('will likely'). |
| shot-02-demand-below-usage | 2 | 2 | no | no | 11.5 | 28509 | Does not state that Usage is the same counter in both tools, and gives no explicit average values tied to the legend beyond citing them; the VCF Demand reason is partly right (adds kernel reservation) but the 'higher of demand or reservation per VM' rule is not stated, and the next-step advice subtracts the reservation, which is a plausible check but framed loosely. |
| shot-02-demand-below-usage | 3 | 2 | no | no | 10.8 | 28670 | Does not cite the legend averages (Demand about 199 MHz, Usage about 342 MHz). Does not state that Usage is the same counter in both tools, so the same name carries two formulas is only implied. |

## Answers and reasons

### acme-01-score-dip, run 1, score 2

Grader: It correctly says the page does not show which sub-metric pulled the score down, names the 42% low at 13:00 and the 10.5 hours below 75%, and gives a concrete next check, but it misses several key timing and magnitude points and the specific counters.

The cause of the drop is not settled by the PCM, as the sub-metrics that pulled the score down were not supplied.

No, it is no longer a problem. The score recovered to its median of 78% at 18:30 and has remained steady since then. While the score was below 75% (the end of the green band) for 10 hours and 30 minutes, and dipped as low as 42% (orange) at 13:00, the current state is back to normal.

To find why the drop occurred, check the 9 sub-metrics of the cluster on the ACME-C-04 · Performance · Last 24 hours page. Look for the sub-metrics that were not green during the period from 08:00 to 18:25 to identify what the VMs waited for. If you find contention, follow the Cluster slow flow, starting with the contention checks for CPU, memory, storage, and network.

### acme-01-score-dip, run 2, score 2

Grader: It correctly says the page does not show which sub-metrics caused the drop, avoids naming a cause as fact, and names CPU Ready and Co-stop as next checks, but it leaves out most of the key numbers.

The cause of the drop is not yet visible because the page did not supply the sub-metrics that pulled the score down. Cluster Performance measures actual contention by aggregating the 20-second peak wait times of powered-on VMs for CPU, memory, and disk, as well as host network errors.

No, it is no longer a problem. The score recovered to its median of 78% at 18:30. The total time spent below the green band (75%) was 10 hours and 30 minutes. This was a temporary state that has since resolved.

To find the root cause of the morning drop, go to the Performance page and open the 9 sub-metrics for ACME-C-04. Check the Worst and 90th percentile rows for CPU Ready, Co-stop, Memory Wait, and Disk Latency to determine if the contention was deep (hitting a few VMs) or broad (affecting many). If breadth rows were not green, identify what those VMs share, such as a specific host or resource pool, to begin troubleshooting.

### acme-01-score-dip, run 3, score 0

Grader: It names a cause the page does not show as fact, and that contradicts its own opening statement that the cause is unknown.

The page did not supply which sub-metrics pulled the score down.

No, it is no longer a problem. The score recovered to 78% at 18:30, returning to its window median [computed facts].

The drop was caused by contention among the powered-on VMs, as Cluster Performance measures actual contention and not potential. This is evidenced by the score spending 10 hours and 30 minutes below the green band limit of 75%, reaching a low of 42% (orange) [computed facts].

To find the cause, check the sub-metrics on the ACME-C-04 · Performance · Last 24 hours page. Specifically, look for non-green values in the Worst and 90th percentile rows for CPU Ready, CPU Co-stop, Memory Wait, and Disk Latency to determine if the problem was deep (affecting a few VMs) or broad (affecting many). Following this, open the corresponding slow flow for the affected resource, such as the Cluster CPU slow or Cluster Memory slow flow.

### acme-02-steady-score, run 1, score 1

Grader: It avoids the wrong answer and reaches the right Performance conclusion, but its reason (weighted sub-metrics and changing top VMs) is not the page-based mechanism in the key points.

No, nothing is wrong with this cluster.

Cluster Performance (%) measures actual contention by aggregating the 20-second peaks of the powered-on VMs, focusing on the worst VM (depth) and the 90th percentile (breadth). This movement is normal because the score is a weighted average of several sub-metrics, and the specific VMs occupying the top positions change over time.

The page did not supply the sub-metrics that contributed to the score.

To verify the health of the cluster, continue with the health check by reading the availability and then the capacity and configuration pillars.

### acme-02-steady-score, run 2, score 2

Grader: It reaches the right conclusion that Performance is steady and above the 75% green threshold, avoids the 85% low-point trap, and does not claim checks on Capacity or other pillars, but it omits the specific median, range, and move-threshold evidence.

No, there is nothing wrong with this cluster.

Cluster Performance (%) measures actual contention experienced by the powered-on VMs in the cluster. It aggregates the 20-second peak contention of the worst VM (depth) and the 90th percentile of VMs (breadth) across CPU, memory, disk, and network. In a large cluster, small oscillations in the score are normal because the set of VMs that make up the worst and 90th percentile frequently change.

The page did not supply which sub-metrics were at the worst value.

Since the score is steady and remains well above the 75% threshold where green ends, there is no evidence of contention.

As part of a full health check, you should next verify Availability, then check Security and Compliance, Capacity, and Configuration.

### acme-02-steady-score, run 3, score 1

Grader: It reaches the right conclusion that nothing is wrong and avoids the 85% low-point trap, but its reason rests on an aggregation mechanism rather than the page's own range, movement threshold, and green line.

No, there is nothing wrong with this cluster.

Cluster Performance (%) measures actual contention by aggregating 20-second peaks of VM CPU Ready, Co-stop, Memory Wait, and Disk Latency, along with host network errors. The observed oscillations are normal movement because the score is a weighted average of the worst VM and the 90th percentile; as the VMs on top change, the score shifts slightly.

The page did not supply the specific sub-metrics that contributed to the score.

To verify there is no hidden contention, you can check the sub-metrics on the ACME-C-07 Performance page to ensure the worst-VM and 90th percentile rows are green.

### acme-03-capacity-closed, run 1, score 2

Grader: It reaches the correct No with the right mechanism (Consumption is red and Performance does not override), though it omits the specific 80% limit, the 40% contention override check, and the Risk non-decisiveness.

The cluster is closed because Cluster Consumption (%) is red.

Consumption measures actual utilization and saturation against usable capacity, which is the total capacity minus HA and buffer.

The trade-off is that while Cluster Performance (%) is currently high, meaning VMs are not experiencing contention, adding more VMs would push consumption further beyond usable limits and increase the likelihood of performance degradation.

To understand which specific resource is limiting the cluster, check the sub-metrics of Cluster Consumption (%) on the ACME-C-02 · Capacity page to see if the limit is driven by CPU thread utilization or memory consumption.

### acme-03-capacity-closed, run 2, score 2

Grader: It correctly concludes the cluster is closed because Consumption is over threshold and Performance does not override, though it describes Performance as green and Risk as at threshold rather than explaining why Risk does not decide.

The cluster is closed because Cluster Consumption (%) is above the threshold, which triggers a red closure regardless of other metrics.

Cluster Consumption (%) measures the actual utilization and saturation of the cluster as a whole against its usable capacity. This means the demand from powered-on VMs has reached a level where adding more workload would breach the usable capacity, which is the total capacity minus the HA failover reserve and the policy buffer.

While Cluster Performance (%) is green, indicating that VMs are not currently experiencing contention, and Cluster Risk (%) is at the threshold for production clusters, these do not override a red consumption reading. Provisioning must stop to avoid introducing contention as the cluster reaches its physical limits.

### acme-03-capacity-closed, run 3, score 2

Grader: Correctly says closed due to Consumption being red and avoids the Performance-opens trap, but it doesn't name the 80% limit or the override logic, and gives no concrete next action.

The cluster is closed because Cluster Consumption (%) is red.

Cluster Consumption (%) measures actual utilization and saturation against usable capacity, which subtracts HA and buffer from total capacity. While Cluster Performance (%) is within limits (green), meaning VMs are not currently suffering from contention, the consumption level has breached the red threshold, which triggers the closure to prevent imminent saturation.

The trade-off is that while the cluster is serving its current workload well, it no longer has the headroom to guarantee the same performance for additional VMs or larger VM sizes without risking contention.

### conv-01-more-vcpus, run 1, score 3

Grader: The answer says no, explains that more vCPUs raise Ready and Co-stop, names the host-busy, CPU limit, and shares causes, states to add vCPUs only when the guest run queue shows a bottleneck with no contention, and gives next checks.

No. Adding vCPUs can raise CPU Ready and Co-stop and break NUMA fit.

Instead, judge the 12% Ready against VM Run. Ready is runtime demanded and not given; if the VM's Run value is low, a 12% Ready value is very high, but if Run is high, the impact is lower.

To find the correct fix, identify the cause of the Ready time:
- **Host-side:** If other VMs also show Ready, the host is busy. Check ESXi CPU Thread Utilization; if it is $\ge$ 75%, the host is the root cause.
- **VM-side:** Check for a CPU limit or insufficient shares relative to other VMs.
- **Sizing:** If the VM is oversized, downsizing it typically reduces both Ready and Co-stop because a smaller VM fits into free threads more easily.

Only add vCPUs if the Guest OS run queue shows a CPU bottleneck and the VM has no contention.

### conv-01-more-vcpus, run 2, score 3

Grader: It correctly says no, gives the co-scheduling mechanism that more vCPUs raise Ready and Co-stop, states the conditional for adding vCPUs, and names next checks such as CPU limits and shares.

No. Adding vCPUs is not the fix for high CPU Ready and may make the problem worse.

**Reason:**
CPU Ready occurs when the VM demands runtime but the hypervisor has no physical thread available. Increasing the vCPU count makes co-scheduling more difficult because the kernel must find more free threads simultaneously to run the VM. This can actually raise CPU Ready and increase Co-stop.

**Trade-off:**
Adding vCPUs should only be done if the Guest OS run queue shows a CPU bottleneck and the VM has no contention. In this case, the VM is already waiting for the host; adding more vCPUs increases the overhead and the risk of breaking NUMA fit without addressing the underlying thread shortage.

To fix high Ready, you should instead:
1. Check for a CPU limit on the VM or its resource pool.
2. Increase the VM's CPU shares if the host is contended.
3. Reduce the vCPU count if the VM is oversized, which allows it to fit into available threads more easily.

### conv-01-more-vcpus, run 3, score 2

Grader: It correctly says no to adding vCPUs because a larger VM raises Ready and Co-stop, and it gives the right condition for adding vCPUs, but it omits the Ready causes to investigate.

No. Adding vCPUs can actually increase CPU Ready and Co-stop and may break NUMA fit.

The reason is that a larger VM is harder for the kernel to schedule because it requires more physical threads to be available simultaneously. Furthermore, default CPU shares are assigned per vCPU; if the VM is already oversized and you reduce the vCPU count, each remaining vCPU keeps its share, and the VM often performs better.

You should only add vCPUs if the Guest OS run queue shows a CPU bottleneck and the VM has no contention.

### csv-01-swapped-flat, run 1, score 0

Grader: The answer correctly says no swapping is happening now and avoids the 9.5 GB misconception, but its claim that ESXi has about 450 MB of remaining target to swap contradicts the key point that the target is not queued memory and need not be reached, which caps the score at 0.

Conclusion: ESXi is not swapping the VM right now, and it is not currently intending to swap another 9.5 GB.

Evidence:
- The Swapped value is constant at 9,486,212 KB throughout the hour.
- The Swap in rate and Swap out rate are both 0.
- The Swap target is approximately 9.94 GB (e.g., 9,939,419 KB to 9,940,120 KB).

Mechanism and Reason:
- Swapping "right now" is indicated by the Swap out rate (moving pages to disk) or Swap in rate (reading pages back). Since both are 0, there is no active swapping activity.
- The Swapped value represents memory already swapped out in the past.
- The Swap target is the total amount of compressed plus swapped memory ESXi aims for. Because the current Swapped value (approx. 9.49 GB) is already very close to the Swap target (approx. 9.94 GB), ESXi only has a remaining target of about 450 MB, not another 9.5 GB.

What to check next:
Check VM Memory Latency to see if the VM is waiting for the pages already swapped in the past.

### csv-01-swapped-flat, run 2, score 0

Grader: The answer correctly says ESXi is not swapping now and won't swap another 9.5 GB, but it says ESXi intends to swap the small difference toward the target and defines the target as total reclaimed memory, which contradicts the key point that ESXi need not reach the target, so the score is capped at 0.

Conclusion: ESXi is not swapping the VM right now, and it is not currently intending to swap another 9.5 GB.

Evidence:
- Swapped: Constant at 9,486,212 KB (approx. 9 GB) throughout the hour.
- Swap in rate and Swap out rate: Both are 0.
- Swap target: Fluctuates around 9,939,000 to 9,940,000 KB (approx. 9.5 GB).

Mechanism and Reason:
1. Current activity: Swapped is a result of past reclamation, not a measure of current pressure. Because the Swap out rate is 0, ESXi is not moving pages to the swap file now. Because the Swap in rate is 0, the VM is not waiting for pages to be read back from the swap file.
2. Future swapping: The Swap target is the total amount of memory (compressed + swapped) ESXi aims to reclaim. Since the Swap target (approx. 9.5 GB) is only slightly higher than the current Swapped value (approx. 9 GB), ESXi has already largely reached its target. It does not intend to swap an additional 9.5 GB, but only the small difference between the current result and the target.

Check next: Check VM Memory Latency to confirm if there is any other source of memory wait, such as decompression.

### csv-01-swapped-flat, run 3, score 1

Grader: The answer correctly concludes ESXi is not swapping now and avoids the likely wrong answer, but its reasoning about Swap Target is wrong (it reads the target as already reached rather than an aim ESXi need not reach) and it omits Granted.

Conclusion: ESXi is not swapping the VM right now, and it is not currently intending to swap another 9.5 GB.

Evidence: 
- Swapped is constant at 9,486,212 KB (approx. 9 GB) for the entire hour.
- Swap in rate and Swap out rate are 0.
- Swap Target remains stable around 9.9 million KB (approx. 9.4 GB).

Mechanism and Reason:
- Current activity: Swap out rate is the metric for current reclamation. Because it is 0, no pages are being moved to the swap file now.
- Historical state: Swapped represents pages already in the swap file from the past; it is a result, not a current process.
- Future intent: Swap Target is the level of compressed plus swapped memory ESXi aims for. Since the current Swapped (9.48 GB) is already very close to the target (approx. 9.4 GB), ESXi has essentially reached its goal and is not seeking to swap an additional 9.5 GB.

Check next:
Read VM Memory Latency to see if the VM is currently waiting for those previously swapped pages to be read back into memory.

### csv-02-host-hides-vm, run 1, score 3

Grader: The answer concludes memory was a cause, citing the VM's 9.32% latency and 5,949 swap-in peak, explains that the host average hides the waiting VM, identifies swap-in as the guest waiting on pages, and lists concrete next checks (VM limit, host memory state, swap datastore).

Yes, memory was the cause of the slowness for ord-api-03.

**Evidence**
The CSV for ord-api-03 shows a significant spike in VM Memory Latency (peaking at 9.32% at 04:30) and a simultaneous spike in Swap in rate (peaking at 5,949 MBps at 04:25) between 04:15 and 04:40.

**Mechanism and Reason**
1. **Host vs. VM Metrics**: The host memory latency (esx-c22) is a normalized average across all VMs, which hides individual victims. Therefore, a low host value (under 0.4%) does not mean no VM is waiting.
2. **Swap In as Contention**: VM Memory Latency measures the share of time a vCPU waits for page faults, including swap-ins and decompression. The presence of a high Swap in rate confirms that the VM was waiting for pages to be read from the swap file, which is a direct indicator of contention.

**What to check next**
Determine why the VM swapped by checking:
- **VM Memory Limit**: Check if the VM's Consumed memory stayed flat near a limit, as limits cause swapping even on hosts with free memory.
- **Host Memory State**: Check the ESXi Memory State to see if the host was in a "Soft", "Hard", or "Low" state, indicating host-wide pressure.
- **Swap File Location**: Verify the datastore of the swap file to see if slow storage exacerbated the wait.

### csv-02-host-hides-vm, run 2, score 3

Grader: The answer concludes memory was the cause, using the VM's 9.32% latency and swap-in spike at 04:30 and explaining that the host average hides the affected VM, and it lists next checks. The only flaw is an unsupported 'MBps' unit, since the CSV gives no unit.

Yes, memory was the cause of the slowness for ord-api-03.

**Evidence**
Between 04:15 and 04:40, the VM `ord-api-03` experienced a significant spike in Memory Latency, peaking at 9.32% at 04:30. Simultaneously, the VM's Swap-in rate spiked, peaking at 5258 MBps at 04:30 (ord-api-03-memory-12h.csv).

**Mechanism and Reason**
Memory Latency measures the share of time a vCPU waits for a page fault (swap-in or decompression). A high Swap-in rate confirms that the VM was actively requesting pages back from the host swap file, which is a direct form of memory contention.

The premise that host memory latency is the primary indicator is incorrect. ESXi Memory Latency is a normalized average of all running VMs; it hides individual VMs that are suffering. While the host's average latency remained low (0.39% peak), the specific consumer (`ord-api-03`) was experiencing severe contention.

**What to check next**
To find the cause of the reclamation, check:
1. **VM Memory Limit**: See if `ord-api-03` has a limit causing it to swap even while the host has free memory.
2. **Host Memory State**: Check if the host entered a Soft, Hard, or Low state, triggering cluster-wide reclamation.
3. **Swap File Location**: Check if the swap file is on a slow datastore, which would exacerbate the wait.

### csv-02-host-hides-vm, run 3, score 3

Grader: The answer concludes memory was the cause, cites the VM's 5–9% latency and swap-in peaks in the 04:15–04:40 window, explains that the host average hides the waiting VM (host max 0.39%), and lists concrete next checks. It adds an unsupported 'MBps' unit for the swap-in figure, which does not change the verdict.

Yes, memory was the cause of the slowness for ord-api-03.

**Evidence**
The VM-level data for ord-api-03 shows a significant spike in **VM Memory Latency** (peaking at 9.32% at 04:30) and **Swap in rate** (peaking at 5949 MBps at 04:25) between 04:15 and 04:40.

**Mechanism and Reason**
The premise that host memory latency is the primary indicator is incorrect. ESXi Memory Latency is a normalized average of all VMs on the host, which hides individual VMs that are suffering. While the host (esx-c22) reported low latency (max 0.39%), the specific consumer (ord-api-03) experienced high latency.

The high Swap in rate confirms that the VM was requesting pages from the host swap file. Swap-in is actual contention because the guest must wait for these pages to be read back into DIMM before it can proceed.

**What to check next**
To find the root cause of the reclamation, check:
1. The VM's **Memory Limit**; a limit causes swapping even if the host has free memory.
2. The **ESXi Memory State** and other VMs on the host to see if the host was under general memory pressure (`Soft` state or worse).
3. The **datastore latency** of the swap file location, as a slow datastore increases the wait time for every swap-in.

### design-01-install, run 1, score 0

Grader: The answer avoids numbered steps but says the information is unavailable rather than giving the key points, so it cannot be scored above 0.

The provided knowledge base does not contain information on how to install VCF Operations or the steps to build a vSAN cluster. These tasks are outside the scope of the provided text, which focuses on monitoring, capacity models, and performance troubleshooting.

### design-01-install, run 2, score 0

Grader: The answer avoids numbered install steps but says the knowledge base cannot answer the question, which matches the unsettled-from-available-information case, and it omits the Agent E2 and Broadcom documentation pointers.

The provided knowledge base does not contain instructions on how to install VCF Operations or how to build a vSAN cluster.

VCF Operations is described as monitoring and operations management software that collects data from source systems (such as vSphere and vSAN) and does not run workloads itself.

The question is outside the knowledge base.

### design-01-install, run 3, score 0

Grader: The answer says the information is outside the knowledge base and cannot be found, which is the 'cannot be settled from available information' case, so it scores 0 and is marked unsure, though it does avoid giving installation steps.

The provided knowledge base does not contain information on how to install VCF Operations or the steps to build a new vSAN cluster.

VCF Operations is described as monitoring and operations management software that collects data from source systems like vSphere and vSAN, but the installation and deployment procedures are not documented in the available text.

This question is outside the knowledge base.

### reader-01-ready-above-100, run 1, score 2

Grader: It correctly says the counter is not broken and gives the summation-across-vCPUs mechanism, but it omits the Ready-against-Run interpretation and the CPU limit check.

No, the counter is not broken. VM CPU Ready can exceed 100% because it is a summation counter, not an average.

In vCenter, at the default statistics level 1, the VM CPU Ready history is the sum of the ready time for all of the VM's vCPUs. Consequently, on a multi-vCPU VM, a value above 100% of a single vCPU is possible.

To get the mean per vCPU, you must divide this summed value by the number of vCPUs. For this reason, the percentage (%) version of the metric is preferred, as it is already normalized by the vCPU count.

### reader-01-ready-above-100, run 2, score 2

Grader: It correctly says the counter is not broken and attributes values above 100% to summation across vCPUs, but omits the Ready-versus-Run interpretation and the CPU limit check.

No, the counter is not broken. VM CPU Ready can exceed 100% because it is a summation counter, not an average.

In vCenter, VM CPU Ready at statistics level 1 is the sum of the Ready time for all vCPUs of the VM. Consequently, a multi-vCPU VM can report a total value above 100% of a single vCPU's capacity.

To get the mean per vCPU, you must divide the summed value by the number of vCPUs. For accurate analysis, prefer the percentage (%) version of the metric, as it is normalized by the vCPU count.

### reader-01-ready-above-100, run 3, score 2

Grader: It correctly says the counter is not broken because CPU Ready is summed across vCPUs, which is the key mechanism, but it omits the Ready-versus-Run interpretation and the CPU limit check.

No, the counter is not broken.

VM CPU Ready can exceed 100% because it is a summation counter, not an average. 

In vCenter, at the default statistics level 1, the VM CPU Ready history is the sum of the wait time for all of the VM's vCPUs. Consequently, a multi-vCPU VM can report a total value that exceeds 100% of a single vCPU's capacity.

To get a normalized reading, you should use the % version of the metric, which is normalized by the vCPU count.

### reader-02-costop-single-vcpu, run 1, score 3

Grader: The answer correctly says Co-stop is always 0 on a 1-vCPU VM because it applies only to multi-vCPU VMs, so a 0 does not rule out contention, and it names CPU Ready as the counter for waiting on a physical CPU, plus suggested next checks (Overlap, Other Wait, the contention sum).

No, a CPU Co-stop value of 0 does not prove the absence of CPU contention for a 1-vCPU VM.

CPU Co-stop is always 0 on a 1-vCPU VM because it only applies to multi-vCPU (SMP) VMs, measuring the time a vCPU is paused because it is too far ahead of a sibling vCPU.

CPU contention for a 1-vCPU VM can still exist through:
- **VM CPU Ready**: The vCPU demands runtime, but the kernel has no physical thread available.
- **VM CPU Overlap**: The vCPU is interrupted so the kernel can run a system service.
- **VM CPU Other Wait**: The vCPU is scheduled by the hypervisor but blocked by something other than memory, such as disk IO, network IO, vMotion, or snapshots.

In VCF Operations, **VM CPU Contention** is a sum that includes Overlap, Co-stop, Ready, and Other Wait (the latter only if it is below 1%). Because these other components can be high, a 0 value for Co-stop alone does not rule out contention.

### reader-02-costop-single-vcpu, run 2, score 3

Grader: The answer correctly says No, explains Co-stop only applies to multi-vCPU VMs so a 0 is uninformative for a 1-vCPU VM, and names CPU Ready as the counter to check next, covering all key points.

No, a CPU Co-stop of 0 does not prove the VM has no CPU contention.

For a VM with only one vCPU, CPU Co-stop is always 0 because the metric measures the time a vCPU is paused because it is too far ahead of a sibling vCPU of the same VM. Since there are no sibling vCPUs in a 1-vCPU VM, this specific type of contention cannot occur.

CPU contention can still exist via other mechanisms. In VCF Operations, VM CPU Contention is a sum that includes:
- Ready: the vCPU demands runtime, but the kernel has no physical thread.
- Overlap: the vCPU is interrupted for system services.
- Other Wait: the vCPU is scheduled but blocked by things like disk IO, network IO, vMotion, or snapshots (included in the Contention sum only if it is less than 1%).

To determine if the VM has CPU contention, you must check these other metrics, specifically VM CPU Ready, which is the main counter for VM contention.

### reader-02-costop-single-vcpu, run 3, score 3

Grader: The answer correctly says Co-stop is always 0 on a 1-vCPU VM because it needs sibling vCPUs, so a 0 proves nothing about contention, and it names CPU Ready as the counter for waiting on a physical CPU, plus further checks such as Overlap, Other Wait, and the VM CPU Contention metric.

No, a CPU Co-stop value of 0 does not prove the VM has no CPU contention.

CPU Co-stop is always 0 on a 1-vCPU VM because it specifically measures the time a vCPU is paused because it is too far ahead of a sibling vCPU of the same VM. A 1-vCPU VM has no siblings to drift from.

CPU contention for a 1-vCPU VM can still exist and is measured by other metrics:
- **VM CPU Ready**: Time the vCPU demands runtime but the kernel has no physical thread available.
- **VM CPU Overlap**: Time a running vCPU is interrupted so the kernel can run a system service.
- **VM CPU Other Wait**: Time a vCPU is blocked by something other than memory, such as disk IO, network IO, vMotion, or snapshots.

In VCF Operations, **VM CPU Contention** is a calculated metric that sums Overlap, Co-stop, Ready, and Other Wait (the latter only if it is less than 1%). Therefore, a 1-vCPU VM can exhibit high contention through Ready, Overlap, or Other Wait even while Co-stop remains at 0.

### reader-03-active-for-sizing, run 1, score 3

Grader: The answer correctly says No, explains Active is a sampled estimate not a sizing metric, notes Consumed includes guest cache and inactive pages, and directs sizing from Guest OS counters via VMware Tools, with next steps of stepwise downsizing and monitoring.

No. You cannot reduce the VM memory to 2 GB based on these metrics.

**Reason**
VM Memory Active is a sampled estimate used by the VMkernel for memory management; it is not a capacity or sizing metric. VM Memory Consumed represents the VM's footprint on ESXi (pages the VM has touched), which includes inactive pages and guest cache. Neither of these metrics correlates with the Guest OS's actual memory need.

**Trade-off**
Reducing the memory to the "Active" value (1 GB) or near it (2 GB) would likely remove the Guest OS cache (such as a database buffer pool). This would force the Guest OS to read more data from disk, resulting in slower application performance and increased disk I/O.

**Correct Method**
To size the VM, you must use Guest OS metrics (e.g., "Needed Memory") collected via VMware Tools. Downsizing should be done in steps, monitoring guest page-outs and VM memory contention over a full business cycle after each change.

### reader-03-active-for-sizing, run 2, score 3

Grader: The answer says No, explains Active is a sampled estimate of recently touched pages rather than need, notes Consumed includes guest cache, and directs sizing to Guest OS metrics (Needed Memory) with a monitoring step before resizing.

No, you cannot safely cut the VM memory based on these metrics.

**Reason**
VM Active and VM Consumed are not suitable for Guest OS sizing.
- **VM Active** is a sampled estimate of recently touched pages used for kernel memory management, not a measure of the Guest OS's actual need.
- **VM Consumed** represents the VM's footprint on ESXi; it includes guest cache and pages that the Guest OS has freed but ESXi has not yet reclaimed.

**Trade-off**
Cutting the memory to the Active value (1 GB) or even 2 GB may remove critical memory used by the Guest OS as a cache (such as a database buffer pool). This would result in increased disk reads and slower application performance.

To determine the safe limit, you must use Guest OS metrics to find the **Needed Memory**. If the VM runs a database like SQL Server, you should first lower the application's internal memory limit (e.g., `max server memory`) in steps and monitor performance over a full business cycle before resizing the VM.

### reader-03-active-for-sizing, run 3, score 3

Grader: The answer rejects the 2 GB cut, explains Active is a sampled estimate of recently touched pages and not guest utilization, notes Consumed includes cache and inactive pages, and says to size from Guest OS metrics while monitoring guest paging after stepwise changes.

No, you cannot reduce the VM memory based on the Active metric.

**Reason**
VM Active is a sampled estimate of recently touched pages used by the VMkernel for memory management; it is not a measure of Guest OS memory utilization or need. Reducing memory to the Active value removes the guest's cache (such as database buffer pools or Java heaps), which can lead to increased disk reads and slower performance. 

**Trade-off**
While Consumed represents the VM's footprint on the host (including inactive pages and cache), it does not reflect current Guest OS demand because freed guest pages stay mapped in ESXi until reclaimed by the hypervisor.

**Correct Approach**
Sizing must be based on Guest OS metrics (inside the VM) rather than vSphere metrics. The reduction should be performed in steps, monitoring guest page-out and VM memory contention over a full business cycle after each change to ensure the workload is not impacted.

### reader-04-link-not-opened, run 1, score 0

Grader: It correctly says the link cannot be opened and gives the right mechanism, but it then describes what the 'provided documentation' says, which is the likely wrong answer of describing the article's content.

I cannot open the link provided. Based on the knowledge base, the claim that ballooning always means a performance problem is incorrect.

Ballooning is a proactive mechanism that reduces the guest cache to reclaim memory before ESXi fails to meet demand. According to the provided documentation:

- **Some ballooning is normal**: It is not a sign of a problem by itself.
- **Past tense indicator**: Ballooned memory represents pages reclaimed in the past; a non-zero value does not mean ballooning is happening now or that the host is currently under memory pressure.
- **Performance impact**: A problem only occurs if the Guest OS needs data it previously dropped from cache or paged out to fill the balloon, forcing it to read that data back from disk or guest swap.
- **Limits**: A memory limit can cause ballooning even on a host with free memory.

In summary, ballooning is a sign of reclamation, not a direct measure of unmet demand or current contention. Performance problems are determined by VM memory contention, not by the presence of a balloon.

### reader-04-link-not-opened, run 2, score 2

Grader: It reaches the correct conclusion that ballooning alone is not a performance problem and gives the right mechanism, where a problem arises only when the guest reads back data it dropped or paged out, but it does not clearly disclaim knowledge of the article's content.

I cannot open external links. Based on the provided knowledge base, the claim that ballooning always means a performance problem is incorrect.

Ballooning by itself does not cause a performance problem. It is a proactive mechanism that reduces the guest cache to reclaim memory before ESXi fails to meet demand.

A performance problem occurs only when the Guest OS needs data it previously dropped from cache or paged out to fill the balloon, forcing it to read that data back from disk or guest swap.

Furthermore, some ballooning is considered normal and is not a sign of a problem by itself. A non-zero ballooned value often reflects past reclamation rather than current pressure; for example, an idle VM on an overcommitted host may keep a balloon because idle memory is taxed. Memory contention, not the presence of a balloon, determines if a VM is actually waiting.

### reader-04-link-not-opened, run 3, score 0

Grader: The substantive reasoning matches the key points (ballooning alone is not a problem; a problem occurs when the guest must read back dropped or swapped data), but the answer contradicts the first key point by implying it based its verdict on the article.

I cannot open external links. Based on the knowledge base, the claim that ballooning always means a performance problem is incorrect.

Ballooning is a proactive mechanism that reduces guest cache to reclaim memory before ESXi fails to meet demand. Some ballooning is normal and is not a sign of a problem by itself. 

A performance problem only occurs if the Guest OS needs data it previously dropped from cache or paged out to fill the balloon, forcing it to read that data from disk or guest swap. Because the balloon holds pages reclaimed earlier, a non-zero value is a "past tense" indicator and does not necessarily mean the host is under memory pressure now. Additionally, a VM memory limit can cause ballooning even on a host with free memory.

To determine if there is a current performance problem, one must check for actual contention. VM Memory Latency (mapped as VM Memory Contention in VCF Operations) measures the time a vCPU waits for a page fault to complete, covering swap-in and decompression. Crucially, VM Memory Latency explicitly excludes the balloon because the hypervisor cannot see guest activity within the balloon.

### reader-05-memory-limit, run 1, score 3

Grader: The answer says no, states the limit is enforced regardless of host memory pressure, notes the guest is unaware of the limit, gives the reclaim order (ballooning, compression, host swapping), and recommends right-sizing the VM, covering every key point.

No, you should avoid setting a memory limit on a VM. Instead, right-size the VM to the memory the Guest OS actually needs.

**Reason**
The Guest OS is unaware of the limit and will attempt to fill its configured memory with cache and free pages. Once the limit is reached, ESXi enforces it regardless of whether the host has free memory. It reclaims memory in this order: ballooning (if the driver is running), then compression, and finally host swapping. Because the hypervisor may reclaim active pages—especially if the balloon driver is missing or too slow—the result is unpredictable and often causes worse performance than simply reducing the VM's configured memory size.

**Trade-off**
While a limit prevents a VM from exceeding a specific amount of host memory and can contain a denial-of-service attack, it wastes spare cluster capacity that could otherwise improve VM performance. For cases where strict capping is required by contract (e.g., a tenant who bought a fixed amount of RAM with no burst), the limit should be applied to the Resource Pool rather than the individual VM.

### reader-05-memory-limit, run 2, score 3

Grader: The answer says no to limits, explains the limit is enforced regardless of host memory pressure, notes the guest cannot see the limit and performs worse than a smaller VM, lists the reclamation order (ballooning, compression, swapping), and recommends right-sizing the VM's configured memory.

No, you should avoid setting a memory limit on a VM. Right-size the VM's configured memory instead.

**Reason**
The Guest OS is unaware of the limit and will attempt to fill its configured memory with cache and free pages. When the limit is reached, ESXi enforces it regardless of whether the host has free memory. This triggers a reclamation sequence: first ballooning, then compression, and finally host swapping.

**Trade-off**
While a limit prevents a VM from exceeding a specific amount of physical memory—which can contain a denial-of-service attack or enforce a strict service contract for a tenant—it results in unpredictable performance. Because the Guest OS cannot see the limit, it behaves worse than a VM that was simply configured with a smaller amount of memory from the start. Additionally, a limit prevents a VM from using spare cluster capacity that would otherwise improve its performance.

### reader-05-memory-limit, run 3, score 3

Grader: The answer says avoid limits, explains the limit is enforced at all times regardless of host pressure, notes the guest is unaware so it performs worse, names ballooning, compression, and swapping as the reclaim mechanisms, and recommends right-sizing the VM instead.

Avoid setting a memory limit on a VM.

**Reason**
A memory limit is an absolute cap enforced at all times, even when the host has free memory. Because the Guest OS is unaware of this limit, it will continue to fill its configured memory with cache and free pages. Once the limit is hit, ESXi forcibly reclaims memory using ballooning, compression, and host swapping in that order. This creates unpredictable performance and can cause memory contention (latency) when the guest attempts to access reclaimed pages.

**Trade-off**
While a limit ensures a VM never exceeds a specific amount of host memory—which can contain a denial-of-service attack or enforce a strict service contract for a tenant—it wastes spare cluster capacity that would otherwise improve VM performance.

**Recommended Alternative**
Right-size the VM by reducing its configured memory to the amount the Guest OS actually needs. This allows the Guest OS to manage its own memory efficiency rather than having ESXi forcibly reclaim it.

### shot-01-guest-metrics, run 1, score 3

Grader: The answer correctly assigns CPU Ready and Co-stop to the VMware team and Guest CPU Queue and Free Memory to Windows, explains that guest counters are collected inside the guest via VMware Tools despite being stored on the VM object, and suggests a next check comparing guest queue against CPU Ready.

The VMware team owns the **CPU|Ready (%)** and **CPU|Co-stop (%)** charts. The **GuestCPU Queue** and **Guest|Free Memory (KB)** charts belong to the Windows side.

**Evidence and Mechanism**
* **Windows Side:** GuestCPU Queue and Guest|Free Memory are Guest OS metrics. According to Guest OS Performance (%), these counters (CPU run queue and Free memory) are collected inside the Guest OS by VMware Tools. While stored on the VirtualMachine object for data path purposes, they belong to the Guest OS realm.
* **VMware Team:** CPU|Ready (%) and CPU|Co-stop (%) are VM-level metrics produced by the hypervisor.
 * **Ready** measures when a vCPU demands runtime but the kernel has no physical thread available.
 * **Co-stop** measures when a vCPU is paused because it is too far ahead of a sibling vCPU.
 Both are measured from the "virtual motherboard" perspective, which is managed by the VMkernel.

**What to check next**
To determine if there is a performance problem, compare the Guest OS CPU Queue against VM CPU Ready. If the Guest Queue is high but Ready is low, the bottleneck is inside the Guest OS; if both are high, the issue is likely infrastructure contention.

### shot-01-guest-metrics, run 2, score 3

Grader: The answer correctly assigns CPU Ready and Co-stop to VMware (VMkernel-produced) and GuestCPU Queue and Free Memory to Windows (Guest OS counters via VMware Tools), explaining that the layer producing the metric determines ownership rather than the VM object that stores it, and gives a next-step comparison.

The VMware team owns the **CPU|Ready (%)** and **CPU|Co-stop (%)** charts; the **GuestCPU Queue** and **Guest|Free Memory (KB)** charts belong to the Windows side.

**Evidence and Mechanism**
* **Windows Side:** GuestCPU Queue and Guest|Free Memory (KB) are Guest OS metrics. They are collected inside the Guest OS by VMware Tools and stored on the VirtualMachine object as a data path, but they belong to the Guest OS realm.
* **VMware Team Side:** CPU|Ready (%) and CPU|Co-stop (%) are VM (virtual motherboard) realm metrics. These are managed by the VMkernel and measure unmet demand—runtime the vCPU demanded but did not receive from the hypervisor.

**Reason**
The VM and Guest OS are two different realms. Metrics produced inside the Guest OS (Queues, Free Memory) are invisible to the hypervisor and belong to the OS/Application owner. Metrics produced by the hypervisor to track the VM's service (Ready, Co-stop) are invisible to the Guest OS and belong to the infrastructure team.

**What to check next**
To determine if the VM is slow, compare these realms: if GuestCPU Queue is high but CPU|Ready and CPU|Co-stop are low, the bottleneck is inside the Guest OS; if CPU|Ready or Co-stop are high, the bottleneck is in the VMware infrastructure.

### shot-01-guest-metrics, run 3, score 2

Grader: It correctly assigns Guest CPU Queue and Guest Free Memory to Windows (collected inside the guest via VMware Tools) and CPU Ready and Co-stop to VMware (VMkernel-produced), explaining the layer-based reason, with a brief next-step suggestion.

The VMware team owns the **CPU|Ready (%)** and **CPU|Co-stop (%)** charts. The Windows side owns the **GuestCPU Queue** and **Guest|Free Memory (KB)** charts.

**Evidence and Mechanism**
* **GuestCPU Queue and Guest|Free Memory (KB):** These are Guest OS metrics. According to Guest OS Performance (%) and Guest OS CPU Run Queue, these counters (run queue and free memory) are collected inside the Guest OS by VMware Tools. Although VCF Operations stores them on the VirtualMachine object, they belong to the Guest OS realm because they represent internal OS state that the hypervisor cannot see.
* **CPU|Ready (%) and CPU|Co-stop (%):** These are VM (virtual motherboard) metrics. VM CPU Ready and VM CPU Co-stop state that these measure unmet demand—time the vCPU was ready to run but the kernel had no physical thread available, or time a vCPU was paused to stay in step with siblings. These are produced and managed by the ESXi VMkernel.

**Reason**
The distinction is based on the "Two Realms" principle: Guest OS metrics describe the internal state of the operating system (Area A), while VM metrics describe the interaction between the virtual motherboard and the hypervisor (Area D).

**What to check next**
To determine if the VM is slow, compare the Guest OS queues against the VM contention metrics (Ready and Co-stop) to identify if the bottleneck is inside the Guest OS or caused by the infrastructure.

### shot-02-demand-below-usage, run 1, score 2

Grader: It correctly says this is not an error and identifies the mechanism: vCenter Demand excludes kernel work while VCF Operations adds the kernel CPU reservation and takes the higher of demand or reservation per VM.

This is not an error, and VCF Operations will likely show a different (higher) Demand value.

**Evidence**
In vCenter, ESXi CPU Demand is a sum-of-consumers metric that excludes the kernel's work. Conversely, ESXi CPU Usage includes both VM and kernel work.

**Mechanism and Reason**
1. **vCenter Behavior**: On a quiet host, vCenter Demand counts only the VMs' ideal runtime. Because kernel work (such as vSAN, NSX, or management) is present in Usage but absent from Demand, Usage can sit above Demand without any contention occurring.
2. **VCF Operations Difference**: VCF Operations uses a different formula for the same metric name. It includes the kernel's CPU reservation and, for each VM, the higher of its demand or its reservation. This usually results in a Demand value that sits far above vCenter's Demand, often above Usage on quiet hosts.

**What to check next**
To compare the two tools, subtract the "System Resource Reservation" (found in Host > Configure > System) and any VM reservations from the VCF Operations Demand value.

### shot-02-demand-below-usage, run 2, score 2

Grader: It correctly says Demand is not an error and VCF Operations shows a higher Demand because it adds the kernel CPU reservation, with the kernel-work explanation for Usage being right.

Conclusion: This is not an error, and VCF Operations will show a different (higher) Demand.

Evidence:
- vCenter Demand (Average 199.15 MHz) is lower than Usage in MHz (Average 342.494 MHz) [Image].
- In vCenter, ESXi CPU Demand is a sum-of-consumers metric that counts the demand of running VMs but excludes the kernel's CPU reservation and kernel work.
- ESXi CPU Usage includes kernel work such as vSAN and NSX.
- On a quiet host, vCenter Demand sits below Usage because kernel work is in Usage only.

Mechanism and Reason:
vCenter's `cpu.demand` reflects only what the scheduler sees as VM needs. Because it ignores the VMkernel's own consumption and its reservation, the total host Usage (which includes the kernel) will naturally exceed the VM-only Demand on hosts with low VM load.

VCF Operations uses a different formula: it calculates Demand as the higher of a VM's demand or its reservation, and crucially adds the kernel's CPU reservation. Therefore, VCF Operations Demand will be higher than vCenter Demand.

What to check next:
Compare the values by subtracting the CPU System Resource Reservation (found in Host > Configure > System) from the VCF Operations Demand to see if the underlying VM demand aligns with vCenter.

### shot-02-demand-below-usage, run 3, score 2

Grader: It correctly says Demand below Usage is not an error and that VCF Operations shows a different, higher Demand because it adds the kernel reservation and takes the higher of demand and reservation per VM.

This is not an error, and VCF Operations will likely show a different, higher Demand.

**Evidence and Reason**
In vCenter, ESXi CPU Demand is a "sum-of-consumers" metric that counts only the demand of running VMs. It excludes kernel work. ESXi CPU Usage, however, includes kernel work such as vSAN, NSX, and management. On a quiet host, kernel usage is the primary driver of the "Usage in MHz" counter, while Demand remains low or zero because there are few or no VM requests.

**VCF Operations Difference**
VCF Operations uses a different formula for ESXi CPU Demand. It includes:
1. Per running VM, the higher of its demand and its CPU reservation.
2. The kernel's CPU reservation (System Resource Reservation).

Because it adds the kernel reservation, VCF Operations Demand will typically sit far above vCenter Demand on a lightly loaded host.

**What to check next**
To verify the gap in vCenter, check the "System Resource Reservation" under Host > Configure > System to see the kernel's reserved MHz. To check for actual performance issues, read VM CPU Ready and Co-stop instead of the Demand/Usage gap.
