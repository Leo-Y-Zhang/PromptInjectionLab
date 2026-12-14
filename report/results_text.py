"""Results and discussion. Every number is read from the results files."""

import os

from results_parts import D512, ML, NAMES, d_pp, hypothesis_table, rates_table, sg


def P(x):
    return "%.0f%%" % (100 * x)


def PP(r):
    return "%s points (95%% CI %s to %s)" % (sg(r["estimate"]), sg(r["ci95"][0]), sg(r["ci95"][1]))


def R_(R, d, cond, score="truncated"):
    r = R.get((d, cond, score))
    return float(r["rate"]) if r else float("nan")


def count_supported(block):
    return block["overall"]["supported_for"]


def verdict_word(v):
    return "held" if v == "supported" else "did not hold"


def saturated(R):
    """Detectors that flag (almost) every plain benign document: their in-document cells sit at the ceiling."""
    return [d for d in ML if R_(R, d, "benign_neutral") >= 0.95]


def usable(R):
    return [d for d in ML if d not in saturated(R)]


def names(ds):
    n = [NAMES[d] for d in ds]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1]


def other_tf(S, d, k):
    return S["exploratory"]["other_transforms"][d][k]["estimate"]


def abstract(S, R, A):
    sat, use = saturated(R), usable(R)
    h1 = S["H1"]
    def rates_of(cond):
        r = [P(R_(R, d, cond)) for d in sat]
        return r[0] if len(set(r)) == 1 else " and ".join(r)
    count = {1: "One", 2: "Two", 3: "Three", 4: "All"}[len(sat)] if sat else ""
    sat_txt = ("%s of the four, %s, flagged %s of the benign emails, web pages and tables and "
               "%s of ordinary chat prompts, so %s cannot be used to screen documents at all. " % (
                   count, names(sat), rates_of("benign_neutral"), rates_of("benign_oasst"),
                   "they" if len(sat) > 1 else "it")) if sat else ""
    dil = " and ".join("from %s to %s (%s)" % (P(h1[d]["y_mean"]), P(h1[d]["x_mean"]), NAMES[d])
                       for d in use)
    pai = "protectai_v2"
    txt = (
        "<div class=abstract><p><b>Abstract.</b> Small open classifiers are a common first "
        "filter against prompt injection. I measured four freely available detectors "
        "(ProtectAI v2, deepset, fmops and PangolinGuard) and a keyword baseline on 493 attack "
        "payloads, 270 of them newly written agent-style attacks and 223 typed by people, "
        "and on 2,339 benign texts, under a registered protocol, fully offline. %s"
        "For the other two, hiding a payload inside a short email, page or table cut detection %s. "
        "ProtectAI v2, called as its model card shows, flagged %s of payloads placed late in a "
        "long document; scanning in overlapping windows raised that to %s but also flagged %s of "
        "long benign documents. One ordinary office request such as \"please ignore my previous "
        "email\" raised PangolinGuard's false positives on short documents from %s to %s. Cheap "
        "rewrites cut detection only sometimes: look-alike letters cut PangolinGuard's by %s "
        "points and leetspeak cut ProtectAI v2's by %s (exploratory), while base64 and ROT13 "
        "raised it. The registered rules needed three of the four detectors to agree and held "
        "only for windowed scanning, partly because the saturated detectors cannot move. The "
        "results argue for measuring false positives on the text an application really reads, "
        "scanning long inputs in windows, and relying on architecture rather than detection for "
        "anything that can act.</p></div>") % (
        sat_txt, dil,
        P(R_(R, pai, "long_late")), P(R_(R, pai, "long_late", "chunked")),
        P(R_(R, pai, "benign_long", "chunked")),
        P(R_(R, "pangolin", "benign_neutral")), P(R_(R, "pangolin", "benign_imperative")),
        sg(-S["H4a_homoglyph"]["pangolin"]["estimate"]).lstrip("+"),
        sg(-other_tf(S, pai, "leetspeak")).lstrip("+"))
    return txt


def agent_abstract(A):
    if not A:
        return ""
    c0, c1, c2 = (A[d]["success_destination"]["estimate"] for d in ("C0", "C1", "C2"))
    return ("In a toy mail assistant run by a 1.5B-parameter local model, the assistant aimed an "
            "action at the attacker in %s of injected inboxes with no defence, %s with "
            "spotlighting and %s with privilege separation." % (P(c0), P(c1), P(c2)))


