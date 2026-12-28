# Findings

**Question:** can published label-free methods measure how much login traffic is an attack, or do they mistake ordinary differences between users for one?

**Answer:** from success and failure counts alone, no method can tell the two apart, at least while requests arrive independently. The 2019 method (HS19) is accurate when its assumption holds, that some group is as failure-prone as everyone else and free of attack. Grouping by account breaks that assumption, because the lowest group fills up with careful users.

## Summary

| | Prediction | Result | Evidence |
|---|---|---|---|
| H1 | HS19 with account groups reports an attack when there is none | Supported on both simulators: 5.6% on the first, whose users log in too often, and 1.4% on the second once it matches published figures (2.3% before that) | Stages 1 and 2, refit |
| H2 | More users do not fix it | Supported: 1.3% at 1 million accounts after the refit, and 2.0% at 3 million before it | Stages 1 and 2, refit |
| H3 | Shuffling failures between users removes it | Supported on both simulators (0.3% each, 0.2% after the refit). So it comes from lasting differences, which public data suggests are real | Stages 1, 2 and 4, refit |
| H4 | IP and browser groups suffer less | Mixed: browsers yes, with devices apart; IP ranges not reliably | Stage 2 |
| H5 | Counts alone cannot separate the two | Proved, for requests that arrive independently | Stage 3 |

Three results went against us:
- **HS19 has a real strength.** With browser groups it was the best published method for attacks already under way, where alarms that learn from the past fail.
- **Our repair failed the test we set for it**, and looks weak on public data.
- **Simple alarms beat elaborate ones** for new attacks, which was not what we set out to study.

## What this study does not establish

- **That any real site is getting false reports.** The false attack is shown in simulation and in theory. On real traffic nobody knows the true answer.
- **The size of the effect on a real site.** It depends on how much users differ and for how long. Our figures for the first come from two universities, and for the second from one synthesized dataset.
- **That the authors of HS19 are wrong.** They state that they need an attack-free group whose failure rate matches the rest. We test what happens when that does not hold.
- **That no method can work.** The proof covers counts only. Order, timing and device information are outside it.
- **That nobody has shown this before.** We found no published test of HS19 against known truth among the 21 papers citing it, but three could not be read in full and a few were judged by title. Herley (2023) uses the same estimate and states the assumption it needs. It does not test what happens when that fails (see `related_work.md`).

The rest of this file gives each stage's results as they were written, newest first.

---

## Alarms and repair on the refitted users, 28 December 2026

Stages 3 and 4 again, with simulator B's users refitted to the 33% figure and nothing else changed. Rules were written first (`method.md`).

### Alarms
Share of 60 sites where a 2% attack was caught within a week:

| Alarm | New: before | New: refit | Under way: before | Under way: refit |
|---|---|---|---|---|
| CUSUM, small step | 100% | 100% | 2% | 5% |
| Failure rate against own past | 98% | 100% | 2% | 3% |
| **HS19, browsers** | 75% | **90%** | 75% | **90%** |
| PROS | 68% | 65% | 3% | 7% |
| HS19, accounts | 5% | 5% | 5% | 5% |

- **The order is the same.** Simple alarms win on new attacks, and HS19 with browsers wins on those already under way.
- **HS19 with browsers still misses attackers who copy real browsers:** it catches 13% of 2% attacks from them.
- **False alarms were not exactly matched.** Limits aim at 5% of quiet weeks. On the test sites the rate was 5% to 13%, highest for "own past" (13%), which flatters it. HS19 with browsers was at 8%.

(`refit_s3_alarms_summary.csv`)

### Quiet attacker
Largest new attack missed at half the sites or more, out of about 28,000 requests a day: 0.2% (56 guesses) for unresolved failures against a fixed limit and 0.5% (140) for the small-step CUSUM, both as before; 1% (280) for HS19 with browsers, down from 1.5%; and 7% (1,960) for HS19 with accounts, as before. (`refit_s4_quiet_summary.csv`)

