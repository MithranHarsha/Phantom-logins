# Related work and novelty check

Checked 26 December 2026. Herley 2023 and the Google Scholar list were added on 28 December 2026.

## What is new here

> Herley and Schechter (2019) proposed estimating login attack traffic without labels, by treating the group with the lowest failure rate as attack-free. We found no published test of that estimate against known truth. We test it, and ask whether lasting differences between legitimate users make it report attacks that are not there.

Two things are **not** new here, because Herley (2023) already states them: that the method depends on legitimate failure rates being the same in every group, and that without labels or that assumption the two kinds of traffic cannot be separated. What we add is what happens when the assumption fails: how large the error is, which groupings cause it, and a proof that counts alone cannot reveal it.

## Closest work

### Herley 2023, Approximating Naive Bayes on Unlabelled Categorical Data
The closest paper. By one of the HS19 authors, though it does not cite HS19.
- **It uses the same estimate.** Its bot share is `1 - P(x*) / max P(x*|group)`, where `x*` is an attribute more common in real traffic. With `x*` as "login succeeded", its own password example, this equals the HS19 attack share for the same groups. The difference is that it takes the maximum over every group of every feature.
- **It names the assumption.** Within real traffic, `x*` must be independent of the grouping features. It says the two kinds of traffic cannot be separated without labels, then imposes independence to go on.
- **It does not test what happens when that fails.** Its evaluation uses simulated data where independence is built in, and compares how well requests are ranked, not the estimated attack share. Its stated limits are attack-free groups and small samples.
- **It says the estimate is a lower bound.** Under its assumption, it is. Our false attack is a case where the assumption fails and the estimate comes out too high.
- We ran it on browsers and IP ranges together. It reports a 1.7% attack when there is none (`findings.md`).
- It does not suggest accounts as a grouping feature. It suggests browsers, regions and IP blocks.

### Bohuk 2024, Cornell PhD thesis, chapter 4
Tests thresholds, WhoAreYou, StopGuessing and three new detectors on 34M real logins, and shows attackers can evade the new ones.
- It set HS19 aside as needing an "attack-free period". HS19 asks for an attack-free *group*, so the thesis does not answer our question.
- Its truth is a set of attacks found by Araña. Checking the false alarms by hand turned up 221 further malicious IP-days at one university. This shows why known truth matters.
- **Overlap:** comparing detectors, and evasion. We claim neither as new.
- The chapter has the same title as the paper listed as "in preparation". We found no separate publication.

### Herley 2022 (PROS)
Same idea of finding unattacked groups, using feature independence instead of failure rates. Tested on web logs and Twitter followers, not logins. It calls HS19 similar in principle.

### Javed and Paxson 2013
Shows on real SSH data that legitimate failures vary more than a simple model allows, partly because users differ. **This supports our premise, so we must credit it.** It does not concern HS19, which came later.

### Hastings et al. 2024
Measures how much failure rates differ between users at one university. We use its figures for calibration.

### Araña (2023) and Gossamer (2022)
Real login data and offline attack clustering. The data is not public.

## Citation check

| Paper | Citing papers listed | Result |
|---|---|---|
| HS19 | 15 | Read the available citing sentences and titles. They describe or borrow from it. None appears to test it |
| Araña | 11 | Titles only. None looks like a test of HS19 |
| Gossamer | 7 | Titles only. None looks like a test of HS19 |
| Herley 2023 | 0 | OpenAlex lists no citing papers |

OpenAlex also lists 15 papers citing HS19. Titles only, and none looks like a test of it.

### Google Scholar

Google Scholar lists 20 citing papers. OpenAlex has 14 of them and one more, *Beyond risk scores* (2023), so there are 21 in all. **We found no test of HS19 in any of them.** The six that only Google Scholar lists:

| Paper | What we read | What it does with HS19 |
|---|---|---|
| Bohuk 2024, thesis | Chapter 4 | Sets it aside (see above) |
| Islam 2025, thesis | Every passage citing it | Background, and support for assuming that attacks are a small share and mostly fail. Says its own login data has no known truth |
| Wilkens 2022, thesis | Every passage citing it | Suggests using it to filter out real logins before the thesis's own method. Does not test it |
| Liu et al. 2022, LOG-OFF | Abstract only, paywalled | Not known. Builds a profile for each user from past failures, so it also treats users as different |
| Wang 2021, thesis | Not found. Read the passage in the matching 2020 paper | The paper describes HS19 and notes its assumption fails for reused passwords |
| Wiefling 2023, thesis | Abstract only | Not known. It is about risk-based login checks |

The Wilkens thesis shows why a test is useful: it recommends the method for a real task without any warning about differences between users.

A web search for public code implementing HS19 found none.

## Limits of this check
- LOG-OFF and the Wang and Wiefling theses could not be read in full. A few others were judged by title only.
- Work that criticises the method without citing it could be missed.
