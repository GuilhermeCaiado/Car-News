(function () {
  "use strict";

  const PILLAR_LABELS = {
    seguros: "Seguros & Regulação",
    assistencias: "Assistências & Mobilidade",
    aftermarket: "Aftermarket & Vidros",
    "dados-ia": "Dados, IA & Insurtech",
    players: "Players & Mercado",
  };

  const IMPACT_LABELS = {
    alto: "Alto Impacto",
    medio: "Médio",
    monitorar: "Monitorar",
  };

  const TAB_CONFIG = {
    day: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMO DIA",
      sectionTitle: "Melhores do Último Dia",
      briefingKey: "daily_briefing",
      itemsKey: "top_day",
      insightLabel: "Impacto no Setor",
      insightField: "sector_impact",
    },
    week: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMA SEMANA",
      sectionTitle: "Maiores da Última Semana",
      briefingKey: "weekly_briefing",
      itemsKey: "top_week",
      insightLabel: "Por que marcou a semana",
      insightField: "highlight_reason",
    },
    month: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMO MÊS",
      sectionTitle: "Maiores do Último Mês",
      briefingKey: "monthly_briefing",
      itemsKey: "top_month",
      insightLabel: "Por que marcou o mês",
      insightField: "highlight_reason",
    },
    year: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMO ANO",
      sectionTitle: "Maiores Marcos do Último Ano",
      briefingKey: "yearly_briefing",
      itemsKey: "top_year",
      insightLabel: "Por que marcou o ano",
      insightField: "highlight_reason",
    },
  };

  const state = {
    edition: null,
    activeTab: "day",
    activePillar: "all",
    highImpactOnly: false,
    query: "",
  };

  const els = {
    editionBadge: document.getElementById("editionBadge"),
    editionSelect: document.getElementById("editionSelect"),
    searchInput: document.getElementById("searchInput"),
    themeToggle: document.getElementById("themeToggle"),
    tabs: Array.from(document.querySelectorAll(".timeframe-tab")),
    counts: {
      day: document.getElementById("count-day"),
      week: document.getElementById("count-week"),
      month: document.getElementById("count-month"),
      year: document.getElementById("count-year"),
    },
    briefingEyebrow: document.getElementById("briefingEyebrow"),
    briefingWindow: document.getElementById("briefingWindow"),
    briefingHeadline: document.getElementById("briefingHeadline"),
    briefingParagraphs: document.getElementById("briefingParagraphs"),
    radarAlert: document.getElementById("radarAlert"),
    radarAlertLabel: document.getElementById("radarAlertLabel"),
    radarAlertText: document.getElementById("radarAlertText"),
    takeawaysList: document.getElementById("takeawaysList"),
    telemetryUpdated: document.getElementById("telemetryUpdated"),
    telemetrySources: document.getElementById("telemetrySources"),
    telemetryCount: document.getElementById("telemetryCount"),
    pillarChips: Array.from(document.querySelectorAll("#pillarChips .chip")),
    highImpactToggle: document.getElementById("highImpactToggle"),
    sectionTitle: document.getElementById("sectionTitle"),
    resultsMeta: document.getElementById("resultsMeta"),
    newsGrid: document.getElementById("newsGrid"),
    emptyState: document.getElementById("emptyState"),
    emptyTitle: document.getElementById("emptyTitle"),
    resetFiltersBtn: document.getElementById("resetFiltersBtn"),
  };

  function isSafeHttpUrl(raw) {
    try {
      const parsed = new URL(raw);
      return parsed.protocol === "https:" || parsed.protocol === "http:";
    } catch {
      return false;
    }
  }

  function formatDateShort(isoString) {
    if (!isoString) return "";
    const parsed = new Date(isoString.length === 10 ? isoString + "T12:00:00-03:00" : isoString);
    if (Number.isNaN(parsed.getTime())) return isoString.slice(0, 10);
    return new Intl.DateTimeFormat("pt-BR", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    })
      .format(parsed)
      .replace(".", "");
  }

  function formatTimestampBRT(isoString) {
    if (!isoString) return "—";
    const parsed = new Date(isoString);
    if (Number.isNaN(parsed.getTime())) return isoString;
    const datePart = new Intl.DateTimeFormat("pt-BR", {
      day: "2-digit",
      month: "short",
    })
      .format(parsed)
      .replace(".", "");
    const timePart = new Intl.DateTimeFormat("pt-BR", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(parsed);
    return `${datePart} · ${timePart} BRT`;
  }

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function renderEditionMeta() {
    const meta = state.edition.meta || {};
    const num = String(meta.edition_number || 1).padStart(2, "0");
    const dateStr = formatDateShort(meta.edition_date);
    els.editionBadge.textContent = `Edição #${num} · ${dateStr}`;
    els.telemetryUpdated.textContent = formatTimestampBRT(meta.generated_at);
    const checked = meta.sources_checked || 0;
    els.telemetrySources.textContent = checked > 0 ? `${checked} feeds` : "Curadoria";

    els.counts.day.textContent = String((state.edition.top_day || []).length);
    els.counts.week.textContent = String((state.edition.top_week || []).length);
    els.counts.month.textContent = String((state.edition.top_month || []).length);
    els.counts.year.textContent = String((state.edition.top_year || []).length);
  }

  function renderBriefing() {
    const cfg = TAB_CONFIG[state.activeTab];
    const briefing = state.edition[cfg.briefingKey] || {};
    const items = state.edition[cfg.itemsKey] || [];
    const meta = state.edition.meta || {};

    els.briefingEyebrow.textContent = cfg.eyebrow;
    els.briefingWindow.textContent =
      state.activeTab === "day"
        ? meta.window_label || "Último dia útil"
        : state.activeTab === "week"
        ? "Janela móvel · 7 dias"
        : state.activeTab === "month"
        ? "Janela móvel · 30 dias"
        : "Janela móvel · 12 meses";

    els.briefingHeadline.textContent = briefing.headline || "Síntese indisponível";

    clearNode(els.briefingParagraphs);
    (briefing.summary_paragraphs || []).forEach(function (text) {
      const p = document.createElement("p");
      p.textContent = text;
      els.briefingParagraphs.appendChild(p);
    });

    if (briefing.radar_alert && briefing.radar_alert.label && briefing.radar_alert.text) {
      els.radarAlert.hidden = false;
      els.radarAlertLabel.textContent = briefing.radar_alert.label;
      els.radarAlertText.textContent = briefing.radar_alert.text;
    } else {
      els.radarAlert.hidden = true;
    }

    clearNode(els.takeawaysList);
    (briefing.key_takeaways || []).forEach(function (point) {
      const li = document.createElement("li");
      li.textContent = point;
      els.takeawaysList.appendChild(li);
    });

    els.telemetryCount.textContent = `${items.length} notícias`;
  }

  function buildNewsCard(item, cfg) {
    const article = document.createElement("article");
    article.className = "news-card";

    const topBlock = document.createElement("div");

    const metaTop = document.createElement("div");
    metaTop.className = "card-meta-top";

    const badgeRow = document.createElement("div");
    badgeRow.className = "badge-row";

    const pillarBadge = document.createElement("span");
    const pillarSlug = PILLAR_LABELS[item.pillar] ? item.pillar : "seguros";
    pillarBadge.className = `pillar-badge pillar-${pillarSlug}`;
    pillarBadge.textContent = PILLAR_LABELS[pillarSlug];
    badgeRow.appendChild(pillarBadge);

    const impactSlug = IMPACT_LABELS[item.impact_level] ? item.impact_level : "medio";
    const impactBadge = document.createElement("span");
    impactBadge.className = `impact-badge impact-${impactSlug}`;
    impactBadge.textContent = IMPACT_LABELS[impactSlug];
    badgeRow.appendChild(impactBadge);

    metaTop.appendChild(badgeRow);

    const sourceDate = document.createElement("span");
    sourceDate.className = "card-source-date";
    sourceDate.textContent = `${item.source || "Fonte"} · ${formatDateShort(item.published_at)}`;
    metaTop.appendChild(sourceDate);

    topBlock.appendChild(metaTop);

    const h3 = document.createElement("h3");
    h3.className = "card-title";
    if (isSafeHttpUrl(item.url)) {
      const link = document.createElement("a");
      link.className = "card-title-link";
      link.href = item.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = item.title || "Sem título";

      const arrow = document.createElement("span");
      arrow.className = "external-arrow";
      arrow.setAttribute("aria-hidden", "true");
      arrow.textContent = "↗";
      link.appendChild(arrow);

      h3.appendChild(link);
    } else {
      h3.textContent = item.title || "Sem título";
    }
    topBlock.appendChild(h3);

    const summary = document.createElement("p");
    summary.className = "card-summary";
    summary.textContent = item.summary || "";
    topBlock.appendChild(summary);

    article.appendChild(topBlock);

    const insightText = item[cfg.insightField] || item.sector_impact || item.highlight_reason;
    if (insightText) {
      const insight = document.createElement("div");
      insight.className = "card-insight";

      const label = document.createElement("span");
      label.className = "card-insight-label";
      label.textContent = cfg.insightLabel;

      const text = document.createElement("p");
      text.className = "card-insight-text";
      text.textContent = insightText;

      insight.appendChild(label);
      insight.appendChild(text);
      article.appendChild(insight);
    }

    return article;
  }

  function renderNewsList() {
    const cfg = TAB_CONFIG[state.activeTab];
    const allItems = state.edition[cfg.itemsKey] || [];
    const normalizedQuery = state.query.trim().toLowerCase();

    const filtered = allItems.filter(function (item) {
      if (state.activePillar !== "all" && item.pillar !== state.activePillar) {
        return false;
      }
      if (state.highImpactOnly && item.impact_level !== "alto") {
        return false;
      }
      if (normalizedQuery) {
        const blob = [
          item.title,
          item.summary,
          item.source,
          item.sector_impact,
          item.highlight_reason,
          PILLAR_LABELS[item.pillar],
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        if (!blob.includes(normalizedQuery)) {
          return false;
        }
      }
      return true;
    });

    els.sectionTitle.textContent = cfg.sectionTitle;
    els.resultsMeta.textContent =
      filtered.length === allItems.length
        ? `${allItems.length} notícias`
        : `${filtered.length} de ${allItems.length} notícias`;

    clearNode(els.newsGrid);
    if (filtered.length === 0) {
      els.emptyState.hidden = false;
      els.emptyTitle.textContent =
        allItems.length === 0
          ? "Ainda não há notícias registradas neste período."
          : "Nenhuma notícia encontrada com os filtros atuais.";
      return;
    }

    els.emptyState.hidden = true;
    const frag = document.createDocumentFragment();
    filtered.forEach(function (item) {
      frag.appendChild(buildNewsCard(item, cfg));
    });
    els.newsGrid.appendChild(frag);
  }

  function renderAll() {
    if (!state.edition) return;
    renderEditionMeta();
    renderBriefing();
    renderNewsList();
  }

  async function loadEdition(path) {
    const cacheBust = `?v=${Date.now()}`;
    const res = await fetch(`${path}${cacheBust}`, { cache: "no-store" });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    state.edition = await res.json();
    renderAll();
  }

  async function loadEditionsIndex() {
    try {
      const res = await fetch(`data/editions_index.json?v=${Date.now()}`, {
        cache: "no-store",
      });
      if (!res.ok) return;
      const data = await res.json();
      const editions = data.editions || [];
      clearNode(els.editionSelect);

      const latestOpt = document.createElement("option");
      latestOpt.value = "data/newsletter.json";
      latestOpt.textContent = "Edição mais recente";
      els.editionSelect.appendChild(latestOpt);

      editions.forEach(function (ed) {
        const opt = document.createElement("option");
        opt.value = ed.file;
        const num = String(ed.edition_number || 1).padStart(2, "0");
        opt.textContent = `#${num} · ${formatDateShort(ed.edition_date)}`;
        els.editionSelect.appendChild(opt);
      });
    } catch {
      // Optional archive index — fail silently
    }
  }

  function bindEvents() {
    els.tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        state.activeTab = tab.dataset.tab;
        els.tabs.forEach(function (btn) {
          const active = btn.dataset.tab === state.activeTab;
          btn.classList.toggle("is-active", active);
          btn.setAttribute("aria-selected", String(active));
        });
        renderBriefing();
        renderNewsList();
      });
    });

    els.pillarChips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        state.activePillar = chip.dataset.pillar;
        els.pillarChips.forEach(function (c) {
          c.classList.toggle("is-active", c.dataset.pillar === state.activePillar);
        });
        renderNewsList();
      });
    });

    els.highImpactToggle.addEventListener("click", function () {
      state.highImpactOnly = !state.highImpactOnly;
      els.highImpactToggle.classList.toggle("is-active", state.highImpactOnly);
      els.highImpactToggle.setAttribute("aria-pressed", String(state.highImpactOnly));
      renderNewsList();
    });

    els.searchInput.addEventListener("input", function (event) {
      state.query = event.target.value;
      renderNewsList();
    });

    els.resetFiltersBtn.addEventListener("click", function () {
      state.activePillar = "all";
      state.highImpactOnly = false;
      state.query = "";
      els.searchInput.value = "";
      els.highImpactToggle.classList.remove("is-active");
      els.highImpactToggle.setAttribute("aria-pressed", "false");
      els.pillarChips.forEach(function (c) {
        c.classList.toggle("is-active", c.dataset.pillar === "all");
      });
      renderNewsList();
    });

    els.editionSelect.addEventListener("change", function (event) {
      loadEdition(event.target.value).catch(showLoadError);
    });

    els.themeToggle.addEventListener("click", function () {
      const current = document.documentElement.getAttribute("data-theme");
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem("car-news-theme", next);
      } catch {}
    });
  }

  function showLoadError() {
    els.editionBadge.textContent = "Edição indisponível";
    els.briefingHeadline.textContent = "Não foi possível carregar a edição.";
    clearNode(els.briefingParagraphs);
    const p = document.createElement("p");
    p.textContent = "Verifique se o arquivo data/newsletter.json foi gerado e recarregue a página.";
    els.briefingParagraphs.appendChild(p);
  }

  bindEvents();
  loadEditionsIndex();
  loadEdition("data/newsletter.json").catch(showLoadError);
})();
