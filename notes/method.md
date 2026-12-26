# Method specifications

Written 26 December 2026, during Stage 0. Each method is described from its paper. Anything the paper leaves open is listed as a choice, with the alternatives we will test.

Notation: `L` successful logins, `F` failed logins, `p` legitimate failure rate, `c = p/(1-p)`, `k` a group of traffic.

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

## 6. Not specified

**Herley 2023** (*Approximating Naive Bayes on Unlabelled Categorical Data*). The only full copy we found is behind a human-verification page, so it is unread and **left out** unless we get the PDF.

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

The first miss matters: B has too many users who never fail, which could exaggerate the effect. We therefore also run B with fewer saved passwords.

Gossamer's session figures are not used. Its average of 2.25 attempts per session cannot be squared with 5% of requests failing if a success ends a session.
