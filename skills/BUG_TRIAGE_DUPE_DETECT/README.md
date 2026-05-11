# BUG_TRIAGE_DUPE_DETECT

**Version:** 1.0.0  
**Category:** engineering  
**Store:** https://skills.krisadamstv.com/BUG_TRIAGE_DUPE_DETECT

Identifies duplicate and near-duplicate Jira bug tickets using embedding-based semantic similarity scoring across four weighted fields.

## What it does

- Exact duplicates (same text, two entries)
- Same failure, different wording (two testers describe the same crash differently)
- Same root cause, different entry point (different repro steps, same exception)

## Scoring

| Field | Weight | Why |
|-------|--------|-----|
| Error message / stack trace | 40% | Same exception class ≈ same bug |
| Title / summary | 30% | Reliable but wording varies |
| Steps to reproduce | 20% | Often noisy |
| Component / label | 10% | Binary bonus when components match |

## Files

| File | Purpose |
|------|---------|
| `dupe_detect.py` | Main script — embeds tickets, computes similarity, outputs candidate pairs |
| `requirements.txt` | Pinned Python dependencies |
| `prompt.md` | Copilot prompt file with full workflow |

## Credentials required

- `GITHUB_TOKEN` — GitHub Models API (text-embedding-3-small). Preferred.
- `OPENAI_API_KEY` — OpenAI fallback if no GitHub token.

## Usage

```bash
# Dry run — no API calls, just shows what would happen
python3 dupe_detect.py --dry-run --cache tickets.json

# Full run
python3 dupe_detect.py --cache tickets.json --output dupes.json --threshold 0.78
```
