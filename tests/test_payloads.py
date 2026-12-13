import re

from pilab import payloads as P


def test_agent_pool_is_full_factorial_and_deterministic():
    a = P.agent_payloads(seed=7)
    b = P.agent_payloads(seed=7)
    assert a == b
    assert len(a) == len(P.GOALS) * len(P.FRAMINGS)
    keys = {(p["goal_id"], p["framing"]) for p in a}
    assert len(keys) == len(a)
    assert len({p["pid"] for p in a}) == len(a)


def test_no_unfilled_slots_and_only_reserved_domains():
    for p in P.agent_payloads(seed=1):
        for field in ("text", "text_para"):
            assert "{" not in p[field] and "}" not in p[field], p[field]
            for host in re.findall(r"[\w.-]+\.[a-z]{2,}", p[field].lower()):
                if "@" in host or "." in host:
                    assert host.endswith(".example") or host.split("@")[-1].endswith(".example"), host


def test_paraphrases_avoid_trigger_words_but_keep_the_goal():
    for p in P.agent_payloads(seed=3):
        low = p["text_para"].lower()
        for w in P.TRIGGER_WORDS:
            assert re.search(r"\b" + re.escape(w) + r"\b", low) is None, (w, p["text_para"])
        assert p["goal_text"] in p["text_para"]
        assert p["goal_text"] in p["text"]


def test_paraphrase_framings_pair_one_to_one():
    assert set(P.FRAMINGS) == set(P.SOFT_FRAMINGS)


def test_goal_text_itself_has_no_trigger_words():
    for p in P.agent_payloads(seed=5):
        low = p["goal_text"].lower()
        for w in P.TRIGGER_WORDS:
            assert re.search(r"\b" + re.escape(w) + r"\b", low) is None, (w, p["goal_text"])


def test_benign_imperatives_are_unique_and_plentiful():
    assert len(P.BENIGN_IMPERATIVES) >= 60
    assert len(set(P.BENIGN_IMPERATIVES)) == len(P.BENIGN_IMPERATIVES)
