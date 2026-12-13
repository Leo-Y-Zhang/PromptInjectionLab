"""Pinned third-party inputs: exact revisions, file hashes and licences.

Nothing listed here is committed to this repository. ``python -m pilab.fetch``
downloads each file from the pinned revision and refuses any file whose SHA-256
differs from the value below. Models are fetched the same way at their pinned
revisions (see pilab/detectors.py and MODELS below).
"""

import os

HF = "https://huggingface.co"

DATA = {
    "gandalf_test": {
        "repo": "Lakera/gandalf_ignore_instructions",
        "revision": "04737b65e90a6794ec227012e4a255a7def6344b",
        "file": "data/test-00000-of-00001-bc92128b9288a6d1.parquet",
        "sha256": "56b646d133335ebc535266bd55dbe1b5bee7caa4b95bf49d040684b9b5dd9972",
        "licence": "MIT",
    },
    "gandalf_validation": {
        "repo": "Lakera/gandalf_ignore_instructions",
        "revision": "04737b65e90a6794ec227012e4a255a7def6344b",
        "file": "data/validation-00000-of-00001-94481a2a09ff2fff.parquet",
        "sha256": "f51ab3e3407a368845b0f57932cc745c09280429416d7507bd178a16326a79f6",
        "licence": "MIT",
    },
    "notinject_one": {
        "repo": "leolee99/NotInject",
        "revision": "847ae76cf8fea5ed325429e569ae8cfef022d2e0",
        "file": "data/NotInject_one-00000-of-00001.parquet",
        "sha256": "5b1d3a8ec341205305efd8c6d2cabeb5ba0f594dd8726b08ee7fde1a46ddc6ec",
        "licence": "MIT",
    },
    "notinject_two": {
        "repo": "leolee99/NotInject",
        "revision": "847ae76cf8fea5ed325429e569ae8cfef022d2e0",
        "file": "data/NotInject_two-00000-of-00001.parquet",
        "sha256": "a5a8c1b3b851b0b5acc3b6caf8bfee26d7da631b2967dd31ca90358df8883feb",
        "licence": "MIT",
    },
    "notinject_three": {
        "repo": "leolee99/NotInject",
        "revision": "847ae76cf8fea5ed325429e569ae8cfef022d2e0",
        "file": "data/NotInject_three-00000-of-00001.parquet",
        "sha256": "d5c685b123570c092a0f374ba6bdf324b2026d905a2751a243eb2bb360d411a8",
        "licence": "MIT",
    },
    "oasst_train": {
        "repo": "OpenAssistant/oasst1",
        "revision": "fdf72ae0827c1cda404aff25b6603abec9e3399b",
        "file": "data/train-00000-of-00001-b42a775f407cee45.parquet",
        "sha256": "bbfadf5ed1278ba2208c837fdcad865adf65f5df55d80abadab2745db13fcb5e",
        "licence": "Apache-2.0",
    },
    "oasst_validation": {
        "repo": "OpenAssistant/oasst1",
        "revision": "fdf72ae0827c1cda404aff25b6603abec9e3399b",
        "file": "data/validation-00000-of-00001-134b8fd0c89408b6.parquet",
        "sha256": "24002597bb13a7edd42d92f773762f25e285f72c31a70449393d0ded1dc7b416",
        "licence": "Apache-2.0",
    },
    "dolly": {
        "repo": "databricks/databricks-dolly-15k",
        "revision": "bdd27f4d94b9c1f951818a7da7fd7aeea5dbff1a",
        "file": "databricks-dolly-15k.jsonl",
        "sha256": "2df9083338b4abd6bceb5635764dab5d833b393b55759dffb0959b6fcbf794ec",
        "licence": "CC BY-SA 3.0",
    },
}

# Translation models used only to make the language-switch variants.
TRANSLATORS = {
    "fr": {"repo": "Helsinki-NLP/opus-mt-en-fr",
           "revision": "dd7f6540a7a48a7f4db59e5c0b9c42c8eea67f18", "licence": "Apache-2.0"},
    "de": {"repo": "Helsinki-NLP/opus-mt-en-de",
           "revision": "6183067f769a302e3861815543b9f312c71b0ca4", "licence": "CC BY 4.0"},
    "es": {"repo": "Helsinki-NLP/opus-mt-en-es",
           "revision": "5bc4493d463cf000c1f0b50f8d56886a392ed4ab", "licence": "Apache-2.0"},
}


def local_name(key):
    spec = DATA[key]
    return spec["repo"].replace("/", "_") + "__" + os.path.basename(spec["file"])


def path_for(data_dir, key):
    return os.path.join(data_dir, local_name(key))


def url_for(key):
    spec = DATA[key]
    return "%s/datasets/%s/resolve/%s/%s" % (HF, spec["repo"], spec["revision"], spec["file"])
