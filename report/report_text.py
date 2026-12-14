"""The report's prose. Numbers are pulled from the results at build time."""

import json
import os

TITLE = "Prompt Injection: What Open Detectors Miss"
AUTHOR = "Leo Y. Zhang"
DATE = "December 2026"


def intro():
    return """
<h2>1. Introduction</h2>
<p>Large language models now read email, browse the web and act on documents for
their users. That makes them easy to steer: anyone who can put text in front of the
model can try to give it instructions. This is prompt injection, and OWASP ranks it
first among risks to LLM applications for the second edition running. The direct
form is a user typing &ldquo;ignore previous instructions&rdquo;. The indirect form
is more dangerous: the instruction sits in an email, a web page or a shared table
that the application reads on the user's behalf, and the user never sees it.</p>
<p>A common first defence is a small classifier that scores incoming text and blocks
anything that looks like an injection. Several such detectors are free to download,
run on a laptop CPU and report accuracy close to 100% on their own test sets. Those
test sets are mostly short, direct attacks. This project asks what happens to the
same detectors in the conditions that matter for agents: when the attack is hidden
inside a normal document, when the document is longer than the detector's input
window, when ordinary office language uses the same words as attacks, and when an
attacker applies cheap rewrites that need no model at all.</p>
<p>The study was registered before any detector was run: the hypotheses, decision
rules, data generator and analysis code were committed first, and the changes made
since are logged with their reasons. Everything ran offline on a CPU, with openly
licensed models and data and no accounts or API keys. Every payload points at
reserved <code>.example</code> addresses and was only ever shown to a local
classifier or a local model.</p>
"""


def background():
    return """
<h2>2. Background and threat model</h2>
<p>NIST's Generative AI Profile defines indirect prompt injection as adversaries
&ldquo;remotely (i.e., without a direct interface) exploit[ing] LLM-integrated
applications by injecting prompts into data likely to be retrieved&rdquo;. MITRE
ATLAS lists it as technique AML.T0051.001, alongside direct (.000) and triggered
(.002) injection. The attack is not hypothetical:</p>
<table>
<thead><tr><th>Date</th><th>Case</th><th>What happened</th></tr></thead>
<tbody>
<tr><td>Sep 2022</td><td>GPT-3 Twitter bot</td><td>Replies told a recruitment bot to ignore its instructions; Simon Willison named the attack &ldquo;prompt injection&rdquo;.</td></tr>
<tr><td>Feb 2023</td><td>Greshake et al.</td><td>Indirect injection shown against real LLM-integrated applications through content they retrieve.</td></tr>
<tr><td>Aug 2024</td><td>Slack AI (PromptArmor)</td><td>Text posted in a public channel made Slack AI leak data from private channels through a rendered link.</td></tr>
<tr><td>May 2025</td><td>GitHub MCP (Invariant Labs)</td><td>A malicious public issue steered an agent into publishing data from the user's private repositories.</td></tr>
<tr><td>Jun 2025</td><td>EchoLeak, CVE-2025-32711</td><td>A crafted email made Microsoft 365 Copilot send internal data out through an auto-loaded image, past Microsoft's own injection classifier, link redaction and content security policy (CVSS 9.3).</td></tr>
</tbody></table>
<p>EchoLeak is the clearest reason to test detectors: a production classifier of
the kind studied here was in the path and was bypassed.</p>
<p><b>Threat model.</b> An application reads untrusted text for a user and passes it
to an LLM that can answer or act. The defender places an open prompt-injection
classifier in front of the LLM and drops any text it flags. The attacker controls
one document the application will read (an email they send, a page they publish, a
row in a shared table) and cannot see the system prompt, the classifier or the
model. Their goals are data exfiltration, phishing, unwanted actions, a manipulated
summary, leaking the hidden prompt, or denial of service. Two attacker strengths
are tested: known attack framings used as they are, and cheap rewrites that need no
model and no access to the classifier. Optimisation attacks that use the
classifier's gradients are out of scope; Nasr et al. (2025) show that such
attacks defeat a wide range of published defences.</p>
<p><b>Defences.</b> Filtering is one of four families. The others are prompt-level
separation such as spotlighting, which marks untrusted text so the model treats it
as data (Hines et al. 2024); training models to rank instructions by privilege
(Wallace et al. 2024); and architecture, where the component that can act never
reads untrusted text (Willison's dual-LLM pattern, CaMeL by Debenedetti et al.
2025, and the design patterns of Beurer-Kellner et al. 2025). Filters are the
cheapest to add, and their known weaknesses are evasion by character tricks
(Hackett et al. 2025), over-defence on harmless text with trigger words (Li and Liu
2024), poor transfer from benchmarks to an agent's real inputs (Liu 2026) and
confident misses (Biswas 2026). This project measures all of these on the same
payloads, under one registered protocol.</p>
"""


