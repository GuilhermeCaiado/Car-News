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
    medio: "Relevante",
    monitorar: "Monitorar",
  };

  const TAB_CONFIG = {
    day: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMO DIA",
      sectionTitle: "Edição do Último Dia",
      briefingKey: "daily_briefing",
      itemsKey: "top_day",
      insightLabel: "Análise do Setor",
      insightField: "sector_impact",
    },
    week: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMA SEMANA",
      sectionTitle: "Maiores Reportagens da Semana",
      briefingKey: "weekly_briefing",
      itemsKey: "top_week",
      insightLabel: "Por que marcou a semana",
      insightField: "highlight_reason",
    },
    month: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMO MÊS",
      sectionTitle: "Maiores Fatos do Último Mês",
      briefingKey: "monthly_briefing",
      itemsKey: "top_month",
      insightLabel: "Por que marcou o mês",
      insightField: "highlight_reason",
    },
    year: {
      eyebrow: "RESUMO EXECUTIVO · ÚLTIMO ANO",
      sectionTitle: "Grandes Marcos do Último Ano",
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
    fullReadingMode: true,
    query: "",
  };

  const els = {
    mastheadDate: document.getElementById("mastheadDate"),
    mastheadSub: document.getElementById("mastheadSub"),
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
    telemetryReadTime: document.getElementById("telemetryReadTime"),
    pillarChips: Array.from(document.querySelectorAll("#pillarChips .desk-tab")),
    highImpactToggle: document.getElementById("highImpactToggle"),
    readingModeToggle: document.getElementById("readingModeToggle"),
    sectionTitle: document.getElementById("sectionTitle"),
    resultsMeta: document.getElementById("resultsMeta"),
    leadStorySlot: document.getElementById("leadStorySlot"),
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

  function formatDateLong(isoString) {
    if (!isoString) return "";
    const parsed = new Date(isoString.length === 10 ? isoString + "T12:00:00-03:00" : isoString);
    if (Number.isNaN(parsed.getTime())) return isoString.slice(0, 10);
    const formatted = new Intl.DateTimeFormat("pt-BR", {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
    }).format(parsed);
    return formatted.charAt(0).toUpperCase() + formatted.slice(1);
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
    return `Atualizado ${datePart} · ${timePart} BRT`;
  }

  function estimateReadingMinutes(items, briefing) {
    let words = 0;
    const countWords = function (s) {
      return s ? String(s).trim().split(/\s+/).length : 0;
    };
    (briefing.summary_paragraphs || []).forEach(function (p) {
      words += countWords(p);
    });
    (briefing.key_takeaways || []).forEach(function (k) {
      words += countWords(k);
    });
    items.forEach(function (it) {
      words += countWords(it.title) + countWords(it.summary);
      (it.body_paragraphs || []).forEach(function (p) {
        words += countWords(p);
      });
      words += countWords(it.sector_impact || it.highlight_reason);
    });
    return Math.max(2, Math.round(words / 210));
  }

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function renderEditionMeta() {
    const meta = state.edition.meta || {};
    const num = String(meta.edition_number || 1).padStart(2, "0");
    els.mastheadDate.textContent = formatDateLong(meta.edition_date);
    els.mastheadSub.textContent = meta.window_label || "Edição do Dia · Brasil";
    els.editionBadge.textContent = `Edição nº ${num}`;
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
        ? "Janela móvel · últimos 7 dias"
        : state.activeTab === "month"
        ? "Janela móvel · últimos 30 dias"
        : "Retrospectiva · últimos 12 meses";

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

    els.telemetryCount.textContent = `${items.length} matérias`;
    els.telemetryReadTime.textContent = `${estimateReadingMinutes(items, briefing)} min`;
  }

  function buildKickerRow(item) {
    const row = document.createElement("div");
    row.className = "story-kicker-line";

    const left = document.createElement("div");
    left.className = "story-kicker-group";

    const pillarSlug = PILLAR_LABELS[item.pillar] ? item.pillar : "seguros";
    const desk = document.createElement("span");
    desk.className = "story-desk";
    desk.textContent = PILLAR_LABELS[pillarSlug];
    left.appendChild(desk);

    const impactSlug = IMPACT_LABELS[item.impact_level] ? item.impact_level : "medio";
    const sep = document.createElement("span");
    sep.className = "story-byline";
    sep.textContent = "·";
    left.appendChild(sep);

    const impact = document.createElement("span");
    impact.className = `story-impact impact-${impactSlug}`;
    impact.textContent = IMPACT_LABELS[impactSlug];
    left.appendChild(impact);

    row.appendChild(left);

    const byline = document.createElement("span");
    byline.className = "story-byline";
    byline.textContent = `${item.source || "Fonte"} · ${formatDateShort(item.published_at)}`;
    row.appendChild(byline);

    return row;
  }

  function buildTitle(item) {
    const h3 = document.createElement("h3");
    h3.className = "story-title";
    if (isSafeHttpUrl(item.url)) {
      const a = document.createElement("a");
      a.href = item.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = item.title || "Sem título";
      h3.appendChild(a);
    } else {
      h3.textContent = item.title || "Sem título";
    }
    return h3;
  }

  function buildFactsBlock(item) {
    if (!Array.isArray(item.key_facts) || item.key_facts.length === 0) {
      return null;
    }
    const box = document.createElement("div");
    box.className = "story-facts";

    const label = document.createElement("span");
    label.className = "story-facts-label";
    label.textContent = "Dados & Números";
    box.appendChild(label);

    const ul = document.createElement("ul");
    item.key_facts.forEach(function (fact) {
      const li = document.createElement("li");
      li.textContent = fact;
      ul.appendChild(li);
    });
    box.appendChild(ul);
    return box;
  }

  function buildAnalysisBlock(item, cfg) {
    const insightText = item[cfg.insightField] || item.sector_impact || item.highlight_reason;
    if (!insightText) return null;

    const box = document.createElement("div");
    box.className = "story-analysis";

    const label = document.createElement("span");
    label.className = "story-analysis-label";
    label.textContent = cfg.insightLabel;

    const p = document.createElement("p");
    p.className = "story-analysis-text";
    p.textContent = insightText;

    box.appendChild(label);
    box.appendChild(p);
    return box;
  }

  function buildStoryFooter(item, containerEl, hasBody) {
    const footer = document.createElement("div");
    footer.className = "story-footer";

    if (isSafeHttpUrl(item.url)) {
      const link = document.createElement("a");
      link.className = "source-link";
      link.href = item.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = `Fonte original: ${item.source || "Abrir"} ↗`;
      footer.appendChild(link);
    } else {
      const span = document.createElement("span");
      span.className = "story-byline";
      span.textContent = item.source || "";
      footer.appendChild(span);
    }

    if (hasBody && !state.fullReadingMode) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "expand-btn";
      btn.textContent = "Ler matéria completa";
      btn.addEventListener("click", function () {
        const expanded = containerEl.classList.toggle("is-expanded");
        btn.textContent = expanded ? "Recolher texto" : "Ler matéria completa";
      });
      footer.appendChild(btn);
    }

    return footer;
  }

  function buildBodyDiv(item) {
    const paragraphs = Array.isArray(item.body_paragraphs) ? item.body_paragraphs : [];
    if (paragraphs.length === 0) return null;

    const div = document.createElement("div");
    div.className = "story-body";
    paragraphs.forEach(function (text) {
      const p = document.createElement("p");
      p.textContent = text;
      div.appendChild(p);
    });
    return div;
  }

  function buildLeadStory(item, cfg) {
    const article = document.createElement("article");
    article.className = "story-lead";

    const mainCol = document.createElement("div");
    mainCol.appendChild(buildKickerRow(item));
    mainCol.appendChild(buildTitle(item));

    const deck = document.createElement("p");
    deck.className = "story-deck";
    deck.textContent = item.summary || "";
    mainCol.appendChild(deck);

    const bodyDiv = buildBodyDiv(item);
    if (bodyDiv) mainCol.appendChild(bodyDiv);

    article.appendChild(mainCol);

    const sideCol = document.createElement("aside");
    sideCol.className = "story-lead-aside";
    const facts = buildFactsBlock(item);
    if (facts) sideCol.appendChild(facts);
    const analysis = buildAnalysisBlock(item, cfg);
    if (analysis) sideCol.appendChild(analysis);
    sideCol.appendChild(buildStoryFooter(item, article, Boolean(bodyDiv || facts)));

    article.appendChild(sideCol);
    return article;
  }

  function buildStoryItem(item, cfg) {
    const article = document.createElement("article");
    article.className = "story-item";

    article.appendChild(buildKickerRow(item));
    article.appendChild(buildTitle(item));

    const deck = document.createElement("p");
    deck.className = "story-deck";
    deck.textContent = item.summary || "";
    article.appendChild(deck);

    const bodyDiv = buildBodyDiv(item);
    if (bodyDiv) article.appendChild(bodyDiv);

    const facts = buildFactsBlock(item);
    if (facts) article.appendChild(facts);

    const analysis = buildAnalysisBlock(item, cfg);
    if (analysis) article.appendChild(analysis);

    article.appendChild(buildStoryFooter(item, article, Boolean(bodyDiv || facts)));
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
          (item.body_paragraphs || []).join(" "),
          (item.key_facts || []).join(" "),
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
        ? `${allItems.length} reportagens`
        : `${filtered.length} de ${allItems.length} reportagens`;

    document.body.classList.toggle("is-compact", !state.fullReadingMode);

    clearNode(els.leadStorySlot);
    clearNode(els.newsGrid);

    if (filtered.length === 0) {
      els.emptyState.hidden = false;
      els.emptyTitle.textContent =
        allItems.length === 0
          ? "Ainda não há reportagens registradas neste período."
          : "Nenhuma matéria encontrada com os filtros atuais.";
      return;
    }

    els.emptyState.hidden = true;

    const leadItem = filtered[0];
    els.leadStorySlot.appendChild(buildLeadStory(leadItem, cfg));

    const frag = document.createDocumentFragment();
    filtered.slice(1).forEach(function (item) {
      frag.appendChild(buildStoryItem(item, cfg));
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
        opt.textContent = `Nº ${num} · ${formatDateShort(ed.edition_date)}`;
        els.editionSelect.appendChild(opt);
      });
    } catch {
      // Optional archive index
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

    els.readingModeToggle.addEventListener("click", function () {
      state.fullReadingMode = !state.fullReadingMode;
      els.readingModeToggle.classList.toggle("is-active", state.fullReadingMode);
      els.readingModeToggle.setAttribute("aria-pressed", String(state.fullReadingMode));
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
