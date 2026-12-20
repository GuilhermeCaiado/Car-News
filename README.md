# Car News

**Radar Diário · Mobilidade, Seguros, Assistências & Aftermarket Automotivo.**

Portal estático de curadoria editorial atualizado automaticamente de segunda a sexta às 07:00 (BRT), organizado em quatro recortes temporais — **Último Dia**, **Última Semana**, **Último Mês** e **Último Ano** — todos com **Resumo Executivo** e lista curada de notícias por pilar.

## Estrutura do Projeto

- `scripts/sources.py`: fontes RSS especializadas e consultas Google News RSS nos 5 pilares (`seguros`, `assistencias`, `aftermarket`, `dados-ia`, `players`).
- `scripts/fetch_news.py`: coleta determinística (Python 3.11 stdlib, zero `pip install`), deduplicação, pré-ranking e geração do payload compacto `data/daily_input.json`.
- `scripts/publish_edition.py`: merge do `data/daily_delta.json`, expiração automática (`7d`, `30d`, `365d`), validação de schema (`scripts/schema.py`), atualização de `site/data/` e commit/push opcional (`--push`).
- `site/`: site estático puro (HTML, CSS, JS) publicado automaticamente no GitHub Pages via `.github/workflows/pages.yml`.
- `tests/`: suíte de testes unitários em `unittest`.

## Como Rodar Localmente

1. Executar os testes unitários:
   ```powershell
   python -m unittest discover -s tests -v
   ```
2. Visualizar o site localmente:
   ```powershell
   python -m http.server 8000 --directory site
   ```
   Abra `http://localhost:8000` no navegador.

3. Rodar uma atualização manual do coletor:
   ```powershell
   python scripts/fetch_news.py
   ```

## Publicação no GitHub Pages

1. Crie um repositório no GitHub (por exemplo, `car-news`).
2. Inicialize o Git local e envie a branch `main`:
   ```powershell
   git init -b main
   git add .
   git commit -m "feat: initial Car News portal"
   git remote add origin https://github.com/SEU_USUARIO/car-news.git
   git push -u origin main
   ```
3. No GitHub, acesse **Settings → Pages → Build and deployment → Source** e selecione **GitHub Actions**.
4. A cada `git push` em `main` (inclusive os pushes automáticos das 07:00), o workflow `.github/workflows/pages.yml` publica a pasta `site/` automaticamente.
