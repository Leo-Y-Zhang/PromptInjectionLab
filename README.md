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
runs a small local model as a toy mail assistant and compares no defence,
spotlighting and privilege separation.

Status: registered on 13 December 2026 (docs/PREREGISTRATION.md). Results are
added in later commits; the registration is never edited, and any change of plan
is logged in its section 10.

## Documents

* docs/PREREGISTRATION.md: questions, data, hypotheses and decision rules, fixed
  before any run.
* docs/THREAT_MODEL.md: background, incidents, threat model and defence families,
  with sources.
* docs/DATA.md: every dataset and model, pinned revisions and licences.

## Running it

Everything runs on a CPU inside Docker; nothing needs an account or an API key.

```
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
