# Findings
SwarmOS memory.py scopes SQL reads to project/task and returns source_run. test_memory.py checks restart, isolation and an off switch. evaluation.py uses a known baseline. Adapt these patterns with profile/key lookup, opaque revision IDs and paired exact rendering. No writes to SwarmOS.
Mem0 dependency unavailable. See docs/backend.md for the feasibility evidence. Python 3.13.7 with SQLite 3.50.4 available. Ollama loopback is denied. Check existing local Transformers snapshots after deterministic acceptance.
The cached Qwen2.5-0.5B-Instruct snapshot was usable through Transformers without Ollama. After deterministic gates passed, the single model generation dropped bullet markers and added an unsupported deployment claim.
