# Judge verdict cache

`groundedness-v1.jsonl` holds one verdict per (rubric version, question, context, answer).

| Field | Meaning |
|---|---|
| `key` | First 16 hex chars of the SHA-256 of the rubric version and the exact inputs |
| `case_id` | `<golden id>:answer` or `<golden id>:degraded` |
| `score` / `reasoning` / `unsupported_claims` | The verdict |
| `model` | Model that produced the verdict |
| `source` | `api` for a live Anthropic call, `seed` for a verdict written by hand |

**Provenance of the current file.** The repository was built without Anthropic credentials,
so the initial 21 verdicts are `seed` records (`model: seed-manual`): written by applying
the rubric of `src/agent_evals/judge_prompt.py` by hand, case by case. They let CI and the
docs build replay a complete run. Replace them with real verdicts:

```bash
export ANTHROPIC_API_KEY=...          # or: ant auth login
uv run agent-evals run --mode live    # re-judges every case, appends `api` records
uv run agent-evals run --degrade 6 --mode live   # same for the degraded answers
```

The last record for a key wins, so live verdicts supersede the seeds without deleting them.
