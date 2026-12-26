# Related work and novelty check

Checked 26 December 2026.

## Novelty statement (approved 26 December 2026)

> Herley and Schechter (2019) proposed estimating login attack traffic without labels, by treating the group with the lowest failure rate as attack-free. We found no published test of that estimate against known truth. We test it, and ask whether lasting differences between legitimate users make it report attacks that are not there.

Do not say "first", "nobody has" or "the method is broken".

## Closest work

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

A web search for public code implementing HS19 found none.

## Limits of this check
- The lists come from Semantic Scholar and look incomplete. **Google Scholar has not been checked.**
- Work that criticises the method without citing it could be missed.
- Herley 2023 is unread. It is a follow-up by the same author and could discuss this weakness. **Read it before publishing any novelty claim.**
- Repeat the search before release.
