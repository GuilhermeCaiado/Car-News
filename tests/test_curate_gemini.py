import json
import unittest

from scripts.curate_gemini import curate_with_gemini, extract_json_payload


def make_briefing(headline: str) -> dict:
    return {
        "headline": headline,
        "summary_paragraphs": ["Parágrafo 1 de síntese.", "Parágrafo 2 de contexto."],
        "key_takeaways": ["Ponto 1", "Ponto 2", "Ponto 3"],
        "radar_alert": None,
    }


def make_fixtures():
    daily_input = {
        "edition_date": "2026-12-21",
        "window_label": "Últimas 48 horas",
        "sources_checked": 18,
        "sources_failed": 0,
        "candidates": [
            {
                "id": "c1_aaa",
                "title": "Seguro Auto avança em SP",
                "source": "CQCS",
                "published_at": "2026-12-21T06:00:00-03:00",
                "pillar": "seguros",
                "snippet": "Alta de 21% no faturamento.",
            },
            {
                "id": "c2_bbb",
                "title": "Grupo Autoglass amplia operação de vidros",
                "source": "Revista Cobertura",
                "published_at": "2026-12-20T18:00:00-03:00",
                "pillar": "players",
                "snippet": "Expansão em centros urbanos.",
            },
        ],
    }
    archive = {
        "sources_checked": 18,
        "sources_failed": 0,
        "window_label": "Últimas 48 horas",
        "candidates_by_id": {
            "c1_aaa": {
                **daily_input["candidates"][0],
                "url": "https://cqcs.com.br/seguro-auto",
            },
            "c2_bbb": {
                **daily_input["candidates"][1],
                "url": "https://revistacobertura.com.br/autoglass",
            },
        },
    }
    existing = {
        "meta": {
            "brand": "Car News",
            "edition_date": "2026-12-20",
            "edition_number": 1,
            "generated_at": "2026-12-20T07:00:00-03:00",
            "window_label": "Últimas 48 horas",
            "sources_checked": 18,
            "sources_failed": 0,
        },
        "daily_briefing": make_briefing("Dia anterior"),
        "weekly_briefing": make_briefing("Semana"),
        "monthly_briefing": make_briefing("Mês"),
        "yearly_briefing": make_briefing("Ano"),
        "top_day": [],
        "top_week": [],
        "top_month": [],
        "top_year": [],
    }
    valid_delta = {
        "edition_date": "2026-12-21",
        "daily_briefing": make_briefing("Novo dia"),
        "weekly_briefing": None,
        "monthly_briefing": None,
        "yearly_briefing": None,
        "top_day": [
            {
                "candidate_id": "c1_aaa",
                "pillar": "seguros",
                "impact_level": "alto",
                "summary": "Seguro Auto avança 21% em SP.",
                "body_paragraphs": ["Parágrafo 1 detalhado.", "Parágrafo 2 de contexto."],
                "key_facts": ["Alta de 21%"],
                "sector_impact": "Aumenta exposição e demanda por assistências.",
            }
        ],
        "promote_to_week": [],
        "promote_to_month": [],
        "promote_to_year": [],
    }
    return daily_input, archive, existing, valid_delta


class TestCurateGemini(unittest.TestCase):
    def test_extract_json_handles_markdown_fences(self):
        raw = "```json\n{\"ok\": true}\n```"
        self.assertEqual(extract_json_payload(raw), {"ok": True})

    def test_retries_when_invalid_candidate_id_returned(self):
        daily_input, archive, existing, valid_delta = make_fixtures()
        bad_delta = json.loads(json.dumps(valid_delta))
        bad_delta["top_day"][0]["candidate_id"] = "c999_inexistente"

        calls = []

        def fake_invoke(model: str, prompt: str) -> str:
            calls.append((model, prompt))
            if len(calls) == 1:
                return json.dumps(bad_delta)
            return json.dumps(valid_delta)

        result = curate_with_gemini(
            daily_input=daily_input,
            archive=archive,
            existing=existing,
            models=("gemini-3.8-flash",),
            invoke_fn=fake_invoke,
        )
        self.assertIsNotNone(result)
        self.assertEqual(len(calls), 2)
        self.assertIn("c999_inexistente", calls[1][1])

    def test_falls_back_to_secondary_model_on_transport_error(self):
        daily_input, archive, existing, valid_delta = make_fixtures()
        tried_models = []

        def fake_invoke(model: str, prompt: str) -> str:
            tried_models.append(model)
            if model == "gemini-3.8-flash":
                raise RuntimeError("503 Service Unavailable")
            return json.dumps(valid_delta)

        result = curate_with_gemini(
            daily_input=daily_input,
            archive=archive,
            existing=existing,
            models=("gemini-3.8-flash", "gemini-3.5-flash-lite"),
            invoke_fn=fake_invoke,
        )
        self.assertIsNotNone(result)
        self.assertEqual(tried_models, ["gemini-3.8-flash", "gemini-3.5-flash-lite"])

    def test_skips_when_insufficient_candidates(self):
        daily_input, archive, existing, _ = make_fixtures()
        daily_input["candidates"] = []
        result = curate_with_gemini(
            daily_input=daily_input,
            archive=archive,
            existing=existing,
            invoke_fn=lambda m, p: "{}",
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
