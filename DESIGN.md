---
name: LIMTIC
description: The lab's public site and member workspace, set as a library catalogue of ruled records.
colors:
  brand: "#95be0d"
  brand-ink: "#4a6106"
  on-brand: "#010101"
  ink: "#010101"
  paper: "#ffffff"
  wash: "#f3f5ee"
  rule: "#d9ddd2"
  accent: "#e8efd2"
  accent-ink: "#2f3d04"
  muted-ink: "#565a50"
  input-stroke: "#8d9286"
  destructive: "#b42318"
  success: "#3f6212"
  warning: "#8a5a00"
  dark-background: "#0b0c09"
  dark-foreground: "#eef0e8"
  dark-brand-ink: "#b5d94a"
  dark-wash: "#15170f"
  dark-rule: "#33372b"
  dark-muted-ink: "#a3a898"
  dark-input-stroke: "#5c6152"
  dark-accent: "#222a0c"
  dark-accent-ink: "#d4ea8c"
  dark-destructive: "#f97066"
  dark-success: "#a3d65c"
  dark-warning: "#f2b33d"
typography:
  wordmark:
    fontFamily: "Jost, sans-serif"
    fontSize: "2rem"
    fontWeight: 500
    lineHeight: 1
    letterSpacing: "-0.02em"
  display:
    fontFamily: "Jost, sans-serif"
    fontSize: "2.5rem"
    fontWeight: 500
    lineHeight: 1.25
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Jost, sans-serif"
    fontSize: "2.25rem"
    fontWeight: 500
    lineHeight: 1.25
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Atkinson Hyperlegible Next, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 700
    lineHeight: 1.375
    letterSpacing: "0em"
  body:
    fontFamily: "Atkinson Hyperlegible Next, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "lnum"
  body-small:
    fontFamily: "Atkinson Hyperlegible Next, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.43
  label:
    fontFamily: "Jost, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 500
    letterSpacing: "0.1em"
  section-label:
    fontFamily: "Jost, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 500
    letterSpacing: "0.1em"
  nav:
    fontFamily: "Jost, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.43
  cote:
    fontFamily: "Red Hat Mono, monospace"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: 1.6
rounded:
  none: "0px"
  tab-top: "3px"
spacing:
  gutter: "24px"
  record-y: "20px"
  row-y: "16px"
  section-gap: "64px"
  column-gap: "48px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.nav}"
    rounded: "{rounded.none}"
    padding: "0 10px"
    height: "32px"
  button-outline:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.nav}"
    rounded: "{rounded.none}"
    padding: "0 10px"
    height: "28px"
  button-outline-hover:
    backgroundColor: "{colors.wash}"
  guide-tab:
    backgroundColor: "{colors.wash}"
    textColor: "{colors.ink}"
    typography: "{typography.nav}"
    rounded: "{rounded.tab-top}"
    padding: "10px 16px 8px"
  guide-tab-hover:
    backgroundColor: "{colors.accent}"
  guide-tab-active:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
  query-label:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
    typography: "{typography.label}"
    padding: "0 16px"
    height: "64px"
  query-submit:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    width: "64px"
    height: "64px"
  query-submit-hover:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
  rank-stamp-top:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.brand}"
    rounded: "{rounded.none}"
    size: "56px"
  rank-stamp-strong:
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    size: "56px"
  rank-stamp-other:
    textColor: "{colors.muted-ink}"
    rounded: "{rounded.none}"
    size: "56px"
  status-stamp:
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "1px 6px"
  facet-row-active:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
    padding: "6px 4px"
  input:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "4px 10px"
    height: "32px"
---

# Design System: LIMTIC

## Overview

**Creative North Star: "The Lab Catalogue"**

Every person, publication and document is a catalogued record. A page reads like a drawer of library cards: white sheet, black ink, ruled fields, a call number in the margin, and green guide tabs that index the drawer. Credibility comes from the record itself: explicit fields (AUTEURS · ANNÉE · RANG · DOI) and the venue rank stamped beside it. Nothing is decorated for its own sake.