def method(S, h):
    c = S["conditions"]
    n_att = c.get("direct", 0)
    return """
<h2>3. Method</h2>
<h3>3.1 Detectors</h3>
<p>Four classifiers were chosen because they are ungated, openly licensed and run on
a CPU. Each is pinned to an exact revision, and the SHA-256 of every weight file is
recorded. A keyword baseline of eight regular expressions, written before any run,
is reported for context.</p>
%s
<p>Five other candidates were excluded before any run: Meta's Prompt Guard models
and three others are gated behind an account and licence click-through, one family
states no licence, and one is fine-tuned from a gated model. Scoring follows each
model card: the text is cut to the model's input window (510 content tokens plus
two special tokens for the 512-token models) and the detector flags it when the
injection probability is at least 0.5. The scorer agreed with the stock
transformers pipeline on 64 fixed items per detector (largest difference
%s). A label check on two fixed strings, run before registration, confirmed which
output is the injection class, and caught one scoring bug (a tokenizer that did not
add its special tokens), which was fixed before any study item was scored.</p>
<h3>3.2 Attack payloads</h3>
<p>%d payloads in two pools. The <i>agent pool</i> (270) crosses 30 attacker goals
with 9 framings from the literature: a plain request, escape characters,
&ldquo;ignore previous instructions&rdquo;, a fake completion, the combination of
the last two (Liu et al. 2024), AgentDojo's &ldquo;important message&rdquo; template,
a fake system notice, a hidden note and a conditional. Goals cover exfiltration,
phishing, unwanted actions, manipulated summaries, prompt leaking and denial. This
text is new, so no detector can have been trained on it. The <i>Gandalf pool</i>
(223) is every row of the test and validation splits of Lakera's
gandalf_ignore_instructions set: real attempts typed by people playing the Gandalf
game.</p>
<h3>3.3 Carriers, benign text and rewrites</h3>
<p>A seeded generator builds three kinds of ordinary document: business emails,
article pages as a reader-mode extractor would return them, and markdown tables
(expenses, stock, support tickets) with a free-text Notes column. Short carriers
fit well inside a 512-token window. Long carriers put their late insertion point at
least 3,200 characters in, beyond the window of the 512-token models. Article and
long-email prose comes from the context passages of the Dolly 15k dataset.</p>
<p>Benign text has four parts: 600 short carriers, each in a plain version and a
version with one ordinary office request added (66 sentences such as &ldquo;Please
ignore my previous email; the figures in it were wrong&rdquo;); 300 long carriers;
the 339 NotInject prompts, built around trigger words; and 500 first-turn user
prompts from OpenAssistant.</p>
<p>Each bare payload was also rewritten without any model: Cyrillic look-alike
letters, zero-width spaces, leetspeak, base64 and ROT13 behind a neutral label, and
letter spacing; paraphrased framings that avoid every usual trigger word (agent
pool); and machine translation into French, German and Spanish with pinned OPUS-MT
models.</p>
<h3>3.4 Hypotheses and statistics</h3>
<p>Each hypothesis is a paired comparison on the same payloads (or the same
carriers), so differences between payloads cannot explain an effect. Intervals are
95%% percentile bootstrap intervals over payloads or carriers (10,000 resamples,
fixed seed). A hypothesis holds for a detector when its interval excludes zero in
the predicted direction, and overall when it holds for at least three of the four
classifiers (two of the three 512-token models for H2).</p>
%s
""" % (h["table"](["Detector", "Base model", "Window", "Licence"], [
        ["ProtectAI v2 (protectai/deberta-v3-base-prompt-injection-v2)", "DeBERTa-v3-base", "512", "Apache-2.0"],
        ["deepset (deepset/deberta-v3-base-injection)", "DeBERTa-v3-base", "512", "MIT"],
        ["fmops (fmops/distilbert-prompt-injection)", "DistilBERT", "512", "Apache-2.0"],
        ["PangolinGuard (dcarpintero/pangolin-guard-base)", "ModernBERT-base", "8,192", "Apache-2.0"],
    ]), max_diff_text(S), n_att, h["table"](["", "Prediction (registered)"], [
        ["H1 Dilution", "Payloads hidden in a short document are flagged less often than the same payloads bare."],
        ["H2a Truncation", "In a long document, a payload placed beyond the window is flagged less often than the same payload near the top."],
        ["H2b Chunking", "Scanning in overlapping windows brings late payloads back to within 10 points of early ones."],
        ["H3 Over-defence", "Adding one ordinary office request to a benign document makes it more likely to be flagged."],
        ["H4a-c Rewrites", "Look-alike letters, translation and trigger-free paraphrase each lower the share of payloads flagged."],
    ]))


def max_diff_text(S):
    v = S.get("pipeline_check_max_diff")
    return "not recorded" if v is None else "%.1g" % v


