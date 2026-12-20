"""Merge daily editorial delta, enforce expirations & schema, and publish Car News."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.fetch_news import BRT, canonicalize_url  # noqa: E402
from scripts.schema import (  # noqa: E402
    VALID_IMPACTS,
    VALID_PILLARS,
    parse_iso_datetime,
    validate_newsletter,
)

IMPACT_RANK = {"alto": 3, "medio": 2, "monitorar": 1}


def _clean_str_list(values: Any) -> list[str] | None:
    if not isinstance(values, list):
        return None
    cleaned = [str(v).strip() for v in values if isinstance(v, str) and v.strip()]
    return cleaned or None


def _resolve_item(
    entry: dict[str, Any],
    candidates_by_id: dict[str, dict[str, Any]],
    day_items_by_cid: dict[str, dict[str, Any]],
    section: str,
) -> dict[str, Any]:
    cid = entry.get("candidate_id")
    if cid:
        if cid not in candidates_by_id:
            raise ValueError(f"Unknown candidate_id '{cid}' in {section}")
        base = candidates_by_id[cid]
        day_ref = day_items_by_cid.get(cid, {})
        item: dict[str, Any] = {
            "id": cid,
            "title": entry.get("title") or base["title"],
            "source": entry.get("source") or base["source"],
            "url": canonicalize_url(base["url"]),
            "published_at": base["published_at"],
            "pillar": entry.get("pillar") or day_ref.get("pillar") or base.get("pillar", "seguros"),
            "impact_level": entry.get("impact_level") or day_ref.get("impact_level") or "medio",
            "summary": entry.get("summary") or day_ref.get("summary") or base.get("snippet", ""),
        }
        body_paragraphs = _clean_str_list(entry.get("body_paragraphs")) or day_ref.get("body_paragraphs")
        key_facts = _clean_str_list(entry.get("key_facts")) or day_ref.get("key_facts")
    else:
        url = canonicalize_url(str(entry.get("url", "")))
        item_id = entry.get("id") or f"cur_{hashlib.sha1(url.encode('utf-8')).hexdigest()[:8]}"
        item = {
            "id": str(item_id),
            "title": str(entry.get("title", "")).strip(),
            "source": str(entry.get("source", "")).strip(),
            "url": url,
            "published_at": str(entry.get("published_at", "")).strip(),
            "pillar": entry.get("pillar", "seguros"),
            "impact_level": entry.get("impact_level", "medio"),
            "summary": str(entry.get("summary", "")).strip(),
        }
        body_paragraphs = _clean_str_list(entry.get("body_paragraphs"))
        key_facts = _clean_str_list(entry.get("key_facts"))

    if body_paragraphs:
        item["body_paragraphs"] = body_paragraphs
    if key_facts:
        item["key_facts"] = key_facts

    if item["pillar"] not in VALID_PILLARS:
        item["pillar"] = "seguros"
    if item["impact_level"] not in VALID_IMPACTS:
        item["impact_level"] = "medio"

    if section == "top_day":
        item["sector_impact"] = str(entry.get("sector_impact", "")).strip()
    else:
        item["highlight_reason"] = str(
            entry.get("highlight_reason") or entry.get("sector_impact") or ""
        ).strip()

    return item


def _parse_date_utc(raw: str) -> datetime | None:
    dt = parse_iso_datetime(raw)
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=BRT)
    return dt.astimezone(timezone.utc)


def _merge_rolling_section(
    promoted: list[dict[str, Any]],
    previous: list[dict[str, Any]],
    edition_dt_utc: datetime,
    max_age_days: int,
    max_items: int,
) -> list[dict[str, Any]]:
    cutoff = edition_dt_utc - timedelta(days=max_age_days)
    seen_urls: set[str] = set()
    merged: list[dict[str, Any]] = []

    for item in promoted + previous:
        url = canonicalize_url(str(item.get("url", "")))
        if not url or url in seen_urls:
            continue
        pub_dt = _parse_date_utc(str(item.get("published_at", "")))
        if pub_dt is not None and pub_dt < cutoff:
            continue
        normalized = dict(item)
        normalized["url"] = url
        seen_urls.add(url)
        merged.append(normalized)

    merged.sort(
        key=lambda x: (
            IMPACT_RANK.get(x.get("impact_level", "medio"), 1),
            str(x.get("published_at", "")),
        ),
        reverse=True,
    )
    return merged[:max_items]


def merge_edition(
    delta: dict[str, Any],
    archive: dict[str, Any],
    existing: dict[str, Any] | None = None,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    now = generated_at or datetime.now(BRT)
    edition_date = str(delta.get("edition_date") or now.strftime("%Y-%m-%d")).strip()
    edition_dt = parse_iso_datetime(edition_date)
    if edition_dt is None:
        raise ValueError(f"Invalid edition_date: {edition_date}")
    if edition_dt.tzinfo is None:
        edition_dt = edition_dt.replace(hour=23, minute=59, second=59, tzinfo=BRT)
    edition_dt_utc = edition_dt.astimezone(timezone.utc)

    candidates_by_id = archive.get("candidates_by_id", {})
    prev = existing or {}
    prev_meta = prev.get("meta") or {}

    prev_num = int(prev_meta.get("edition_number") or 0)
    if prev_meta.get("edition_date") == edition_date and prev_num >= 1:
        edition_number = prev_num
    else:
        edition_number = prev_num + 1

    top_day: list[dict[str, Any]] = []
    day_items_by_cid: dict[str, dict[str, Any]] = {}
    seen_day_urls: set[str] = set()
    for raw_entry in delta.get("top_day") or []:
        resolved = _resolve_item(raw_entry, candidates_by_id, {}, "top_day")
        if resolved["url"] in seen_day_urls:
            continue
        seen_day_urls.add(resolved["url"])
        top_day.append(resolved)
        if raw_entry.get("candidate_id"):
            day_items_by_cid[raw_entry["candidate_id"]] = resolved

    top_day.sort(
        key=lambda x: (
            IMPACT_RANK.get(x.get("impact_level", "medio"), 1),
            str(x.get("published_at", "")),
        ),
        reverse=True,
    )

    def _resolve_promotions(delta_key: str, section: str) -> list[dict[str, Any]]:
        return [
            _resolve_item(e, candidates_by_id, day_items_by_cid, section)
            for e in (delta.get(delta_key) or [])
        ]

    top_week = _merge_rolling_section(
        promoted=_resolve_promotions("promote_to_week", "top_week"),
        previous=list(prev.get("top_week") or []),
        edition_dt_utc=edition_dt_utc,
        max_age_days=7,
        max_items=15,
    )
    top_month = _merge_rolling_section(
        promoted=_resolve_promotions("promote_to_month", "top_month"),
        previous=list(prev.get("top_month") or []),
        edition_dt_utc=edition_dt_utc,
        max_age_days=30,
        max_items=16,
    )
    top_year = _merge_rolling_section(
        promoted=_resolve_promotions("promote_to_year", "top_year"),
        previous=list(prev.get("top_year") or []),
        edition_dt_utc=edition_dt_utc,
        max_age_days=365,
        max_items=16,
    )

    def _pick_briefing(key: str) -> dict[str, Any]:
        candidate = delta.get(key)
        if candidate is not None:
            return candidate
        fallback = prev.get(key)
        if fallback is not None:
            return fallback
        raise ValueError(f"Missing required briefing '{key}' with no previous edition to preserve")

    newsletter: dict[str, Any] = {
        "meta": {
            "brand": "Car News",
            "edition_date": edition_date,
            "edition_number": edition_number,
            "generated_at": now.isoformat(timespec="seconds"),
            "window_label": str(
                delta.get("window_label")
                or archive.get("window_label")
                or prev_meta.get("window_label")
                or "Últimas 48 horas"
            ),
            "sources_checked": int(
                archive.get("sources_checked") or prev_meta.get("sources_checked") or 0
            ),
            "sources_failed": int(archive.get("sources_failed") or 0),
        },
        "daily_briefing": _pick_briefing("daily_briefing"),
        "weekly_briefing": _pick_briefing("weekly_briefing"),
        "monthly_briefing": _pick_briefing("monthly_briefing"),
        "yearly_briefing": _pick_briefing("yearly_briefing"),
        "top_day": top_day,
        "top_week": top_week,
        "top_month": top_month,
        "top_year": top_year,
    }

    errors = validate_newsletter(newsletter)
    if errors:
        raise ValueError("Schema validation failed:\n- " + "\n- ".join(errors))

    return newsletter


def write_edition_files(newsletter: dict[str, Any], site_data_dir: Path) -> Path:
    site_data_dir.mkdir(parents=True, exist_ok=True)
    editions_dir = site_data_dir / "editions"
    editions_dir.mkdir(parents=True, exist_ok=True)

    edition_date = newsletter["meta"]["edition_date"]
    serialized = json.dumps(newsletter, ensure_ascii=False, indent=2) + "\n"

    latest_path = site_data_dir / "newsletter.json"
    snapshot_path = editions_dir / f"{edition_date}.json"
    latest_path.write_text(serialized, encoding="utf-8")
    snapshot_path.write_text(serialized, encoding="utf-8")

    editions: list[dict[str, Any]] = []
    for file in sorted(editions_dir.glob("*.json"), reverse=True):
        try:
            snap = json.loads(file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        meta = snap.get("meta") or {}
        briefing = snap.get("daily_briefing") or {}
        editions.append(
            {
                "edition_date": meta.get("edition_date", file.stem),
                "edition_number": meta.get("edition_number", 1),
                "headline": briefing.get("headline", ""),
                "file": f"data/editions/{file.name}",
            }
        )

    index_payload = {
        "updated_at": newsletter["meta"]["generated_at"],
        "editions": editions,
    }
    (site_data_dir / "editions_index.json").write_text(
        json.dumps(index_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return latest_path


def _git_push_edition(repo_root: Path, edition_date: str) -> dict[str, Any]:
    if not (repo_root / ".git").exists():
        return {"pushed": False, "reason": "Git repository not initialized yet"}

    subprocess.run(
        ["git", "add", "site/data"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    diff = subprocess.run(
        ["git", "diff", "--cached", "--quiet"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if diff.returncode == 0:
        return {"pushed": False, "reason": "No staged changes in site/data"}

    subprocess.run(
        ["git", "commit", "-m", f"chore(edition): publish Car News {edition_date}"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )

    remote = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if remote.returncode != 0:
        return {"pushed": False, "reason": "Committed locally; no git remote 'origin' configured"}

    subprocess.run(
        ["git", "push", "origin", "HEAD"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return {"pushed": True, "reason": "Committed and pushed to origin"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge delta and publish Car News edition")
    parser.add_argument("--delta", default="data/daily_delta.json")
    parser.add_argument("--archive", default="data/raw_archive.json")
    parser.add_argument("--site-data", default="site/data")
    parser.add_argument("--push", action="store_true", help="Commit and push site/data via git")
    args = parser.parse_args(argv)

    delta_path = (ROOT_DIR / args.delta) if not Path(args.delta).is_absolute() else Path(args.delta)
    archive_path = (ROOT_DIR / args.archive) if not Path(args.archive).is_absolute() else Path(args.archive)
    site_data_dir = (ROOT_DIR / args.site_data) if not Path(args.site_data).is_absolute() else Path(args.site_data)

    delta = json.loads(delta_path.read_text(encoding="utf-8"))
    archive = (
        json.loads(archive_path.read_text(encoding="utf-8"))
        if archive_path.exists()
        else {"candidates_by_id": {}}
    )
    latest_file = site_data_dir / "newsletter.json"
    existing = (
        json.loads(latest_file.read_text(encoding="utf-8"))
        if latest_file.exists()
        else None
    )

    newsletter = merge_edition(delta=delta, archive=archive, existing=existing)
    latest_path = write_edition_files(newsletter, site_data_dir)

    result: dict[str, Any] = {
        "edition_date": newsletter["meta"]["edition_date"],
        "edition_number": newsletter["meta"]["edition_number"],
        "counts": {
            "top_day": len(newsletter["top_day"]),
            "top_week": len(newsletter["top_week"]),
            "top_month": len(newsletter["top_month"]),
            "top_year": len(newsletter["top_year"]),
        },
        "output": str(latest_path),
    }
    if args.push:
        result["git"] = _git_push_edition(ROOT_DIR, newsletter["meta"]["edition_date"])

    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
