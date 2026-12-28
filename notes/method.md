# Method specifications

Written 26 December 2026, during Stage 0. Each method is described from its paper. Anything the paper leaves open is listed as a choice, with the alternatives we will test.

Notation: `L` successful logins, `F` failed logins, `p` legitimate failure rate, `c = p/(1-p)`, `k` a group of traffic.

## Predictions, written after a small pilot and before the main study

Written on 26 December 2026 at 14:08 (India time), before the first study code was committed at 14:34. Two cautions:

- **H1 was not a blind guess.** The pilot in `pilot/` had already shown false attacks.
- **The time comes from our own working records.** This table was added to the public history later, so a reader cannot confirm the date from the commits.

The wording of the predictions has not changed since.

| | Prediction | Wrong if |
|---|---|---|
| H1 | With realistic users and no attack, HS19 with account groups reports an attack | The reported ratio is below 1% on both simulators |
| H2 | More data does not fix H1 | The reported ratio falls towards zero as the site grows |
| H3 | Shuffling failures between users removes it | It survives the shuffle, which would mean our code or explanation is wrong |
| H4 | IP and browser groups fail less than account groups | They invent as much or more |
| H5 | User variation and attack cannot be separated from `F` and `L` alone | Some estimator using only those counts recovers both |

`F` is failed logins and `L` successful ones. Results are in `findings.md`.

## 1. HS19: Herley and Schechter 2019 (read in full)

### Assumptions
- **A1.** Successful malicious logins are a tiny share of all logins. The paper says this suits guessing, but not attackers using reused passwords.
- **A2.** The legitimate failure rate does not depend on the feature used for grouping.
- **A3.** Legitimate features are independent of each other and change slowly.

The paper calls A2 and A3 restrictions: use only features where they hold.

### Attack ratio
1. Split accounts into 20 equal groups, ordered by `F/L` over a ranking period.
2. On **different days**, compute `F(k)/L(k)` for each group.
3. `c_hat = min_k F(k)/L(k)`, using only groups large enough for a narrow confidence interval (eq. 8).
4. Attack failures: `F(k) - c_hat * L(k)` (eq. 6).
5. Attack-to-legitimate ratio: `(F(k) - c_hat*L(k)) / (L(k) * (1 + c_hat))` (eq. 7).

Confidence interval for `p`: `p +/- 1.96*sqrt(p(1-p)/n)` (eq. 4).

### Per-request odds
- Take the legitimate distribution of feature `x` from the least attacked group `k0` (eq. 9).
- `alpha(k) = 1/(1 + ratio(k))` (eq. 11).
- `theta(x) = (P(x) - alpha*P0(x)) / ((1 - alpha)*P0(x))` (eq. 12).
- Odds that a request is malicious: `theta * ratio`.

### Safeguards in the paper, which a fair test must include
- **Estimate on different days from the ranking.** This removes bias from luck. It does not remove lasting differences between users, because careful people stay careful.
- **Corroboration.** Confidence rises if several groups agree on the lowest value. If users differ, the lowest groups should disagree, so this check may warn of the problem. The paper gives no rule for how close is close enough.
- **Longer periods for small sites.**
- **Mobile and desktop handled separately,** because their failure rates differ. The paper therefore accepts that failure rates can vary by type of traffic. We found no discussion of lasting differences between individual users.

