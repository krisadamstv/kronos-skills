#!/usr/bin/env python3
"""
dupe_detect.py — Jira duplicate bug detector
Part of BUG_TRIAGE_DUPE_DETECT skill (skills.krisadamstv.com)

Usage:
    python3 dupe_detect.py --cache tickets.json [--output dupes.json] [--threshold 0.78]

Requires:
    pip install openai numpy
    GITHUB_TOKEN (GitHub Models) or OPENAI_API_KEY env var
"""

import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

# ─── Config ───────────────────────────────────────────────────────────────────

DEFAULT_THRESHOLD = 0.78
EMBEDDING_MODEL   = "text-embedding-3-small"

# Composite similarity weights
WEIGHTS = {
    "error_message": 0.40,  # most diagnostic — same exception ≈ same bug
    "title":         0.30,  # reliable but wording varies by tester
    "steps":         0.20,  # noisy — same steps written many ways
    "component":     0.10,  # binary bonus when components match exactly
}

# ─── Embedding client ─────────────────────────────────────────────────────────

def get_client():
    """OpenAI-compatible client. Prefers GitHub Models, falls back to OpenAI."""
    try:
        from openai import OpenAI
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            return OpenAI(base_url="https://models.inference.ai.azure.com", api_key=token)
        key = os.environ.get("OPENAI_API_KEY")
        if key:
            return OpenAI(api_key=key)
        print("ERROR: set GITHUB_TOKEN or OPENAI_API_KEY", file=sys.stderr)
        sys.exit(1)
    except ImportError:
        print("ERROR: pip install openai", file=sys.stderr)
        sys.exit(1)

def embed_batch(client, texts, cache_path):
    """Embed a list of texts. Results are cached by content hash."""
    cache = {}
    if cache_path.exists():
        with open(cache_path) as f:
            cache = json.load(f)

    results = []
    changed = False
    for text in texts:
        key = hashlib.sha256((text or " ").encode()).hexdigest()[:20]
        if key not in cache:
            print(f"  embed {key[:8]}...", end="", flush=True)
            resp = client.embeddings.create(model=EMBEDDING_MODEL, input=text or " ")
            cache[key] = resp.data[0].embedding
            changed = True
            print(" ok")
            time.sleep(0.05)
        results.append(cache[key])

    if changed:
        with open(cache_path, "w") as f:
            json.dump(cache, f)

    return results

# ─── Ticket parsing ───────────────────────────────────────────────────────────

def extract_error(ticket):
    """Pull the most diagnostic signal: exception class, stack trace lines."""
    text = ticket.get("error_message") or ticket.get("description") or ""
    lines = text.split("\\n")
    error_lines = [
        l.strip() for l in lines
        if any(kw in l for kw in [
            "Exception", "Error:", "FATAL", "Caused by", "at ", "AssertionError",
            "NullPointer", "TypeError", "ValueError", "stack trace"
        ])
    ]
    return " ".join(error_lines[:6]) if error_lines else text[:400]

def fields(ticket):
    """Extract the four weighted fields from a ticket dict."""
    return {
        "error_message": extract_error(ticket),
        "title":         ticket.get("title") or ticket.get("summary") or "",
        "steps":         (ticket.get("steps_to_reproduce") or ticket.get("description") or "")[:500],
        "component":     ticket.get("component") or (ticket.get("labels") or [""])[0],
    }

# ─── Similarity ───────────────────────────────────────────────────────────────

def cosine(a, b):
    dot   = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(y * y for y in b))
    return dot / (mag_a * mag_b) if mag_a and mag_b else 0.0

