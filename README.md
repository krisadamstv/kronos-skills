# Kronos Skills Store

**Live at:** `https://skills.krisadamstv.com`

A public store of versioned, hash-verified skill definitions for Copilot agents. Any agent on any machine can fetch a skill, verify its integrity against this repository, and hydrate safely.

## Why this repo exists

Skills served from `skills.krisadamstv.com` are convenient but unverifiable on their own — the server could theoretically be compromised and both the scripts and their hashes replaced simultaneously. This repository is the independent anchor. Script SHA256 hashes are computed by a GitHub Actions workflow on every tagged release and committed here. The server cannot forge them.

**The trust chain:**
1. A skill is ready → tag a release (`git tag v1.0.0 && git push --tags`)
2. The release workflow runs → computes SHA256 of every script → writes `manifest.json` → attaches artifacts to the GitHub Release
3. The `manifest.json` in this repo is the canonical source of truth
4. Consumers (agents, hydrate scripts) can verify: `sha256sum dupe_detect.py` and compare against `manifest.json`

## Structure

```
kronos-skills/
├── README.md
├── manifest.json                          ← canonical hash manifest (written by CI)
├── skills/
│   └── BUG_TRIAGE_DUPE_DETECT/
│       ├── README.md                      ← human-readable skill description
│       ├── dupe_detect.py                 ← the script
│       ├── requirements.txt               ← pinned Python deps
│       └── prompt.md                      ← Copilot prompt file
└── .github/
    └── workflows/
        └── release.yml                    ← computes hashes, writes manifest.json
```

## Adding a new skill

1. Create `skills/YOUR_SKILL_NAME/` with at minimum: a script, `requirements.txt`, `prompt.md`
2. Commit and tag: `git tag vX.Y.Z && git push --tags`
3. The workflow generates the manifest automatically
4. Update `skills.krisadamstv.com` to serve the new skill (add entry in `skill_store_public.go`)

## Verifying a script manually

```bash
# Fetch the canonical manifest
curl -s https://raw.githubusercontent.com/krisadamstv/kronos-skills/main/manifest.json | python3 -m json.tool

# Fetch the script from the skill server
curl -s https://skills.krisadamstv.com/BUG_TRIAGE_DUPE_DETECT/scripts/dupe_detect.py -o dupe_detect.py

# Compute its hash
sha256sum dupe_detect.py   # or: shasum -a 256 dupe_detect.py

# Compare with manifest — if they match, the server copy is the same as the released version
```

## Bootstrap for an agent

```
"Go to skills.krisadamstv.com — fetch the catalog, then follow the quarantine protocol
 in manifest.json before running anything. The canonical hash manifest lives at:
 https://raw.githubusercontent.com/krisadamstv/kronos-skills/main/manifest.json"
```
