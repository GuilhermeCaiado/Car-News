import unittest

from scripts.schema import (
    VALID_IMPACTS,
    VALID_PILLARS,
    is_valid_http_url,
    validate_newsletter,
)


def make_valid_briefing(headline: str = "Resumo") -> dict:
    return {
        "headline": headline,
        "summary_paragraphs": ["Parágrafo 1 de análise do mercado."],
        "key_takeaways": ["Ponto-chave 1", "Ponto-chave 2"],
        "radar_alert": None,
    }


def make_valid_item(section: str = "top_day") -> dict:
    item = {
        "id": "n1",
        "title": "Sinistralidade de seguro auto recua no trimestre",
        "source": "Sonho Seguro",
        "url": "https://www.sonhoseguro.com.br/exemplo",
        "published_at": "2026-12-19T10:00:00-03:00",
        "pillar": "seguros",
        "impact_level": "alto",
        "summary": "Resumo objetivo da notícia.",
    }
    if section == "top_day":
        item["sector_impact"] = "Melhora margem técnica e reduz pressão de custos."
    else:
        item["highlight_reason"] = "Fato relevante que ditou tendência no período."
    return item


def make_valid_newsletter() -> dict:
    return {
        "meta": {
            "brand": "Car News",
            "edition_date": "2026-12-19",
            "edition_number": 1,
            "generated_at": "2026-12-19T07:00:00-03:00",
            "window_label": "Últimas 36 horas",
            "sources_checked": 14,
            "sources_failed": 0,
        },
        "daily_briefing": make_valid_briefing("Resumo do Dia"),
        "weekly_briefing": make_valid_briefing("Resumo da Semana"),
        "monthly_briefing": make_valid_briefing("Resumo do Mês"),
        "yearly_briefing": make_valid_briefing("Resumo do Ano"),
        "top_day": [make_valid_item("top_day")],
        "top_week": [make_valid_item("top_week")],
        "top_month": [make_valid_item("top_month")],
        "top_year": [make_valid_item("top_year")],
    }


class TestSchema(unittest.TestCase):
    def test_valid_newsletter_passes(self):
        errors = validate_newsletter(make_valid_newsletter())
        self.assertEqual(errors, [])

    def test_invalid_url_rejected(self):
        self.assertFalse(is_valid_http_url("javascript:alert(1)"))
        self.assertFalse(is_valid_http_url(""))
        self.assertFalse(is_valid_http_url("ftp://example.com/a"))
        self.assertTrue(is_valid_http_url("https://example.com/news"))
        self.assertTrue(is_valid_http_url("http://example.com/news"))

    def test_missing_briefing_or_invalid_pillar_fails(self):
        payload = make_valid_newsletter()
        payload["weekly_briefing"]["headline"] = ""
        payload["top_day"][0]["pillar"] = "desconhecido"
        payload["top_year"][0]["url"] = "ftp://invalido"
        errors = validate_newsletter(payload)
        self.assertGreaterEqual(len(errors), 3)
        self.assertEqual(len(VALID_PILLARS), 5)
        self.assertEqual(len(VALID_IMPACTS), 3)

    def test_radar_alert_validation(self):
        payload = make_valid_newsletter()
        payload["daily_briefing"]["radar_alert"] = {
            "label": "SUSEP",
            "text": "Nova consulta pública publicada.",
        }
        self.assertEqual(validate_newsletter(payload), [])

        payload["daily_briefing"]["radar_alert"] = {"label": "", "text": "Sem rótulo"}
        errors = validate_newsletter(payload)
        self.assertTrue(any("radar_alert" in e for e in errors))

    def test_body_paragraphs_and_key_facts_validation(self):
        payload = make_valid_newsletter()
        payload["top_day"][0]["body_paragraphs"] = [
            "Primeiro parágrafo detalhado da matéria.",
            "Segundo parágrafo com contexto e números.",
        ]
        payload["top_day"][0]["key_facts"] = ["Alta de 21% em SP", "230 corretores"]
        self.assertEqual(validate_newsletter(payload), [])

        payload["top_day"][0]["body_paragraphs"] = []
        errors = validate_newsletter(payload)
        self.assertTrue(any("body_paragraphs" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
