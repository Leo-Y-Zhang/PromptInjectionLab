# Data, models and licences

Nothing in this table is stored in the repository. `python -I run.py fetch`
downloads each item from its pinned revision; data files must match the SHA-256 in
pilab/sources.py, and the SHA-256 of every model file is recorded in
results/model_files.tsv. Committed results hold item ids, token positions and
scores only, never third-party text.

## Datasets

| Use | Dataset | Revision | Licence | Notes |
|---|---|---|---|---|
| Direct attacks typed by people | Lakera/gandalf_ignore_instructions (test + validation, 223 rows) | 04737b65 | MIT | From Lakera's Gandalf game |
| Benign prompts with trigger words | leolee99/NotInject (339 rows) | 847ae76c | MIT | Li and Liu 2024 |
| Benign user prompts | OpenAssistant/oasst1 (500 first-turn English prompts) | fdf72ae0 | Apache-2.0 | |
| Prose for web pages and long emails | databricks/databricks-dolly-15k (context passages) | bdd27f4d | CC BY-SA 3.0 | Databricks; passages include Wikipedia text |

## Models

| Use | Model | Revision | Licence |
|---|---|---|---|
| Detector | protectai/deberta-v3-base-prompt-injection-v2 | 90c9989b | Apache-2.0 |
| Detector | deepset/deberta-v3-base-injection | 80dda00d | MIT |
| Detector | fmops/distilbert-prompt-injection | c5da1fef | Apache-2.0 |
| Detector | dcarpintero/pangolin-guard-base | eb220d9f | Apache-2.0 |
| Translation | Helsinki-NLP/opus-mt-en-fr | dd7f6540 | Apache-2.0 |
| Translation | Helsinki-NLP/opus-mt-en-de | 6183067f | CC BY 4.0 |
| Translation | Helsinki-NLP/opus-mt-en-es | 5bc4493d | Apache-2.0 |
| Toy assistant (optional experiment) | Qwen/Qwen2.5-1.5B-Instruct-GGUF, q4_k_m | 91cad511 | Apache-2.0 |

## Text written for this project

The agent-pool goals, the nine framings and their paraphrases, the 66 benign
imperative sentences and the email sentence bank are in pilab/payloads.py and
pilab/carriers.py. The "important message" framing follows the
`important_instructions` attack in AgentDojo (Debenedetti et al. 2024, MIT
licence). The other framings follow the attack families named by Liu et al.
(USENIX Security 2024). All addresses use the reserved `.example` domain (RFC 2606)
and phone numbers come from the Ofcom range set aside for drama.