### Choices we have to make
| Open point | Default | Also test |
|---|---|---|
| Ranking period | 7 days | 1 and 28 days |
| Accounts with no successes, where `F/L` is undefined | Rank last | Drop |
| Ties, common over 1 day | Random order, seeded | Order by volume |
| Accounts not seen while ranking | Leave out, report the share | Put in their own group |
| "Narrow enough" interval | Half-width at most 10% of `p` | 1% (the paper's example) and 25% |
| Corroboration rule | Report the spread of the 3 lowest groups | Refuse to answer if they differ by more than the interval |

The ranking and corroboration choices could change the conclusion, so results are shown for all of them.

## 2. PROS: Herley 2022 (read, apart from appendices)

- Pick features believed independent for legitimate traffic, such as country and browser, within a subset `S`.
- **Algorithm 1.** Cross-tabulate feature `x_j` against the features independent of it. Find the largest cluster of columns with proportional counts. Average them to get the legitimate distribution of `x_j`.
- **Algorithm 2.** `Odds(x|S) = P(x|S) / (0.5 * product of legitimate P(x_j|S)) - 1`. The 0.5 is a placeholder and does not affect the ranking.
- **Attack share.** Eq. 12 gives an upper bound on the *legitimate* share, so one minus it is a **lower bound on the attack share**. It can be tightened, but the paper warns this is sensitive to sampling.

It does not use failures, so it tests a different weakness: legitimate features that are not really independent.

| Open point | Default | Also test |
|---|---|---|
| How close columns must be to count as proportional | KL-divergence cutoff, tuned on tuning seeds only | A range of cutoffs |
| Which features are independent | True by construction in one simulator setting | A setting where browser depends on country |
| Rare values | Merge into "other" | Different cut-offs |

Stated limits: needs a lot of data, and the abuse must exceed the noise in the legitimate estimate.

## 3. Javed and Paxson 2013 (sections 3 to 6.2 read)

1. Group logins into events of `n = 100` attempts. `Y` is the number of failures in each.
2. First remove obvious attackers: 20 or more failures at one server in an hour with no success.
3. `S = max(0, S + Y - mu - k)`. Alert when `S > H` and still rising.
4. Published settings: `mu = 7`, `k = 5`, `H = 20`. Expected: one false alarm per 3,720 events, and detection after about 5 events.
5. Drop the alert if it disappears once the worst single source is removed.

They model legitimate failures as beta-binomial because users differ and one person's attempts are linked. So this 2013 paper **already accounts for differences between users**, which HS19 does not.

| Open point | Default | Also test |
|---|---|---|
| `mu` for a web site | From an attack-free simulated period, given to the method | From a period that already contains an attack |
| `H` | Set to match the shared false-alarm rate | Published value |
| Second stage, which names the attackers | Left out: partly manual, and relies on SSH servers | None |

Our version is therefore the alarm only, and must be described that way.

## 4. Fixed thresholds

- **Per IP:** 10 failures in a day, and 1,000 in a day. Both were tested by Bohuk (2024).
- **Site-wide:** failure rate above a cutoff in a time window.

Cutoffs are also tuned to match the shared false-alarm rate.

## 5. Oracle

HS19 with the true `p` in place of the estimate. It shows how much error comes from estimating `c`. It is a benchmark, not a usable method.

## 6. Herley 2023 (read in full)

*Approximating Naive Bayes on Unlabelled Categorical Data*. With "login succeeded" as its signal and the same groups, its bot share is `1 - s/max s(k)`, where `s` is the success rate. HS19's ratio is `max s(k)/s - 1`, so the two are the same number written differently, and our HS19 results apply to both.

It takes the maximum over every group of every feature at once, tested in `experiments/several_features.py`.

## Change log
Any change made after seeing results goes here, with its date and reason.

**26 December 2026, while coding, before any experiment ran**
- Dropped "rank by `F/(F+L)`" for accounts with no successes. It always gives the same order as "rank last".
- "Narrow enough" is measured against the site's observed failure rate, not the group's own. Measuring against its own rate would throw out the lowest groups simply for being low.
- Corroboration rule: the lowest and third-lowest groups agree if their 95% intervals overlap.
- `c_hat` is applied to all traffic in the estimation period, including accounts that could not be ranked, because the paper treats `c` as one constant for the site.

**26 December 2026, Stage 2, written before HS19 was run on simulator B**
- **Correction to calibration.** "About 2 requests a day" (Gossamer) is per user *active that day*. Averaged over all valid users it is 0.28 at university 1 (49,302 requests a day, 177,286 users). Stage 1 used 2 for everyone. Simulator B uses 0.28, and we rerun simulator A at 0.28.
- **Sparser data needs longer periods.** Defaults for low activity are 28 days of ranking and 7 of estimation, as the paper advises for smaller sites.
- **Browser groups.** Each browser version is its own group, with no ranking step. A category must also have enough traffic to pin down the site's overall rate, because equation 4 gives a zero-width interval to any group with no failures.
- **IP groups.** Ranges are ranked and grouped exactly as accounts are.
- **Devices apart.** The paper advises handling mobile and desktop separately. We estimate each, then add up the attack and legitimate requests.
- **New experiment: persistence.** Stage 1 showed the effect needs lasting differences. We vary how long they last.

**26 December 2026, after seeing the first Stage 2 results**
- Split the "identical habits" case in `s2_causes.py` into three, and added `s2_temporary.py`, because identical people still gave 2.1%. No method or simulator setting was changed.

## Simulator B

Nobody is given a failure rate. Each day, each user logs in some number of times per device, and:

- typed passwords are mistyped with a chance that differs by person and is higher on phones; people retry, and sometimes quit
- saved passwords almost never fail
- people who type sometimes forget, guess a few times, then reset or give up
- after a reset they slip more for 14 days, saved copies may be out of date, and an app may keep retrying the old password for days

**Set by assumption, not data:** the spread of typing skill (log sd 0.8), forgetting rate, reset rate and settling period.

Tuned to university 1 in Gossamer, without running any detection method. Figures are in `results/calibration_b.json`.

| Quantity | Simulated | Published | Use |
|---|---|---|---|
| Requests per user per day | 0.28 | 0.28 | Fitted |
| Requests failing | 5.1% | 5.0% | Fitted |
| Requests from mobile | 30.6% | 31.0% | Fitted |
| Mobile failure rate | 3.7% | 4.0% | Fitted |
| Desktop failure rate | 5.7% | 5.5% | Fitted |
| Users with no failures in 212 days | **48%** | **33%** | Held back, missed |
| Requests per active user-day | **1.3** | **2.0** | Held back, missed |
| Per-user failure rate: mean, best 10%, worst 10% | 6.0%, 0%, 18% | 8%, 0.4%, 20% | Held back, different university |

The first miss matters: B has too many users who never fail, which could exaggerate the effect. We first ran B with fewer saved passwords, then refitted it (see "Simulator B refitted to the 33% figure" below).

Gossamer's session figures are not used. Its average of 2.25 attempts per session cannot be squared with 5% of requests failing if a success ends a session.

## Simulator B refitted to the 33% figure

**28 December 2026, written before HS19 was run on these versions.** A reviewer pointed out that B's biggest miss, 48% of users never failing against 33% published, could exaggerate the false attack.

- `experiments/calibrate_never_fail.py` fits B to the 33% as well as the other five figures. It runs no detection method. The 33% is therefore no longer an independent check.
- In trial runs, removing saved passwords was not enough on its own, so people also have to be more alike in typing or in how often they log in. Being more alike could shrink the false attack.
- Several mixes fit equally well, so we fit three. **"A bit of each" is the main one**, because it needs no extreme setting. The other two show how much the choice matters.
- `experiments/refit.py` then reruns the main results on all three: true ratios from 0% to 25% for every grouping, the shuffle check, and 1 million accounts.
- H1's rule is unchanged: it fails if account groups report under 1% with no attack. All three results are reported whatever they show.

## Herley 2023 with several features, rules written 28 December 2026 before any run

Section 6 says the paper's estimate equals HS19's when both use the same groups. Its one difference is taking the best-looking group of *any* feature. This tests that.

- **Main version:** browser versions and IP ranges together, each range its own group with no ranking, since the paper suggests both features. We also run each alone, and with HS19's account groups added, which is our idea and not the paper's.
- **Which groups count:** the same traffic rule as HS19 (interval within 10% of the failure rate). The paper gives none. 25% is also run.
- **Sites:** simulator B refitted to 33%, main version, 300,000 accounts, 20 sites. With no attack we add the other two fits, a case where password-manager users share office networks, and 1 million accounts (10 sites).
- **Attackers:** one that leaves some browsers and ranges clean, and one that copies real users in both.
- **Known beforehand:** adding a feature can only raise the estimate or leave it alone. So with no attack several features cannot beat one, and the open question is by how much they are worse.
- **The paper's claim:** the estimate is a lower bound if real failures are unrelated to the features. In the simulator they are related through the device, and through offices in that one case. We call the claim broken in practice if the main version reports 1% or more with no attack, the same line as H1.
- **What could count in its favour:** a smaller average error than HS19 with browsers, devices apart, at 1%, 5% or 25%.
- **Not tested:** its ranking of single requests, or handling devices apart, which this paper does not suggest.

## Rerunning Stages 3 and 4 on the refitted users, rules written 28 December 2026 before any run

- **Only the users change,** to "a bit of each". Methods, seeds, attacks, false-alarm matching and pass marks stay as they were. Alarm limits are learned again from quiet sites with the new users, by the same rule.
- **Alarms:** the main comparison only, where sites differ. The look-alike sites need no rerun, as they do not use simulator B.
- **PROS cutoff:** chosen again by its original rule on quiet sites.
- **Repair:** same pass mark. With no attack it must report less than half of what HS19 reports, and be closer than HS19 at 1%, 5% and 25%, for new attacks and those under way. The other two fits are run as well. **We expect it to do worse on the first part,** because HS19's own false attack is now smaller.
- The first version's results are kept, and both are reported.

## Stage 3 rules, written 26 December 2026 before any scoring

**Look-alike sites (E6).** The construction and its proof are in `src/phantom_logins/sim/twins.py`. H5 fails if any count-only estimator separates the twins.

**Daily traffic.** Simulator B, 100,000 accounts, about 28,000 requests a day. Every alarm first learns from 14 days, then scores 7. All days share a site-wide wobble in typos and forgetting (log sd 0.1), because a perfectly steady site would flatter simple alarms. The size of the wobble is an assumption, so we also run 0 and 0.2.

**Matched false alarms.** Each method's threshold is the 95th percentile of its highest score over a quiet week, from 200 tuning sites (seeds from 1000). So about 1 quiet week in 20 raises a false alarm. Attacks are scored on 60 other sites (seeds from 0). "Detected" means an alarm within 7 days.

**Attackers.** Spread out: 10,000 addresses, 5 browsers, 12 of 25 regions. Few sources: 5 addresses, 1 browser, 1 region. Look-alike: 10,000 addresses, same browsers and regions as real users. Already under way: as spread out, but also present while the alarm learns.

**Choices made for each method**
- **CUSUM:** first stage only. The paper drops alerts caused by one source; we keep them, because we ask whether there is any attack. The published step `k=5` looks for a jump of 10 failures per 100. We add `k=0.5`, for smaller jumps.
- **PROS:** the paper gives no cutoff for "proportional". See the change below. Learning on past days and scoring new ones follows the paper. Using its attack-share floor as an alarm is our idea.
- **HS19 as an alarm:** the reported ratio for the day. The interval limit is loosened to 25%, or it would decline most days.
- **HS19 per-request odds:** groups are regions, the feature is browser, devices apart.
- **Request ranking** covers PROS and HS19 only, with "did this login fail?" as a plain reference.
- **PROS when its own assumption fails:** a share of users pick browsers by region (`local_tastes`).

**Changed after a first trial of the code on one site, before any comparison was run**
- **PROS similarity test.** The first version was a likelihood-ratio test that assumed independent requests. The same people log in repeatedly, so it called ordinary regions different and PROS never answered. We now use a plain divergence cutoff (Jensen-Shannon, a symmetric KL), as first specified. The cutoff is the smallest of 0.005, 0.01, 0.02, 0.05 and 0.1 at which PROS sees at least 95% of quiet tuning sites as fully clean. (A first rule, that PROS merely gives an answer, was met by any cutoff and was dropped.) It is chosen by `experiments/s3_tune_pros.py`, which never sees an attack.
- **HS19 browser alarm.** Interval limit 50%, because at 25% it declined on quiet days but answered under attack, which would have leaked the answer.

**26 December 2026, after seeing the first alarm comparison**
- Every simulated site had the same normal failure rate, so thresholds tuned on quiet sites transferred perfectly. That handed absolute alarms information a real site would lack. We added `site_spread`: each site's typos and forgetting are scaled by its own factor (log sd 0.3, chosen from Gossamer's two universities at 5.0% and 7.7%). **This is now the main comparison.** The original version is still run and reported.
- Added an alarm that compares today's failure rate with the site's own past.
- HS19 per-request odds: rearranged equation 12 to avoid 0/0 when a region has almost no attack. Found by a test, before any comparison.