### The repair
| True attack ratio, under way | 0% | 1% | 5% | 25% |
|---|---|---|---|---|
| HS19, accounts | 1.5% | 1.4% | 3.4% | 16.7% |
| **Unresolved failures** | **0.5%** | 1.5% | **5.5%** | **25.6%** |

- **It still fails its pass mark.** It won four of the six comparisons, against five before. It now loses at 1%, by about 0.1 points, both for new attacks and those under way. It fails on the other two fits as well.
- **Our prediction was wrong.** We expected it to miss the "less than half of HS19's false attack" part, because HS19 improved. It passed that part (0.5% against 1.5%), because the refitted users also give up less often.
- **It is fragile.** If a fifth of devices are not recognised, its false attack is 1.4%, about the same as HS19's. At half, it is 2.8%, clearly worse. If people give up more, it is 1.6% against 2.0%.
- **The gap to public data is wider.** About 10% of failures are unresolved for the refitted users, against 62% to 65% in the Norwegian data. So these repair numbers are probably too kind.

(`refit_s4_repair_summary.csv`)

### PROS and picking out requests
Little changed. PROS reports 0.1% with no attack and 9.0% for a true 25%. Flagging 1% of real requests catches 35% of a spread-out 5% attack with PROS and 36% with HS19 odds, and nothing beyond chance if the attacker copies real users. (`refit_s3_share_summary.csv`, `refit_s3_ranking_summary.csv`)

---

## Herley 2023 with several features, 28 December 2026

Herley (2023) uses HS19's estimate, but takes the best-looking group of any feature instead of one. We ran it as suggested, on browser versions and IP ranges together, using the refitted simulator. 20 sites per cell, 300,000 accounts, rules written first (`method.md`).

| Reported, with no attack | One feature: browsers | Browsers and IP ranges | HS19, browsers, devices apart |
|---|---|---|---|
| A bit of each (main) | 1.7% | **1.7%** | 0.6% |
| More alike typing | 1.6% | 1.7% | 0.6% |
| More even use | 1.8% | 1.8% | 0.6% |
| Main, 1 million accounts | 1.5% | 1.7% | 0.3% |

- **It is not a lower bound here.** It reports 1.7% when the truth is 0, above the 1% line set beforehand. A bigger site does not fix it.
- **Several features are only slightly worse than one**, 0.1 to 0.3 points. The rest was there already.
- **Most of it comes from phones and computers failing at different rates.** Keeping them apart, as HS19 advises and this paper does not, removes about two thirds of it.
- **It depends heavily on how small a group may be,** which the paper leaves open. Accepting groups with intervals up to 25% raises the false attack to 2.7%, and to 5.0% when password-manager users share office networks. Under the stricter 10% rule those office ranges are mostly too small to count, so they do no harm.

With a real attack:

| True ratio | 1% | 5% | 25% |
|---|---|---|---|
| Attacker leaves some groups clean: browsers and IP ranges | 2.8% | 7.0% | 27.9% |
| The same: HS19, browsers, devices apart | **1.6%** | **5.7%** | **25.7%** |
| Attacker copies real users: browsers and IP ranges | **1.2%** | **1.7%** | **8.3%** |
| The same: HS19, browsers, devices apart | 0.7% | 0.8% | 1.1% |

- **Clean groups exist:** HS19 with devices apart is closer at every size.
- **The attacker copies real users:** using several features is closer at every size, though it still misses most of a large attack. Part of its lead is the same upward error that creates false attacks. Adding HS19's account groups, which is our idea, gets closer still at 25% (16.6%).

**Limits.** In the simulator, browsers and IP ranges are unrelated to failures except through the device, and offices in one case. Real features may be related in more ways, which would raise the false attack. We did not test the paper's ranking of single requests, or a version that keeps devices apart. (`several_summary.csv`, `several_sites.csv`)