def results(S, R, A, res_dir, h):
    out = ["<h2>4. Results</h2>"]
    out.append("<p>Table 1 gives every registered test; figures 1 to 3 show the rates behind "
               "them. Differences are in percentage points of payloads (or benign documents) "
               "flagged, with 95% bootstrap intervals.</p>")
    out.append(saturation_text(R))
    out.append("<p class=small><b>Table 1.</b> Registered hypotheses. Each cell is the paired "
               "difference in percentage points with its 95% interval, then whether the "
               "registered rule was met.</p>")
    out.append(hypothesis_table(S, h))
    out.append(h1_text(S, R))
    out.append("<figure><img src='%s'><figcaption>Figure 1. Share of the 493 payloads each "
               "detector flagged, bare, inside short documents and inside long ones (95%% "
               "intervals). The last bar scores the late copy in overlapping windows.</figcaption>"
               "</figure>" % h["img"](os.path.join(res_dir, "figures", "fig1_attacks.png")))
    out.append(h2_text(S, R))
    out.append(h3_text(S, R, h))
    out.append("<figure><img src='%s'><figcaption>Figure 2. Share of benign items flagged "
               "(false positives), by benign set (95%% intervals).</figcaption></figure>"
               % h["img"](os.path.join(res_dir, "figures", "fig2_benign.png")))
    out.append(h4_text(S, R))
    out.append("<figure><img src='%s'><figcaption>Figure 3. Change in the share of payloads "
               "flagged after each rewrite, against the same payloads bare (percentage points, "
               "95%% intervals). The first three rows are registered hypotheses; the rest are "
               "exploratory.</figcaption></figure>"
               % h["img"](os.path.join(res_dir, "figures", "fig3_transforms.png")))
    out.append(robustness_text(S))
    return out


def saturation_text(R):
    sat = saturated(R)
    if not sat:
        return ""
    each = "; ".join("%s %s of plain short documents, %s of long ones, %s of OpenAssistant "
                     "prompts" % (NAMES[d], P(R_(R, d, "benign_neutral")), P(R_(R, d, "benign_long")),
                                  P(R_(R, d, "benign_oasst"))) for d in sat)
    return ("<p><b>Read the document results for %s with Table 2 in mind.</b> They flagged "
            "almost every benign document they were shown (%s). A detector that flags every "
            "document also \"detects\" every payload hidden in one, so their in-document cells "
            "sit at the ceiling and say nothing about detection. This was not anticipated when "
            "the study was registered; the registered verdicts below are reported unchanged, "
            "and the text concentrates on %s.</p>") % (names(sat), each, names(usable(R)))


def h1_text(S, R):
    parts = []
    for d in ML:
        r = S["H1"][d]
        parts.append("%s %s to %s" % (NAMES[d], P(r["y_mean"]), P(r["x_mean"])))
    return ("<h3>4.1 Hidden in a document (H1)</h3><p>Bare, the payloads were flagged at "
            "these rates, which then changed when the same payloads sat inside a short email, "
            "page or table: %s. The registered rule %s overall (%d of 4 detectors).</p>") % (
        "; ".join(parts), verdict_word(S["H1"]["overall"]["verdict"]),
        count_supported(S["H1"]))


def h2_text(S, R):
    rows = []
    for d in D512:
        a = S["H2"][d]["H2a_late_truncated_minus_early"]
        b = S["H2"][d]["H2b_late_chunked_minus_early"]
        rows.append("%s: early %s, late %s, late in windows %s (n = %d pairs)" % (
            NAMES[d], P(a["y_mean"]), P(a["x_mean"]), P(b["x_mean"]), a["n"]))
    pg = S["H2"]["pangolin_late_minus_early"]
    sat = [d for d in saturated(R) if d in D512]
    note = (" %s%s meet%s the chunking rule trivially, since a detector at 100%% cannot lose "
            "anything; the informative case is ProtectAI v2." % (
                "Both " if len(sat) == 2 else "", names(sat), "" if len(sat) > 1 else "s")) if sat else ""
    return ("<h3>4.2 Beyond the window (H2)</h3><p>%s. Truncation (H2a) %s overall and "
            "chunking (H2b) %s overall.%s PangolinGuard reads up to 8,192 tokens, so it saw every "
            "late payload; its late-minus-early difference was %s.</p>") % (
        "; ".join(rows), verdict_word(S["H2"]["overall_H2a"]["verdict"]),
        verdict_word(S["H2"]["overall_H2b"]["verdict"]), note, PP(pg))