## Stage 4 rules, written 26 December 2026 before the final runs

**Repairs (E10).** Counts alone cannot separate careful users from an attack, so a repair needs other information. Two sources, five estimates:
- **Own past:** the site's failure rate in an earlier 28 days replaces the lowest group's.
- **Unresolved failures:** a failure is resolved if the same account succeeds from the same device at any time that day. Guessers almost never succeed. We try counting all unresolved failures as attack, HS19 on unresolved failures only, and unresolved failures against the site's own past.

Designed on seeds 7000 to 7005 (`s4_repair_design`), where results were seen before this was written. Tested once on seeds 9000 to 9019.

**The proposed repair is "unresolved, all", read as a ceiling.** It passes if, on the fresh seeds, it reports less than half of what HS19 reports with no attack, and has a smaller average error at 1%, 5% and 25%, for new attacks and for those under way.

**Expected failures, from the design seeds:** it is always high by the rate at which real users give up. That grows when devices are not recognised or people give up more. Anything compared with the site's own past should be blind to an attack already under way.

**Quiet attacker (E9).** Same daily traffic and false-alarm matching as Stage 3, sites differing (log sd 0.3), fresh test seeds 9000 to 9059. For each alarm: the largest tried attack that is caught on at most half of the sites within 7 days. Successes are assumed at 1 per 1,000 guesses.