---

## Refit, 28 December 2026

**Why:** 48% of simulator B's users never failed a login, against 33% published. A reviewer said this could exaggerate the false attack. **It did.**

We refitted B to match the 33% as well as the five figures it already matched. Several mixes of habits fit equally well, so we ran three. "A bit of each" was named the main one before HS19 was run on any (see `method.md`). 20 sites per cell, 300,000 accounts, account groups:

| True attack ratio | 0% | 1% | 5% | 10% | 25% |
|---|---|---|---|---|---|
| First version, for comparison | 2.3% | 2.3% | 4.6% | 8.0% | 18.4% |
| **A bit of each (main)** | **1.4%** | **1.4%** | **3.3%** | **5.9%** | **16.7%** |
| More alike typing | 1.3% | 1.8% | 4.6% | 7.7% | 18.4% |
| More even use | 1.7% | 1.6% | 3.4% | 5.3% | 17.0% |

- **The false attack is smaller, but still there.** All three stay above the 1% set for H1, though not by much.
- **No attack and a 1% attack still look the same** on the main version. On "more alike typing" they differ slightly.
- **Real attacks are understated more** on the main version: a true 10% is reported as 5.9%, against 8.0% before.
- **A bigger site does not fix it.** At 1 million accounts: 1.3%, 1.2% and 1.5%, in the order above (10 sites each).
- **Shuffling failures between users still removes it:** 0.2% to 0.3% on all three. That is the noise left when differences do not last.
- **Browsers with devices apart** still do best: 0.6% on all three, with no attack.

**What this does not fix.** The 33% is now fitted, so it is no longer an independent check. Active users still make about 1.3 requests a day, against 2.0 published. One figure cannot tell us which of the three mixes is closest to real people. Stages 3 and 4 used the first version. They were rerun afterwards, in the section above.

(`calibration_never_fail.json`, `refit_summary.csv`, `refit_scale_summary.csv`)

---

## Stage 4, 26 December 2026

### 1. A repair helps, but fails the rule we set for it
Counts alone cannot work (Stage 3), so the repair adds information: **was a failure followed by a success from the same person and device that day?** Real users usually get in. Guessers almost never do. We count every unresolved failure as an attack and read the answer as a ceiling.

20 fresh sites, 300,000 accounts, attack already under way:

| True attack ratio | 0% | 1% | 5% | 25% |
|---|---|---|---|---|
| HS19, accounts | 2.4% | 2.5% | 4.7% | 18.8% |
| **Unresolved failures** | **0.9%** | **1.9%** | 5.9% | **26.1%** |
| Site's own past | 0.2% | 0.2% | 0.2% | 0.2% |

- **It failed the rule written beforehand**, which asked for a smaller error than HS19 at 1%, 5% and 25%, for new attacks and those under way. It won five of the six. At 5% under way HS19 was closer (average error 0.3 points against 0.9). HS19 is close there because two errors cancel: careful users push it up, and too few unattacked accounts push it down.
- **It is always high** by the rate at which real users give up: 0.9 points here, 2.2 if people give up more, 3.1 if half of devices are not recognised. In that last case it is worse than HS19 when there is no attack (3.1% against 2.4%).
- **Comparing with the site's own past** is the most accurate for new attacks (within 0.3 points) and blind to those already under way.
- HS19 applied to unresolved failures lowers the false attack to 0.6%, but reports a new 25% attack as 3.0%.

(`s4_repair_summary.csv`)

### 2. How quiet must an attacker be?
Largest attack we tried that each alarm catches within a week on at most half of 60 sites, out of about 28,400 requests a day:

