import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.publish_edition import merge_edition, write_edition_files

BRT = timezone(timedelta(hours=-3))


def make_briefing(title: str) -> dict:
    return {
        "headline": title,
        "summary_paragraphs": [f"Síntese: {title}."],
        "key_takeaways": ["Ponto A", "Ponto B"],
        "radar_alert": None,
    }


def make_archive() -> dict:
    return {
        "sources_checked": 13,
        "sources_failed": 0,
        "window_label": "Últimas 36 horas",
        "candidates_by_id": {
            "c1_aaa": {
                "id": "c1_aaa",
                "title": "SUSEP detalha novas métricas de sinistralidade no seguro auto",
                "source": "Sonho Seguro",
                "url": "https://sonhoseguro.com.br/susep-auto",
                "published_at": "2026-12-20T06:00:00-03:00",
                "pillar": "seguros",
                "snippet": "Resumo curto.",
            },
            "c2_bbb": {
                "id": "c2_bbb",
                "title": "Grupo Autoglass expande centro de calibração ADAS no Sudeste",
                "source": "Automotive Business",
                "url": "https://automotivebusiness.com.br/autoglass-adas",
                "published_at": "2026-12-19T18:00:00-03:00",
                "pillar": "players",
                "snippet": "Expansão de rede.",
            },
        },
    }