Density is that of a reference catalogue, not a marketing page. Lists are the main form: records stacked on hairline rules, each with a narrow margin column for its call number and an optional stamp on the right. The member workspace (`/espace`) uses the same record language: the same tabs, rules, stamps and labels, applied to tables and forms.

The system refuses the generic SaaS look it replaced: rounded cards, soft shadows, pill badges and a blue accent. Corners are square, depth is drawn with rules, and state is shown with stamps.

**Key Characteristics:**
- Logo green (`brand`) as fill only: guide tabs, the drawer rule, stamps, the query label, selection.
- Hairline rules (`rule`) between records; black rules (`ink`) under headings.
- A call-number margin on every record, set in Red Hat Mono in `brand-ink`.
- Small-caps Jost field labels name each value of a record.
- Square corners everywhere, except the 3px tops of guide tabs.
- No shadows and no boxed cards.
- Light and dark modes are equal citizens; dark mode inverts ink and keeps the same green.

## Colors

Black ink on white paper with one green, the LIMTIC logo green. A pale green-grey wash carries quiet surfaces.

### Primary
- **Logo Green** (`brand`): the lab's colour from the official logo, the same in both modes. It is a fill colour: the active guide tab, the 3px drawer rule under the nav, the query-bar label cell, an active facet row, the dark-mode rank stamp, the logo pixels, and `::selection`. Text set on it uses `on-brand` (ink).
- **Ink Green** (`brand-ink`; `dark-brand-ink` in dark mode): the only green for text on paper or wash. It colours call numbers (cotes), member grades, inline links ("Tout voir", "Ouvrir"), the focus ring, and the caret.

### Neutral
- **Catalogue Ink** (`ink`): text, heading rules, the 2px query-bar frame, the primary button, the light-mode Q1 stamp fill. In dark mode, foreground is `dark-foreground`.
- **Card Paper** (`paper`): the page. In dark mode, `dark-background`.
- **Drawer Wash** (`wash` / `dark-wash`): inactive tabs, hover on rows and links, focused inputs, muted surfaces, avatar fallbacks.
- **Hairline** (`rule` / `dark-rule`): the default border, the rule between records, the border of inactive tabs and of minor rank stamps.
- **Pale Leaf** (`accent` / `dark-accent`) with **Deep Leaf** text (`accent-ink` / `dark-accent-ink`): hover on guide tabs, highlighted excerpt `<mark>`s in search results.
- **Faded Ink** (`muted-ink` / `dark-muted-ink`): secondary text, descriptions, counts, minor ranks.
- **Field Stroke** (`input-stroke` / `dark-input-stroke`): input borders, draft-state stamp border, scrollbar thumb.

### Status
- **Seal Green** (`success`): the validated stamp.
- **Amber Ink** (`warning`): the submitted stamp.
- **Correction Red** (`destructive`): errors and destructive actions.

### Named Rules
**The Fill-Not-Text Rule.** Logo green is a fill colour. It fails contrast as text on paper, so green text on paper or wash always uses `brand-ink`. The one place `brand` is text is on an ink fill: the light-mode Q1 / A* rank stamp.

**The Tokens-Only Rule.** Components never hold hex values, `bg-white` or Tailwind palette colours. Every colour comes from a token in `frontend/app/globals.css` (`bg-brand`, `text-brand-ink`, `border-rule`, `bg-wash`…), so light and dark modes both work without per-component overrides.

**The Two-Modes Rule.** Every surface ships in light and dark. Dark mode swaps paper and ink, lightens `brand-ink` and the status colours, and keeps `brand` unchanged. The primary button flips from ink to green.

## Typography

**Display Font:** Jost (with sans-serif)
**Body Font:** Atkinson Hyperlegible Next (with sans-serif)
**Label/Mono Font:** Red Hat Mono (with monospace), only for call numbers and data