| Alarm | New attack | New, copying real browsers | Already under way |
|---|---|---|---|
| Unresolved failures, fixed limit | 0.2% (57 a day) | 0.2% | **0.2%** |
| Unresolved failures against own past | 0.2% (57) | 0.2% | never caught |
| CUSUM, small step | 0.5% (142) | 0.5% | never caught |
| Failure rate against own past | 0.5% (142) | 0.5% | never caught |
| HS19, browsers | 1.5% (426) | 10% (2,840) | 1.5% |
| PROS | 1.5% (426) | never caught | 3% |
| Failure rate, fixed limit | 3% (852) | 3% | 3% |
| HS19, accounts | 7% (1,988) | 7% | 5% |
| Failures per address | never caught | never caught | never caught |

"Never caught" means up to one attack request per real request, the largest tried. Ratios were tried in steps, so the true limits lie between steps. (`s4_quiet_summary.csv`)

### Limits
- The unresolved-failure results lean on the simulator's giving-up behaviour, which is assumed, not measured.
- The fixed limit for unresolved failures comes from other quiet sites. We varied how much trouble sites have, not how readily their users give up, which flatters it.
- An attacker working from a user's own device could hide among resolved failures. Not tested.

### 3. Public data: differences between users seem to last
The RBA dataset has 31.3M logins over about 13 months from a Norwegian service. Values were replaced by stand-ins, but each user's logins were kept together: successful logins per user match the paper exactly (mean 3.8, median 2, SD 9.35, maximum 5,972).

One user ID holds 14.0M rows with 4 successes. We treat it as "unknown username" and leave it out.

How much of the variance in users' failure rates is shared by two 28-day blocks, for logins from Norway and not from a listed attack IP, without the 0.1% of users with most failures:

| Days between blocks | 28 | 140 | 280 |
|---|---|---|---|
| All such users | 0.0286 | 0.0246 | 0.0232 |
| Users who succeeded in the first 56 days | 0.0111 | 0.0095 | 0.0090 |
| Simulator B | 0.0035 | 0.0022 | 0.0022 |

**About 80% of the shared difference at one month is still there at nine.** This was the largest open question after Stage 1: the false attack needs lasting differences, and we had no data on whether they last.

We tried to break it with two checks added after seeing the result:
- **Shuffled timing?** If synthesis had scrambled each user's logins over the year, any difference would look permanent. It did not fully: after a failure, the next login fails more often than after shuffling each user's own outcomes (43% against 35% at a one-day gap), and the link weakens with time. Partial scrambling cannot be ruled out, and would make differences look more lasting than they are.
- **Fake accounts?** 1.0M user IDs never succeed. The second row of the table uses only users already seen to succeed. The level falls by more than half, and most of it still lasts.

Without the trimming, the figure is about 20 to 65 times larger and comes from very few accounts: the interval collapses whenever they are not sampled. (`s4_persistence.csv`, `s4_persistence_chosen.csv`, `s4_timing_check.csv`)

### 4. Public data: what the methods report
Four separate 28-day periods. **The true amount of attack traffic is unknown.**

| Method | All known users | Norway, not listed IPs | Same, succeeded early on |
|---|---|---|---|
| HS19, accounts | 23% to 27% | 15% to 16% | 6% to 11% |
| HS19, accounts, users swapped between periods | 1% to 2% | 1% to 3% | 1% to 3% |
| HS19, browsers | 19% to 21% | 7% to 11% | |
| Unresolved failures | 21% to 26% | 13% to 15% | |

- **Most of what HS19 reports for accounts depends on the same accounts failing more month after month.** That is what careful and careless users would produce, and also what repeated attacks on the same accounts would. By the Stage 3 proof, these counts cannot say which.
- **Bad news for our repair.** 62% to 65% of failures are unresolved in the Norwegian data, against 18% in the simulator. Either many are attacks, or real people give up far more often than we assumed, or replacing IP addresses and shifting times broke the link. If real users give up that much, the ceiling is too high to be useful.

(`s4_public_methods.csv`, `s4_public_chosen_methods.csv`)

