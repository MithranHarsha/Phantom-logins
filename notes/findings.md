# Findings

## Stage 1, 26 December 2026

One simulator (A), one method (HS19 with account groups). Unless stated: 300,000 accounts, 2 logins a day each, 80% of accounts targeted, accounts ranked over 7 days and measured on the next day, 20 simulated sites per row. "Ratio" is attack requests per legitimate request. "Realistic" users have failure rates spread like those published by Hastings et al. (2024). "Identical" users all fail 8% of the time.

### 1. The method works when its assumptions hold
Identical users, 28-day ranking: a true 25% is reported as 25.1%, and 50% as 50.2%. This is the check on our implementation. (`e1_recovery_summary.csv`)

### 2. With realistic users it reports an attack that is not there

| True ratio | Realistic, 7 days | Realistic, 28 days | Identical, 7 days | Identical, 28 days |
|---|---|---|---|---|
| 0% | **5.6%** | **7.7%** | 0.3% | 0.3% |
| 1% | 5.6% | 7.8% | 0.3% | 0.3% |
| 5% | 6.6% | 12.2% | 1.3% | 3.3% |
| 10% | 10.5% | 18.3% | 4.7% | 9.6% |
| 25% | 29.9% | 34.5% | 23.0% | 25.1% |

HS19 says its estimates always err towards calling traffic legitimate. Here they do not.

It also misses attacks. With identical users and 7 days, a true 5% is reported as 1.3%. (`e1_recovery_summary.csv`)

### 3. More data does not help
With no attack and realistic users, the reported ratio levels off: 5.5% at 1 million accounts and 5.4% at 10 million. For identical users it falls towards zero (0.06% at 10 million). A longer ranking period makes it worse: 2.1%, 5.6% and 7.7% for 1, 7 and 28 days, because careful users are found more accurately. The 10 million row uses 5 sites. (`e3_scale_summary.csv`, `e3_largest_summary.csv`, `e1_recovery_summary.csv`)

### 4. It needs lasting differences between users

| No attack, realistic users | Reported |
|---|---|
| As simulated | 5.6% |
| Failures shuffled between users | 0.3% |
| Users still differ, but not in a way that lasts from one period to the next | 0.4% |
| Identical users | 0.3% |

(`e5_nulls_summary.csv`)

### 5. Theory predicts the size
A formula worked out without the simulator matches to within 0.35 percentage points wherever it applies. The leftover is always positive, as expected when picking the smallest of 20 noisy groups. It does not apply to 28 days with the two narrowest spreads tested above zero. (`e2_theory.csv`)

The effect grows smoothly with user spread. At 7 days it is 0.7% for a very narrow spread (concentration 200) and 5.6% for the realistic one (8).

### 6. The paper's cross-check does not warn of it
The paper suggests more confidence when several groups agree on the lowest rate. Under our rule, the groups agreed on all 20 sites with realistic users and no attack. Many accounts have no failures while being ranked, so several of the lowest groups are equally careful. They agree with each other and are all misleading. With a 25% attack they disagreed on all 20 sites. The paper gives no exact rule, so other rules may behave differently. (`choices_summary.csv`)

### 7. Our reading of the paper's open points does not change the answer
Across every variant that gave an answer, realistic users with no attack were reported at 5.5% to 6.3%. Demanding very narrow intervals (1%) made the method decline to answer at this site size. (`choices_summary.csv`)

## Hypotheses so far

| | Status |
|---|---|
| H1: reports an attack with realistic users and none present | Supported on simulator A. Needs simulator B |
| H2: more data does not fix it | Supported on simulator A, up to 10 million accounts |
| H3: shuffling failures removes it | Supported on simulator A |
| H4, H5 | Not tested yet |

## What this does not establish
- **Anything about real sites.** This is our own simulator.
- **That real users differ this consistently.** Simulator A gives each user one fixed failure rate forever. Finding 4 shows the effect depends on this. We have a published figure for how much users differ, but none for how long the difference lasts. This is the biggest open question.
- **The exact size.** The spread comes from one university and includes MFA errors. Part of it is chance, because rates were measured from limited logins, so true differences may be smaller.
- **That HS19 fails with other groupings.** IP and browser groups come in Stage 2.
- **Behaviour with bursts, retries or users who log in at different rates.** Simulator A has none of these.
