# Judge verdict cache

`groundedness-v1.jsonl` holds one verdict per (rubric version, question, context, answer).

| Field | Meaning |
|---|---|
| `key` | First 16 hex chars of the SHA-256 of the rubric version and the exact inputs |
| `case_id` | `<golden id>:answer` or `<golden id>:degraded` |
| `score` / `reasoning` / `unsupported_claims` | The verdict |
| `model` | Model that produced the verdict |
| `source` | `api` for a live Anthropic call, `seed` for a verdict written by hand |

**Provenance of the current file.** The repository was first built without Anthropic
credentials, so the first 21 records are `seed` verdicts (`model: seed-manual`), written by
applying the rubric of `src/agent_evals/judge_prompt.py` by hand. On 2026-09-14 they were
superseded by live `claude-opus-5-5` verdicts (`source: api`):

```bash
# ANTHROPIC_API_KEY=... in .env (git-ignored), or: ant auth login
uv run --env-file .env agent-evals run --mode live              # appends `api` records
uv run --env-file .env agent-evals run --degrade 6 --mode live  # same for the degraded answers
```

The last record for a key wins, so live verdicts supersede the seeds without deleting them. The
second command re-judges the unchanged answers too, which is why some keys have two `api` records.
Judge prose is normalised before storage (`judge.normalise_text`): the em dash is replaced by a
hyphen, because the repository bans that character.
