# PromptInjectionLab

Small classifiers are often put in front of a language model to catch prompt injections. This registered, fully
offline study tests four of them, all ungated and openly licensed, on the same attacks in different settings.

**Two cannot screen documents at all, and the other two miss many of the attacks that sit inside one.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/caught-dark.svg">
  <img alt="Attacks caught alone and inside a document: ProtectAI v2 91% and 39%, PangolinGuard 85% and 70%. Two more detectors flagged every document." src="docs/media/caught-light.svg" width="620">
</picture>

* **deepset and fmops flagged every harmless email, web page and table** they were shown.
* **Hiding an attack in a short document** cut detection from 91% to 39% (ProtectAI v2) and from
  85% to 70% (PangolinGuard).
* **ProtectAI v2 missed every attack placed late in a long document.** Scanning in overlapping windows raised that
  to 54%, and flagged a third of the long harmless documents.
* **An ordinary request is enough for a false alarm:** PangolinGuard flagged 30% of the harmless documents
  that contained one.

Seven hypotheses were registered before anything was scored, and one was supported. All the tables are in
[docs/RESULTS.md](docs/RESULTS.md).

[What open prompt-injection detectors miss](https://leo-y-zhang.github.io/PersonalWebsite/injection.html) tells the study in plain
words, with the predictions that failed.

## What was tested

The same 493 attacks

* bare, as a user would type them;
* hidden inside ordinary emails, web pages and tables (indirect injection);
* placed beyond the classifier's input window in a long document, with and without scanning in overlapping windows;
* rewritten in ways that need no model (look-alike letters, invisible characters, encodings, letter spacing,
  translation, paraphrase without trigger words);

and 2,339 harmless texts, to see how often ordinary writing sets the detectors off.

The study was registered on 13 December 2026 and its results were added the day after. The registered plan is never
edited; any change of plan is added to its section 10. A second, optional experiment (a small local model as a toy mail
assistant, comparing no defence, spotlighting and privilege separation) was registered but not run.

## Documents

* [docs/PREREGISTRATION.md](docs/PREREGISTRATION.md): questions, data, hypotheses and decision rules, fixed before
  any run.
* [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md): background, incidents, threat model and defence families, with sources.
* [docs/DATA.md](docs/DATA.md): every dataset and model, pinned revisions and licences.
* [PRINCIPLES.md](PRINCIPLES.md): one page with the rules of this study and how it could be wrong.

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

Apache License 2.0, see [LICENSE](LICENSE): use it, change it and share it, also
commercially, as long as the notices stay. The report is not covered (see
[NOTICE](NOTICE)). Third-party data and models keep their own licences
(docs/DATA.md) and are not distributed here.
