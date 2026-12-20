"""Schema validation rules for Car News newsletter payloads."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlparse

VALID_PILLARS: tuple[str, ...] = (
    "seguros",
    "assistencias",
    "aftermarket",
    "dados-ia",
    "players",
)

PILLAR_LABELS: dict[str, str] = {
    "seguros": "Seguros & Regulação",
    "assistencias": "Assistências & Mobilidade",
    "aftermarket": "Aftermarket & Vidros",
    "dados-ia": "Dados, IA & Insurtech",
    "players": "Players & Mercado",
}

VALID_IMPACTS: tuple[str, ...] = ("alto", "medio", "monitorar")

BRIEFING_KEYS: tuple[str, ...] = (
    "daily_briefing",
    "weekly_briefing",
    "monthly_briefing",
    "yearly_briefing",
)

SECTION_KEYS: tuple[str, ...] = (
    "top_day",
    "top_week",
    "top_month",
    "top_year",
)


def is_valid_http_url(url: Any) -> bool:
    if not isinstance(url, str) or not url.strip():
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def parse_iso_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_briefing(briefing: Any, field_name: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(briefing, dict):
        return [f"{field_name}: must be an object"]

    if not _is_non_empty_str(briefing.get("headline")):
        errors.append(f"{field_name}.headline: must be a non-empty string")

    paragraphs = briefing.get("summary_paragraphs")
    if not isinstance(paragraphs, list) or not paragraphs or not all(
        _is_non_empty_str(p) for p in paragraphs
    ):
        errors.append(
            f"{field_name}.summary_paragraphs: must be a non-empty list of strings"
        )

    takeaways = briefing.get("key_takeaways")
    if not isinstance(takeaways, list) or not takeaways or not all(
        _is_non_empty_str(t) for t in takeaways
    ):
        errors.append(
            f"{field_name}.key_takeaways: must be a non-empty list of strings"
        )

    radar_alert = briefing.get("radar_alert")
    if radar_alert is not None:
        if not isinstance(radar_alert, dict):
            errors.append(f"{field_name}.radar_alert: must be an object or null")
        else:
            if not _is_non_empty_str(radar_alert.get("label")):
                errors.append(
                    f"{field_name}.radar_alert.label: must be a non-empty string"
                )
            if not _is_non_empty_str(radar_alert.get("text")):
                errors.append(
                    f"{field_name}.radar_alert.text: must be a non-empty string"
                )

    return errors


def validate_news_item(item: Any, section: str, index: int) -> list[str]:
    prefix = f"{section}[{index}]"
    if not isinstance(item, dict):
        return [f"{prefix}: must be an object"]

    errors: list[str] = []
    for req in ("id", "title", "source", "summary"):
        if not _is_non_empty_str(item.get(req)):
            errors.append(f"{prefix}.{req}: must be a non-empty string")

    body_paragraphs = item.get("body_paragraphs")
    if body_paragraphs is not None:
        if not isinstance(body_paragraphs, list) or not body_paragraphs or not all(
            _is_non_empty_str(p) for p in body_paragraphs
        ):
            errors.append(
                f"{prefix}.body_paragraphs: must be a non-empty list of strings when provided"
            )

    key_facts = item.get("key_facts")
    if key_facts is not None:
        if not isinstance(key_facts, list) or not all(
            _is_non_empty_str(f) for f in key_facts
        ):
            errors.append(f"{prefix}.key_facts: must be a list of strings when provided")

    if not is_valid_http_url(item.get("url")):
        errors.append(f"{prefix}.url: must be a valid http(s) URL")

    if parse_iso_datetime(item.get("published_at")) is None:
        errors.append(f"{prefix}.published_at: must be a valid ISO-8601 date/datetime")

    if item.get("pillar") not in VALID_PILLARS:
        errors.append(
            f"{prefix}.pillar: must be one of {', '.join(VALID_PILLARS)}"
        )

    if item.get("impact_level") not in VALID_IMPACTS:
        errors.append(
            f"{prefix}.impact_level: must be one of {', '.join(VALID_IMPACTS)}"
        )

    if section == "top_day":
        if not _is_non_empty_str(item.get("sector_impact")):
            errors.append(f"{prefix}.sector_impact: must be a non-empty string")
    else:
        if not _is_non_empty_str(item.get("highlight_reason")):
            errors.append(f"{prefix}.highlight_reason: must be a non-empty string")

    return errors


def validate_newsletter(payload: Any) -> list[str]:
    if not isinstance(payload, dict):
        return ["root: payload must be an object"]

    errors: list[str] = []
    meta = payload.get("meta")
    if not isinstance(meta, dict):
        errors.append("meta: must be an object")
    else:
        for req in ("brand", "edition_date", "generated_at", "window_label"):
            if not _is_non_empty_str(meta.get(req)):
                errors.append(f"meta.{req}: must be a non-empty string")
        if parse_iso_datetime(meta.get("edition_date")) is None:
            errors.append("meta.edition_date: must be YYYY-MM-DD")
        if parse_iso_datetime(meta.get("generated_at")) is None:
            errors.append("meta.generated_at: must be ISO-8601 datetime")
        if not isinstance(meta.get("edition_number"), int) or meta["edition_number"] < 1:
            errors.append("meta.edition_number: must be an integer >= 1")

    for key in BRIEFING_KEYS:
        errors.extend(validate_briefing(payload.get(key), key))

    for section in SECTION_KEYS:
        items = payload.get(section)
        if not isinstance(items, list):
            errors.append(f"{section}: must be a list")
            continue
        for idx, item in enumerate(items):
            errors.extend(validate_news_item(item, section, idx))

    return errors