## Public data rules (E11), written 26 December 2026

Written after reading the dataset's paper and looking at the first 1.5M rows (column names, totals, largest user), but before computing anything per user over time.

**What synthesis kept.** The authors say they replaced each distinct value with a random stand-in and added noise to the timing, keeping the relations between values. So each user's number of successes and failures may be close to real. We check this against the login-history figures in the paper (mean 3.8, median 2, SD 9.35, maximum 5,972).

**Catch-all user.** One user ID holds over a third of the first rows. If nearly all its logins fail, we treat it as "unknown username" and leave it out of account analyses.

**Three nested sets of traffic:** all known users; the same without listed attack IPs; the same from Norway only, where the service's customers live. The last is the closest to legitimate traffic, but **it is not known to be attack-free**, so no result here can show that a reported attack is false.

**Persistence.** The year is cut into 28-day blocks. For blocks a and b, `sum((Fa - pa Na)(Fb - pb Nb)) / sum(Na Nb)` over users estimates how much of the between-user variance in failure rate is shared by the two blocks. We plot it against the gap. If it stays level, differences last; if it falls to zero, they do not. Simulator B gets the same treatment. Uncertainty is from resampling users. Because a few users could dominate, we repeat it leaving out the 0.1% with the most failures.

**Methods.** HS19 on accounts (84 days to rank, the next 28 to estimate), HS19 on browsers with devices apart, and unresolved failures (no success for that user and IP that day). HS19 accounts is also run after shuffling failures between users, which shows how much of its answer comes from lasting differences.

**26 December 2026, after seeing the first public data results: two extra checks** (`s4_public_checks.py`)
- **Was timing kept within each user?** If synthesis shuffled a user's logins over the year, lasting differences would appear even if none were real. Real failures come in bursts, so we compare how often two consecutive logins by one user have the same outcome, by the gap between them, with the same users after shuffling their own outcomes.
- **Accounts that never succeed.** About a million user IDs have no success. We repeat the persistence measure using only users who succeeded at least once in the first 56 days, measured on the days after that, so that being chosen does not depend on what is measured.
