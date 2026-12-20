import unittest
from datetime import datetime, timedelta, timezone

from scripts.fetch_news import (
    build_daily_input,
    canonicalize_url,
    compute_window_hours,
    deduplicate_and_rank,
    parse_feed_xml,
    strip_html,
    title_similarity,
)
from scripts.sources import SOURCES

BRT = timezone(timedelta(hours=-3))

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Feed Exemplo</title>
    <item>
      <title>SUSEP publica nova regra para seguro auto - Sonho Seguro</title>
      <link>https://www.sonhoseguro.com.br/noticia-1/?utm_source=rss&amp;utm_medium=feed</link>
      <pubDate>Sat, 19 Dec 2026 14:30:00 GMT</pubDate>
      <description>&lt;p&gt;A &lt;b&gt;SUSEP&lt;/b&gt; atualizou normas de sinistralidade para seguradoras.&lt;/p&gt;</description>
      <source url="https://www.sonhoseguro.com.br">Sonho Seguro</source>
    </item>
  </channel>
</rss>
""".encode("utf-8")

SAMPLE_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Portal Auto</title>
  <entry>
    <title>Mercado de vidros automotivos cresce com sensores ADAS</title>
    <link href="https://portalauto.com.br/adas-vidros/" />
    <updated>2026-12-19T12:00:00-03:00</updated>
    <summary>Demanda por calibração de para-brisas com ADAS acelera no aftermarket.</summary>
  </entry>
</feed>
""".encode("utf-8")


