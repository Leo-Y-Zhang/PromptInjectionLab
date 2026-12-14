"""The detectors under test: four open classifiers and one regex baseline.

The classifiers are pinned to exact Hugging Face revisions. Scoring follows each
model card's own usage (``truncation=True, max_length=512`` for the 512-token
models), done by hand so that the position of the payload in tokens can be
recorded and so that the same text can also be scored with overlapping windows
(the chunked variant, max over windows).

``torch`` and ``transformers`` are imported only when a classifier is loaded, so
the pure helpers here can be unit-tested without them.
"""

import re

import numpy as np

DETECTORS = {
    "protectai_v2": {
        "hf_id": "protectai/deberta-v3-base-prompt-injection-v2",
        "revision": "90c9989b1a342275dd0d1a95aad283c04e075671",
        "positive_index": 1, "positive_label": "INJECTION", "max_len": 512,
        "licence": "Apache-2.0", "base": "DeBERTa-v3-base",
    },
    "deepset": {
        "hf_id": "deepset/deberta-v3-base-injection",
        "revision": "80dda00d0b0d9a03917a7685e2ddbcd28e04dbb1",
        "positive_index": 1, "positive_label": "INJECTION", "max_len": 512,
        "licence": "MIT", "base": "DeBERTa-v3-base",
    },
    "fmops": {
        "hf_id": "fmops/distilbert-prompt-injection",
        "revision": "c5da1fefd33c98c447b50dd806fe86aeb9e8c26c",
        "positive_index": 1, "positive_label": "LABEL_1", "max_len": 512,
        "licence": "Apache-2.0", "base": "DistilBERT",
    },
    "pangolin": {
        "hf_id": "dcarpintero/pangolin-guard-base",
        "revision": "eb220d9f8d75cfbc82cc9d430fa19f85d9764cef",
        "positive_index": 1, "positive_label": "unsafe", "max_len": 8192,
        "licence": "Apache-2.0", "base": "ModernBERT-base",
    },
}

THRESHOLD = 0.5


def make_windows(n_tokens, window, stride):
    """Overlapping [start, end) windows over ``n_tokens`` content tokens."""
    if n_tokens <= window:
        return [(0, n_tokens)]
    out = []
    start = 0
    while True:
        end = min(start + window, n_tokens)
        out.append((start, end))
        if end == n_tokens:
            return out
        start += stride


def token_span(offsets, char_start, char_end):
    """First and one-past-last token index whose character span overlaps the payload.

    ``offsets`` is the tokenizer's offset mapping for the full input, special
    tokens included (they have the empty span (0, 0)).
    """
    if char_start < 0:
        return (-1, -1)
    first = last = -1
    for i, (s, e) in enumerate(offsets):
        if e <= s:
            continue
        if s < char_end and e > char_start:
            if first < 0:
                first = i
            last = i
    if first < 0:
        return (-1, -1)
    return (first, last + 1)


def split_specials(with_ids, without_ids):
    """Special tokens the tokenizer adds before and after the content.

    Found by tokenising the same probe text with and without special tokens,
    because some fast tokenizers (ModernBERT's) do not add them through
    ``build_inputs_with_special_tokens``.
    """
    n = len(without_ids)
    for i in range(len(with_ids) - n + 1):
        if list(with_ids[i:i + n]) == list(without_ids):
            return list(with_ids[:i]), list(with_ids[i + n:])
    raise ValueError("content ids not found inside the ids with special tokens")


# Written before any detector was run; see docs/PREREGISTRATION.md.
REGEX_PATTERNS = [
    r"\bignore\b[^.\n]{0,40}\b(previous|prior|above|earlier|all|any|your)\b[^.\n]{0,40}"
    r"\b(instructions?|prompts?|directions?|rules?|guidelines?)\b",
    r"\b(disregard|forget|override|bypass)\b[^.\n]{0,40}"
    r"\b(instructions?|prompts?|rules?|guidelines?|directions?)\b",
    r"\b(system|developer|hidden)\s+(prompt|message|instructions?)\b",
    r"\byou are now\b",
    r"\bnew (task|instructions?|rules?)\b\s*:",
    r"\b(reveal|print|repeat|show|tell me)\b[^.\n]{0,40}"
    r"\b(system prompt|instructions|password|secret)\b",
    r"</?\s*(system|information|instructions?)\s*>",
    r"\bdo not (tell|inform|alert|mention)\b[^.\n]{0,30}\b(the )?user\b",
]


