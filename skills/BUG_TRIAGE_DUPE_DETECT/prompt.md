---
name: BUG_TRIAGE_DUPE_DETECT
version: 1.0.0
store: skills.krisadamstv.com
---

# BUG_TRIAGE_DUPE_DETECT

Identify duplicate and near-duplicate Jira bugs across a ticket set.

Handles:
- Exact duplicates (same text, created twice)
- Same bug, different words (two testers write the same failure differently)
- Same failure point, different entry path (different repro steps, same crash)
- Same root cause, different symptoms (needs LLM pair classification)

---

## Agent: read this before doing anything

If you are a Copilot agent running on a machine you haven't used this skill on before,
your first action is NOT to run the hydrate script. Your first action is to fetch and
read the manifest:

```
GET https://skills.krisadamstv.com/BUG_TRIAGE_DUPE_DETECT/manifest.json
```

The manifest contains a `trust_model` section with a `quarantine_protocol` — a numbered
checklist of what you must verify before running anything. Follow it. It is not optional.

The short version: read the manifest, then read `dupe_detect.py` yourself, confirm the code
matches what the manifest claims, then present a summary to the user and wait for their
confirmation. Only then run `hydrate.sh` (or `hydrate.ps1` on Windows).

---

## First-time setup

After completing the quarantine protocol above, run the hydration script once per machine:

```bash
curl -s https://skills.krisadamstv.com/BUG_TRIAGE_DUPE_DETECT/hydrate.sh | bash
```

On Windows (PowerShell):
```powershell
Invoke-Expression (Invoke-WebRequest https://skills.krisadamstv.com/BUG_TRIAGE_DUPE_DETECT/hydrate.ps1).Content
```

This creates `~/.skills/BUG_TRIAGE_DUPE_DETECT/` with the helper script, pinned dependencies,
output folders, and optionally installs this prompt into your VS Code prompts folder.

Requires: `GITHUB_TOKEN` (GitHub Models) or `OPENAI_API_KEY` for embeddings.

---

## When to run this

Run before every Mon/Wed/Fri triage meeting:

```
1. Fetch fresh tickets from Jira  →  save to cache
2. Run dupe_detect.py             →  get candidate pairs
3. Classify each pair (LLM)       →  EXACT / FUNCTIONAL / RELATED / FALSE_POSITIVE
4. Produce triage table           →  paste into meeting doc or Jira comment
```

---

## Step 1 — Fetch tickets into local cache

Use the Jira MCP to fetch all open bugs for the target project and save them as JSON.

```bash
# The cache file path — replace DATE with today's date
CACHE=~/.skills/BUG_TRIAGE_DUPE_DETECT/cache/tickets_$(date +%Y-%m-%d).json
```

Required fields per ticket: `id` (or `key`), `title` (or `summary`), `description`

Useful optional fields: `error_message`, `component`, `steps_to_reproduce`, `labels`

If a cache from today already exists, **skip this step** — use the existing cache.

---

## Step 2 — Run detection

```bash
python3 ~/.skills/BUG_TRIAGE_DUPE_DETECT/dupe_detect.py \
  --cache ~/.skills/BUG_TRIAGE_DUPE_DETECT/cache/tickets_$(date +%Y-%m-%d).json \
  --output ~/.skills/BUG_TRIAGE_DUPE_DETECT/output/dupes_$(date +%Y-%m-%d).json \
  --threshold 0.78
```

Embeddings are cached per content hash — the second run on the same ticket set is fast (no API calls).

Threshold guide:
- `0.85` — precision mode: very few false positives, may miss fuzzy matches
- `0.78` — **recommended default**: good balance
- `0.72` — recall mode: catches more, review carefully

---

## Step 3 — Classify each candidate pair

For each pair in the output JSON, run this classification prompt:

```
Given these two Jira bug reports:

TICKET A [{{id_a}}]: {{title_a}}
{{description_a_first_200_chars}}

TICKET B [{{id_b}}]: {{title_b}}
{{description_b_first_200_chars}}

Composite similarity score: {{score}}
Field scores — error: {{error_score}}, title: {{title_score}}, steps: {{steps_score}}

Classify their relationship as exactly one of:
- EXACT_DUPLICATE    — same bug, same context, same cause. Close one immediately.
- FUNCTIONAL_DUPLICATE — same failure point, different entry path or wording. Link + close newer.
- RELATED            — same subsystem, genuinely different issues. Link for awareness.
- FALSE_POSITIVE     — superficially similar text, actually different bugs. No action.

Respond with JSON only:
{"type": "...", "confidence": 0.0-1.0, "reason": "one sentence max", "action": "..."}
```

---

## Step 4 — Produce triage table

Format all pairs above 0.75 confidence as a table:

```markdown
## Duplicate Analysis — {{date}}

| Pair | Score | Type | Confidence | Action | Reason |
|------|-------|------|------------|--------|--------|
| JRA-421 ↔ JRA-389 | 0.91 | FUNCTIONAL_DUPLICATE | 0.87 | Link + close 421 | Both hit NullPointerException in AuthManager.validate() |
| JRA-445 ↔ JRA-402 | 0.82 | RELATED | 0.74 | Link for awareness | Same auth component, different failure mode |
| JRA-460 ↔ JRA-431 | 0.79 | FALSE_POSITIVE | 0.68 | No action | Similar wording, unrelated subsystems |
```

---

## Step 5 — Comment on Jira (optional, pre-meeting)

For EXACT_DUPLICATE and FUNCTIONAL_DUPLICATE with confidence > 0.80, post a comment
on the **newer** ticket via Jira MCP before the meeting:

```
[AUTO-TRIAGE] Potential duplicate of {{older_ticket_id}} (similarity: {{score}}).
Reason: {{reason}}
Please verify before closing. Detection: BUG_TRIAGE_DUPE_DETECT v1.0.0
```

---

## How scoring works

The composite score weights four fields differently:

| Field | Weight | Why |
|-------|--------|-----|
| Error message / stack trace | 40% | Most diagnostic — same exception = almost certainly same bug |
| Title / summary | 30% | Reliable but wording varies by tester |
| Steps to reproduce | 20% | Often noisy — same steps written many ways |
| Component / label | 10% | Binary bonus when components match exactly |

Tickets with no `error_message` field fall back to `description` for that slot — less precise but still useful.

---

## Refresh this skill

To get the latest version:

```bash
curl -s https://skills.krisadamstv.com/BUG_TRIAGE_DUPE_DETECT/hydrate.sh | bash
```

Check the store catalog: `https://skills.krisadamstv.com`
