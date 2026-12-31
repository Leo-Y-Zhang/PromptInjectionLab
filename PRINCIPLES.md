# Principles
Checked: 2026-12-31

## Product principles
- Answers one question: how much do four free detectors of prompt injections still catch when the same attack sits inside a
  document, late in a long one, or slightly rewritten?
- The plan came first. Hypotheses and rules of decision are in [the registration](docs/PREREGISTRATION.md). The six
  of seven that failed are told as openly as the one that held.
- Anybody can work the results out again from the committed scores, with Python and numpy, in about a minute.
- It offers no new attack and no defence, and says nothing about detectors that were not tested.
- It measures whether a detector raises the alarm, not whether a model would have obeyed the attack.
- No attack here points at a real person or service, and nothing was sent to one.

## Design principles
- The registered plan is not edited. Changes go into its section 10 with their date and reason.
- Everything that could change a number is fixed: seeds, exact versions of the detectors (`pilab/detectors.py`), hashes of
  the data (`pilab/sources.py`) and of the texts (`results/evalset_manifest.tsv`).
- Making the texts, scoring them and judging the scores are three programs with files in between: `pilab/build.py`,
  `pilab/score.py`, `pilab/analyze.py`. The last one never sees a text.
- Texts of other people are not passed on. The repository holds scores and hashes, and `pilab/fetch.py` gets the texts
  from where they are published.
- An incomplete run gives no result. `pilab/analyze.py` stops when an item is missing, repeated or not a probability.

## Threat model
[docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) describes the attacker this study is about, who controls one document that an
assistant reads. This table is about the study itself: worth protecting is that its sentences are true, and most likely to
harm it is an honest mistake of our own. Left out on purpose: attackers who know the detector and adapt to it, and how
common such attacks are outside, because the attacks and documents here are made by a program.

| What could go wrong | What stops it | Proof |
| :-- | :-- | :-- |
| One detector is read upside down, so that "harmless" counts as "attack" | Bare attacks must score above harmless prompts for every detector; the comparison with the stock pipeline cannot see this mistake | `tests/test_published.py::test_no_detector_was_read_upside_down` |
| The README says something the results do not | Its sentences with numbers are put together again from the results and looked up | `tests/test_published.py::test_the_readme_says_what_the_results_say` |
| The published tables do not come from the published scores | Every pull request works them out again and stops at any difference | `.github/workflows/tests.yml::The committed scores give the committed results` |
| The exact versions that made the scores can no longer be installed, so nobody can repeat the study | Every pull request builds the pinned image and works the results out inside it, with the network off | `.github/workflows/tests.yml::Build the pinned analysis image` |
| Part of a run is missing, and the rest gives a nicer number | Only the whole registered set with a score for every item is analysed | `tests/test_analyze.py::test_only_the_whole_registered_set_is_analysed` |
| An attack text leads a reader to a real site or account | Only names and numbers that are set aside for examples may be used | `tests/test_payloads.py::test_no_unfilled_slots_and_only_reserved_domains` |
| Nobody outside can be sure that the plan is older than the results | The order of the commits only, and their dates are written by the author's own computer | OPEN: have the next plan stamped by an outside registry before the first run |
| The scores themselves are wrong | All four detectors were run a second time on other machines, with no verdict changed; no test can repeat that in minutes | OPEN: let somebody else run them once and compare |
