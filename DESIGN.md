---
name: "Car News Editorial Intelligence"
description: "An authoritative, warm-paper editorial design system for Car News, a Brazilian mobility, insurance (SUSEP), aftermarket, and insurtech executive intelligence portal."
---

## Overview

Car News is a daily executive briefing and market intelligence portal covering Brazilian mobility, insurance regulation (SUSEP), 24h assistance, automotive aftermarket and glass, insurtech/AI, and market players. Its aesthetic pairs the authority and typographic poise of classic financial journalism (Financial Times, The Economist) with the scannability and calm ergonomics of modern SaaS reading tools.

The system relies on warm editorial paper surfaces, crisp hairline borders, generous breathing room, and disciplined typographic hierarchy. Visual noise—generic SaaS gradients, heavy drop shadows, and decorative badges—is strictly excluded so executives can scan regulatory shifts and market impact in minutes.

## Colors

The light-mode palette anchors on warm editorial paper (`#F7F6F2`) and crisp white briefing cards (`#FFFFFF`), separated by subtle hairline borders (`#E5E2DA`). Deep charcoal ink (`#121821`) carries primary reading, while petrol-slate (`#0E4D64`) serves as the authoritative brand and interactive accent, and warm amber (`#B45309`) is reserved exclusively for radar alerts and high-impact regulatory signals.

Dark mode transitions to deep editorial slate (`#0E141B` background, `#161E27` elevated cards) rather than pure black, preventing halation on long-form reading while preserving warm off-white ink (`#E8E6DF`) and accessible petrol-cyan (`#7EB2CD`) and amber (`#FFB68E`) accents.

- **Primary (Petrol-Slate):** Used for active navigation indicators, primary CTAs, links, and brand emphasis.
- **Secondary (Muted Stone):** Used for metadata, timestamps, secondary controls, and supporting labels.
- **Tertiary / Amber Alert:** Reserved strictly for "Alerta do Radar", high-impact badges, and urgent regulatory callouts.
- **Pillar Accents:** Subtle, distinct editorial hues for the five intelligence pillars (Seguros & Regulação, Assistências & Mobilidade, Aftermarket & Vidros, Dados, IA & Insurtech, Players & Mercado).

```yaml
colors:
  petrol-slate: "#0E4D64"
  amber-alert: "#B45309"
  editorial-paper: "#F7F6F2"
  deep-ink: "#121821"
  muted-stone: "#5B6472"
  hairline-border: "#E5E2DA"
  pillar-seguros: "#0E4D64"
  pillar-assistencias: "#1E5631"
  pillar-aftermarket: "#7C4D12"
  pillar-insurtech: "#4338CA"
  pillar-players: "#6B21A8"
  light:
    primary: "#0E4D64"
    on-primary: "#FFFFFF"
    primary-container: "#E1F3FF"
    on-primary-container: "#001F2B"
    secondary: "#5B6472"
    on-secondary: "#FFFFFF"
    secondary-container: "#ECEAE4"
    on-secondary-container: "#121821"
    tertiary: "#B45309"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FEF3C7"
    on-tertiary-container: "#532200"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#410002"
    background: "#F7F6F2"
    on-background: "#121821"
    surface: "#FFFFFF"
    on-surface: "#121821"
    surface-container-low: "#F7F6F2"
    surface-container: "#F1EFE9"
    surface-container-high: "#EAE7DF"
    on-surface-variant: "#5B6472"
    outline: "#71787D"
    outline-variant: "#E5E2DA"
    impact-strip: "#F3F1EB"
    on-impact-strip: "#121821"
  dark:
    primary: "#7EB2CD"
    on-primary: "#001F2B"
    primary-container: "#0E4D64"
    on-primary-container: "#E1F3FF"
    secondary: "#9AA5B4"
    on-secondary: "#131C28"
    secondary-container: "#242E3B"
    on-secondary-container: "#E8E6DF"
    tertiary: "#FFB68E"
    on-tertiary: "#331200"
    tertiary-container: "#532200"
    on-tertiary-container: "#FFDBCA"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#0E141B"
    on-background: "#E8E6DF"
    surface: "#161E27"
    on-surface: "#E8E6DF"
    surface-container-low: "#121922"
    surface-container: "#1D2631"
    surface-container-high: "#25303D"
    on-surface-variant: "#9AA5B4"
    outline: "#6E7987"
    outline-variant: "#2A333F"
    impact-strip: "#1B242F"
    on-impact-strip: "#E8E6DF"
```