def find_pairs(tickets, embs_by_field, threshold):
    n = len(tickets)
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            score = 0.0
            field_scores = {}
            for field, weight in WEIGHTS.items():
                s = cosine(embs_by_field[field][i], embs_by_field[field][j])
                field_scores[field] = round(s, 3)
                score += weight * s

            # Component exact-match bonus
            ci = tickets[i].get("component", "")
            cj = tickets[j].get("component", "")
            if ci and cj and ci == cj:
                score = min(1.0, score + 0.05)

            if score >= threshold:
                id_a = tickets[i].get("id") or tickets[i].get("key") or f"ticket-{i}"
                id_b = tickets[j].get("id") or tickets[j].get("key") or f"ticket-{j}"
                pairs.append({
                    "ticket_a":    id_a,
                    "ticket_b":    id_b,
                    "score":       round(score, 4),
                    "field_scores": field_scores,
                    "title_a":     tickets[i].get("title") or tickets[i].get("summary", ""),
                    "title_b":     tickets[j].get("title") or tickets[j].get("summary", ""),
                    "component_a": tickets[i].get("component", ""),
                    "component_b": tickets[j].get("component", ""),
                    "description_a": (tickets[i].get("description") or "")[:200],
                    "description_b": (tickets[j].get("description") or "")[:200],
                })

    pairs.sort(key=lambda x: x["score"], reverse=True)
    return pairs

# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="Jira duplicate bug detector")
    ap.add_argument("--cache",       required=True,  help="Tickets JSON file")
    ap.add_argument("--output",      default=None,   help="Output JSON (default: stdout)")
    ap.add_argument("--threshold",   type=float, default=DEFAULT_THRESHOLD)
    ap.add_argument("--embed-cache", default=None,   help="Embedding cache path")
    ap.add_argument("--limit",       type=int,   default=0, help="Max tickets (0=all)")
    ap.add_argument("--dry-run",     action="store_true",
                    help="Load tickets and show what would be embedded/compared. No API calls, no output files.")
    args = ap.parse_args()

    cache_path = Path(args.cache)
    if not cache_path.exists():
        print(f"ERROR: {cache_path} not found", file=sys.stderr)
        sys.exit(1)

    with open(cache_path) as f:
        tickets = json.load(f)
    if args.limit > 0:
        tickets = tickets[:args.limit]
    print(f"Loaded {len(tickets)} tickets from {cache_path.name}")

    if args.dry_run:
        print("\n--- DRY RUN MODE --- No API calls will be made.")
        print(f"Would embed {len(tickets)} tickets across {len(WEIGHTS)} fields ({len(tickets) * len(WEIGHTS)} total embeddings).")
        print(f"Would evaluate {len(tickets) * (len(tickets)-1) // 2} ticket pairs at threshold {args.threshold}.")
        print("\nField weights:")
        for field, weight in WEIGHTS.items():
            sample = fields(tickets[0])[field][:80] if tickets else ""
            print(f"  {field:<20} {weight:.0%}   e.g. {repr(sample)}...")
        print("\nTicket preview (first 3):")
        for t in tickets[:3]:
            tid = t.get("id") or t.get("key", "?")
            title = t.get("title") or t.get("summary", "(no title)")
            print(f"  [{tid}] {title[:80]}")
        print("\nDry run complete. Run without --dry-run to generate embeddings and detect duplicates.")
        return

    embed_cache = Path(args.embed_cache) if args.embed_cache else cache_path.parent / ".embed_cache.json"
    client = get_client()

    # Embed each field separately — weighted composite scoring
    embs_by_field = {}
    for field in WEIGHTS:
        print(f"\\nEmbedding field: {field}")
        texts = [fields(t)[field] or " " for t in tickets]
        embs_by_field[field] = embed_batch(client, texts, embed_cache)

    print(f"\\nComputing {len(tickets)}×{len(tickets)} similarity matrix...")
    pairs = find_pairs(tickets, embs_by_field, args.threshold)

    result = {
        "run_date":       time.strftime("%Y-%m-%d %H:%M"),
        "skill":          "BUG_TRIAGE_DUPE_DETECT",
        "version":        "1.0.0",
        "ticket_count":   len(tickets),
        "threshold":      args.threshold,
        "pair_count":     len(pairs),
        "candidate_pairs": pairs,
    }

    print(f"\\nFound {len(pairs)} candidate pairs at threshold {args.threshold}")

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w") as f:
            json.dump(result, f, indent=2)
        print(f"Results written to {out}")
    else:
        print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
