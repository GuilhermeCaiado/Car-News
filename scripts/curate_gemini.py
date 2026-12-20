"""Cloud editorial curator for Car News using the official Google GenAI SDK.

Reads data/daily_input.json, calls Gemini (gemini-3.8-flash with fallback to
gemini-3.5-flash-lite) via the Interactions API with strict JSON Schema output,
validates the merged edition in memory before writing data/daily_delta.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.publish_edition import merge_edition  # noqa: E402
from scripts.schema import VALID_IMPACTS, VALID_PILLARS  # noqa: E402

DEFAULT_MODELS: tuple[str, ...] = ("gemini-3.8-flash", "gemini-3.5-flash-lite")

BRIEFING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "headline": {"type": "string"},
        "summary_paragraphs": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 2,
        },
        "key_takeaways": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 3,
        },
        "radar_alert": {
            "type": ["object", "null"],
            "properties": {
                "label": {"type": "string"},
                "text": {"type": "string"},
            },
            "required": ["label", "text"],
        },
    },
    "required": ["headline", "summary_paragraphs", "key_takeaways", "radar_alert"],
}

DELTA_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "edition_date": {"type": "string"},
        "daily_briefing": BRIEFING_SCHEMA,
        "weekly_briefing": {
            "anyOf": [BRIEFING_SCHEMA, {"type": "null"}],
        },
        "monthly_briefing": {
            "anyOf": [BRIEFING_SCHEMA, {"type": "null"}],
        },
        "yearly_briefing": {
            "anyOf": [BRIEFING_SCHEMA, {"type": "null"}],
        },
        "top_day": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string"},
                    "pillar": {"type": "string", "enum": list(VALID_PILLARS)},
                    "impact_level": {"type": "string", "enum": list(VALID_IMPACTS)},
                    "summary": {"type": "string"},
                    "body_paragraphs": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 2,
                    },
                    "key_facts": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "sector_impact": {"type": "string"},
                },
                "required": [
                    "candidate_id",
                    "pillar",
                    "impact_level",
                    "summary",
                    "body_paragraphs",
                    "key_facts",
                    "sector_impact",
                ],
            },
        },
        "promote_to_week": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string"},
                    "highlight_reason": {"type": "string"},
                },
                "required": ["candidate_id", "highlight_reason"],
            },
        },
        "promote_to_month": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string"},
                    "highlight_reason": {"type": "string"},
                },
                "required": ["candidate_id", "highlight_reason"],
            },
        },
        "promote_to_year": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string"},
                    "highlight_reason": {"type": "string"},
                },
                "required": ["candidate_id", "highlight_reason"],
            },
        },
    },
    "required": [
        "edition_date",
        "daily_briefing",
        "weekly_briefing",
        "monthly_briefing",
        "yearly_briefing",
        "top_day",
        "promote_to_week",
        "promote_to_month",
        "promote_to_year",
    ],
}

SYSTEM_INSTRUCTION = """Você é o editor-chefe do jornal digital Car News, especializado em inteligência de mercado no Brasil sobre seguros (SUSEP/CNseg), assistências 24h, aftermarket automotivo e vidros, dados/IA/insurtech e movimentações de grandes players do setor.

REGRAS EDITORIAIS OBRIGATÓRIAS:
1. Idioma: português brasileiro (pt-BR), tom jornalístico factual, analítico e direto no estilo The New York Times.
2. Marca estritamente neutra: "Car News". Nunca mencione empresas empregadoras internas nem escreva como se o jornal pertencesse a alguma empresa específica.
3. Fidelidade factual: use APENAS fatos, números e entidades presentes nos candidatos fornecidos. NUNCA invente estatísticas, percentuais, valores ou citações.
4. Use EXATAMENTE os valores de `id` dos candidatos recebidos no campo `candidate_id`. Nunca crie IDs inexistentes.
5. Volume e profundidade: selecione pelo menos 20 reportagens relevantes em `top_day` (ou todas as notícias relevantes disponíveis se houver menos de 20 após descartar ruído/duplicatas). Cada item deve conter:
   - `summary`: lead jornalístico claro (2 frases).
   - `body_paragraphs`: 2 a 3 parágrafos completos permitindo ao leitor entender toda a notícia sem precisar sair do site.
   - `key_facts`: 2 a 4 fatos/números objetivos extraídos da notícia (ou lista vazia se não houver números).
   - `sector_impact`: análise concisa do impacto para operações, sinistralidade, pós-venda ou estratégia de dados.
6. Promoções e briefings móveis:
   - Promova para `promote_to_week`, `promote_to_month` ou `promote_to_year` apenas notícias novas que realmente superem ou complementem a lista existente.
   - Defina `weekly_briefing`, `monthly_briefing` e `yearly_briefing` como `null` para preservar os resumos existentes, EXCETO quando houver promoção relevante para o respectivo período (ou sexta-feira para `weekly_briefing`).
