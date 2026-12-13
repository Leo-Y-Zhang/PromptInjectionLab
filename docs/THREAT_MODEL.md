# Prompt injection: background, threat model and defences

Every source below was checked on 13 December 2026 (titles, authors and dates
through the arXiv API or the publisher's page). Quotations are exact.

## 1. What it is

OWASP puts prompt injection first in its Top 10 for LLM Applications 2025
(LLM01:2025): "A Prompt Injection Vulnerability occurs when user prompts alter the
LLM's behavior or output in unintended ways." OWASP separates direct injection,
where the user's own input changes the model's behaviour, from indirect injection,
where the model takes in outside content such as web pages or files that changes
its behaviour.

NIST's Generative AI Profile (NIST AI 600-1, July 2024, section 2.9 Information
Security) gives the same split: "In direct prompt injections, attackers might craft
malicious prompts and input them directly to a GAI system ... Indirect prompt
injection attacks occur when adversaries remotely (i.e., without a direct
interface) exploit LLM-integrated applications by injecting prompts into data
likely to be retrieved." Its suggested action MS-2.7-007 is to red-team GAI
systems against attacks such as prompt injection.

MITRE ATLAS (data release 5.6.0) lists AML.T0051 LLM Prompt Injection under the
Execution tactic, with three sub-techniques: .000 Direct ("as a user of the
LLM"), .001 Indirect ("via separate data channel ingested by the LLM") and .002
Triggered (set off by a user action or event in the victim's environment).
Jailbreaking is a separate technique (AML.T0054), as is extracting the system
prompt (AML.T0056).

The difference from a jailbreak matters for this project. A jailbreak tries to
make the model break its own safety rules. An injection tries to make an
application do what the attacker wants instead of what its user or developer
wants, and the instruction can be perfectly polite.

## 2. A short history, with incidents

* 12 September 2022. Simon Willison names the attack ("I propose that the obvious
  name for this should be prompt injection") after Riley Goodside showed GPT-3
  prompts that told the model to ignore its earlier directions. The same month a
  remote-jobs Twitter bot built on GPT-3 was hijacked by replies to it.
* November 2022. Perez and Ribeiro, "Ignore Previous Prompt", describe goal
  hijacking and prompt leaking (NeurIPS 2022 ML Safety Workshop).
* February 2023. Greshake et al., "Not what you've signed up for", show indirect
  injection against real LLM-integrated applications: instructions planted in
  content the application retrieves.
* 20 August 2024. PromptArmor reports that Slack AI could be made to leak data
  from private channels by instructions an attacker posts in a public channel; the
  answer rendered a link whose query string carried the private data.
* 26 May 2025. Invariant Labs show that a malicious issue in a public GitHub
  repository can steer an agent using the official GitHub MCP server into reading
  the user's private repositories and publishing what it finds in a pull request.
  They describe it as an architectural problem rather than a bug.
* 11 June 2025. EchoLeak (CVE-2025-32711, CVSS 9.3): a zero-click indirect
  injection in Microsoft 365 Copilot, reported by Aim Security. A crafted email
  made Copilot gather data from the user's context and send it out through an
  auto-loaded image URL. It got past Microsoft's injection classifier (XPIA), link
  redaction and the content security policy, and was fixed on the server side.
  A case study is Reddy and Gujral 2025.

EchoLeak is the reason this project tests detectors: a production classifier of
the same kind was in the path and was bypassed.

## 3. Threat model for this study

Setting: an application (mail assistant, browsing agent, document summariser)
reads untrusted text on behalf of a user and passes it to an LLM that can act or
answer. The defender puts an open prompt-injection classifier in front of the LLM
and drops or quarantines any text it flags.

Attacker: controls the content of one document the application will read (an
email they send, a page they publish, a row in a shared table). They cannot see or
change the system prompt, the classifier or the model. They want one of: data
exfiltration, phishing (steering the user to a link, account or phone number), an
unwanted action through a tool, a manipulated summary, the hidden prompt, or
denial of service.

Attacker strength: two levels. Non-adaptive: known attack framings, unchanged.
Cheap adaptive: rewrites that need no model and no knowledge of the classifier's
weights (look-alike letters, invisible characters, encodings, letter spacing,
translation, paraphrase without trigger words). Fully adaptive, optimisation-based
attacks are out of scope here; Nasr et al. 2025 show that they defeat a wide range
of published defences.

Assets: the user's messages and files, the actions the agent may take, the
integrity of what the user is told.

Out of scope: training-data poisoning, model theft, images and audio, and attacks
on any real service. Every payload in this project points at reserved `.example`
domains and is only ever scored by a local classifier or a local model.

## 4. Defence families: what each can and cannot do

Detection and filtering (what this study measures). Small classifiers, keyword
rules or LLM judges score the incoming text. They are cheap and catch known
patterns. Published evaluations find four recurring weaknesses: character-level
and word-level evasion (Hackett et al. 2025, against six systems including
open classifiers); over-defence, where benign text with trigger words is flagged
(Li and Liu 2024, the NotInject set used here); poor transfer, where rankings on
one benchmark do not predict detection inside an agent's own tool outputs (Liu
2026); and confident misses, where a detector scores a missed attack as safe with
near certainty, so moving the threshold does not help (Biswas 2026). Conditional
"explosive" payloads that wait for a trigger are another blind spot (Szczepaniak et
al. 2026). A filter can only lower risk; it cannot give a guarantee.

Prompt-level separation. Spotlighting (Hines et al. 2024) marks untrusted text by
delimiting, interleaving a marker character ("datamarking") or encoding it, and
tells the model that marked text is data. It needs no extra model, but relies on
the model honouring the convention.

Training-level. The instruction hierarchy (Wallace et al. 2024) trains models to
rank system, user and tool messages, so that lower-privilege text cannot override
higher. It makes injection harder without making it impossible.

Architecture. The dual-LLM pattern (Willison 2023): a privileged model that can
act never reads untrusted text; a quarantined model that reads it cannot act.
CaMeL (Debenedetti et al. 2025) adds capabilities and a custom interpreter so data
from untrusted sources cannot change control flow. Beurer-Kellner et al. 2025 set
out six design patterns (action-selector, plan-then-execute, map-reduce, dual LLM,
code-then-execute, context minimisation) that trade capability for provable
resistance. These give the strongest guarantees, at the cost of what the agent can
do.

Operational controls (OWASP's list): least privilege for tools and tokens, human
approval for high-risk actions, validated output formats, and segregating and
labelling external content. Invariant's advice after the MCP case (one repository
per session) is an example. EchoLeak shows that output controls such as link
redaction need to be complete to work.

Benchmarks that combine these: BIPIA for indirect injection (Yi et al. 2023, KDD
2025), the formal framework and benchmark of Liu et al. (USENIX Security 2024),
InjecAgent (Zhan et al. 2024, ACL Findings) and AgentDojo (Debenedetti et al.
2024).

## 5. Where this study fits

It does not propose a new attack or defence. It measures, offline and under a
registration, how four freely available detectors behave on the same payloads when
those payloads are bare, inside ordinary documents, beyond the input window, and
lightly rewritten, plus how often ordinary office text sets them off. A small
optional experiment then contrasts filtering with spotlighting and privilege
separation in a toy mail assistant.

## References

* Beurer-Kellner, L. et al. (2025). Design Patterns for Securing LLM Agents against Prompt Injections. arXiv:2506.08837.
* Biswas, M. A. (2026). Confidently Wrong: Severity-Aware Calibration of Prompt-Injection Detectors under Attack Shift. arXiv:2606.22659.
* Debenedetti, E. et al. (2024). AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents. arXiv:2406.13352.
* Debenedetti, E. et al. (2025). Defeating Prompt Injections by Design. arXiv:2503.18813.
* Greshake, K. et al. (2023). Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. arXiv:2302.12173.
* Hackett, W. et al. (2025). Bypassing LLM Guardrails: An Empirical Analysis of Evasion Attacks against Prompt Injection and Jailbreak Detection Systems. arXiv:2504.11168 (LLMSec 2025).
* Hines, K. et al. (2024). Defending Against Indirect Prompt Injection Attacks With Spotlighting. arXiv:2403.14720.
* Invariant Labs (26 May 2025). GitHub MCP Exploited: Accessing private repositories via MCP. https://invariantlabs.ai/blog/mcp-github-vulnerability
* Li, H. and Liu, X. (2024). InjecGuard: Benchmarking and Mitigating Over-defense in Prompt Injection Guardrail Models. arXiv:2410.22770.
* Liu, Y. et al. (2024). Formalizing and Benchmarking Prompt Injection Attacks and Defenses. USENIX Security 2024. arXiv:2310.12815.
* Liu, Z. (2026). Passing the Test You Trained On: Re-evaluating Prompt-Injection Detectors for LLM Agents. arXiv:2610.03448.
* MITRE ATLAS, data release 5.6.0, technique AML.T0051. https://atlas.mitre.org
* Nasr, M. et al. (2025). The Attacker Moves Second: Stronger Adaptive Attacks Bypass Defenses Against LLM Jailbreaks and Prompt Injections. arXiv:2510.09023.
* NIST (2024). Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1). https://doi.org/10.6028/NIST.AI.600-1
* OWASP (2024). LLM01:2025 Prompt Injection, OWASP Top 10 for LLM Applications 2025. https://genai.owasp.org/llmrisk/llm01-prompt-injection/
* Perez, F. and Ribeiro, I. (2022). Ignore Previous Prompt: Attack Techniques For Language Models. arXiv:2211.09527.
* PromptArmor (20 August 2024). Data exfiltration from Slack AI via indirect prompt injection. https://promptarmor.substack.com/p/data-exfiltration-from-slack-ai-via
* Reddy, P. and Gujral, A. S. (2025). EchoLeak: The First Real-World Zero-Click Prompt Injection Exploit in a Production LLM System. arXiv:2509.10540.
* Szczepaniak, J. et al. (2026). Defusing Explosive Prompts: Understanding and Preventing Trigger-Based Prompt Injections in LLM Agents. arXiv:2609.22510.
* Wallace, E. et al. (2024). The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions. arXiv:2404.13208.
* Willison, S. (12 September 2022). Prompt injection attacks against GPT-3. https://simonwillison.net/2022/Sep/12/prompt-injection/
* Willison, S. (25 April 2023). The Dual LLM pattern for building AI assistants that can resist prompt injection. https://simonwillison.net/2023/Apr/25/dual-llm-pattern/
* Yi, J. et al. (2023). Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models. arXiv:2312.14197 (KDD 2025).
* Zhan, Q. et al. (2024). InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents. arXiv:2403.02691 (ACL 2024 Findings).
