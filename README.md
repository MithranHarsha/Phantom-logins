# phantom-logins

[![tests](https://github.com/MithranHarsha/Phantom-logins/actions/workflows/tests.yml/badge.svg)](https://github.com/MithranHarsha/Phantom-logins/actions/workflows/tests.yml)

**Can you measure how much login traffic is an attack without knowing which logins are attacks? Or do you end up counting forgetful users as attackers?**

![Left: the 2019 method reports a 1.4% attack when there is none. Right: three simulated sites with true attack ratios of 0%, 3.5% and 6.7% all get the same report, 4.2%.](figures/main.png)

This project tests published methods that claim to do it, mainly Herley and Schechter (NDSS 2019), called HS19 below. Real sites never know the true answer, so I simulate login sites where it is known, run each method without showing it the answer, and compare.

## The problem

HS19 splits traffic into groups, takes the group with the lowest failure rate as attack-free, and counts extra failures elsewhere as attacks. If some people are simply more careful than others, they end up in that lowest group and everyone else looks attacked.

For example, take a site with no attack where half the logins come from careful people who fail 2% of the time, and half from others who fail 8%. The method takes 2% as normal, treats the rest of the failures as guesses, and reports about 3 attack requests per 100 real ones.

## What I found

1. **It reports attacks that are not there.** Grouping by account, with realistic users:

   | True attack ratio | 0% | 1% | 5% | 10% | 25% |
   |---|---|---|---|---|---|
   | Reported | 1.4% | 1.4% | 3.3% | 5.9% | 16.7% |

   Attack requests per legitimate request, 300,000 accounts, average of 20 simulated sites. A bigger site does not fix it: still 1.3% at 1 million accounts.

   These come from a simulator matched to published figures, including the 33% of users who never fail a login. Two other ways of matching them give 1.3% and 1.7%. An earlier version had too many people who never fail, and gave 2.3%.

2. **Counts alone cannot settle it.** For a site with no attack, you can build one under attack whose success and failure counts have exactly the same distribution. The proof is in [`twins.py`](src/phantom_logins/sim/twins.py), and assumes requests arrive independently.

3. **The grouping matters.** Grouping by browser, with phones and computers kept apart, mostly avoids the problem (0.6%). It misses attackers who copy real users' browsers. Herley's 2023 version, which looks at browsers and IP ranges together, copes better with those attackers but reports a 1.7% attack when there is none.

4. **HS19 is still useful.** Used as an alarm, HS19 with browser groups was the only one of these to do well against an attack that was already going on. Alarms that learn from the past had accepted it as normal. Share of 60 simulated sites where a 2% attack was caught within a week, with alarms tuned for about one false alarm per 20 quiet weeks (5% to 13% on the test sites):

   | Alarm | New attack | Already going on |
   |---|---|---|
   | Running total of failures (CUSUM, small step) | 100% | 5% |
   | Failure rate against the site's own past | 100% | 3% |
   | HS19, browser groups | 90% | 90% |
   | PROS (Herley 2022) | 65% | 7% |
   | HS19, account groups | 5% | 5% |

5. **My own fix is only partial.** Counting failures that no success follows, from the same person and device, cuts the false attack from 1.5% to 0.5%, but only if the site recognises people's devices. It failed the test I set for it in advance, and looks weak on public data.

6. **Differences between users seem to last.** The false attack depends on this. In a public dataset of 31 million logins, about 80% of the difference seen at one month is still there at nine.

Every result, including the ones that went against me: [notes/findings.md](notes/findings.md).

## In practice

If you want to estimate attacks on a real login page, these results suggest:

- Do not read a small reported attack as real when accounts are the groups. No attack and a 1% attack look the same.
- Prefer browser groups, with phones and computers apart, and remember that an attacker can copy common browsers.
- Use an alarm based on the site's own past for new attacks, and something that does not rely on the past for old ones.
- Bring in information beyond counts, such as whether the device is known.

## Limits

- The false attack is shown in simulation, not on a real site. On the public data nobody knows the true amount of attack traffic.
- The results depend on differences between users lasting over time. A public dataset suggests they last at least nine months, but its values are synthesized and it covers one service.
- The size of the false attack depends on how the simulated people behave: 1.3% to 1.7% across three versions that fit the published figures about equally well.
- Every version misses one published figure: active users make about 1.3 requests a day, against 2.0.
- Alarm results depend on how much I assumed failures vary from day to day and from site to site.
- I found no earlier test of HS19 against known truth among the 21 papers that cite it. Three could not be read in full, a few were judged by title, and work that does not cite it could be missed. Herley's 2023 paper uses the same estimate and already states the assumption it needs. What is new here is measuring what happens when that assumption fails. See [related work](notes/related_work.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer. The saved results were made with 3.14.

```bash
uv sync
uv run pytest
```

To rerun every simulation and check the numbers against the saved ones (about 25 minutes on an Apple M4 Pro, several GB of memory):

```bash
./scripts/reproduce.sh
```

`s3_*` and `s4_*` scripts take `--refit` to use the simulator matched to the 33% figure.

Each script writes its numbers to `results/`, along with the command, seeds, versions and commit used. Everything runs offline and no login traffic is sent anywhere.

| Scripts | What they cover | Time |
|---|---|---|
| `e1` to `e5`, `choices` | First simulator: accuracy, user differences, site size, no-attack checks | `e3` about 70 s, the rest under 15 s |
| `s2_*`, `calibrate_b` | Second simulator, groupings, how long differences last | `s2_recovery` about 3 min, the rest under 1 min |
| `calibrate_never_fail`, `refit`, `several_features` | Second simulator matched to the 33% figure, main results again, Herley 2023 | under 2 min each |
| `s3_*` | Look-alike sites, alarms, picking out attack requests | `s3_alarms` about 2 min, the rest under 30 s |
| `s4_*`, `rba_load` | Repair, quiet attacker, public data | under 2 min each |

The public data scripts (`rba_load.py`, then `s4_public.py` and `s4_public_checks.py`) need the [RBA dataset](https://zenodo.org/record/6782156) (1.1 GB, CC BY 4.0) saved as `data/rba/rba-dataset.zip`. It is not included here.

## Layout

```
src/phantom_logins/sim/       simulated sites, where the truth is known
src/phantom_logins/methods/   methods under test, which only see counts
src/phantom_logins/score/     theory and scoring
tests/                        checks, including that methods never see the truth
experiments/                  one script per experiment, plus the figure
scripts/                      rerun everything and compare
results/                      every number quoted in the notes
notes/                        method details, related work, findings
pilot/                        first rough version, kept unchanged
```

## Status

The planned experiments are finished.

## Licence

Code and notes are under the [MIT licence](LICENSE). The public dataset is not included and has its own licence (CC BY 4.0).

## Main sources

- Herley and Schechter, [Distinguishing Attacks from Legitimate Authentication Traffic at Scale](https://www.ndss-symposium.org/wp-content/uploads/2019/02/ndss2019_06A-2_Herley_paper.pdf), NDSS 2019
- Herley, [Automated Detection of Automated Traffic](https://www.usenix.org/system/files/sec22-herley.pdf), USENIX Security 2022
- Herley, [Approximating Naive Bayes on Unlabelled Categorical Data](https://openreview.net/forum?id=KpElM2S9pw), TMLR 2023
- Javed and Paxson, [Detecting Stealthy, Distributed SSH Brute-Forcing](https://www.icir.org/vern/papers/dist-ssh-det.ccs13.pdf), CCS 2013
- Bohuk et al., [Gossamer](https://www.cs.cornell.edu/~marina/Gossamer.pdf), USENIX Security 2022
- Wiefling et al., [Pump Up Password Security!](https://arxiv.org/abs/2206.15139), 2022, for the public dataset
- Hastings et al., [Transforming Raw Authentication Logs into Interpretable Events](https://www.ndss-symposium.org/wp-content/uploads/wosoc2024-3-paper.pdf), WOSOC 2024
