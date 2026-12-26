# phantom-logins

**Can you measure how much login traffic is an attack without knowing which logins are attacks? Or do you end up counting forgetful users as attackers?**

![Left: the 2019 method reports a 2.3% attack when there is none. Right: three simulated sites with true attack ratios of 0%, 3.5% and 6.7% all get the same report, 4.2%.](figures/main.png)

This project tests published methods that claim to do it, mainly Herley and Schechter (NDSS 2019), called HS19 below. Real sites never know the true answer, so I simulate login sites where it is known, run each method without showing it the answer, and compare.

## The problem

HS19 splits traffic into groups, takes the group with the lowest failure rate as attack-free, and counts extra failures elsewhere as attacks. If some people are simply more careful than others, they end up in that lowest group and everyone else looks attacked.

## What I found

1. **It reports attacks that are not there.** Grouping by account, with realistic users:

   | True attack ratio | 0% | 1% | 5% | 10% | 25% |
   |---|---|---|---|---|---|
   | Reported | 2.3% | 2.3% | 4.6% | 8.0% | 18.4% |

   Attack requests per legitimate request, 300,000 accounts, average of 20 simulated sites. A bigger site does not fix it: still 2.0% at 3 million accounts.

2. **Counts alone cannot settle it.** For a site with no attack, you can build one under attack whose success and failure counts have exactly the same distribution. The proof is in [`twins.py`](src/phantom_logins/sim/twins.py), and assumes requests arrive independently.

3. **The grouping matters.** Grouping by browser, with phones and computers kept apart, mostly avoids the problem (0.7%). It misses attackers who copy real users' browsers.

4. **HS19 is still useful.** For an attack that was already going on, HS19 with browser groups worked best of the published methods. For a new attack, simply comparing a site with its own past did better.

5. **My own fix is only partial.** Counting failures that no success follows, from the same person and device, cuts the false attack to 0.9%. It failed the test I set for it in advance, and looks weak on public data.

6. **Differences between users seem to last.** The false attack depends on this. In a public dataset of 31 million logins, about 80% of the difference seen at one month is still there at nine.

Every result, including the ones that went against me: [notes/findings.md](notes/findings.md).

## Limits

- The false attack is shown in simulation, not on a real site. On the public data nobody knows the true amount of attack traffic.
- The results depend on differences between users lasting over time. A public dataset suggests they last at least nine months, but its values are synthesized and it covers one service.
- The simulator misses some published figures. For example, 48% of its users never fail a login, against 33% in the real data.
- Herley's 2023 follow-up paper has not been read yet.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.14.

```bash
uv sync
uv run pytest
```

To rerun every simulation and check the numbers against the saved ones (about 15 minutes, several GB of memory):

```bash
./scripts/reproduce.sh
```

Each script writes its numbers to `results/`, along with the command, seeds, versions and commit used. Everything runs offline and no login traffic is sent anywhere.

| Scripts | What they cover | Time |
|---|---|---|
| `e1` to `e5`, `choices` | First simulator: accuracy, user differences, site size, no-attack checks | `e3` about 70 s, the rest under 15 s |
| `s2_*`, `calibrate_b` | Second simulator, groupings, how long differences last | `s2_recovery` about 3 min, the rest under 1 min |
| `s3_*` | Look-alike sites, alarms, picking out attack requests | `s3_alarms` about 2 min, the rest under 30 s |
| `s4_*`, `rba_load` | Repair, quiet attacker, public data | under 2 min each |

The public data scripts (`rba_load.py`, then `s4_public.py` and `s4_public_checks.py`) need the [RBA dataset](https://zenodo.org/record/6782156) (1.1 GB, CC BY 4.0) saved as `data/rba/rba-dataset.zip`. It is not included here.

Times are from an Apple M4 Pro. The largest runs need several GB of memory.

## Layout

```
src/phantom_logins/sim/       simulated sites, where the truth is known
src/phantom_logins/methods/   methods under test, which only see counts
src/phantom_logins/score/     theory and scoring
experiments/                  one script per experiment, plus the figure
scripts/                      rerun everything and compare
results/                      every number quoted in the notes
notes/                        method details, related work, findings
pilot/                        first rough version, kept unchanged
```

## Status

The planned experiments are finished. Before publishing, Herley's 2023 follow-up paper still has to be read.

## Licence

Code and notes are under the [MIT licence](LICENSE). The public dataset is not included and has its own licence (CC BY 4.0).

## Main sources

- Herley and Schechter, [Distinguishing Attacks from Legitimate Authentication Traffic at Scale](https://www.ndss-symposium.org/wp-content/uploads/2019/02/ndss2019_06A-2_Herley_paper.pdf), NDSS 2019
- Herley, [Automated Detection of Automated Traffic](https://www.usenix.org/system/files/sec22-herley.pdf), USENIX Security 2022
- Javed and Paxson, [Detecting Stealthy, Distributed SSH Brute-Forcing](https://www.icir.org/vern/papers/dist-ssh-det.ccs13.pdf), CCS 2013
- Bohuk et al., [Gossamer](https://www.cs.cornell.edu/~marina/Gossamer.pdf), USENIX Security 2022
- Wiefling et al., [Pump Up Password Security!](https://arxiv.org/abs/2206.15139), 2022, for the public dataset
- Hastings et al., [Transforming Raw Authentication Logs into Interpretable Events](https://www.ndss-symposium.org/wp-content/uploads/wosoc2024-3-paper.pdf), WOSOC 2024