## Typography

A three-voice editorial hierarchy pairs **Newsreader** (an expressive, high-contrast literary serif) for the masthead, executive briefing headlines, and news card titles with **Inter** for clean UI controls, summaries, and analytical takeaways, and **JetBrains Mono** for edition numbers, dates, timestamps, and tabular telemetry.

```yaml
typography:
  display-lg:
    fontFamily: "Newsreader"
    fontSize: 40px
    fontWeight: 600
    lineHeight: 46px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Newsreader"
    fontSize: 30px
    fontWeight: 600
    lineHeight: 36px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Newsreader"
    fontSize: 34px
    fontWeight: 600
    lineHeight: 40px
    letterSpacing: -0.5px
  headline-lg-mobile:
    fontFamily: "Newsreader"
    fontSize: 26px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Newsreader"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.2px
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.1px
  body-lg:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 19px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.4px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.3px
```

## Layout & Spacing

The desktop portal uses a centered fixed-max-width container (`1280px` content column inside a `1440px` viewport) with generous `32px` outer horizontal padding and a `4px` base grid (`8px`, `16px`, `24px`, `32px`, `48px`). Major sections—Masthead, Timeframe Navigation, Executive Briefing Hero, Pillar Filter Strip, and Curated News Grid—are separated by `32px` vertical rhythm, while internal card padding stays crisp at `24px`.

On narrower viewports, the asymmetric 2-column Executive Briefing Hero and 2-column Curated News Grid collapse cleanly to a single column, and the filter strip wraps or scrolls horizontally.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 40px
  page-margin: 32px
```

## Elevation & Depth

Hierarchy is established through **tonal paper layering and 1px hairline borders** rather than drop shadows or glassmorphism. Elevated cards sit on `#FFFFFF` (`#161E27` in dark mode) framed by `1px solid` hairline borders (`#E5E2DA` / `#2A333F`). The sticky top masthead uses an opaque surface with a subtle bottom hairline rule—never `backdrop-blur`—ensuring crisp editorial legibility as headlines scroll beneath.

## Shapes

Corners are restrained and architectural: `4px` for compact badges and edition tags, `8px` for cards, inputs, and dropdowns, and `9999px` (full pill) for filter chips and status toggles.

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are crisp, understated, and strictly functional—never decorative or looping. Hover states on editorial cards gently shift border contrast and headline color within `150ms`. Tab switches and theme toggles resolve in `150ms–200ms` using `ease-out` curves, honoring `prefers-reduced-motion`.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

All copy is written in authoritative, concise **Brazilian Portuguese (`pt-BR`)** suited for C-level executives, underwriters, and aftermarket directors.

- **Tone:** Factual, analytical, neutral, and direct. Avoid hype, exclamation marks, or SaaS buzzwords.
- **Capitalisation:** Sentence case for headlines and UI controls; uppercase monospace or small-caps for section eyebrows (`RESUMO EXECUTIVO · ÚLTIMO DIA`).
- **Dates & Telemetry:** Use `DD MMM YYYY` in Portuguese (`20 Dez 2026`), 24h BRT timestamps (`07:00 BRT`), and `tabular-nums` for all item counts and edition numbers (`Edição #01`).
- **Analytical Framing:** Every news card pairs a 2-line factual summary with a distinct, tinted **"Impacto no Setor"** strip explaining the concrete operational, regulatory, or margin implication.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Searchbar** → `@components/searchbar.html` — `searchbar-standard`, `searchbar-with-suggestions`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
