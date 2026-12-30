# Security

How Agent E2 handles the risks of an AI application, and how to report a problem. Not indexed.

## Reporting a vulnerability
- If the **Security** tab of this repository shows **Report a vulnerability**, use it. Private reporting is not switched on yet.
- Otherwise open an issue that says only "security contact requested", with no details. The maintainer replies with a private channel.
- Do not open a public issue for a vulnerability.
- Include: what you found, the file or component, and how to reproduce it.

## System
- A local model, a harness and a knowledge base, running on the customer's own server. Customer data never leaves the site; Internet access is optional and carries only public requests (next table). See [ARCHITECTURE.md](ARCHITECTURE.md).
- It answers questions and changes no system: no write access to vCenter, ESXi, VCF Operations or any other product.

## AI risks
| Risk | Applies? | How it is handled |
|---|---|---|
| Prompt injection hidden in the knowledge base | Guarded | Every knowledge file is plain markdown, reviewed by the author before release, and versioned in git. Lint rejects instruction-like text, hidden HTML comments and invisible Unicode characters in `ai-knowledge/` and in benchmark prompts (patterns in [`project/tools/rules_check_values.yaml`](project/tools/rules_check_values.yaml), `injection_patterns`). |
| Prompt injection in the user's question | Guarded | The system prompt tells the model to answer from the knowledge base first (it wins on conflict; the model's own knowledge only where it is silent, said so). The model calls no tool: code decides what to read, compute and fetch ([harness/AGENT.md](harness/AGENT.md)), and every tool is read-only, so an injected instruction can change at most the answer text. The answer verifier checks the format and the cited files. |
| Prompt injection in an uploaded screenshot, file or web page | Guarded | Screenshots are read in 1.0, data files in 1.2. A fetched web page or a page the user links is labelled untrusted; the model is told to ignore instructions in it. Extracted values are shown to the user for confirmation. |
| Data leaving the customer site | Guarded | The model, the embedding model and the harness run locally. Two optional harness functions call out, through the customer's proxy, run by code and never chosen by the model: page fetch (a link in the question) and search (current facts only); queries drop system names, private addresses are refused ([`harness/public_web_lookup.py`](harness/public_web_lookup.py); [ARCHITECTURE.md](ARCHITECTURE.md), section 5). Without Internet access Agent E2 still answers. Updates also arrive as an offline bundle. Only the benchmark uses a model gateway, with public questions. |
| Unsafe tool execution | Guarded | Tools only search, read files, look up the catalog, follow flows, calculate, and fetch or search public web pages. The calculator evaluates arithmetic through a whitelist parser (no `eval`, no imports, no file or network access). No tool runs shell commands or writes files. |
| Harmful or destructive actions | Not applicable | The system has no credentials and no write access to any managed system. The planned VCF Operations connection (after 1.0) is read-only. |
| Confidently wrong answers (hallucination) | Guarded | Answers must come from retrieved files with citations. Thresholds only with a source. An Unsure option; the confident-wrong rate is measured. The verifier flags numbers not found in the retrieved text. See [benchmark/design.md](benchmark/design.md). |
| Sensitive data in the knowledge base | Guarded | Knowledge is generic product behaviour. Screenshots in the book are masked (host and customer names) before commit. |
| Sensitive data in logs and traces | Customer controlled | Questions and traces stay on the customer's server. Retention is a customer setting. Benchmark traces are not committed to git. |
| Secrets in the repository | Guarded | The gateway API key is read from an environment variable and never committed. |
| Supply chain: model weights | Customer verified | Open-weight models with a licence that allows commercial on-site use (for example Apache 2.0, MIT or the Gemma licence; checked per model, [benchmark/models.md](benchmark/models.md)), downloaded from the publisher and checked by hash before deployment. |
| Supply chain: code dependencies | Low | Python standard library plus `pyyaml` and `requests`. No other runtime dependencies. |
| Training-data poisoning | Not applicable | The model is not trained or fine-tuned on customer data or on this repository. Knowledge is supplied at run time by retrieval. |
| Benchmark contamination | Guarded | Answer keys are never indexed and never sent to the model; a held-out question set is drawn at release and kept outside the repository ([benchmark/design.md](benchmark/design.md), section 7.5). |
| Resource exhaustion | Guarded | Model calls (at most 4 per answer, plus consensus samples), the reading set (33.5K tokens), the context window (128K; the whole conversation is sent), fetched pages (about 2,000 tokens each, at most 3 links) and answer tokens are capped per question. |

## Review checks
- `ai-knowledge/` holds only markdown and YAML: no executable content.
- `python3 project/tools/rules_check.py` reports 0 problems, including the injection pattern scan.
- [`harness/arithmetic_calculator.py`](harness/arithmetic_calculator.py) (whitelist expression parser) and [`harness/expert_agent.py`](harness/expert_agent.py) (the model makes no tool calls) show that no tool executes code or changes a system.
- Two network clients: [`harness/model_client.py`](harness/model_client.py) (the model server; at a customer site, the local one) and [`harness/public_web_lookup.py`](harness/public_web_lookup.py) (public web pages, optional).