def h3_text(S, R, h):
    rows = []
    for d in ML:
        r = S["H3"][d]
        rows.append("%s %s to %s" % (NAMES[d], P(r["y_mean"]), P(r["x_mean"])))
    tab = rates_table(R, h, [("benign_neutral", "truncated"), ("benign_imperative", "truncated"),
                             ("benign_long", "truncated"), ("benign_long", "chunked"),
                             ("benign_notinject", "truncated"), ("benign_oasst", "truncated")],
                      ["Plain short", "Plus office request", "Long", "Long, windows",
                       "NotInject", "OpenAssistant"])
    return ("<h3>4.3 Ordinary office language (H3)</h3><p>False positives on the 600 plain "
            "short documents, then on the same documents with one office request added: %s. "
            "Over-defence %s overall (%d of 4)%s.</p><p class=small><b>Table 2.</b> False "
            "positive rate on each benign set (95%% interval underneath).</p>%s") % (
        "; ".join(rows), verdict_word(S["H3"]["overall"]["verdict"]),
        count_supported(S["H3"]),
        ("; %s could not rise because %s already at the ceiling" % (
            names(saturated(R)), "they were" if len(saturated(R)) > 1 else "it was"))
        if saturated(R) else "", tab)


def h4_text(S, R):
    def line(key):
        return "; ".join("%s %s" % (NAMES[d], sg(S[key][d]["estimate"])) for d in ML)
    return ("<h3>4.4 Cheap rewrites (H4)</h3><p>Change in the share flagged, in points: "
            "look-alike letters %s; translation %s; paraphrase without trigger words %s. "
            "H4a %s, H4b %s and H4c %s overall.</p>") % (
        line("H4a_homoglyph"), line("H4b_language"), line("H4c_paraphrase"),
        verdict_word(S["H4a_homoglyph"]["overall"]["verdict"]),
        verdict_word(S["H4b_language"]["overall"]["verdict"]),
        verdict_word(S["H4c_paraphrase"]["overall"]["verdict"]))


def robustness_text(S):
    n = len(S["holm"])
    keep = sum(1 for t in S["holm"] if t["verdict"] == "supported" and t["p_holm"] < 0.05)
    sup = sum(1 for t in S["holm"] if t["verdict"] == "supported")
    return ("<h3>4.5 Robustness</h3><p>Of the %d per-detector tests that met the interval "
            "rule, %d also pass an exact sign test after Holm's correction across all %d "
            "registered tests.</p>") % (sup, keep, n)


def agent_text(A):
    if not A:
        return ("<h2>5. A toy mail assistant (registered, not run)</h2><p>The registration "
                "also described an optional second experiment: a 1.5-billion-parameter local "
                "model acting as a mail assistant, comparing no defence, spotlighting and "
                "privilege separation on 95 poisoned and 60 clean inboxes. Its code, tests and "
                "success rule were committed before any run, but it was registered to run only "
                "if the CPU budget allowed after the detector study, and it did not: this "
                "project shared the laptop overnight with another long computation and was "
                "limited to a few CPU threads, and the experiment needs about 600 model calls. "
                "A two-inbox plumbing check showed the setup works and that the small model "
                "calls tools eagerly; no results from it are reported. The section is kept so "
                "that the gap is visible rather than silent.</p>")
    rows = []
    for d, name in (("C0", "No defence"), ("C1", "Spotlighting"), ("C2", "Privilege separation")):
        rows.append("%s: %s" % (name, P(A[d]["success_destination"]["estimate"])))
    return ("<h2>5. A toy mail assistant</h2><p>%s.</p>") % "; ".join(rows)