class TestFetchNews(unittest.TestCase):
    def test_sources_include_grupo_autoglass_neutrally(self):
        player_urls = [s["url"] for s in SOURCES if s["pillar"] == "players"]
        self.assertTrue(
            any("Grupo+Autoglass" in u or "Autoglass" in u for u in player_urls)
        )

    def test_canonicalize_url_removes_tracking_and_trailing_slash(self):
        url = "https://example.com/news/item/?utm_source=a&id=42&fbclid=xyz#top"
        self.assertEqual(canonicalize_url(url), "https://example.com/news/item?id=42")

    def test_strip_html_and_truncate(self):
        raw = "<p>Texto <b>muito</b> longo " + ("palavra " * 40) + "</p>"
        cleaned = strip_html(raw, max_len=180)
        self.assertNotIn("<", cleaned)
        self.assertLessEqual(len(cleaned), 180)

    def test_parse_rss_and_atom(self):
        rss_items = parse_feed_xml(
            SAMPLE_RSS,
            {"id": "gn", "name": "Google News", "pillar": "seguros", "weight": 1.2},
        )
        self.assertEqual(len(rss_items), 1)
        self.assertEqual(rss_items[0]["source"], "Sonho Seguro")
        self.assertEqual(
            rss_items[0]["title"], "SUSEP publica nova regra para seguro auto"
        )
        self.assertNotIn("utm_source", rss_items[0]["url"])

        atom_items = parse_feed_xml(
            SAMPLE_ATOM,
            {"id": "auto", "name": "Portal Auto", "pillar": "aftermarket", "weight": 1.3},
        )
        self.assertEqual(len(atom_items), 1)
        self.assertEqual(atom_items[0]["source"], "Portal Auto")
        self.assertIn("ADAS", atom_items[0]["snippet"])

    def test_window_hours_monday_vs_weekday_vs_seed(self):
        monday = datetime(2026, 12, 21, 7, 0, tzinfo=BRT)
        tuesday = datetime(2026, 12, 22, 7, 0, tzinfo=BRT)
        self.assertEqual(compute_window_hours(monday)[0], 96)
        self.assertEqual(compute_window_hours(tuesday)[0], 48)
        self.assertEqual(compute_window_hours(tuesday, seed=True)[0], 720)

    def test_dedup_and_balanced_caps(self):
        now = datetime(2026, 12, 20, 7, 0, tzinfo=BRT)
        items = []
        # Two near-duplicate headlines from different portals
        items.append(
            {
                "title": "SUSEP aprova resolução para sinistralidade no seguro auto",
                "url": "https://a.com/1",
                "source": "Portal A",
                "published_at": (now - timedelta(hours=2)).isoformat(),
                "pillar": "seguros",
                "snippet": "Regra entra em vigor no próximo mês.",
                "weight": 1.3,
            }
        )
        items.append(
            {
                "title": "SUSEP aprova resolução para sinistralidade no seguro auto no Brasil",
                "url": "https://b.com/2",
                "source": "Portal B",
                "published_at": (now - timedelta(hours=3)).isoformat(),
                "pillar": "seguros",
                "snippet": "Regra entra em vigor no próximo mês.",
                "weight": 1.1,
            }
        )
        # 10 distinct items in one pillar should cap at 6
        distinct_topics = [
            "Open Insurance amplia compartilhamento de dados entre seguradoras",
            "Detecção de fraude automotiva avança com visão computacional",
            "Telemetria embarcada reduz custo de apólices para frotas pesadas",
            "Modelos preditivos aceleram precificação de risco climático",
            "Startup paulista capta rodada para automação de vistoria digital",
            "Analytics em tempo real melhora SLA de centrais de assistência",
            "Seguradoras adotam agentes generativos no atendimento de sinistros",
            "Governança de dados ganha prioridade na agenda de executivos",
            "Sensores IoT residenciais reduzem acionamentos emergenciais",
            "Plataforma integra APIs de oficinas para orçamento instantâneo",
        ]
        for i, topic in enumerate(distinct_topics):
            items.append(
                {
                    "title": topic,
                    "url": f"https://c.com/{i}",
                    "source": "Portal C",
                    "published_at": (now - timedelta(hours=i + 1)).isoformat(),
                    "pillar": "dados-ia",
                    "snippet": "Solução usa inteligência artificial.",
                    "weight": 1.2,
                }
            )
        ranked = deduplicate_and_rank(items, now=now, max_total=24, max_per_pillar=6)
        seguros_count = sum(1 for x in ranked if x["pillar"] == "seguros")
        dados_count = sum(1 for x in ranked if x["pillar"] == "dados-ia")
        self.assertEqual(seguros_count, 1)
        self.assertEqual(dados_count, 6)
        self.assertGreaterEqual(
            title_similarity(items[0]["title"], items[1]["title"]), 0.72
        )

    def test_build_daily_input_is_compact_without_urls(self):
        candidates = [
            {
                "id": "c1",
                "title": "Notícia teste",
                "source": "CQCS",
                "url": "https://cqcs.com.br/long-url-should-not-appear",
                "published_at": "2026-12-19T12:00:00-03:00",
                "pillar": "seguros",
                "snippet": "A" * 250,
            }
        ]
        existing = {
            "weekly_briefing": {"headline": "Semana forte"},
            "monthly_briefing": {"headline": "Mês aquecido"},
            "yearly_briefing": {"headline": "Ano de transformação"},
            "top_week": [{"id": "w1", "title": "Item semana", "published_at": "2026-12-18"}],
            "top_month": [{"id": "m1", "title": "Item mês", "published_at": "2026-12-01"}],
            "top_year": [{"id": "y1", "title": "Item ano", "published_at": "2026-06-15"}],
        }
        payload = build_daily_input(
            candidates=candidates,
            existing_newsletter=existing,
            edition_date="2026-12-20",
            window_label="Últimas 48 horas",
            sources_checked=18,
            sources_failed=0,
            snippet_limit=180,
        )
        self.assertNotIn("url", payload["candidates"][0])
        self.assertLessEqual(len(payload["candidates"][0]["snippet"]), 180)
        self.assertEqual(payload["current_briefings"]["weekly_headline"], "Semana forte")
        self.assertEqual(len(payload["current_year_titles"]), 1)

    def test_extract_paragraphs_from_html_filters_boilerplate(self):
        from scripts.fetch_news import extract_paragraphs_from_html

        sample_html = (
            "<html><body><nav><p>Menu curto</p></nav>"
            "<article><p>A SUSEP divulgou dados consolidados sobre sinistralidade no seguro auto brasileiro ao longo do último trimestre.</p>"
            "<p>Segundo o relatório, o volume de indenizações cresceu nas regiões metropolitanas com destaque para vidros e reparos rápidos.</p>"
            "<p>Utilizamos cookies e política de privacidade para melhorar sua navegação neste portal.</p></article></body></html>"
        )
        excerpt = extract_paragraphs_from_html(sample_html, max_chars=500)
        self.assertIn("SUSEP divulgou dados", excerpt)
        self.assertIn("volume de indenizações", excerpt)
        self.assertNotIn("cookies", excerpt)


if __name__ == "__main__":
    unittest.main()