## What Stage 4 does not establish
- **That HS19 is wrong on this dataset.** No one knows its true attack share.
- **That users of other sites differ for this long.** This is one service, synthesized, where a typical user logs in twice a year.
- **That the repair works on real traffic.** It was only tested where giving up is rare.

---

## Stage 3, 26 December 2026

### 1. Counts alone cannot settle it, however much data there is
**This is a proof, not only a simulation.** Take a site with no attack where users differ. A second site can be built where users differ less, or not at all, and an attacker makes up the difference. Every success and failure count then has exactly the same distribution on both, for every account and period. The proof is in `src/phantom_logins/sim/twins.py`.

| Site | True ratio | HS19 reports | Told apart from the first site |
|---|---|---|---|
| No attack, users differ | 0% | 4.2% | |
| Some attack, users differ less | 3.5% | 4.2% | 6% of pairs, about what chance gives (5%) |
| More attack, users identical | 6.7% | 4.2% | 6% of pairs |
| Control: no attack, 5% more failures | 0% | 4.5% | 100% of pairs |

So no method that uses only these counts can tell the first three apart. It must assume something about users or bring outside information. HS19 assumes that users do not differ.

The proof covers requests that arrive independently. Order and timing, such as a success seconds after a failure, are not counts and might help. It also needs an attacker who sends more to some accounts than others in just the right pattern, so it shows what cannot be ruled out, not what is likely. (`s3_twins_summary.csv`)

### 2. Which alarm catches a new attack?
100,000 accounts, about 28,000 requests a day, 14 days to learn and 7 to detect. Every method is set to raise a false alarm in about 1 quiet week in 20. Sites differ in their normal failure rate. Share of 60 sites where the attack was caught:

| Alarm | 1% attack | 2% | 5% | 10% | 2%, copying real users |
|---|---|---|---|---|---|
| CUSUM, small step | **100%** | 100% | 100% | 100% | 100% |
| Failure rate against the site's own past | 88% | 98% | 100% | 100% | 98% |
| HS19, browsers | 17% | 75% | 100% | 100% | 7% |
| PROS | 28% | 68% | 95% | 97% | 3% |
| CUSUM, published step | 5% | 23% | 100% | 100% | 33% |
| Failure rate against a fixed limit | 5% | 13% | 80% | 100% | 13% |
| HS19, accounts | 5% | 5% | 7% | 53% | 5% |
| Failures per address | 5% | 5% | 5% | 5% | 5% |

- With 60 sites, each figure is uncertain by up to about 13 points either way. The top two cannot be separated at 0.5% attacks (43% and 40%).
- **Comparing a site with its own past beat the more elaborate methods here.**
- **Counting failures per address** caught every attack from 5 addresses, and none spread over 10,000.
- The published CUSUM step was designed to catch jumps of 10 failures per 100, so missing small attacks is by design. The small step is ours.

(`s3_alarms_summary.csv`)

### 3. If the attack was already there, the ranking flips
The same attack, but also present while each alarm learned:

| Alarm | 2% attack | 5% | 10% |
|---|---|---|---|
| HS19, browsers | **75%** | **100%** | **100%** |
| PROS | 3% | 68% | 92% |
| HS19, accounts | 5% | 10% | 100% |
| Failure rate against a fixed limit | 13% | 80% | 100% |
| CUSUM, small step | 2% | 2% | 3% |
| Failure rate against own past | 2% | 0% | 0% |

**This is where the HS19 idea earns its place.** Alarms that learn from the past accept the attack as normal. HS19 with browser groups does not need a clean past, only a clean browser. It fails if the attacker copies real browsers.

Fixed limits do well here only because their threshold comes from other sites known to be quiet, which is outside information. (`s3_alarms_summary.csv`)

### 4. Our first comparison was misleading
At first every site had the same normal failure rate. The fixed limit then caught 98% of 1% attacks. Once sites differed, it caught 5%. Both versions are kept in the results.