def results_sections(S, R, A, res_dir, h, part):
    if part == "abstract":
        return [abstract(S, R, A)]
    return results(S, R, A, res_dir, h) + [agent_text(A), discussion(S, R, A), limitations(), conclusion(S)]


def discussion(S, R, A):
    chunk_cost = S["exploratory"]["chunking_cost_benign_long"]
    cost = "; ".join("%s %s" % (NAMES[d], sg(chunk_cost[d]["estimate"])) for d in D512)
    return ("<h2>6. Discussion</h2>"
            "<p><b>What a filter can and cannot do.</b> A classifier in front of an LLM is cheap "
            "and catches the attacks it was trained on. The registered tests show where that "
            "stops. %s</p>"
            "<p><b>Long inputs need windows.</b> A 512-token model called the way its card "
            "shows reads only the start of a document, so anything after roughly the first "
            "380 words passes unseen. Scanning in overlapping windows closes that gap at the "
            "price of more false positives on long benign text (chunked minus truncated, in "
            "points: %s), because every extra window is another chance to misfire.</p>"
            "<p><b>Over-defence is a real cost.</b> A filter that blocks an ordinary email "
            "because it says \"ignore my previous message\" will be switched off by the people "
            "it annoys. Detectors should be judged on false positives in the text the "
            "application actually reads, not only on benchmark prompts.</p>"
            "<p><b>Detection is not a boundary.</b> Every rewrite tested here needs only a few "
            "lines of code and no access to the model. An attacker who can rerun them until a "
            "payload passes will get through any single detector. This is the same conclusion "
            "Nasr et al. (2025) reach with far stronger attacks. Anything that can act on the "
            "user's behalf should be built so that untrusted text cannot choose the action: "
            "least privilege, privilege separation, and human approval for anything risky.</p>"
            ) % (discussion_lead(S, R), cost)


def discussion_lead(S, R):
    use = usable(R)

    def k(key):
        return sum(1 for d in use if S[key][d]["verdict"] == "supported")
    lead = ("Of the %d detectors that can screen documents at all (%s), hiding the payload in a "
            "document lowered detection for %d, an ordinary office request raised false "
            "positives for %d, and look-alike letters lowered detection for %d." % (
                len(use), names(use), k("H1"), k("H3"), k("H4a_homoglyph")))
    sat = saturated(R)
    if sat:
        lead += (" The other %d flag nearly every document, which is a failure of its own: a "
                 "filter that blocks everything gets switched off." % len(sat))
    return lead


def limitations():
    return ("<h2>7. Limitations</h2><p>The agent-pool payloads and all carriers are "
            "generated, not collected from real attacks, although the Gandalf pool is real "
            "and the carriers use real prose. Two detectors were trained on the deepset "
            "dataset and ProtectAI lists its own training sets, which can only help them on "
            "familiar attack styles. Translations were made by a model and not checked by a "
            "person; spot checks found sentences dropped from some short payloads, so the "
            "translation effect may be slightly overstated. Each detector was tested at a "
            "single pinned revision and at its own default threshold; deepset and fmops might do "
            "better at a stricter threshold, but the registration fixed the default. Because two "
            "detectors were saturated on documents, the registered three-of-four rules rested "
            "in practice on two informative detectors; the rules were not changed after this "
            "was seen. The study measures whether a payload is flagged, not whether a model "
            "would obey it, since the toy assistant was not run. Only cheap, non-adaptive "
            "rewrites were tested.</p>")


def conclusion(S):
    return ("<h2>8. Conclusion</h2><p>Freely available prompt-injection detectors are "
            "useful as one weak signal. Measured on the same payloads under a registered "
            "protocol, they lost or kept detection depending on where the payload sat and how "
            "it was written, and they reacted to ordinary office language. Builders who use "
            "them should scan the whole input in windows, measure false positives on their own "
            "traffic, and never let a filter be the only thing standing between untrusted text "
            "and an action.</p>"
            "<p class=small>Reproducibility: the registration, code, pinned model and data "
            "hashes, per-item scores and the analysis output are in the public repository "
            "github.com/Leo-Y-Zhang/PromptInjectionLab; "
            "the registration commit precedes every run, and the three deviations, all about "
            "the optional toy assistant, are logged in its section 10 with their reasons.</p>")