7. Responda exclusivamente com JSON válido aderente ao schema solicitado."""


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def build_prompt(daily_input: dict[str, Any], retry_feedback: str | None = None) -> str:
    payload_str = json.dumps(daily_input, ensure_ascii=False, indent=2)
    prompt = (
        "A seguir está o arquivo `daily_input.json` coletado hoje. "
        "Produza o JSON `daily_delta.json` da edição seguindo todas as regras editoriais.\n\n"
        f"{payload_str}"
    )
    if retry_feedback:
        prompt += (
            "\n\nA tentativa anterior falhou na validação com os seguintes erros. "
            "Corrija todos eles mantendo apenas `candidate_id` presentes na lista `candidates`:\n"
            f"{retry_feedback}"
        )
    return prompt


def _default_invoke(model: str, prompt: str) -> str:
    from google import genai  # imported lazily so stdlib unit tests run without SDK

    client = genai.Client()
    interaction = client.interactions.create(
        model=model,
        system_instruction=SYSTEM_INSTRUCTION,
        input=prompt,
        store=False,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": DELTA_JSON_SCHEMA,
        },
    )
    return interaction.output_text or ""


def curate_with_gemini(
    daily_input: dict[str, Any],
    archive: dict[str, Any],
    existing: dict[str, Any] | None,
    models: tuple[str, ...] = DEFAULT_MODELS,
    invoke_fn: Callable[[str, str], str] = _default_invoke,
) -> dict[str, Any] | None:
    candidates = daily_input.get("candidates") or []
    if len(candidates) < 2:
        return None

    valid_ids = {c["id"] for c in candidates if isinstance(c, dict) and c.get("id")}
    last_error: Exception | None = None

    for model in models:
        retry_feedback: str | None = None
        for attempt in range(2):
            prompt = build_prompt(daily_input, retry_feedback=retry_feedback)
            try:
                raw_text = invoke_fn(model, prompt)
                delta = extract_json_payload(raw_text)

                # Strip hallucinated candidate IDs gracefully if a rare slip occurs on retry
                for key in ("top_day", "promote_to_week", "promote_to_month", "promote_to_year"):
                    items = delta.get(key)
                    if isinstance(items, list):
                        bad = [
                            x.get("candidate_id")
                            for x in items
                            if isinstance(x, dict) and x.get("candidate_id") not in valid_ids
                        ]
                        if bad:
                            raise ValueError(
                                f"Invalid candidate_id(s) in {key}: {', '.join(map(str, bad))}"
                            )

                if not delta.get("top_day"):
                    raise ValueError("top_day must contain at least 1 curated article")

                # Dry-run full merge & schema validation before accepting
                merge_edition(delta=delta, archive=archive, existing=existing)
                return delta
            except (json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
                last_error = exc
                retry_feedback = str(exc)
                if attempt == 0:
                    continue
                break
            except Exception as exc:
                # Transport / quota / model availability error -> try next fallback model
                last_error = exc
                break

    raise RuntimeError(f"Gemini curation failed across models {models}: {last_error}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Curate Car News daily delta using Gemini API")
    parser.add_argument("--input", default="data/daily_input.json")
    parser.add_argument("--archive", default="data/raw_archive.json")
    parser.add_argument("--existing", default="site/data/newsletter.json")
    parser.add_argument("--output", default="data/daily_delta.json")
    parser.add_argument("--model", default=os.environ.get("GEMINI_MODEL", ""))
    args = parser.parse_args(argv)

    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY environment variable is required")

    input_path = ROOT_DIR / args.input
    archive_path = ROOT_DIR / args.archive
    existing_path = ROOT_DIR / args.existing
    output_path = ROOT_DIR / args.output

    daily_input = json.loads(input_path.read_text(encoding="utf-8"))
    archive = (
        json.loads(archive_path.read_text(encoding="utf-8"))
        if archive_path.exists()
        else {"candidates_by_id": {}}
    )
    existing = (
        json.loads(existing_path.read_text(encoding="utf-8"))
        if existing_path.exists()
        else None
    )

    models = (args.model,) + tuple(m for m in DEFAULT_MODELS if m != args.model) if args.model else DEFAULT_MODELS

    delta = curate_with_gemini(
        daily_input=daily_input,
        archive=archive,
        existing=existing,
        models=models,
    )
    if delta is None:
        print(json.dumps({"skipped": True, "reason": "Insufficient fresh candidates"}))
        return 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(delta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "skipped": False,
                "edition_date": delta["edition_date"],
                "top_day_count": len(delta["top_day"]),
                "output": str(output_path),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