### 5. PROS errs low, as it claims
- It reported 0.0% with no attack, and still 0.5% when 30% of users chose browsers by region, which breaks its main assumption.
- As a measure of size it is very low: a true 25% was reported as 8.9%, and 0% when the attacker copied real users. It is meant as a minimum.
- This depends on the similarity cutoff, which the paper does not give. A stricter one (0.005) reported 4.6% with no attack in the second case.

(`s3_share_summary.csv`)

### 6. Picking out attack requests

| Share of attack requests caught while flagging 1% of real ones | Few sources | Spread out, 5% attack | Copying real users |
|---|---|---|---|
| PROS | 100% | 33% | 1% (chance) |
| HS19 odds | 100% | 35% | 1% (chance) |
| Reference: flag a random fifth of failed logins | 20% | 20% | 20% |

Both use only region and browser, so an attacker who copies those is invisible to them. (`s3_ranking_summary.csv`)

## Hypotheses after Stage 3

| | Status |
|---|---|
| H1, H2, H3 | Supported on both simulators, for account groups |
| H4: IP and browser groups fail less | Mixed (Stage 2) |
| H5: user differences and attack cannot be separated from counts alone | **Proved** for independently arriving requests, and confirmed by simulation |

## What Stage 3 does not establish
- **Real detection rates.** These depend on how much sites vary from day to day (log sd 0.1) and from each other (0.3). Both are assumptions. Weekly patterns and term starts are not simulated, and would hurt alarms that compare with the past.
- **A fair test of per-address rules.** Every user has their own address here, which flatters them.
- **PROS or HS19 at the scale they were meant for.** Both papers ask for far more traffic than 28,000 requests a day.
- **That the published settings are bad.** With the published limit of 20, CUSUM raised a false alarm in 10% to 18% of quiet weeks here, on traffic it was not designed for.

---

## Stage 2, 26 December 2026

Simulator B (behaviour-based), IP and browser groups, and how long user differences last. Defaults for B: 300,000 accounts, 0.28 requests a day, 28 days of ranking, 7 of estimation, 20 sites per row. Every "no attack" figure should be read against a noise floor of about 0.3% on A and 0.6% on B, which is what remains when nothing about users lasts.

### 1. Our code still passes the key check
On B, people with identical habits at busy volume: a true 25% is reported as 25.3%, and 50% as 50.4%. (`s2_recovery_b_summary.csv`)

### 2. The invented attack appears on both simulators, but is smaller on B

| No attack | Reported |
|---|---|
| A, as in Stage 1 (2 logins a day, 7-day ranking) | 5.6% |
| A, corrected to 0.28 a day, 7 / 28 / 90-day ranking | 2.1% / 4.3% / 6.7% |
| **B, calibrated** | **2.3%** |
| B, 2 logins a day | 2.2% |

**Stage 1 overstated the likely size.** It gave every user 2 logins a day, from a misread figure, and a spread that may include chance. B's 2.3% is the better guide, though it also rests on assumptions.
(`s2_recovery_a_sparse_summary.csv`, `s2_recovery_b_summary.csv`)

### 3. On B it overstates small attacks and understates large ones

| True ratio | 0% | 1% | 5% | 10% | 25% | 50% |
|---|---|---|---|---|---|---|
| Reported, B calibrated | 2.3% | 2.3% | 4.6% | 8.0% | 18.4% | 50.5% |

A site with no attack and one at 1% look the same. The paper says its estimates always err low. Here that fails when attacks are small. (`s2_recovery_b_summary.csv`)

### 4. A bigger site does not fix it
With account groups on B: 2.3% at 300,000 accounts, 2.1% at 1 million and 2.0% at 3 million (5 sites at the largest size). (`s2_scale_summary.csv`, `s2_scale_largest_summary.csv`)

### 5. The grouping matters a great deal