**Character:** Jost's geometric shapes echo the lowercase logo wordmark and carry titles, labels and navigation. Atkinson Hyperlegible carries everything that is read, including record titles. Red Hat Mono appears only where the catalogue speaks in codes.

### Hierarchy
- **Wordmark** (`wordmark`): the lowercase "limtic" beside the 3×3 pixel mark, header only.
- **Display** (`display`): the home page title; `text-3xl` on mobile.
- **Headline** (`headline`): page titles in the page header, on a black rule; `text-3xl` on mobile.
- **Title** (`title`): record titles (publications, documents). Atkinson bold, not Jost, so titles read as content rather than chrome. Axis and event titles use the same face at 1rem.
- **Body** (`body`): reading text, max 65ch. Lining numerals site-wide; tables use tabular numerals.
- **Body small** (`body-small`): record metadata, descriptions, hints.
- **Label** (`label`): the `.field-label` small-caps label, uppercase with 0.1em tracking: field names inside a record (AUTEURS, SUPPORT, ANNÉE), the workspace role, the footer line, the query-bar label.
- **Section label** (`section-label`): the same label at 0.8125rem, used as the `h2` of a section head.
- **Nav** (`nav`): guide tabs, buttons, sidebar entries.
- **Cote** (`cote`): call numbers like `LIM·REV·2025·040`, holding codes, dates in record margins.

### Named Rules
**The Mono-Means-Code Rule.** Red Hat Mono is reserved for call numbers, codes, counts and query syntax. It never sets prose or headings.

**The Field-Label Rule.** A small-caps label names the value that follows it, or it is the section heading itself. It never sits above a heading as a kicker.

## Layout

One centred column, `max-w-6xl` (1152px), with 24px side gutters (`gutter`). The main area has 40px vertical padding; the footer sits 80px below the content.

Records are grids with a fixed margin column for the call number: `9.5rem 1fr auto` for publications (cote, body, stamp), `7.5rem 1fr` for documents, `3.5rem 1fr` for axes, `5.5rem 1fr` for events. Each record has 20px vertical padding (`record-y`); short list rows use 16px (`row-y`). The margin column folds above the body on mobile.

Pages split into a narrow index column and a wide main column: `12rem 1fr` on the home page (holdings), `15rem 1fr` on search (facets), and a sticky sidebar in the workspace. Major home bands are 64px apart (`section-gap`); paired columns sit 48px apart (`column-gap`). Below `md`, columns stack; below `lg`, the guide tabs collapse into a sheet menu of ruled entries with a square bullet.

The direction contract named a 12px grid module taken from the logo pixels. The build does not use one: the 12px pitch lives only inside the logo mark, and spacing follows Tailwind's 4px steps.

## Elevation & Depth

Flat. Depth comes from rules and fills, never from shadows: a black rule under a heading, hairlines between records, a 3px green drawer rule under the tabs, and a 2px ink frame around the query bar. Hover and focus change a fill (to `wash` or `brand`), not a shadow or a lift.

### Named Rules
**The Ruled-Not-Raised Rule.** No surface casts a shadow. If something must stand apart, give it a rule or a fill.

## Shapes

Square corners (`--radius: 0`), so every token-based radius utility (`rounded-sm` to `rounded-4xl`) resolves to 0. Bare `rounded` does not: Tailwind maps it to a fixed 0.25rem, so it is not used anywhere. The one curve is the 3px top corners of a guide tab (`tab-top`), which make it read as an index tab on a drawer. Stamps, buttons, inputs, avatars and member portraits are square. Borders are 1px hairlines by default; frames that must be read as one object (the query bar, the stamps) use 2px. Border style carries meaning on status stamps: dashed, solid, double.

## Components

### Buttons
Plain, square and quiet.
- **Shape:** square (0px), 32px high (28px small), Jost 500.
- **Primary:** ink fill, paper text; in dark mode, green fill with ink text. Hover fades to 80%.
- **Outline:** 1px ink border on paper (input-stroke border in dark mode), wash on hover.
- **Ghost:** no border, wash on hover.
- **Focus:** `brand-ink` ring; active presses down 1px.

