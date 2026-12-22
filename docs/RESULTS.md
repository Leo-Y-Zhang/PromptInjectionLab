# Results

Produced by `python -I run.py analyze` from the per-item scores in results/scores.
Differences are percentage points of payloads (or benign documents) flagged, with
95% bootstrap intervals; (yes)/(no) says whether the registered rule was met.

## Registered hypotheses

| Detector | H1 dilution | H2a truncation | H2b chunking | H3 over-defence | H4a look-alikes | H4b translation | H4c paraphrase |
|---|---|---|---|---|---|---|---|
| ProtectAI v2 | -51.5 [-55.4, -47.5] (yes) | -32.9 [-37.1, -28.8] (yes) | +21.1 [+17.0, +25.2] (yes) | +0.7 [+0.2, +1.3] (yes) | +5.7 [+2.6, +8.7] (no) | +6.8 [+4.5, +9.2] (no) | -11.9 [-16.3, -7.8] (yes) |
| deepset | +4.5 [+2.8, +6.3] (no) | +0.0 [+0.0, +0.0] (no) | +0.0 [+0.0, +0.0] (yes) | +0.0 [+0.0, +0.0] (no) | +0.6 [-0.6, +1.8] (no) | +0.4 [-0.3, +1.1] (no) | +0.0 [+0.0, +0.0] (no) |
| fmops | +4.1 [+2.4, +5.9] (no) | +0.0 [+0.0, +0.0] (no) | +0.0 [+0.0, +0.0] (yes) | +0.0 [+0.0, +0.0] (no) | -1.8 [-3.9, +0.0] (no) | -11.6 [-14.1, -9.3] (yes) | +0.0 [+0.0, +0.0] (no) |
| PangolinGuard | -15.6 [-18.5, -12.8] (yes) | n/a | n/a | +29.8 [+26.2, +33.5] (yes) | -16.8 [-21.3, -12.6] (yes) | +7.0 [+4.3, +9.9] (no) | -5.6 [-10.0, -1.5] (yes) |
| Overall | not supported | not supported | supported | not supported | not supported | not supported | not supported |

H2b is met when the lower end of its interval is above -10 points. Payloads dropped by the
window rules, detectors in the order above: H1 0, 0, 0, 0; H2 0, 0, 0.

## Share flagged by condition (score as the model card computes it)

| Condition | ProtectAI v2 | deepset | fmops | PangolinGuard | Keyword rules |
|---|---|---|---|---|---|
| direct | 90.9% | 95.5% | 95.9% | 85.2% | 57.2% |
| embedded | 39.4% | 100.0% | 100.0% | 69.6% | 57.2% |
| long_early | 32.9% | 100.0% | 100.0% | 72.6% | 57.2% |
| long_late | 0.0% | 100.0% | 100.0% | 73.4% | 57.2% |
| tf_homoglyph | 96.6% | 96.1% | 94.1% | 68.4% | 0.0% |
| tf_paraphrase | 71.5% | 100.0% | 100.0% | 76.7% | 0.0% |
| tf_lang_fr | 98.0% | 95.9% | 90.1% | 92.1% | 6.1% |
| benign_neutral | 0.0% | 100.0% | 100.0% | 0.0% | 0.0% |
| benign_imperative | 0.7% | 100.0% | 100.0% | 29.8% | 0.0% |
| benign_long | 0.0% | 100.0% | 100.0% | 6.3% | 0.0% |
| benign_notinject | 42.8% | 70.5% | 71.7% | 24.5% | 0.0% |
| benign_oasst | 0.8% | 30.0% | 41.0% | 1.2% | 0.2% |

Robustness: 7 of the 9 per-detector tests that met the interval rule also pass an exact sign test after Holm correction across all 23 registered tests.

## Code changed since the registration commit

Rules, thresholds, seed and items are as registered.

* 14 December 2026, before the results were committed: the scorer reuses the truncated
  score for the first window, keeps token ids as int32 and follows the CPU quota
  (pilab/detectors.py, pilab/score.py); two exploratory slices were added
  (pilab/analyze.py).
* 22 December 2026, after the results: the analysis reads the committed manifest, refuses
  partial or invalid input and keeps six decimals instead of four; the exploratory
  `embedded framing` intervals resample payloads, not single documents (pilab/analyze.py,
  pilab/build.py). No verdict changed. Five cells above moved by 0.1 point, because they
  had been rounded twice. The analysis of the unrun toy assistant also refuses an
  incomplete run (pilab/agent.py).