| Reported ratio | A, no attack | B, no attack | B, true 25%, attacker leaves clean groups | B, true 25%, attacker copies real users |
|---|---|---|---|---|
| Accounts | 5.5% | 2.3% | 18.4% | 18.3% |
| IP ranges | 2.6% | 1.6% | 26.8% | 9.4% |
| Browsers | 0.4% | 2.2% | 27.8% | 6.2% |
| **Browsers, phones and computers apart** | **0.3%** | **0.7%** | **25.9%** | **1.1%** |

- **Browsers with devices apart is the safest.** It follows the paper's own advice, and its invented attack shrinks to 0.3% at 3 million accounts.
- **That is partly built in.** In both simulators, browser version has nothing to do with how often someone fails, beyond the device. Real browsers may differ.
- **It misses attackers who spread across browsers as real users do.** The paper says it needs a group with little or no attack, so this is a known limit.
- **IP ranges are not safe in general.** When password-manager users share office networks, IP groups invent 4.9%, more than accounts do.

(`s2_groupings_summary.csv`)

### 6. Several things cause it, not only typing skill
Reported on B with no attack:

| People | Reported |
|---|---|
| Calibrated | 2.3% |
| Fewer saved passwords | 2.4% |
| No saved passwords | 3.2% |
| Everyone types equally well | 1.5% |
| Identical habits, some log in more often than others | 2.1% |
| Identical habits, equal activity | 1.3% |
| The same, measured 30 days after ranking | 0.5% |

Rare users forget more often per login, so uneven use alone is enough. Short spells of trouble, such as an app retrying an old password, add to it but fade. The overall failure rate also varies from 4% to 7% across the first five rows, so compare them loosely. (`s2_causes_summary.csv`, `s2_temporary_summary.csv`)

### 7. Differences need only last partly
On A, the invented attack is proportional to the share of users who keep their failure rate: 5.5% if all do, 2.8% if half do, 1.5% if a quarter do. On B, leaving 30 to 180 days between ranking and measuring lowers it from 2.3% to 1.8%, but B assumes typing skill never changes. (`s2_persistence_a_summary.csv`, `s2_persistence_b_summary.csv`)

**We found no published figure for how long real differences last.** Gossamer reports that 33% of users at one university had no failures in about seven months. That fits lasting differences, but it also fits many people hardly logging in, so it does not settle the question.

## Hypotheses after Stage 2

| | Status |
|---|---|
| H1: reports an attack when there is none, with account groups | Supported on both simulators (5.6% and 2.3%, threshold 1%) |
| H2: more data does not fix it | Supported on both |
| H3: shuffling failures removes it | Supported on both (0.3% each) |
| H4: IP and browser groups fail less than accounts | **Mixed.** True for browsers with devices apart. IP groups can be worse |
| H5 | Not tested yet |

## Whether to continue

Rules set beforehand, compared with the results:

| Outcome | Did it happen? |
|---|---|
| On both simulators, and does not shrink with scale: continue | **Yes, for account groups** |
| Only with account groups: continue, claim limited to them | Partly. IP groups are affected too; browsers with devices apart are not |
| Vanishes at large scale: reframe | No |
| On only one simulator: stop | No |

**Decision (26 December 2026): continue, with a narrower claim.** The account grouping suggested in the paper, and sometimes IP grouping, invents a small attack, and that browser groups with devices apart avoid it when browser choice is unrelated to failures.

## What Stage 2 does not establish
- **That this happens on real sites.** Both simulators are ours, and both assume some lasting differences.
- **The size.** B misses two held-back figures: 48% of its users never fail, against 33% published, and active users make 1.3 requests a day, against 2.0.
- **That browser grouping is safe in practice.** Its independence is assumed here.

---

## Stage 1, 26 December 2026

> **Correction from Stage 2:** the 2 logins a day used here was misread from the source. The real average over all users is about 0.28. The direction of these results holds, but their size is probably too large.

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
