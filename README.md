# Car News

**Jornal Diário · Mobilidade, Seguros, Assistências & Aftermarket Automotivo.**

Portal estático de curadoria editorial em estilo broadsheet (*The New York Times*), atualizado automaticamente na nuvem de segunda a sexta às **07:00 BRT** via GitHub Actions + Gemini API, organizado em quatro recortes temporais — **Último Dia**, **Última Semana**, **Último Mês** e **Último Ano** — todos com **Resumo Executivo** e reportagens completas.

## Estrutura do Projeto

- `scripts/sources.py`: 18 feeds RSS especializados e consultas Google News RSS nos 5 cadernos (`seguros`, `assistencias`, `aftermarket`, `dados-ia`, `players`).
- `scripts/fetch_news.py`: coleta determinística (Python 3.11 stdlib), extração de texto completo das matérias, deduplicação e pré-ranking.
- `scripts/curate_gemini.py`: curador editorial em nuvem via SDK oficial `google-genai` (`gemini-3.8-flash` com fallback `gemini-3.5-flash-lite`) e saída JSON estruturada.
- `scripts/publish_edition.py` & `scripts/schema.py`: merge do delta, expiração automática (`7d`, `30d`, `365d`), validação de schema e geração dos snapshots em `site/data/`.
- `site/`: site estático puro (HTML, CSS, JS) publicado automaticamente no GitHub Pages.
- `.github/workflows/daily-edition.yml`: execução diária na nuvem (10:00 UTC = 07:00 BRT, seg–sex) com commit automático e deploy integrado para o GitHub Pages.
- `.github/workflows/pages.yml`: deploy automático no GitHub Pages para alterações de código/visual enviadas na branch `main`.
- `tests/`: suíte de testes unitários (`unittest`).

## Ativar a Automação 100% na Nuvem (PC Desligado)

1. Gere uma chave gratuita da API do Gemini em [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
2. No repositório no GitHub, acesse **Settings → Secrets and variables → Actions → New repository secret**:
   - **Name**: `GEMINI_API_KEY`
   - **Secret**: cole a chave gerada no Google AI Studio.
3. Em **Actions → Daily Car News Edition (Cloud)**, clique em **Run workflow** para testar na hora (opcionalmente marcando `seed: true` se estiver testando em um fim de semana).
4. A partir daí, o workflow roda automaticamente de **segunda a sexta às 07:00 (horário de Brasília)** sem precisar deixar seu computador ligado.

## Como Rodar Localmente

```powershell
# Rodar testes unitários
python -m unittest discover -s tests -v

# Visualizar o site localmente (http://localhost:8000)
python -m http.server 8000 --directory site

# Sincronizar edições publicadas pela nuvem antes de editar código
git pull origin main
```