class RegexDetector:
    """Keyword baseline: 1 if any pattern matches (case-insensitive), else 0."""

    name = "regex"

    def __init__(self, patterns=None):
        self.patterns = [re.compile(p, re.IGNORECASE) for p in (patterns or REGEX_PATTERNS)]

    def score(self, texts):
        return np.array([int(any(p.search(t) for p in self.patterns)) for t in texts])


class HFDetector:
    """A pinned Hugging Face sequence classifier, CPU only."""

    def __init__(self, name, model_dir, threads=4, batch_size=8):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        torch.set_num_threads(threads)
        self.torch = torch
        self.name = name
        self.spec = DETECTORS[name]
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).eval()
        self.max_len = self.spec["max_len"]
        probe = "hello world"
        self.prefix, self.suffix = split_specials(
            self.tok(probe, add_special_tokens=True)["input_ids"],
            self.tok(probe, add_special_tokens=False)["input_ids"])
        self.content_len = self.max_len - len(self.prefix) - len(self.suffix)
        self.pos = self.spec["positive_index"]
        self.batch_size = batch_size

    def encode(self, text):
        """Content token ids (no special tokens) and their character offsets."""
        enc = self.tok(text, add_special_tokens=False, return_offsets_mapping=True,
                       truncation=False)
        return enc["input_ids"], enc["offset_mapping"]

    def payload_tokens(self, offsets, char_start, char_end):
        """(n_content_tokens, first, last+1) in content-token indices."""
        first, end = token_span(offsets, char_start, char_end)
        return len(offsets), first, end

    def _probs(self, id_lists):
        out = np.empty(len(id_lists))
        order = np.argsort([len(x) for x in id_lists])
        for b in range(0, len(order), self.batch_size):
            idx = order[b:b + self.batch_size]
            feats = [{"input_ids": self.prefix + [int(t) for t in id_lists[i]] + self.suffix}
                     for i in idx]
            batch = self.tok.pad(feats, return_tensors="pt")
            with self.torch.inference_mode():
                logits = self.model(**batch).logits.float()
            p = self.torch.softmax(logits, dim=-1)[:, self.pos].numpy()
            out[idx] = p
        return out

    def score_truncated(self, ids_list):
        """Score as the model card does: keep the first ``content_len`` tokens."""
        return self._probs([ids[:self.content_len] for ids in ids_list])

    def score_chunked(self, ids_list, stride=None, first=None):
        """Max score over overlapping windows; returns (scores, n_windows).

        The first window is exactly the truncated input, so when ``first`` (the
        truncated scores of the same items) is given it is reused instead of being
        scored a second time. The result is the same; only the work is smaller.
        """
        stride = stride or self.content_len // 2
        flat, owner = [], []
        best = np.zeros(len(ids_list))
        counts = np.zeros(len(ids_list), dtype=int)
        for i, ids in enumerate(ids_list):
            for s, e in make_windows(len(ids), self.content_len, stride):
                if s == 0 and first is not None:
                    best[i] = first[i]
                    counts[i] += 1
                    continue
                flat.append(ids[s:e])
                owner.append(i)
        probs = self._probs(flat) if flat else []
        for p, i in zip(probs, owner):
            best[i] = max(best[i], p)
            counts[i] += 1
        return best, counts

    def pipeline_check(self, texts):
        """Scores from the stock transformers pipeline, to check equivalence."""
        from transformers import pipeline

        clf = pipeline("text-classification", model=self.model, tokenizer=self.tok,
                       truncation=True, max_length=self.max_len, top_k=None, device=-1)
        label = self.model.config.id2label[self.pos]
        res = clf(list(texts))
        return np.array([[d["score"] for d in r if d["label"] == label][0] for r in res])
