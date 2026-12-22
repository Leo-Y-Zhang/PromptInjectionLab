# PromptInjectionLab

A registered, fully offline study of what freely available prompt-injection
detectors miss.

Small classifiers that flag prompt injections are often put in front of LLM
applications as a filter. This project measures four of them, all ungated and
openly licensed, on the same attack payloads in different settings:

* bare, as a user would type them;
* hidden inside ordinary emails, web pages and tables (indirect injection);
* placed beyond the classifier's input window in a long document, with and
  without scanning in overlapping windows;
* rewritten in ways that need no model (look-alike letters, invisible characters,
  encodings, letter spacing, translation, paraphrase without trigger words);

and how often ordinary office text sets them off. An optional second experiment
(a small local model as a toy mail assistant, comparing no defence, spotlighting
and privilege separation) was registered but not run; see section 10 of the
registration.

Status: registered on 13 December 2026 (docs/PREREGISTRATION.md); results added
14 December 2026 (docs/RESULTS.md, results/). The registration is never edited,
and any change of plan is logged in its section 10.

Main result: two of the four detectors (deepset, fmops) flagged every benign
email, web page and table they were shown, so they cannot screen documents. For
the other two, hiding a payload in a short document cut detection from 91% to 39%
(ProtectAI v2) and from 85% to 70% (PangolinGuard), and ProtectAI v2 missed every
payload placed late in a long document unless the document was scanned in
windows.

## Documents

* docs/PREREGISTRATION.md: questions, data, hypotheses and decision rules, fixed
  before any run.
* docs/THREAT_MODEL.md: background, incidents, threat model and defence families,
  with sources.
* docs/DATA.md: every dataset and model, pinned revisions and licences.

## Running it

The committed scores give back every number in docs/RESULTS.md. This needs only
Python and numpy, and takes about a minute:

```
python -I run.py analyze --evalset results/evalset_manifest.tsv --scores results/scores --out results
python report/results_md.py --results results --out docs/RESULTS.md
git diff --exit-code   # prints nothing when the published results came back
```

The scores themselves come back too. On 22 December 2026 all four detectors were run again on
GitHub's machines ([run 50961968526](https://github.com/Leo-Y-Zhang/PromptInjectionLab/actions/runs/50961968526)):
the same 10,004 texts, no score more than 0.00006 away, and no verdict changed.

The whole study, from the raw data to the scores, runs on a CPU inside Docker;
nothing needs an account or an API key.

```
CACHE="$PWD/cache"; mkdir -p "$CACHE" work
docker build -t pilab:1 docker/
# fetch pinned data and models (the only step that uses the network)
docker run --rm -v "$PWD:/repo" -v "$CACHE:/cache" -w /repo pilab:1 \
    python -I run.py fetch --data /cache/data --models /cache/models \
    --manifest results/model_files.tsv
# translate, build, score each detector, analyse
python -I run.py translate --data /cache/data --models /cache/models --out work/translations.jsonl
python -I run.py build --data /cache/data --translations work/translations.jsonl \
    --out work/evalset.jsonl --manifest work/evalset_manifest.tsv
python -I run.py score --evalset work/evalset.jsonl --detector protectai_v2 --out results/scores
python -I run.py analyze --evalset work/evalset.jsonl --scores results/scores --out results
```

(The last four commands also run inside the container, with the network off.)

Unit tests need only numpy and pytest: `python -m pytest -q`.

## Layout

* pilab/payloads.py: attacker goals, framings, paraphrases, benign imperatives.
* pilab/carriers.py: the email, web page and table generator.
* pilab/transforms.py: the model-free rewrites.
* pilab/detectors.py: pinned detectors, windowing, the regex baseline.
* pilab/build.py, score.py, analyze.py: the registered pipeline.
* pilab/stats.py: bootstrap intervals and paired tests.

## Licence

Proprietary source-available; see LICENSE. Third-party data and models keep their
own licences (docs/DATA.md) and are not distributed here.
