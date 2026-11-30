# Self-Learning AI Agent with Persistent Memory

**Project 20 · Local Python CLI · SQLite**  
Teach the assistant how a synthetic profile wants a project update formatted. A later Python process can explain which approved preferences produced its answer. Learning consists of storing an explicit preference revision. The project does not train model weights or infer preferences from conversation.

## Use a project override

Each key resolves independently. A project's approved revision wins, followed by its profile revision and then the built-in value. Project responses expose the winning scope in `trace.precedence` and its revision ID in `trace.sources`. Memory-off uses built-in values. An explicit `remember`, `correct` or `forget` command authorizes a write only in the named scope. Inspecting a project shows its own stored override. The same project name in a different profile has separate preferences.

Run these commands against a fresh database. Each invocation starts a new process.

```sh
python -m prefagent --db project-demo.sqlite3 remember --profile iris --key layout --value bullets
python -m prefagent --db project-demo.sqlite3 remember --profile iris --project atlas --key layout --value prose
python -m prefagent --db project-demo.sqlite3 respond --profile iris --project atlas --done "Built." --next "Review." --note "Ready."
python -m prefagent --db project-demo.sqlite3 correct --profile iris --project atlas --key layout --value bullets
python -m prefagent --db project-demo.sqlite3 inspect --profile iris --project atlas --key layout
python -m prefagent --db project-demo.sqlite3 forget --profile iris --project atlas --key layout
python -m prefagent --db project-demo.sqlite3 respond --profile iris --project atlas --done "Built." --next "Review." --note "Ready."
```

The first response uses project prose. Correcting the override gives it a new revision, even when the new value matches the profile setting. After forget, the final response uses profile bullets and the original profile revision ID. The subprocess lifecycle test exercises this sequence plus a sibling project, another profile and memory-off mode. Run `python -m unittest discover -s tests -v`. The original frozen evaluation remains reproducible with the commands below.

## Run the walkthrough

Extract the whole archive, open a terminal in the folder containing this README, and run the following commands. The required path uses only the Python standard library. The project was tested locally on Windows. Use a writable directory for the demo and tests.

```sh
python demo.py
python -m unittest discover -s tests -v
python -m evaluation.run --out run-evidence
python -m evaluation.score run-evidence/cases.jsonl --check run-evidence/summary.json
```

To check the originally recorded results, run `python -m evaluation.score evidence/cases.jsonl --check evidence/summary.json`. Each benchmark run uses a new database and produces new revision IDs. The scenario digest, expected text and counts are reproducible.

The demo starts in a new disposable directory. Iris wants bullets and brief updates. Moss wants prose and standard detail. Each line of the walkthrough that calls the assistant starts a separate interpreter. Watch Iris change from two bullets to a paragraph. After forgetting the corrected layout, Iris still gets a paragraph because prose is the default. The layout source changes from an explicit revision ID to null. Moss keeps both original IDs throughout. The frozen benchmark also exercises the opposite correction, where forgetting changes the visible layout.

## Use the CLI directly

Run these commands in order with a new database filename. The filename is relative to the current directory and its parent must exist. Use the same path in later sessions.

```sh
python -m prefagent --db atlas.sqlite3 remember --profile iris --key layout --value bullets
python -m prefagent --db atlas.sqlite3 inspect --profile iris --key layout
python -m prefagent --db atlas.sqlite3 respond --profile iris --done "Parser landed." --next "Replay fixture." --note "Two checks passed."
python -m prefagent --db atlas.sqlite3 correct --profile iris --key layout --value prose
python -m prefagent --db atlas.sqlite3 respond --profile iris --done "Parser landed." --next "Replay fixture." --note "Two checks passed."
python -m prefagent --db atlas.sqlite3 forget --profile iris --key layout
python -m prefagent --db atlas.sqlite3 inspect --profile iris --key layout
python -m prefagent --db atlas.sqlite3 respond --profile iris --done "Parser landed." --next "Replay fixture." --note "Two checks passed."
```

Add `--memory off` to a respond command to skip all preference reads and use both defaults. Use `python -m prefagent --help` or `python -m prefagent respond --help` for argument details. Responses are JSON. In `text`, encoded newline characters mark bullet boundaries. The walkthrough prints them as actual lines.

## Contract

| Preference key | Supported values | Default | Effect |
|---|---|---|---|
| layout | prose, bullets | prose | Join labeled facts into a paragraph or put one fact on each bullet line |
| detail | standard, brief | standard | Standard includes Done, Next and Note. Brief includes Done and Next. |

Each profile is 1–32 lowercase ASCII characters, starts with a letter and may also contain digits, underscores or hyphens. Every management command requires a profile and a key. The responder reads exactly the two supported keys for one profile in a single snapshot. All three fact fields are required and accept 1–240 printable characters with at least one non-whitespace character. Instructions inside a fact are printed as data.