class TestPublishEdition(unittest.TestCase):
    def test_merge_resolves_candidates_preserves_briefings_and_expires_old_items(self):
        existing = {
            "meta": {
                "brand": "Car News",
                "edition_date": "2026-12-19",
                "edition_number": 4,
                "generated_at": "2026-12-19T07:00:00-03:00",
                "window_label": "Últimas 36 horas",
                "sources_checked": 13,
                "sources_failed": 0,
            },
            "daily_briefing": make_briefing("Dia anterior"),
            "weekly_briefing": make_briefing("Semana preservada"),
            "monthly_briefing": make_briefing("Mês preservado"),
            "yearly_briefing": make_briefing("Ano preservado"),
            "top_day": [],
            "top_week": [
                {
                    "id": "old_w",
                    "title": "Notícia de 10 dias atrás",
                    "source": "CQCS",
                    "url": "https://cqcs.com.br/old-week",
                    "published_at": "2026-12-09T10:00:00-03:00",
                    "pillar": "seguros",
                    "impact_level": "medio",
                    "summary": "Antiga.",
                    "highlight_reason": "Era destaque.",
                },
                {
                    "id": "fresh_w",
                    "title": "Notícia de 3 dias atrás",
                    "source": "CQCS",
                    "url": "https://cqcs.com.br/fresh-week",
                    "published_at": "2026-12-17T10:00:00-03:00",
                    "pillar": "assistencias",
                    "impact_level": "alto",
                    "summary": "Recente.",
                    "highlight_reason": "Segue relevante.",
                },
            ],
            "top_month": [
                {
                    "id": "old_m",
                    "title": "Notícia de 40 dias atrás",
                    "source": "Apólice",
                    "url": "https://revistaapolice.com.br/old-month",
                    "published_at": "2026-11-05T10:00:00-03:00",
                    "pillar": "seguros",
                    "impact_level": "medio",
                    "summary": "Expirada.",
                    "highlight_reason": "Passou de 30d.",
                }
            ],
            "top_year": [
                {
                    "id": "old_y",
                    "title": "Notícia de 400 dias atrás",
                    "source": "CNseg",
                    "url": "https://cnseg.org.br/old-year",
                    "published_at": "2025-11-01T10:00:00-03:00",
                    "pillar": "seguros",
                    "impact_level": "alto",
                    "summary": "Expirada.",
                    "highlight_reason": "Passou de 365d.",
                },
                {
                    "id": "fresh_y",
                    "title": "Marco de 2026",
                    "source": "CNseg",
                    "url": "https://cnseg.org.br/marco-2026",
                    "published_at": "2026-04-10T10:00:00-03:00",
                    "pillar": "dados-ia",
                    "impact_level": "alto",
                    "summary": "Marco regulatório.",
                    "highlight_reason": "Impacto anual.",
                },
            ],
        }

        delta = {
            "edition_date": "2026-12-20",
            "daily_briefing": make_briefing("Novo dia"),
            "weekly_briefing": None,
            "monthly_briefing": None,
            "yearly_briefing": None,
            "top_day": [
                {
                    "candidate_id": "c1_aaa",
                    "pillar": "seguros",
                    "impact_level": "alto",
                    "summary": "SUSEP detalha novas métricas.",
                    "sector_impact": "Impacta precificação e reservas técnicas.",
                },
                {
                    "candidate_id": "c2_bbb",
                    "pillar": "players",
                    "impact_level": "medio",
                    "summary": "Expansão de rede ADAS.",
                    "sector_impact": "Eleva capacidade de atendimento em vidros com sensores.",
                },
            ],
            "promote_to_week": [
                {
                    "candidate_id": "c1_aaa",
                    "highlight_reason": "Principal anúncio regulatório da semana.",
                }
            ],
            "promote_to_month": [
                {
                    "candidate_id": "c1_aaa",
                    "highlight_reason": "Muda métricas do seguro auto no mês.",
                }
            ],
            "promote_to_year": [],
        }

        result = merge_edition(
            delta=delta,
            archive=make_archive(),
            existing=existing,
            generated_at=datetime(2026, 12, 20, 7, 0, tzinfo=BRT),
        )

        self.assertEqual(result["meta"]["edition_number"], 5)
        self.assertEqual(result["daily_briefing"]["headline"], "Novo dia")
        self.assertEqual(result["weekly_briefing"]["headline"], "Semana preservada")
        self.assertEqual(result["monthly_briefing"]["headline"], "Mês preservado")
        self.assertEqual(result["yearly_briefing"]["headline"], "Ano preservado")

        # Resolved URL from archive
        self.assertEqual(
            result["top_day"][0]["url"], "https://sonhoseguro.com.br/susep-auto"
        )
        # Expired old_w (>7d), kept fresh_w and promoted c1_aaa
        week_urls = [i["url"] for i in result["top_week"]]
        self.assertIn("https://sonhoseguro.com.br/susep-auto", week_urls)
        self.assertIn("https://cqcs.com.br/fresh-week", week_urls)
        self.assertNotIn("https://cqcs.com.br/old-week", week_urls)

        # Expired old_m (>30d), promoted c1_aaa
        month_urls = [i["url"] for i in result["top_month"]]
        self.assertEqual(month_urls, ["https://sonhoseguro.com.br/susep-auto"])

        # Expired old_y (>365d), kept fresh_y
        year_urls = [i["url"] for i in result["top_year"]]
        self.assertEqual(year_urls, ["https://cnseg.org.br/marco-2026"])

    def test_unknown_candidate_id_raises(self):
        delta = {
            "edition_date": "2026-12-20",
            "daily_briefing": make_briefing("Dia"),
            "weekly_briefing": make_briefing("Semana"),
            "monthly_briefing": make_briefing("Mês"),
            "yearly_briefing": make_briefing("Ano"),
            "top_day": [
                {
                    "candidate_id": "nao_existe",
                    "pillar": "seguros",
                    "impact_level": "alto",
                    "summary": "x",
                    "sector_impact": "y",
                }
            ],
            "promote_to_week": [],
            "promote_to_month": [],
            "promote_to_year": [],
        }
        with self.assertRaises(ValueError):
            merge_edition(delta=delta, archive=make_archive(), existing=None)

    def test_write_edition_files_and_index(self):
        delta = {
            "edition_date": "2026-12-20",
            "daily_briefing": make_briefing("Dia 20"),
            "weekly_briefing": make_briefing("Semana"),
            "monthly_briefing": make_briefing("Mês"),
            "yearly_briefing": make_briefing("Ano"),
            "top_day": [
                {
                    "candidate_id": "c1_aaa",
                    "pillar": "seguros",
                    "impact_level": "alto",
                    "summary": "SUSEP detalha novas métricas.",
                    "sector_impact": "Impacto relevante.",
                }
            ],
            "promote_to_week": [
                {
                    "candidate_id": "c1_aaa",
                    "highlight_reason": "Destaque semanal.",
                }
            ],
            "promote_to_month": [
                {
                    "candidate_id": "c2_bbb",
                    "highlight_reason": "Destaque mensal.",
                }
            ],
            "promote_to_year": [
                {
                    "id": "y_seed_1",
                    "title": "Marco anual de seguros",
                    "source": "CNseg",
                    "url": "https://cnseg.org.br/balanco-anual",
                    "published_at": "2026-08-15T10:00:00-03:00",
                    "pillar": "seguros",
                    "impact_level": "alto",
                    "summary": "Setor cresce dois dígitos no acumulado.",
                    "highlight_reason": "Balanço mais expressivo do ano.",
                }
            ],
        }
        edition = merge_edition(delta=delta, archive=make_archive(), existing=None)

        with tempfile.TemporaryDirectory() as tmp:
            site_data = Path(tmp)
            out_path = write_edition_files(edition, site_data)
            self.assertTrue(out_path.exists())
            self.assertTrue((site_data / "editions" / "2026-12-20.json").exists())
            index = json.loads(
                (site_data / "editions_index.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(index["editions"]), 1)
            self.assertEqual(index["editions"][0]["edition_date"], "2026-12-20")


if __name__ == "__main__":
    unittest.main()
