"""Curated RSS and Google News RSS sources for Car News."""

from __future__ import annotations

from urllib.parse import quote_plus


def google_news_rss(query: str) -> str:
    return (
        "https://news.google.com/rss/search"
        f"?q={quote_plus(query)}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
    )


SOURCES: list[dict] = [
    # --- Seguros & Regulação ---
    {
        "id": "sonho-seguro",
        "name": "Sonho Seguro",
        "url": "https://www.sonhoseguro.com.br/feed/",
        "pillar": "seguros",
        "weight": 1.35,
    },
    {
        "id": "revista-apolice",
        "name": "Revista Apólice",
        "url": "https://www.revistaapolice.com.br/feed/",
        "pillar": "seguros",
        "weight": 1.30,
    },
    {
        "id": "cqcs",
        "name": "CQCS",
        "url": "https://cqcs.com.br/feed/",
        "pillar": "seguros",
        "weight": 1.25,
    },
    {
        "id": "gn-susep-seguros",
        "name": "Google News · Seguros & SUSEP",
        "url": google_news_rss(
            'SUSEP OR CNseg OR "seguro auto" OR sinistralidade seguros Brasil'
        ),
        "pillar": "seguros",
        "weight": 1.15,
    },
    # --- Assistências & Mobilidade ---
    {
        "id": "gn-assistencias-24h",
        "name": "Google News · Assistências 24h",
        "url": google_news_rss(
            '"assistência 24h" OR "assistência automotiva" OR "assistência residencial" OR "assistência pet" seguros Brasil'
        ),
        "pillar": "assistencias",
        "weight": 1.30,
    },
    {
        "id": "gn-bpo-frotas",
        "name": "Google News · BPO, Sinistros & Frotas",
        "url": google_news_rss(
            '"gestão de sinistros" OR "carro por assinatura" OR "gestão de frotas" OR BPO seguros Brasil'
        ),
        "pillar": "assistencias",
        "weight": 1.15,
    },
    # --- Aftermarket & Vidros ---
    {
        "id": "gn-vidros-aftermarket",
        "name": "Google News · Vidros & Aftermarket",
        "url": google_news_rss(
            '"vidros automotivos" OR "aftermarket automotivo" OR "autopeças" Brasil'
        ),
        "pillar": "aftermarket",
        "weight": 1.35,
    },
    {
        "id": "gn-reparacao-oficinas",
        "name": "Google News · Reparação & Oficinas",
        "url": google_news_rss(
            '"reparação automotiva" OR "oficinas credenciadas" OR "funilaria e pintura" seguradoras Brasil'
        ),
        "pillar": "aftermarket",
        "weight": 1.20,
    },
    # --- Dados, IA & Insurtech ---
    {
        "id": "gn-insurtech-ia",
        "name": "Google News · Insurtech & IA",
        "url": google_news_rss(
            'insurtech OR "inteligência artificial" seguros Brasil'
        ),
        "pillar": "dados-ia",
        "weight": 1.25,
    },
    {
        "id": "gn-analytics-fraude",
        "name": "Google News · Analytics & Fraude",
        "url": google_news_rss(
            '(analytics OR dados OR "fraude em seguros" OR telemetria) seguradoras Brasil'
        ),
        "pillar": "dados-ia",
        "weight": 1.20,
    },
    # --- Players & Mercado ---
    {
        "id": "gn-players-vidros-auto",
        "name": "Google News · Players Vidros & Pós-Venda",
        "url": google_news_rss(
            '"Grupo Autoglass" OR Autoglass OR Carglass Brasil'
        ),
        "pillar": "players",
        "weight": 1.40,
    },
    {
        "id": "gn-players-assistencia",
        "name": "Google News · Players Assistência",
        "url": google_news_rss(
            '"Europ Assistance" OR "Tempo Assist" OR "Allianz Assistance" OR "IKÉ Assistência" Brasil'
        ),
        "pillar": "players",
        "weight": 1.35,
    },
    {
        "id": "gn-players-seguro-mobilidade",
        "name": "Google News · Players Seguros & Mobilidade",
        "url": google_news_rss(
            '("Porto Seguro" OR "Bradesco Seguros" OR "Tokio Marine" OR Localiza) (assistência OR sinistros OR frotas OR autopeças) Brasil'
        ),
        "pillar": "players",
        "weight": 1.15,
    },
]

PILLAR_KEYWORDS: dict[str, tuple[str, ...]] = {
    "seguros": (
        "susep",
        "cnseg",
        "seguradora",
        "seguro auto",
        "sinistralidade",
        "apólice",
        "corretor",
        "prêmio de seguro",
        "resseguro",
        "seguro residencial",
    ),
    "assistencias": (
        "assistência 24",
        "assistência automotiva",
        "assistência residencial",
        "assistência pet",
        "guincho",
        "reboque",
        "carro por assinatura",
        "gestão de frotas",
        "bpo",
        "sinistro",
    ),
    "aftermarket": (
        "vidro automotivo",
        "vidros automotivos",
        "para-brisa",
        "parabrisa",
        "autopeças",
        "aftermarket",
        "oficina",
        "reparação automotiva",
        "funilaria",
        "retrovisor",
        "adas",
    ),
    "dados-ia": (
        "insurtech",
        "inteligência artificial",
        "analytics",
        "machine learning",
        "fraude",
        "telemetria",
        "dados",
        "precificação",
        "automação",
        "open insurance",
    ),
    "players": (
        "autoglass",
        "grupo autoglass",
        "carglass",
        "europ assistance",
        "tempo assist",
        "allianz assistance",
        "iké",
        "porto seguro",
        "tokio marine",
        "bradesco seguros",
        "localiza",
        "movida",
    ),
}