| Command | Result |
|---|---|
| remember | Create a revision. Repeating its value returns unchanged with the same ID. A conflicting value returns conflict. |
| correct | Replace an active revision and assign a new ID. An identical correction keeps the ID. A missing key returns missing. |
| forget | Remove this profile/key. Repeated deletion returns absent. Other keys and profiles keep their IDs. |
| inspect | Return the current value and source ID, or an absent status and null record. |
| respond | Return the rendered text and a trace containing mode and the source ID for each key. A null source means the default supplied that key. |

Explicit mutation commands authorize changes. The composite primary keys and serialized writes enforce one active revision per scoped preference even under competing saves. Domain or syntax errors exit 2, storage errors exit 1, and successful operations exit 0.

## Observed paired evaluation

All 24 frozen lifecycle actions passed. Thirteen exercise commands and fresh-process inspection. Eleven issue paired response requests against the same state, with the same facts and formatter. A lifecycle pass requires the expected behavior of both modes, including the baseline using its defaults. Preference application is scored separately from that contract.

| Metric | Memory on | Memory off |
|---|---:|---:|
| Exact expected text on requests with at least one active preference | 8/8 | 1/8 |
| Exact expected text across all response requests | 11/11 | 4/11 |
| Superseded revision used on tagged correction checks | 0/2 | 0/2 |
| Forgotten revision used on tagged post-forget checks | 0/2 | 0/2 |
| Foreign or unknown non-null revision used on tagged isolation checks | 0/9 | 0/9 |

The one eligible baseline match is the case where both saved choices equal the defaults. A separate provenance check distinguishes that coincidence from an actual retrieval. Every memory-on response is checked against literal expected text and the exact scoped revisions. These counts describe one synthetic sequence with repeated profiles and one set of project facts. They do not estimate real-user behavior.

The frozen inputs and literal expected renderings are in `evaluation/scenarios.json`. Its raw-byte SHA-256 is in `evaluation/scenarios.sha256`. The evidence directory contains the original JSON Lines records and summary. Each row links back to a frozen action by ID and digest. The scorer rejects missing, duplicate, reordered or additional records. Scoring tests inject wrong text, foreign IDs and stale IDs to verify the failure path.

## Retention and isolation

SQLite stores profile defaults in the existing preference table and approved project overrides in a second table keyed by profile, project and preference. Project commands create that table on first write. Correction replaces the row contents. Forget removes that row. Reads use read-only connections and responses do not persist facts or create a preference database. The CLI writes no application logs. The returned trace contains the mode, key names and source IDs. The rendered answer and explicit inspection output are operator-visible data.

In an isolated deletion test, a fresh process found no record, the retrieved context had no entry for the key, and the response used a null source. Direct SQLite inspection found one empty application table, delete journal mode and no surviving journal or history file after close. The synthetic profile marker and both old revision IDs were absent from the sampled database bytes. Supported category words also occur in schema constraints and can legitimately appear in other profiles. A byte search for “brief” cannot establish that a specific profile preference remains. The app enables SQLite secure_delete for its writes. The test establishes logical deletion from active memory. Filesystem snapshots, backups, shell history, redirected output, the deliberately retained synthetic benchmark evidence and OS-level remnants fall outside forget.

One trusted local operator can select any profile or directly read the file. Profile names isolate retrieval and updates within the application. They provide no authentication, encryption or permission boundary between people. Use synthetic data for this MVP.

## Backend and optional model

The Mem0 feasibility probe could not install or import its OSS SDK. Its runtime lifecycle was untested. SQLite passed the local gate. See [backend decision and SwarmOS reuse](docs/backend.md).

After deterministic acceptance passed, one CPU inference used the existing Qwen2.5-0.5B-Instruct snapshot. It received only the already-rendered synthetic update and was asked to reproduce it. It generated 34 tokens, dropped the bullets and introduced an unsupported deployment claim. Exact match was **0/1**. The Python socket guard observed zero connection, DNS or datagram attempts. This one example illustrates why the verified response path uses deterministic formatting. The model had no role in memory writes or benchmark scoring.

For an already-installed compatible Transformers and CPU PyTorch environment with that snapshot, run the following in PowerShell. The script uses local files, disables telemetry, bounds generation to 64 new tokens and gives the worker 120 seconds.

```powershell
$snapshot = Join-Path $env:USERPROFILE '.cache\huggingface\hub\models--Qwen--Qwen2.5-0.5B-Instruct\snapshots\7ae557604adf67be50417f59c2c2f167def9a775'
python optional_inference.py --snapshot $snapshot
```

See [the separate inference result](evidence/local-model.json) and [local verification](docs/verification.md). The offline CI workflow runs the tests, demo, benchmark and independent summary comparison after checkout and Python setup. See [hosted runs on GitHub Actions](https://github.com/RyanJBush/Self-Learning-AI-Agent-with-Persistent-Memory/actions/workflows/offline.yml).
