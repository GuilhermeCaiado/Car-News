"""Deterministic RSS/Atom news collector, full-text extractor, and pre-ranker for Car News.

Uses only Python 3.11 standard library. Produces:
- data/raw_archive.json: full metadata (including verified URLs) indexed by candidate ID
- data/daily_input.json: curated candidate batch with rich factual excerpts for full-depth reporting
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.schema import VALID_PILLARS, parse_iso_datetime  # noqa: E402
from scripts.sources import PILLAR_KEYWORDS, SOURCES  # noqa: E402

BRT = timezone(timedelta(hours=-3))
TRACKING_PARAMS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "ocid",
    "ref",
    "ref_src",
}
STOPWORDS = {
    "de",
    "da",
    "do",
    "das",
    "dos",
    "para",
    "com",
    "por",
    "em",
    "no",
    "na",
    "nos",
    "nas",
    "que",
    "uma",
    "um",
    "os",
    "as",
    "ao",
    "aos",
    "se",
    "e",
    "o",
    "a",
    "brasil",
}
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) CarNewsBot/1.0"
)


def canonicalize_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip())
    kept_params = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
    ]
    path = parsed.path.rstrip("/") or "/"
    cleaned = parsed._replace(
        scheme=parsed.scheme.lower(),
        netloc=parsed.netloc.lower(),
        path="" if path == "/" and not kept_params else path,
        query=urlencode(kept_params, doseq=True),
        fragment="",
    )
    return urlunparse(cleaned).rstrip("/")


def strip_html(text: str, max_len: int = 900) -> str:
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", unescaped)
    no_tags = re.sub(r"<[^>]+>", " ", cleaned)
    # Remove common WordPress RSS footer boilerplate
    no_tags = re.sub(r"\bThe post\b.*?\bappeared first on\b.*$", "", no_tags, flags=re.I)
    collapsed = re.sub(r"\s+", " ", no_tags).strip()
    if len(collapsed) <= max_len:
        return collapsed
    return collapsed[: max_len - 1].rstrip() + "…"


def extract_paragraphs_from_html(html_text: str, max_chars: int = 1200) -> str:
    if not html_text:
        return ""
    cleaned = re.sub(r"(?is)<(script|style|noscript|nav|header|footer|aside)[^>]*>.*?</\1>", " ", html_text)
    paragraphs = re.findall(r"(?is)<p[^>]*>(.*?)</p>", cleaned)
    kept: list[str] = []
    total = 0
    for raw_p in paragraphs:
        text = strip_html(raw_p, max_len=500)
        if len(text) < 45:
            continue
        if any(
            skip in text.lower()
            for skip in ("cookies", "política de privacidade", "assine nossa newsletter", "todos os direitos reservados")
        ):
            continue
        kept.append(text)
        total += len(text) + 1
        if total >= max_chars or len(kept) >= 5:
            break
    joined = " ".join(kept).strip()
    if len(joined) <= max_chars:
        return joined
    return joined[: max_chars - 1].rstrip() + "…"


def _normalize_tokens(text: str) -> set[str]:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    words = re.findall(r"[a-z0-9]{2,}", ascii_text)
    return {w for w in words if w not in STOPWORDS}


def title_similarity(a: str, b: str) -> float:
    tokens_a = _normalize_tokens(a)
    tokens_b = _normalize_tokens(b)
    if not tokens_a or not tokens_b:
        return 0.0
    union = tokens_a | tokens_b
    return len(tokens_a & tokens_b) / len(union)


def _parse_feed_date(raw: str | None) -> datetime | None:
    if not raw or not raw.strip():
        return None
    text = raw.strip()
    iso_dt = parse_iso_datetime(text)
    if iso_dt is not None:
        if iso_dt.tzinfo is None:
            iso_dt = iso_dt.replace(tzinfo=BRT)
        return iso_dt.astimezone(BRT)
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(BRT)
    except (TypeError, ValueError):
        return None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _find_child_text(elem: ET.Element, *names: str) -> str:
    wanted = {n.lower() for n in names}
    for name in names:
        for child in elem:
            if _local_name(child.tag) == name.lower() and child.text:
                return child.text.strip()
    for child in elem:
        if _local_name(child.tag) in wanted and child.text:
            return child.text.strip()
    return ""


def _clean_google_news_title(title: str, source_name: str) -> str:
    if source_name and title.endswith(f" - {source_name}"):
        return title[: -(len(source_name) + 3)].strip()
    return title.strip()


def parse_feed_xml(xml_bytes: bytes, source_meta: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []

    root_name = _local_name(root.tag)
    items: list[dict[str, Any]] = []

    if root_name == "rss" or root.find("channel") is not None:
        channel = root.find("channel")
        nodes = channel.findall("item") if channel is not None else []
        for node in nodes:
            raw_title = _find_child_text(node, "title")
            raw_link = _find_child_text(node, "link")
            raw_date = _find_child_text(node, "pubDate", "date")
            # Prefer full WordPress <content:encoded> when present, fallback to <description>
            raw_encoded = _find_child_text(node, "encoded")
            raw_desc = _find_child_text(node, "description")
            raw_body = raw_encoded if len(raw_encoded) > len(raw_desc) else raw_desc

            source_node = None
            for child in node:
                if _local_name(child.tag) == "source":
                    source_node = child
                    break
            source_name = (
                source_node.text.strip()
                if source_node is not None and source_node.text
                else source_meta["name"]
            )
            title = _clean_google_news_title(strip_html(raw_title, 260), source_name)
            url = canonicalize_url(raw_link)
            dt = _parse_feed_date(raw_date)
            if not title or not url:
                continue
            items.append(
                {
                    "title": title,
                    "url": url,
                    "source": source_name,
                    "published_at": dt.isoformat() if dt else "",
                    "pillar": source_meta["pillar"],
                    "snippet": strip_html(raw_body, 1000),
                    "weight": float(source_meta.get("weight", 1.0)),
                }
            )
    elif root_name == "feed":
        for entry in root:
            if _local_name(entry.tag) != "entry":
                continue
            raw_title = _find_child_text(entry, "title")
            raw_date = _find_child_text(entry, "published", "updated")
            raw_content = _find_child_text(entry, "content")
            raw_summary = _find_child_text(entry, "summary")
            raw_body = raw_content if len(raw_content) > len(raw_summary) else raw_summary

            raw_link = ""
            for child in entry:
                if _local_name(child.tag) == "link":
                    href = child.attrib.get("href", "").strip()
                    rel = child.attrib.get("rel", "alternate")
                    if href and (rel == "alternate" or not raw_link):
                        raw_link = href
            title = strip_html(raw_title, 260)
            url = canonicalize_url(raw_link)
            dt = _parse_feed_date(raw_date)
            if not title or not url:
                continue
            items.append(
                {
                    "title": title,
                    "url": url,
                    "source": source_meta["name"],
                    "published_at": dt.isoformat() if dt else "",
                    "pillar": source_meta["pillar"],
                    "snippet": strip_html(raw_body, 1000),
                    "weight": float(source_meta.get("weight", 1.0)),
                }
            )

    return items


def compute_window_hours(now: datetime, seed: bool = False) -> tuple[int, str]:
    if seed:
        return 720, "Últimos 30 dias (carga inicial)"
    if now.weekday() == 0:  # Monday
        return 96, "Sexta a segunda (último dia útil + fim de semana)"
    return 48, "Últimas 48 horas"


def _infer_pillar_and_keyword_bonus(item: dict[str, Any]) -> tuple[str, float]:
    haystack = f"{item.get('title', '')} {item.get('snippet', '')}".lower()
    best_pillar = item.get("pillar", "seguros")
    scores: dict[str, int] = {p: 0 for p in VALID_PILLARS}
    for pillar, keywords in PILLAR_KEYWORDS.items():
        for kw in keywords:
            if kw in haystack:
                scores[pillar] += 1

    top_pillar = max(scores, key=lambda p: scores[p])
    if scores[top_pillar] >= 2 and scores[best_pillar] == 0:
        best_pillar = top_pillar

    keyword_bonus = min(sum(scores.values()) * 0.22, 1.5)
    return best_pillar, keyword_bonus


def _score_item(item: dict[str, Any], now: datetime) -> float:
    weight = float(item.get("weight", 1.0))
    _, kw_bonus = _infer_pillar_and_keyword_bonus(item)
    richness_bonus = 0.25 if len(item.get("snippet", "")) >= 320 else 0.0
    recency_bonus = 0.2
    dt = parse_iso_datetime(item.get("published_at"))
    if dt is not None:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=BRT)
        age_hours = max(0.0, (now - dt.astimezone(BRT)).total_seconds() / 3600.0)
        recency_bonus = max(0.0, 1.2 - (age_hours / 60.0))
    return weight + kw_bonus + recency_bonus + richness_bonus


def deduplicate_and_rank(
    items: list[dict[str, Any]],
    now: datetime,
    max_total: int = 42,
    max_per_pillar: int = 10,
) -> list[dict[str, Any]]:
    scored: list[tuple[float, dict[str, Any]]] = []
    for raw in items:
        item = dict(raw)
        pillar, _ = _infer_pillar_and_keyword_bonus(item)
        item["pillar"] = pillar
        item["url"] = canonicalize_url(item.get("url", ""))
        item["snippet"] = strip_html(item.get("snippet", ""), 1000)
        scored.append((_score_item(item, now), item))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    seen_urls: set[str] = set()
    kept_titles: list[str] = []
    pillar_counts: dict[str, int] = {p: 0 for p in VALID_PILLARS}
    selected: list[dict[str, Any]] = []

    for _, item in scored:
        url = item["url"]
        title = item["title"]
        pillar = item["pillar"]
        if not url or url in seen_urls:
            continue
        if any(title_similarity(title, prev) >= 0.72 for prev in kept_titles):
            continue
        if pillar_counts.get(pillar, 0) >= max_per_pillar:
            continue
        seen_urls.add(url)
        kept_titles.append(title)
        pillar_counts[pillar] = pillar_counts.get(pillar, 0) + 1
        selected.append(item)
        if len(selected) >= max_total:
            break

    return selected


def _make_candidate_id(url: str, index: int) -> str:
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:6]
    return f"c{index + 1}_{digest}"


def build_daily_input(
    candidates: list[dict[str, Any]],
    existing_newsletter: dict[str, Any] | None,
    edition_date: str,
    window_label: str,
    sources_checked: int,
    sources_failed: int,
    snippet_limit: int = 900,
) -> dict[str, Any]:
    compact_candidates = [
        {
            "id": c["id"],
            "title": c["title"],
            "source": c["source"],
            "published_at": c["published_at"],
            "pillar": c["pillar"],
            "snippet": strip_html(c.get("snippet", ""), snippet_limit),
        }
        for c in candidates
    ]

    existing = existing_newsletter or {}

    def _compact_list(section: str) -> list[dict[str, str]]:
        return [
            {
                "id": str(item.get("id", "")),
                "title": str(item.get("title", "")),
                "published_at": str(item.get("published_at", ""))[:10],
            }
            for item in existing.get(section, [])
            if isinstance(item, dict)
        ]

    return {
        "edition_date": edition_date,
        "window_label": window_label,
        "sources_checked": sources_checked,
        "sources_failed": sources_failed,
        "candidates": compact_candidates,
        "current_briefings": {
            "weekly_headline": (existing.get("weekly_briefing") or {}).get("headline", ""),
            "monthly_headline": (existing.get("monthly_briefing") or {}).get("headline", ""),
            "yearly_headline": (existing.get("yearly_briefing") or {}).get("headline", ""),
        },
        "current_week_titles": _compact_list("top_week"),
        "current_month_titles": _compact_list("top_month"),
        "current_year_titles": _compact_list("top_year"),
    }


def fetch_url(url: str, timeout: int = 10) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _enrich_short_snippets(candidates: list[dict[str, Any]], max_fetches: int = 12) -> None:
    fetched = 0
    for item in candidates:
        if fetched >= max_fetches:
            break
        if len(item.get("snippet", "")) >= 300:
            continue
        url = item.get("url", "")
        host = urlparse(url).netloc.lower()
        if not host or "news.google.com" in host:
            continue
        fetched += 1
        try:
            raw_html = fetch_url(url, timeout=6).decode("utf-8", errors="ignore")
            excerpt = extract_paragraphs_from_html(raw_html, max_chars=1000)
            if len(excerpt) > len(item.get("snippet", "")):
                item["snippet"] = excerpt
        except Exception:
            continue


def run_fetch(
    seed: bool = False,
    enrich: bool = True,
    edition_date_override: str | None = None,
    data_dir: Path | None = None,
    site_data_dir: Path | None = None,
) -> dict[str, Any]:
    now = datetime.now(BRT)
    edition_date = edition_date_override or now.strftime("%Y-%m-%d")
    window_hours, window_label = compute_window_hours(now, seed=seed)
    cutoff = now - timedelta(hours=window_hours)

    data_path = data_dir or (ROOT_DIR / "data")
    site_path = site_data_dir or (ROOT_DIR / "site" / "data")
    data_path.mkdir(parents=True, exist_ok=True)

    raw_items: list[dict[str, Any]] = []
    sources_failed = 0
    failure_notes: list[str] = []

    for src in SOURCES:
        try:
            xml_bytes = fetch_url(src["url"], timeout=10)
            parsed = parse_feed_xml(xml_bytes, src)
            for item in parsed:
                dt = parse_iso_datetime(item.get("published_at"))
                if dt is None:
                    item["published_at"] = now.isoformat(timespec="seconds")
                    raw_items.append(item)
                else:
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=BRT)
                    if dt.astimezone(BRT) >= cutoff:
                        raw_items.append(item)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            sources_failed += 1
            failure_notes.append(f"{src['id']}: {exc}")

    if sources_failed == len(SOURCES):
        raise RuntimeError(
            "All news sources failed to respond: " + "; ".join(failure_notes)
        )

    ranked = deduplicate_and_rank(raw_items, now=now, max_total=42, max_per_pillar=10)
    if enrich:
        _enrich_short_snippets(ranked, max_fetches=12)

    for idx, item in enumerate(ranked):
        item["id"] = _make_candidate_id(item["url"], idx)
        item.pop("weight", None)

    archive_file = data_path / "raw_archive.json"
    archive: dict[str, Any] = {"candidates_by_id": {}, "last_run": ""}
    if archive_file.exists():
        try:
            archive = json.loads(archive_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            archive = {"candidates_by_id": {}, "last_run": ""}

    candidates_map = archive.setdefault("candidates_by_id", {})
    for item in ranked:
        candidates_map[item["id"]] = item

    if len(candidates_map) > 600:
        keys = list(candidates_map.keys())[-600:]
        archive["candidates_by_id"] = {k: candidates_map[k] for k in keys}
    archive["last_run"] = now.isoformat(timespec="seconds")
    archive["sources_checked"] = len(SOURCES)
    archive["sources_failed"] = sources_failed
    archive["window_label"] = window_label

    archive_file.write_text(
        json.dumps(archive, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    existing_newsletter = None
    newsletter_file = site_path / "newsletter.json"
    if newsletter_file.exists():
        try:
            existing_newsletter = json.loads(newsletter_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing_newsletter = None

    daily_input = build_daily_input(
        candidates=ranked,
        existing_newsletter=existing_newsletter,
        edition_date=edition_date,
        window_label=window_label,
        sources_checked=len(SOURCES),
        sources_failed=sources_failed,
    )

    input_file = data_path / "daily_input.json"
    input_file.write_text(
        json.dumps(daily_input, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    return {
        "edition_date": edition_date,
        "window_label": window_label,
        "sources_checked": len(SOURCES),
        "sources_failed": sources_failed,
        "candidates_selected": len(ranked),
        "input_file": str(input_file),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch and pre-rank news for Car News")
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Use 30-day window for initial population",
    )
    parser.add_argument(
        "--no-enrich",
        action="store_true",
        help="Skip fetching direct article pages for short RSS snippets",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Override edition date (YYYY-MM-DD)",
    )
    args = parser.parse_args(argv)
    summary = run_fetch(
        seed=args.seed,
        enrich=not args.no_enrich,
        edition_date_override=args.date,
    )
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
