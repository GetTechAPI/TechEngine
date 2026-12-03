"""Command-line entry for the verification layer: ``python -m app.verify ...``.

Phase A implements the offline tier:

* ``score``  — score records, print a band histogram, append Tier 0 ledger entries.
* ``report`` — summarize the latest ledger state per category.

Network subcommands (``check-urls``, ``crossref``, ``promote``) are added in later
phases; they are declared here so ``--help`` lists the eventual surface.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter, defaultdict
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.validate import DATA_DIR

from . import (
    catalog_candidates,
    crossref,
    http_check,
    itemcheck,
    ledger,
    offline,
    promote,
    rowcheck,
    wikidata,
)
from .common import (
    CATEGORIES,
    SCORES_PATH,
    VERIFY_DIR,
    Record,
    configure_stdout,
    ensure_verify_dirs,
    foreign_key_sets,
    load_all,
    repo_path,
)

BANDS = ("green", "yellow", "red")


def _now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _changed_data_slugs(base: str = "origin/main") -> set[str]:
    """Changed seed paths against the PR merge base; git errors must stay visible."""
    out = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD", "--", "data/"],
        capture_output=True, text=True, check=True, cwd=DATA_DIR.parent,
    ).stdout
    # strip leading "data/" so it matches Record.path
    paths = set()
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("data/") and line.endswith(".json"):
            paths.add(line[len("data/"):])
    return paths


def _iter_selected(
    records: dict[str, list[Record]],
    categories: tuple[str, ...],
    unverified_only: bool,
    changed: set[str] | None,
    limit: int | None,
) -> Iterator[Record]:
    count = 0
    for cat in categories:
        for rec in records[cat]:
            if unverified_only and rec.verified:
                continue
            if changed is not None and rec.path not in changed:
                continue
            yield rec
            count += 1
            if limit is not None and count >= limit:
                return


def cmd_score(args: argparse.Namespace) -> int:
    changed = _changed_data_slugs(args.base) if args.changed else None
    records = load_all(only=changed)
    _, _, soc_release = foreign_key_sets(records)
    now_year = offline.now_year_today()
    ts = _now_iso()

    categories = tuple(args.category) if args.category else CATEGORIES

    # The scores cache is a full-dataset snapshot; only rewrite it on a full run.
    full_scope = args.category is None and args.max is None and not args.changed
    write_cache = full_scope and not args.no_cache

    # category -> band -> count
    hist: dict[str, Counter[str]] = defaultdict(Counter)
    hard_flags: Counter[str] = Counter()
    entries = []
    scored = 0

    for rec in _iter_selected(records, categories, args.unverified_only, changed, args.max):
        if not rec.slug:
            continue
        s = offline.score_record(rec, now_year, soc_release)
        hist[rec.category][s.band] += 1
        scored += 1
        for f in s.flags:
            if f.startswith("!"):
                hard_flags[f] += 1
        if write_cache:
            entries.append(
                ledger.make_tier0_entry(
                    rec.category, rec.slug, rec.path, rec.content_hash(),
                    s.score, s.band, s.subscores, s.flags, s.best_tier, ts,
                )
            )

    if write_cache:
        ledger.replace_all(entries, SCORES_PATH)

    if getattr(args, "format", "text") == "md":
        _print_markdown(hist, scored, hard_flags)
    else:
        _print_histogram(hist, scored, hard_flags, wrote_cache=write_cache)
    return 0


def _print_histogram(
    hist: dict[str, Counter[str]], scored: int, hard_flags: Counter[str], wrote_cache: bool
) -> None:
    print(f"Tier 0 offline score — {scored} record(s)\n")
    header = f"{'category':<12} {'green':>8} {'yellow':>8} {'red':>8} {'total':>8}"
    print(header)
    print("-" * len(header))
    totals: Counter[str] = Counter()
    for cat in CATEGORIES:
        if cat not in hist:
            continue
        c = hist[cat]
        tot = sum(c.values())
        totals.update(c)
        print(f"{cat:<12} {c['green']:>8} {c['yellow']:>8} {c['red']:>8} {tot:>8}")
    print("-" * len(header))
    gtot = sum(totals.values()) or 1
    print(
        f"{'ALL':<12} {totals['green']:>8} {totals['yellow']:>8} "
        f"{totals['red']:>8} {sum(totals.values()):>8}"
    )
    print(
        f"\nbands: green {100*totals['green']/gtot:.1f}%  "
        f"yellow {100*totals['yellow']/gtot:.1f}%  red {100*totals['red']/gtot:.1f}%"
    )
    if hard_flags:
        print("\ntop hard violations:")
        for name, n in hard_flags.most_common(10):
            print(f"  {n:>7}  {name}")
    if wrote_cache:
        print("\ncache: wrote full Tier 0 scores to data/_verify/state/scores.jsonl")


def _band_bar(green: int, yellow: int, red: int, width: int = 12) -> str:
    """Proportional colored-square bar: 🟩 green · 🟨 yellow · 🟥 red, summing to width."""
    tot = green + yellow + red
    if tot == 0:
        return "—"
    cells = {"🟩": green, "🟨": yellow, "🟥": red}
    counts = {k: round(width * v / tot) for k, v in cells.items()}
    # Reconcile rounding so the bar is exactly `width` wide.
    while sum(counts.values()) > width:
        counts[max(counts, key=lambda k: counts[k])] -= 1
    while sum(counts.values()) < width:
        # give the slack to the largest non-zero raw bucket
        counts[max(cells, key=lambda k: cells[k])] += 1
    # Don't let a non-zero band vanish to 0 cells.
    for k in cells:
        if cells[k] > 0 and counts[k] == 0:
            counts[k] = 1
            counts[max(counts, key=lambda j: counts[j])] -= 1
    return "🟩" * counts["🟩"] + "🟨" * counts["🟨"] + "🟥" * counts["🟥"]


def _print_markdown(hist: dict[str, Counter[str]], scored: int, hard_flags: Counter[str]) -> None:
    """Readable PR-comment report: a Mermaid pie of the overall band split (GitHub
    renders it natively) + a per-category table with a proportional colored bar."""
    if scored == 0:
        print("_No records scored._")
        return
    totals: Counter[str] = Counter()
    rows = []
    for cat in CATEGORIES:
        if cat not in hist:
            continue
        c = hist[cat]
        tot = sum(c.values())
        totals.update(c)
        gpct = 100 * c["green"] / tot if tot else 0.0
        bar = _band_bar(c["green"], c["yellow"], c["red"])
        rows.append(
            f"| {cat} | {bar} | {tot} | {c['green']} | {c['yellow']} | {c['red']} | {gpct:.1f}% |"
        )
    gtot = sum(totals.values()) or 1
    print(f"**{scored} record(s) assessed.**\n")

    # Overall distribution as a Mermaid pie (rendered by GitHub). Mermaid colors
    # slices pie1/pie2/pie3 in declaration order, so pin them to green/amber/red
    # to match the labels (default palette would show black/red/blue).
    print("```mermaid")
    print('%%{init: {"theme":"base","themeVariables":'
          '{"pie1":"#3fb950","pie2":"#d29922","pie3":"#f85149",'
          '"pieStrokeWidth":"0px","pieOpacity":"1"}}}%%')
    print("pie showData")
    print('    title Verification bands — all records')
    print(f'    "Green" : {totals["green"]}')
    print(f'    "Yellow" : {totals["yellow"]}')
    print(f'    "Red" : {totals["red"]}')
    print("```\n")

    print("| Category | Distribution | Total | 🟢 | 🟡 | 🔴 | 🟢 % |")
    print("| --- | :-- | ---: | ---: | ---: | ---: | ---: |")
    for r in rows:
        print(r)
    print(
        f"| **All** | {_band_bar(totals['green'], totals['yellow'], totals['red'])} | "
        f"**{sum(totals.values())}** | **{totals['green']}** | "
        f"**{totals['yellow']}** | **{totals['red']}** | "
        f"**{100*totals['green']/gtot:.1f}%** |"
    )
    if hard_flags:
        print("\n**Hard violations** (forced red):\n")
        print("| Count | Check |")
        print("| ---: | --- |")
        for name, n in hard_flags.most_common(10):
            print(f"| {n} | `{name}` |")


def cmd_status(args: argparse.Namespace) -> int:
    """Aggregate the verification state into one JSON file (the synced source of
    truth for "how much is verified"): per-category `verified` counts + Tier 0
    bands + promotion candidates. Default output: data/_verify/status.json."""
    records = load_all()
    _, _, soc_release = foreign_key_sets(records)
    now_year = offline.now_year_today()

    by_category: dict[str, dict[str, Any]] = {}
    tot = ver = g = y = r = 0
    all_models: set[tuple[str, ...]] = set()
    all_verified_models: set[tuple[str, ...]] = set()
    for cat in CATEGORIES:
        ct = cv = cg = cy = cr = 0
        # A model counts as verified once any of its SKUs is: the variants of one
        # phone share a provenance, so the source that verifies one describes the
        # product the others are configurations of.
        models: set[tuple[str, ...]] = set()
        verified_models: set[tuple[str, ...]] = set()
        for rec in records[cat]:
            if not rec.slug:
                continue
            ct += 1
            key = rec.model_key
            models.add(key)
            if rec.verified:
                cv += 1
                verified_models.add(key)
            band = offline.score_record(rec, now_year, soc_release).band
            cg += band == "green"
            cy += band == "yellow"
            cr += band == "red"
        by_category[cat] = {
            "total": ct,
            "verified": cv,
            "verified_pct": round(100 * cv / ct, 2) if ct else 0.0,
            "models": len(models),
            "verified_models": len(verified_models),
            "verified_models_pct": (
                round(100 * len(verified_models) / len(models), 2) if models else 0.0
            ),
            "green": cg,
            "yellow": cy,
            "red": cr,
            # green = high-confidence band; the promotion candidate pool.
            "promotable": cg,
        }
        tot += ct
        ver += cv
        g += cg
        y += cy
        r += cr
        all_models |= models
        all_verified_models |= verified_models

    status = {
        "generated_at": _now_iso(),
        "schema": 1,
        "totals": {
            "records": tot,
            "verified": ver,
            "verified_pct": round(100 * ver / tot, 2) if tot else 0.0,
            # Same verifications counted per product rather than per SKU.
            "models": len(all_models),
            "verified_models": len(all_verified_models),
            "verified_models_pct": (
                round(100 * len(all_verified_models) / len(all_models), 2)
                if all_models else 0.0
            ),
            "green": g,
            "yellow": y,
            "red": r,
            "promotable": g,
        },
        "by_category": by_category,
    }
    out = args.output or (VERIFY_DIR / "status.json")
    # Idempotence: only `generated_at` changes between runs when the verification
    # numbers are unchanged. Preserve the previous timestamp so the file stays
    # byte-identical — otherwise every run rewrites it and commits a no-op change.
    if not args.stdout and out.exists():
        try:
            prev = json.loads(out.read_text(encoding="utf-8"))
            unchanged = {k: v for k, v in status.items() if k != "generated_at"} == {
                k: v for k, v in prev.items() if k != "generated_at"
            }
            if unchanged and isinstance(prev.get("generated_at"), str):
                status["generated_at"] = prev["generated_at"]
        except (OSError, ValueError):
            pass

    blob = json.dumps(status, indent=2, ensure_ascii=False) + "\n"

    if args.stdout:
        print(blob, end="")
    else:
        ensure_verify_dirs()
        out.write_text(blob, encoding="utf-8")
        print(f"wrote verification status: {out}  "
              f"({ver}/{tot} verified = {100*ver/tot:.2f}%, "
              f"{g} green / {y} yellow / {r} red)")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    if not SCORES_PATH.exists():
        return cmd_score(argparse.Namespace(category=None, max=None, unverified_only=False,
                                            changed=False, no_cache=True, format="text"))
    hist: dict[str, Counter[str]] = defaultdict(Counter)
    hard_flags: Counter[str] = Counter()
    for entry in ledger.iter_entries(SCORES_PATH):
        cat = entry.get("category")
        t0 = entry.get("tier0", {})
        band = t0.get("band")
        if cat and band:
            hist[cat][band] += 1
        for f in t0.get("flags", []):
            if isinstance(f, str) and f.startswith("!"):
                hard_flags[f] += 1
    scored = sum(sum(c.values()) for c in hist.values())
    _print_histogram(hist, scored, hard_flags, wrote_cache=False)

    # Promotion decisions live in the git-tracked ledger.
    promoted: Counter[str] = Counter()
    for (cat, _slug), entry in ledger.latest_by_key().items():
        if entry.get("decision") == "promote":
            promoted[cat] += 1
    if sum(promoted.values()):
        print("\npromoted to verified (ledger):")
        for cat, n in promoted.most_common():
            print(f"  {n:>7}  {cat}")
    return 0


def cmd_candidates(args: argparse.Namespace) -> int:
    """Gate Play new-device candidates against the dataset (see catalog_candidates)."""
    rows = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    all_rows = [catalog_candidates.Candidate.from_row(r) for r in rows]
    cands = [catalog_candidates.Candidate.from_row(r) for r in rows
             if r.get("bucket", args.bucket) == args.bucket]
    cats = ("brand", "smartphone", "tablet", "watch", "pda", "device_catalog")
    records = load_all(cats)
    index = catalog_candidates.Index(
        (r for c in cats[1:] for r in records[c]), (r.slug for r in records["brand"] if r.slug)
    )
    decisions = catalog_candidates.gate(cands, all_rows, index)
    with args.out.open("w", encoding="utf-8") as f:
        for d in decisions:
            f.write(json.dumps(d.as_row(), ensure_ascii=False) + "\n")
    tally = Counter(d.reasons[0].split(":")[0] if d.reasons else "accept" for d in decisions)
    for key, n in tally.most_common():
        print(f"  {n:>7}  {key}")
    return 0


def _ranked_unverified(
    records: dict[str, list[Record]], soc_release: dict[str, str], now_year: int,
    categories: tuple[str, ...],
) -> list[Record]:
    """Unverified records of the given categories, scored, highest-confidence first."""
    scored = []
    for cat in categories:
        for rec in records[cat]:
            if rec.verified or not rec.slug:
                continue
            s = offline.score_record(rec, now_year, soc_release)
            scored.append((s.score, rec))
    scored.sort(key=lambda t: t[0], reverse=True)
    return [rec for _score, rec in scored]


def cmd_check_wikidata(args: argparse.Namespace) -> int:
    records = load_all(args.category or ("software", "website"))
    cache = http_check.load_cache()
    now = datetime.now(UTC)
    grouped: dict[str, list[str]] = {}
    for rows in records.values():
        for rec in rows:
            for url in rec.data.get("source_urls", []):
                qid = wikidata.qid_of(url)
                if qid and (args.recheck or url not in cache
                            or not str(cache[url].get("reason", "")).startswith("wikidata-")
                            or not http_check.is_fresh(cache[url], now, args.ttl_days)):
                    grouped.setdefault(qid, []).append(url)
    selected = list(grouped)[:args.max]
    urls = list(dict.fromkeys(u for qid in selected for u in grouped[qid]))
    checked = alive = 0
    for results in wikidata.check_batches(urls):
        for result in results:
            cache[result.url] = http_check.result_to_entry(result, _now_iso())
            checked += 1
            alive += result.alive
        if results:
            http_check.save_cache(cache)
    print(f"check-wikidata: {len(selected)} QIDs; {checked} URLs checked, {alive} alive; "
          "indeterminate results remain uncached")
    return 0


def cmd_check_urls(args: argparse.Namespace) -> int:
    records = load_all()
    _, _, soc_release = foreign_key_sets(records)
    now_year = offline.now_year_today()
    categories = tuple(args.category) if args.category else CATEGORIES

    cache = http_check.load_cache()
    now = datetime.now(UTC)

    def _fresh(u: str) -> bool:
        return u in cache and http_check.is_fresh(cache[u], now, args.ttl_days)

    frontier = _ranked_unverified(records, soc_release, now_year, categories)
    if not args.recheck:
        # Records whose citations are all fresh would fill the quota every run and
        # starve lower-ranked records that were never checked.
        frontier = [rec for rec in frontier if not all(
            _fresh(u) for u in rec.data.get("source_urls", []) if isinstance(u, str)
        )]
    if args.max is not None:
        frontier = frontier[: args.max]

    urls: list[str] = []
    for rec in frontier:
        urls.extend(u for u in rec.data.get("source_urls", []) if isinstance(u, str))
    targets = http_check.dedupe_urls(urls)

    if args.recheck:
        todo = targets
    else:
        todo = [u for u in targets if not _fresh(u)]

    print(
        f"check-urls: {len(frontier)} record(s) -> {len(targets)} unique URL(s); "
        f"{len(targets) - len(todo)} fresh in cache, checking {len(todo)}"
    )
    if not todo:
        _summarize_cache(cache, targets)
        return 0

    ts = _now_iso()
    results = http_check.check_urls(
        [u for u in todo if not wikidata.qid_of(u)],
        max_workers=args.workers,
        min_interval=args.min_interval,
    )
    # A redirect entity must not become alive again through a generic HTTP 200.
    for batch in wikidata.check_batches([u for u in todo if wikidata.qid_of(u)]):
        results.extend(batch)
    # A rate-limited answer is not a verdict — leave it out so the next run asks
    # again instead of parking the URL as dead for the whole TTL.
    throttled = sum(1 for r in results if r.transient)
    # Promotion looks citations up by exact URL, so every citation of a checked
    # resource (e.g. other #fragments of the same page) gets the verdict.
    by_key: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for u in urls:
        key = http_check.url_key(u)
        if key is not None:
            by_key[key].append(u)
    for r in results:
        if not r.transient:
            entry = http_check.result_to_entry(r, ts)
            key = http_check.url_key(r.url)
            for u in (by_key.get(key, []) if key is not None else []) or [r.url]:
                cache[u] = entry
    http_check.save_cache(cache)
    if throttled:
        print(
            f"note: {throttled} URL(s) rate-limited after retries; "
            "not cached, will retry next run"
        )
    print(f"cache: wrote {len(cache)} URL result(s) to data/_verify/state/url_cache.jsonl")
    _summarize_cache(cache, targets)
    return 0


def _summarize_cache(cache: dict[str, dict[str, Any]], targets: list[str]) -> None:
    from collections import Counter
    alive = sum(1 for u in targets if cache.get(u, {}).get("alive"))
    indeterminate = sum(
        1 for u in targets if http_check.is_automation_challenge(cache.get(u, {}))
    )
    dead = sum(
        1 for u in targets
        if u in cache and not cache[u].get("alive")
        and not http_check.is_automation_challenge(cache[u])
    )
    print(
        f"\nliveness over {len(targets)} targeted URL(s): {alive} alive, {dead} dead, "
        f"{indeterminate} automation-challenged"
    )
    reasons = Counter(
        cache[u].get("reason") for u in targets
        if u in cache and not cache[u].get("alive")
        and not http_check.is_automation_challenge(cache[u])
    )
    if reasons:
        print("dead reasons:")
        for reason, n in reasons.most_common(10):
            print(f"  {n:>6}  {reason}")


def cmd_crossref(args: argparse.Namespace) -> int:
    records = load_all()
    _, _, soc_release = foreign_key_sets(records)
    now_year = offline.now_year_today()
    categories = tuple(args.category) if args.category else CATEGORIES

    # Cross-reference the whole unverified frontier, ranked by score. Greens are
    # included on purpose: reality must be able to CONFIRM them (strongest promote)
    # or CONTRADICT them (veto) before they are verified.
    targets = _ranked_unverified(records, soc_release, now_year, categories)[: args.max]

    fetcher = crossref.WikidataFetcher()
    cache = promote.load_crossref_cache()
    ts = _now_iso()
    decisions: Counter[str] = Counter()
    new_entries = []
    for rec in targets:
        key = (rec.category, rec.slug)
        if not args.recheck and key in cache:
            decisions[cache[key].get("decision", "cached")] += 1
            continue
        res = crossref.crossref_record(rec.data, fetcher)
        decisions[res.decision] += 1
        new_entries.append({
            "ts": ts, "category": rec.category, "slug": rec.slug,
            "source": res.source, "decision": res.decision,
            "exact_heading": res.exact_heading, "matched_url": res.matched_url,
        })
    if new_entries:
        cache.update({(str(e["category"]), str(e["slug"])): e for e in new_entries})
        ledger.replace_all(list(cache.values()), promote.CROSSREF_CACHE_PATH)

    print(f"crossref: examined {len(targets)} record(s)")
    for decision, n in decisions.most_common():
        print(f"  {n:>6}  {decision}")
    return 0


def _fresh_checks(
    records: dict[str, list[Record]], path: Path
) -> dict[tuple[str, str], dict[str, Any]]:
    """Cached check results that still describe the record as it is now."""
    cache = promote.load_crossref_cache(path)
    return {
        (rec.category, rec.slug): cache[(rec.category, rec.slug)]
        for rows in records.values() for rec in rows
        if rec.slug and (rec.category, rec.slug) in cache
        and cache[(rec.category, rec.slug)].get("hash") == rec.content_hash()
    }


_ITEM_RANK = {
    itemcheck.CONFIRM: 5, itemcheck.CONTRADICT: 4, itemcheck.INSUFFICIENT: 3,
    itemcheck.NAME_MISMATCH: 2, itemcheck.NOITEM: 1,
}


def cmd_itemcheck(args: argparse.Namespace) -> int:
    """Compare records with the Wikidata item they cite; results are cached."""
    categories = tuple(args.category) if args.category else tuple(itemcheck.FIELDS)
    records = load_all(categories)
    cache = promote.load_crossref_cache(itemcheck.CACHE_PATH)
    store = itemcheck.ItemStore(min_interval=args.min_interval)
    ts = _now_iso()
    decisions: Counter[tuple[str, str]] = Counter()
    todo: list[tuple[Record, str, list[str]]] = []
    for cat in categories:
        for rec in records[cat]:
            if not rec.slug or rec.verified != args.verified:
                continue
            items = itemcheck.cited_items(rec.data)
            if not items:
                continue
            digest = rec.content_hash()
            entry = cache.get((cat, rec.slug))
            if entry and not args.recheck and entry.get("hash") == digest:
                decisions[(cat, str(entry.get("decision")))] += 1
            else:
                todo.append((rec, digest, items))
    if args.max is not None:
        todo = todo[: args.max]

    def save() -> None:
        ledger.replace_all(
            sorted(cache.values(), key=lambda e: (e["category"], e["slug"])),
            itemcheck.CACHE_PATH,
        )

    unreadable = 0
    step = itemcheck.BATCH * 10
    for start in range(0, len(todo), step):
        chunk = todo[start:start + step]
        entities = store.entities(list(dict.fromkeys(q for _r, _d, qs in chunk for q in qs)))
        store.resolve(
            t for rec, _d, qs in chunk for q in qs if q in entities
            for t in itemcheck.target_ids(entities[q], rec.category)
        )
        for rec, digest, items in chunk:
            best: tuple[itemcheck.Decision, str] | None = None
            for qid in items:
                if qid not in entities:
                    continue
                got = itemcheck.check_record(rec.data, rec.category, entities[qid], store.labels)
                if best is None or _ITEM_RANK[got.decision] > _ITEM_RANK[best[0].decision]:
                    best = (got, qid)
            if best is None:
                unreadable += 1  # no verdict: asked again next run
                continue
            verdict, qid = best
            decisions[(rec.category, verdict.decision)] += 1
            cache[(rec.category, str(rec.slug))] = {
                "ts": ts, "category": rec.category, "slug": rec.slug, "hash": digest,
                "decision": verdict.decision, "item": qid,
                "revid": entities[qid].get("lastrevid"),
                "agreements": list(verdict.agreements), "conflicts": list(verdict.conflicts),
            }
        save()
        print(f"  ... {min(start + step, len(todo))}/{len(todo)} checked, "
              f"{store.requests} request(s)", flush=True)
    save()
    print(f"itemcheck: {len(todo)} record(s) checked, {store.requests} request(s), "
          f"{unreadable} without a readable item")
    for (cat, name), n in sorted(decisions.items()):
        print(f"  {cat:<11} {name:<14} {n:>6}")
    return 0


def cmd_rowcheck(args: argparse.Namespace) -> int:
    """Compare records with the Wikipedia table row they cite; results are cached."""
    categories = tuple(args.category) if args.category else tuple(rowcheck.FIELDS)
    records = load_all(categories)
    cache = promote.load_crossref_cache(rowcheck.CACHE_PATH)
    store = rowcheck.PageStore(
        min_interval=args.min_interval,
        cache_dir=Path(args.page_cache) if args.page_cache else None,
        max_age=args.page_cache_days * 86400.0,
    )
    ts = _now_iso()
    decisions: Counter[tuple[str, str]] = Counter()
    conflicts: list[str] = []
    examined = unreadable = 0
    for cat in categories:
        for rec in records[cat]:
            if not rec.slug or rec.verified != args.verified:
                continue
            if not any(rowcheck.page_ref(u) for u in rec.data.get("source_urls") or []):
                continue
            if args.max is not None and examined >= args.max:
                break
            examined += 1
            digest = rec.content_hash()
            entry = cache.get((cat, rec.slug))
            if entry and not args.recheck and entry.get("hash") == digest:
                decisions[(cat, str(entry.get("decision")))] += 1
                continue
            decision, page = rowcheck.check(rec.data, cat, store)
            if page is None:
                unreadable += 1  # no verdict: asked again next run
                continue
            decisions[(cat, decision.decision)] += 1
            cache[(cat, rec.slug)] = {
                "ts": ts, "category": cat, "slug": rec.slug, "hash": digest,
                "decision": decision.decision, "page": page.ref.title, "revid": page.revid,
                "pinned": page.ref.oldid is not None, "section": list(decision.headings),
                "rows_matched": decision.rows_matched,
                "agreements": list(decision.agreements),
                "conflicts": [list(c) for c in decision.conflicts],
            }
            for name, ours, theirs in decision.conflicts:
                conflicts.append(f"{rec.path}: {name} {ours!r} vs cited {theirs!r}")
    ledger.replace_all(
        sorted(cache.values(), key=lambda e: (e["category"], e["slug"])), rowcheck.CACHE_PATH
    )
    print(f"rowcheck: examined {examined} record(s), fetched {store.requests} article(s), "
          f"{store.from_disk} read from the page cache, "
          f"{unreadable} without a readable article")
    for (cat, verdict), n in sorted(decisions.items()):
        print(f"  {cat:<8} {verdict:<12} {n:>6}")
    for line in conflicts[: args.show]:
        print(f"  conflict: {line}")
    if len(conflicts) > args.show:
        print(f"  ... and {len(conflicts) - args.show} more conflict(s)")
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    records = load_all()
    _, _, soc_release = foreign_key_sets(records)
    now_year = offline.now_year_today()
    categories = tuple(args.category) if args.category else CATEGORIES

    url_cache = http_check.load_cache()
    xref_cache = promote.load_crossref_cache()
    row_cache = _fresh_checks(records, rowcheck.CACHE_PATH)
    item_cache = _fresh_checks(records, itemcheck.CACHE_PATH)
    ts = _now_iso()

    candidates = []  # (rec, band, reason)
    evidence: dict[tuple[str, str], dict[str, Any]] = {}
    blocked: Counter[str] = Counter()
    for cat in categories:
        for rec in records[cat]:
            if rec.verified or not rec.slug:
                continue
            s = offline.score_record(rec, now_year, soc_release)
            urls = [u for u in rec.data.get("source_urls", []) if isinstance(u, str)]
            xref = xref_cache.get((cat, rec.slug), {}).get("decision")
            row = row_cache.get((cat, rec.slug), {})
            item = item_cache.get((cat, rec.slug), {})
            d = promote.decide(
                band=s.band, source_urls=urls, url_cache=url_cache, crossref_decision=xref,
                rowcheck_decision=row.get("decision"), itemcheck_decision=item.get("decision"),
            )
            if d.promote and args.reason and d.reason not in args.reason:
                blocked[f"skipped-{d.reason}"] += 1
            elif d.promote:
                evidence[(cat, rec.slug)] = (
                    {"rowcheck": {k: row.get(k) for k in ("page", "revid", "agreements")}}
                    if d.reason == "row-confirm" else
                    {"itemcheck": {k: item.get(k) for k in ("item", "revid", "agreements")}}
                    if d.reason == "item-confirm" else {}
                )
                candidates.append((rec, s, d.reason))
            elif s.band == "green":
                blocked["green-needs-live-t1"] += 1

    if args.max is not None:
        candidates = candidates[: args.max]

    print(f"promote: {len(candidates)} record(s) eligible "
          f"({'APPLY' if args.apply else 'dry-run'})")
    by_reason = Counter(reason for _r, _s, reason in candidates)
    for reason, n in by_reason.most_common():
        print(f"  {n:>6}  {reason}")
    if blocked:
        print("not promoted:")
        for reason, n in blocked.most_common():
            print(f"  {n:>6}  {reason}")

    if not args.apply:
        for rec, s, reason in candidates[:20]:
            print(f"  would promote: {rec.path}  [{s.band} {s.score}] {reason}")
        if len(candidates) > 20:
            print(f"  ... and {len(candidates) - 20} more")
        return 0

    written = 0
    entries = []
    for rec, s, reason in candidates:
        if promote.write_verified_true(repo_path(rec.path)):
            written += 1
            entries.append({
                "ts": ts, "category": rec.category, "slug": rec.slug, "path": rec.path,
                "hash": rec.content_hash(), "decision": "promote",
                "prev_verified": False, "new_verified": True, "reason": reason,
                "tier0": {"score": s.score, "band": s.band},
                "actor": "app.verify.promote",
                **evidence.get((rec.category, rec.slug or ""), {}),
            })
    ledger.append_many(entries)
    print(f"\napplied: flipped verified->true in {written} file(s); ledger updated")
    print("next: run `python -m app.validate` and `git diff` to confirm only verified changed")
    return 0


def cmd_pr(args: argparse.Namespace) -> int:
    """All-tiers verification of a PR's changed records, as one markdown report.

    Tier 0 (offline score) + Tier 1 (source-URL liveness) + Tier 2 (external
    cross-reference) + Tier 3 (promotion decision, DRY-RUN — never writes). Network
    tiers run only over the records changed vs the PR merge base, capped by --max.
    """
    records = load_all()  # full: the baseline below scores everything (see status.json)
    _, _, soc_release = foreign_key_sets(records)
    now_year = offline.now_year_today()

    changed = _changed_data_slugs(args.base)
    changed_recs = [
        rec for cat in CATEGORIES for rec in records[cat]
        if rec.slug and rec.path in changed
    ]

    print("## 🔎 Data verification — Tiers 0–3 (on demand)\n")

    if not changed_recs:
        print("_No data records changed in this PR. Showing the full-dataset "
              "Tier 0 baseline only; network tiers (1–3) have nothing to check._\n")
    else:
        sub = changed_recs[: args.max]
        truncated = len(changed_recs) > args.max
        note = f" (showing first {args.max} for network tiers)" if truncated else ""
        print(f"**{len(changed_recs)} changed data record(s)**{note}. "
              "Tier 3 is dry-run — no `verified` flags are written.\n")

        # Tier 0 — offline score of the changed records.
        scored = [(r, offline.score_record(r, now_year, soc_release)) for r in sub]
        print("### Tier 0 — offline score (changed)\n")
        print("| Slug | Category | Band | Score | Flags |")
        print("| --- | --- | :--: | ---: | --- |")
        for r, s in scored:
            badge = {"green": "🟢", "yellow": "🟡", "red": "🔴"}.get(s.band, s.band)
            flags = ", ".join(f"`{f}`" for f in s.flags) or "—"
            print(f"| {r.slug} | {r.category} | {badge} | {s.score} | {flags} |")
        print()

        # Tier 1 — source-URL liveness (network).
        urls = sorted({u for r, _ in scored
                       for u in r.data.get("source_urls", []) if isinstance(u, str)})
        ts = _now_iso()
        url_cache: dict[str, dict[str, Any]] = {}
        try:
            for res in http_check.check_urls(urls, min_interval=0.5):
                url_cache[res.url] = http_check.result_to_entry(res, ts)
        except Exception as exc:  # network hiccup must not sink the report
            print(f"_Tier 1 skipped: {exc}_\n")
        alive = sum(1 for e in url_cache.values() if e.get("alive"))
        indeterminate = sum(1 for e in url_cache.values() if http_check.is_automation_challenge(e))
        dead = len(url_cache) - alive - indeterminate
        print("### Tier 1 — source-URL liveness (changed)\n")
        print(
            f"Checked **{len(url_cache)}** unique URL(s): **{alive} alive**, "
            f"**{dead} dead**, **{indeterminate} automation-challenged**.\n"
        )
        dead_reasons = Counter(
            e["reason"] for e in url_cache.values()
            if not e.get("alive") and not http_check.is_automation_challenge(e)
        )
        if dead_reasons:
            print("| Dead reason | Count |")
            print("| --- | ---: |")
            for reason, n in dead_reasons.most_common(8):
                print(f"| `{reason}` | {n} |")
            print()

        # Tier 2 — external cross-reference (network, exact-heading only).
        fetcher = crossref.WikidataFetcher()
        xref: dict[tuple[str, str], str] = {}
        decisions: Counter[str] = Counter()
        for r, _ in scored:
            try:
                xres = crossref.crossref_record(r.data, fetcher)
                if r.slug:
                    xref[(r.category, r.slug)] = xres.decision
                decisions[xres.decision] += 1
            except Exception:
                decisions["error"] += 1
        print("### Tier 2 — external cross-reference (changed)\n")
        if decisions:
            print("| Decision | Count |")
            print("| --- | ---: |")
            for d, n in decisions.most_common():
                print(f"| `{d}` | {n} |")
            print()

        # Tier 3 — promotion decision (DRY-RUN).
        promote_rows = []
        hold = 0
        for r, s in scored:
            urls_r = [u for u in r.data.get("source_urls", []) if isinstance(u, str)]
            dec = promote.decide(
                band=s.band,
                source_urls=urls_r,
                url_cache=url_cache,
                crossref_decision=xref.get((r.category, r.slug)) if r.slug else None,
            )
            if dec.promote:
                promote_rows.append((r, dec.reason))
            else:
                hold += 1
        print("### Tier 3 — promotion (dry-run)\n")
        print(f"**{len(promote_rows)}** record(s) would promote to `verified:true`, "
              f"**{hold}** held.\n")
        if promote_rows:
            print("| Slug | Reason |")
            print("| --- | --- |")
            for r, reason in promote_rows:
                print(f"| {r.slug} | `{reason}` |")
            print()

    # Full-dataset Tier 0 baseline (always).
    hist: dict[str, Counter[str]] = defaultdict(Counter)
    hard_flags: Counter[str] = Counter()
    scored_n = 0
    for cat in CATEGORIES:
        for rec in records[cat]:
            if not rec.slug:
                continue
            s = offline.score_record(rec, now_year, soc_release)
            hist[rec.category][s.band] += 1
            scored_n += 1
            for f in s.flags:
                if f.startswith("!"):
                    hard_flags[f] += 1
    print("### Full-dataset Tier 0 baseline\n")
    _print_markdown(hist, scored_n, hard_flags)
    return 0


def _not_implemented(args: argparse.Namespace) -> int:
    print(f"`{args.cmd}` is a later-phase subcommand and is not implemented yet.")
    return 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m app.verify", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("score", help="Tier 0 offline plausibility scoring")
    sc.add_argument("--category", nargs="*", choices=CATEGORIES, help="limit to categories")
    sc.add_argument("--max", type=int, default=None, help="cap number scored")
    sc.add_argument("--unverified-only", action="store_true", help="skip verified:true records")
    sc.add_argument("--changed", action="store_true", help="only records changed vs PR merge base")
    sc.add_argument("--no-cache", action="store_true", help="do not write the scores cache")
    sc.add_argument("--format", choices=["text", "md"], default="text",
                    help="output format: text histogram (default) or markdown table")
    sc.add_argument("--base", default="origin/main", help="PR base SHA or ref")
    sc.set_defaults(func=cmd_score)

    rp = sub.add_parser("report", help="summarize latest ledger state")
    rp.set_defaults(func=cmd_report)

    st = sub.add_parser("status", help="write the aggregated verification status JSON")
    st.add_argument("--output", type=Path, default=None,
                    help="output path (default: data/_verify/status.json)")
    st.add_argument("--stdout", action="store_true", help="print JSON instead of writing a file")
    st.set_defaults(func=cmd_status)

    cu = sub.add_parser("check-urls", help="Tier 1: source_urls HTTP liveness")
    cu.add_argument("--category", nargs="*", choices=CATEGORIES, help="limit to categories")
    cu.add_argument("--max", type=int, default=500, help="number of frontier records to target")
    cu.add_argument("--workers", type=int, default=8, help="concurrent HTTP workers")
    cu.add_argument("--min-interval", type=float, default=1.0, help="seconds between hits per host")
    cu.add_argument("--ttl-days", type=int, default=http_check.DEFAULT_TTL_DAYS,
                    help="cache freshness")
    cu.add_argument("--recheck", action="store_true", help="ignore cache freshness")
    cu.set_defaults(func=cmd_check_urls)

    wd = sub.add_parser("check-wikidata", help="Batched Wikidata source liveness")
    wd.add_argument("--category", nargs="*", choices=CATEGORIES)
    wd.add_argument("--max", type=int, default=20000, help="maximum uncached QIDs")
    wd.add_argument("--ttl-days", type=int, default=http_check.DEFAULT_TTL_DAYS)
    wd.add_argument("--recheck", action="store_true")
    wd.set_defaults(func=cmd_check_wikidata)

    cr = sub.add_parser("crossref", help="Tier 2: external cross-reference (exact heading)")
    cr.add_argument("--category", nargs="*", choices=CATEGORIES, help="limit to categories")
    cr.add_argument("--max", type=int, default=200, help="number of yellow/red records to escalate")
    cr.add_argument("--recheck", action="store_true", help="ignore crossref cache")
    cr.set_defaults(func=cmd_crossref)

    rc = sub.add_parser("rowcheck", help="Tier 2: compare with the cited Wikipedia table row")
    rc.add_argument("--category", nargs="*", choices=tuple(rowcheck.FIELDS))
    rc.add_argument("--max", type=int, default=None, help="cap records examined")
    rc.add_argument("--min-interval", type=float, default=1.5, help="seconds between articles")
    rc.add_argument("--recheck", action="store_true", help="ignore cached results")
    rc.add_argument("--verified", action="store_true",
                    help="audit records already verified instead of unverified ones")
    rc.add_argument("--show", type=int, default=20, help="conflicts to print")
    rc.add_argument("--page-cache", default=None, metavar="DIR",
                    help="keep fetched articles in DIR and read them from there again")
    rc.add_argument("--page-cache-days", type=float, default=7.0,
                    help="days a kept article is read before it is fetched again")
    rc.set_defaults(func=cmd_rowcheck)

    it = sub.add_parser("itemcheck", help="Tier 2: compare with the cited Wikidata item")
    it.add_argument("--category", nargs="*", choices=tuple(itemcheck.FIELDS))
    it.add_argument("--max", type=int, default=None, help="cap records checked this run")
    it.add_argument("--min-interval", type=float, default=1.0, help="seconds between requests")
    it.add_argument("--recheck", action="store_true", help="ignore cached results")
    it.add_argument("--verified", action="store_true",
                    help="audit records already verified instead of unverified ones")
    it.set_defaults(func=cmd_itemcheck)

    pm = sub.add_parser("promote", help="Tier 3: hybrid escalation + verified write-back")
    pm.add_argument("--reason", nargs="*", choices=promote.REASONS,
                    help="promote only for these reasons (default: any)")
    pm.add_argument("--category", nargs="*", choices=CATEGORIES, help="limit to categories")
    pm.add_argument("--max", type=int, default=None, help="cap number promoted")
    pm.add_argument("--apply", action="store_true",
                    help="actually flip verified (default: dry-run)")
    pm.set_defaults(func=cmd_promote)

    pr = sub.add_parser("pr", help="all-tiers (0-3) markdown report for a PR's changed records")
    pr.add_argument("--base", default="origin/main", help="PR base SHA or ref")
    pr.add_argument("--max", type=int, default=40, help="cap changed records for network tiers")
    pr.set_defaults(func=cmd_pr)

    ca = sub.add_parser("candidates", help="gate new-device candidates for device_catalog")
    ca.add_argument("input", type=Path, help="JSONL of Play rows (all rows: brand stats use them)")
    ca.add_argument("--out", type=Path, required=True, help="JSONL with decision + reasons")
    ca.add_argument("--bucket", default="new_catalog", help="rows with this bucket are candidates")
    ca.set_defaults(func=cmd_candidates)

    return p


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    result: int = args.func(args)
    return result