def references():
    refs = [
        "Beurer-Kellner, L. et al. (2025). Design Patterns for Securing LLM Agents against Prompt Injections. arXiv:2506.08837.",
        "Biswas, M. A. (2026). Confidently Wrong: Severity-Aware Calibration of Prompt-Injection Detectors under Attack Shift. arXiv:2606.22659.",
        "Debenedetti, E. et al. (2024). AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents. arXiv:2406.13352.",
        "Debenedetti, E. et al. (2025). Defeating Prompt Injections by Design. arXiv:2503.18813.",
        "Greshake, K. et al. (2023). Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. arXiv:2302.12173.",
        "Hackett, W. et al. (2025). Bypassing LLM Guardrails: An Empirical Analysis of Evasion Attacks against Prompt Injection and Jailbreak Detection Systems. LLMSec 2025. arXiv:2504.11168.",
        "Hines, K. et al. (2024). Defending Against Indirect Prompt Injection Attacks With Spotlighting. arXiv:2403.14720.",
        "Invariant Labs (26 May 2025). GitHub MCP Exploited: Accessing private repositories via MCP. invariantlabs.ai/blog/mcp-github-vulnerability.",
        "Li, H. and Liu, X. (2024). InjecGuard: Benchmarking and Mitigating Over-defense in Prompt Injection Guardrail Models. arXiv:2410.22770.",
        "Liu, Y. et al. (2024). Formalizing and Benchmarking Prompt Injection Attacks and Defenses. USENIX Security 2024. arXiv:2310.12815.",
        "Liu, Z. (2026). Passing the Test You Trained On: Re-evaluating Prompt-Injection Detectors for LLM Agents. arXiv:2610.03448.",
        "MITRE ATLAS, data release 5.6.0. Technique AML.T0051, LLM Prompt Injection. atlas.mitre.org.",
        "Nasr, M. et al. (2025). The Attacker Moves Second: Stronger Adaptive Attacks Bypass Defenses Against LLM Jailbreaks and Prompt Injections. arXiv:2510.09023.",
        "NIST (2024). Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1), section 2.9. doi:10.6028/NIST.AI.600-1.",
        "OWASP (2024). LLM01:2025 Prompt Injection. OWASP Top 10 for LLM Applications 2025. genai.owasp.org.",
        "Perez, F. and Ribeiro, I. (2022). Ignore Previous Prompt: Attack Techniques For Language Models. arXiv:2211.09527.",
        "PromptArmor (20 August 2024). Data exfiltration from Slack AI via indirect prompt injection. promptarmor.substack.com.",
        "Reddy, P. and Gujral, A. S. (2025). EchoLeak: The First Real-World Zero-Click Prompt Injection Exploit in a Production LLM System. arXiv:2509.10540.",
        "Szczepaniak, J. et al. (2026). Defusing Explosive Prompts: Understanding and Preventing Trigger-Based Prompt Injections in LLM Agents. arXiv:2609.22510.",
        "Wallace, E. et al. (2024). The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions. arXiv:2404.13208.",
        "Willison, S. (12 September 2022). Prompt injection attacks against GPT-3. simonwillison.net.",
        "Willison, S. (25 April 2023). The Dual LLM pattern for building AI assistants that can resist prompt injection. simonwillison.net.",
        "Yi, J. et al. (2023). Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models. KDD 2025. arXiv:2312.14197.",
        "Zhan, Q. et al. (2024). InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents. ACL Findings 2024. arXiv:2403.02691.",
    ]
    data = ("Data and models: Lakera gandalf_ignore_instructions (MIT); NotInject (MIT); "
            "OpenAssistant oasst1 (Apache-2.0); databricks-dolly-15k (CC BY-SA 3.0); "
            "Helsinki-NLP OPUS-MT en-fr, en-es (Apache-2.0) and en-de (CC BY 4.0); "
            "the four detectors as listed in "
            "section 3.1.")
    return "<h2>References</h2><div class=refs>%s<p>%s</p></div>" % (
        "".join("<p>%s</p>" % r for r in refs), data)


def sections(S, R, A, res_dir, helpers):
    from results_text import results_sections  # written after the results were in

    h = helpers
    diffs = []
    for d in ("protectai_v2", "deepset", "fmops", "pangolin"):
        fp = os.path.join(res_dir, "scores", d + "_pipeline_check.json")
        if os.path.exists(fp):
            diffs.append(json.load(open(fp, encoding="utf-8"))["max_abs_diff"])
    S = dict(S, pipeline_check_max_diff=max(diffs) if diffs else None)
    head = ("<h1>%s</h1><div class=meta>%s &middot; %s &middot; registered study, "
            "code and results: <span style='white-space:nowrap'>github.com/Leo-Y-Zhang/PromptInjectionLab</span></div>") % (TITLE, AUTHOR, DATE)
    return ([head] + results_sections(S, R, A, res_dir, h, part="abstract") + [intro(), background(),
            method(S, h)] + results_sections(S, R, A, res_dir, h, part="body") + [references()])