### Guide Tabs
The signature navigation. A row of wash tabs with 3px rounded tops sits on a 3px `brand` drawer rule. Inactive: wash fill, hairline border, ink text, Pale Leaf on hover. Active: `brand` fill and border with `on-brand` text. The same tab is used for the site nav, for the default `Tabs` variant (status filters in the workspace), and for the workspace sidebar on mobile. On desktop the sidebar becomes ruled entries, with the active one filled green.

### Catalogue Query Bar
The main search input, on the home page and on `/recherche`. 64px high in a 2px ink frame: a `brand` label cell with the small-caps word "RECHERCHER" (an icon on mobile), a large input that fills wash on focus, an optional mode select, and an ink submit square with an arrow that turns green on hover and focus. A line of query syntax in mono follows below it.

### Records
Publications, documents, axes and events. Each record is a grid row on a hairline rule: the call number in `brand-ink` mono in the margin with its type below in small text, the title in Atkinson bold, metadata as `field-label` + value pairs, and an optional stamp on the right. Search hits add highlighted `<mark>` excerpts (Pale Leaf) and title matches (green fill).

### Rank Stamp
A square stamp with a 2px border, Jost 600, 56px in records and 24px high inline. Q1 / CORE A*: inverted, ink fill with green text in light mode and a green fill with ink text in dark mode. Q2 / A: ink border and ink text. Lower ranks: hairline border and faded text.

### Status Stamp
Workflow state as a catalogue stamp: small-caps uppercase Jost in a 2px square frame. Border style carries the state, so it reads without colour: draft is dashed in field stroke, submitted is solid amber, validated is a 3px double border in green, and locked is an ink fill.

### Inputs / Fields
- **Style:** 1px field-stroke border, transparent fill, square, 32px high.
- **Focus:** `brand-ink` ring; the caret is `brand-ink`.
- **Selects:** native, with the browser chevron replaced by a drawn ink chevron.

### Facets and Chips
Facets are ruled list rows with a mono count on the right. Hover fills them with wash; the active facet fills `brand` with bold `on-brand` text. Chips (language, axes) are the outline badge: a square hairline frame with small text.

### Section and Page Heads
A page head is a Jost headline on a black rule, with actions on the right. A section head is a section-label `h2` on a black rule, with an optional `brand-ink` "Tout voir" link.

### Member Record
An authority record: a 64px square grayscale portrait (in colour on hover, initials on wash as fallback), the name in bold with the surname in capitals, the grade as a `brand-ink` field label, and a call number. A black rule sits above each record.

## Do's and Don'ts

### Do:
- **Do** take every colour from a token (`bg-brand`, `text-brand-ink`, `border-rule`, `bg-wash`, `text-muted-foreground`). Never write a hex value in a component.
- **Do** use `brand` as a fill and `brand-ink` for green text on paper or wash.
- **Do** check every new surface in both light and dark mode.
- **Do** put every UI string in `frontend/messages/fr/<area>.ts` and read it through `t.<area>`.
- **Do** give every record a call number in the margin and name its fields with small-caps labels.
- **Do** separate records with hairline rules and put headings on a black rule.
- **Do** show workflow state with the status stamp and venue rank with the rank stamp, so border style or fill carries the meaning, not colour alone.
- **Do** keep corners square; only guide-tab tops take the 3px radius.

### Don't:
- **Don't** set text in logo green on paper or wash.
- **Don't** use shadows, rounded cards, or boxed card containers; rule the records instead.
- **Don't** box a back-office panel in a border: group a form area on `wash`, list items on rules, and mark alerts with a 4px left rule in their state colour.
- **Don't** use pill-shaped badges or rounded-full chips.
- **Don't** bring back the old blue accent or any second accent hue.
- **Don't** set prose or headings in Red Hat Mono.
- **Don't** put a small-caps label above a heading as a kicker.
- **Don't** hardcode French strings in components.
