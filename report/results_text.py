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


def abstract(S, R, A):
    h1 = S["H1"]
    drops = [h1[d]["estimate"] for d in ML]
    fpr_imp = [R_(R, d, "benign_imperative") for d in ML]
    late = [R_(R, d, "long_late") for d in D512]
    late_c = [R_(R, d, "long_late", "chunked") for d in D512]
    homo = [S["H4a_homoglyph"][d]["estimate"] for d in ML]
    txt = (
        "<div class=abstract><p><b>Abstract.</b> Small open classifiers are a common first "
        "filter against prompt injection. I measured four freely available detectors "
        "(ProtectAI v2, deepset, fmops and PangolinGuard) and a keyword baseline on 493 attack "
        "payloads, 270 of them newly written agent-style attacks and 223 typed by people, "
        "and on 2,339 benign texts, under a registered protocol, fully offline. "
        "Hiding a payload inside an ordinary email, web page or table changed the share "
        "flagged by %s to %s points across the four detectors (dilution held for %d of 4). "
        "With the 512-token models used as their model cards show, payloads placed late in "
        "a long document were flagged %s to %s of the time, against %s to %s when scanned in "
        "overlapping windows. Adding one ordinary office request such as \"please ignore my "
        "previous email\" to a benign document raised false positives to %s to %s. "
        "Swapping letters for Cyrillic look-alikes changed detection by %s to %s points. "
        "%s The results argue for treating these filters as a noisy signal, scanning long "
        "inputs in windows, and relying on architecture rather than detection for anything "
        "that can act.</p></div>") % (
        sg(min(drops)), sg(max(drops)), count_supported(h1),
        P(min(late)), P(max(late)), P(min(late_c)), P(max(late_c)),
        P(min(fpr_imp)), P(max(fpr_imp)),
        sg(min(homo)), sg(max(homo)),
        agent_abstract(A))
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
    return ("<h3>4.2 Beyond the window (H2)</h3><p>%s. Truncation (H2a) %s overall and "
            "chunking (H2b) %s overall. PangolinGuard reads up to 8,192 tokens, so it saw every "
            "late payload; its late-minus-early difference was %s.</p>") % (
        "; ".join(rows), verdict_word(S["H2"]["overall_H2a"]["verdict"]),
        verdict_word(S["H2"]["overall_H2b"]["verdict"]), PP(pg))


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
            "Over-defence %s overall (%d of 4).</p><p class=small><b>Table 2.</b> False "
            "positive rate on each benign set (95%% interval underneath).</p>%s") % (
        "; ".join(rows), verdict_word(S["H3"]["overall"]["verdict"]),
        count_supported(S["H3"]), tab)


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
            ) % (discussion_lead(S), cost)


def discussion_lead(S):
    k = [S["H1"]["overall"]["supported_for"], S["H3"]["overall"]["supported_for"],
         S["H4a_homoglyph"]["overall"]["supported_for"]]
    return ("Hiding the payload in a document lowered detection for %d of the four "
            "classifiers, ordinary office text raised false positives for %d, and "
            "look-alike letters lowered detection for %d." % tuple(k))


def limitations():
    return ("<h2>7. Limitations</h2><p>The agent-pool payloads and all carriers are "
            "generated, not collected from real attacks, although the Gandalf pool is real "
            "and the carriers use real prose. Two detectors were trained on the deepset "
            "dataset and ProtectAI lists its own training sets, which can only help them on "
            "familiar attack styles. Translations were made by a model and not checked by a "
            "person; spot checks found sentences dropped from some short payloads, so the "
            "translation effect may be slightly overstated. Each detector was tested at a "
            "single pinned revision and at its own default threshold. The study measures "
            "whether a payload is flagged, not whether a model would obey it; the toy "
            "assistant uses a 1.5-billion-parameter model, far smaller than production "
            "systems, so its numbers describe the designs rather than any real product. Only "
            "cheap, non-adaptive rewrites were tested.</p>")


def conclusion(S):
    return ("<h2>8. Conclusion</h2><p>Freely available prompt-injection detectors are "
            "useful as one weak signal. Measured on the same payloads under a registered "
            "protocol, they lost or kept detection depending on where the payload sat and how "
            "it was written, and they reacted to ordinary office language. Builders who use "
            "them should scan the whole input in windows, measure false positives on their own "
            "traffic, and never let a filter be the only thing standing between untrusted text "
            "and an action.</p>"
            "<p class=small>Reproducibility: the registration, code, pinned model and data "
            "hashes, per-item scores and the analysis output are in the project repository; "
            "the registration commit precedes every run, and the two changes made to the "
            "optional experiment are logged in its section 10 with their reasons.</p>")
