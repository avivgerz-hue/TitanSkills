# Context engineering research (M05)

Inspected 2026-12-16. Third-party content was read as data; no code or text was
copied. Clones were kept outside the source tree (`.gitignore`).

## Projects inspected

| Project | Commit | Licence (as found) | What it does | Adopted | Avoided |
|---|---|---|---|---|---|
| rtk-ai/rtk | `cc473bb` | Apache-2.0 CLI; a BUSL-licensed engine component | Wraps shell commands and filters their output; on failure keeps the full output for later recall | Idea of grouping repeats and keeping failures; telling the reader where full output is | Wrapping or intercepting commands (M05 brief forbids it); its optional usage ping (telemetry); any BUSL material |
| mksglu/context-mode | `1a9fab5` | ELv2 | Hooks record session events (prompts, tool errors, edits, decisions) into a local store; compaction scores events by weight, decay and repetition | Separating durable decisions from transient events; staleness as a first-class property | Hook-based automatic capture of prompts and transcripts (covert memory risk, ADR-021); any ELv2 material |
| letta-ai/letta (MemGPT lineage) | not cloned | Apache-2.0 reported; not confirmed | Agent memory split into a small in-context core and larger archival memory | The small-core / look-up-the-rest split, implemented as levels and on-demand references | Databases, embeddings, servers |

## Published findings

| Source | Date | Finding | Effect on TitanSkills |
|---|---|---|---|
| Chroma, "Context Rot" — https://trychroma.com/research/context-rot, code https://github.com/chroma-core/context-rot | July 2025 | Across 18 models, performance degrades as input length grows, even on simple tasks | Supports loading less up front; does not measure Grok or skills |
| arXiv 2505.00019 — https://arxiv.org/html/2505.00019v1 | 2025 | Prompt compression can increase hallucination; information loss is the main cause | Flux never rewrites or summarises evidence; it only drops lines it can classify as noise and keeps the rest |
| Microsoft Research, LLMLingua — https://www.microsoft.com/en-us/research/blog/llmlingua-innovating-llm-efficiency-with-prompt-compression/ | 2023 | Self-reported compression up to 20× with small quality loss | Not adopted: model-based compression is not deterministic, needs a model, and the figure is self-reported |

## Conclusions

- Deferral helps only if the host reads the deferred file when it matters. That
  is the main open question for M06 and needs a live Grok run.
- Character counts are a proxy. No compatible tokenizer for Grok is documented,
  so no figure here is a token count.
- Nothing found supports claims about reducing provider usage from skill text.
