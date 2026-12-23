---
name: Teamsheet
description: Premier League match predictions where every number sits beside the evidence that produced it.
colors:
  canvas: "#FAFAF9"
  paper: "#FFFFFF"
  wash: "#F3F3F1"
  line: "#E7E7E4"
  line-strong: "#D3D3CF"
  ink: "#0C0D0E"
  ink-2: "#3F4245"
  ink-3: "#666A6E"
  ink-4: "#A2A5A8"
  lime: "#A3C43A"
  lime-ink: "#4A600E"
  lime-selection: "#E3EDBE"
  pos: "#1F7A4D"
  neg: "#B42318"
  warn: "#9A5B00"
typography:
  display:
    fontFamily: "Satoshi, ui-sans-serif, system-ui, sans-serif"
    fontSize: "3.5rem"
    fontWeight: 600
    lineHeight: 1.05
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Satoshi, ui-sans-serif, system-ui, sans-serif"
    fontSize: "2.5rem"
    fontWeight: 600
    lineHeight: 1.1
  # display/headline/numeral values are the sm+ sizes; phones step down (see Typography)
    letterSpacing: "-0.035em"
  numeral:
    fontFamily: "Satoshi, ui-sans-serif, system-ui, sans-serif"
    fontSize: "2.75rem"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.02em"
    fontFeature: "\"tnum\""
  title:
    fontFamily: "Satoshi, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Satoshi, ui-sans-serif, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  body-sm:
    fontFamily: "Satoshi, ui-sans-serif, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.43
  label:
    fontFamily: "Satoshi, ui-sans-serif, system-ui, sans-serif"
    fontSize: "11px"
    fontWeight: 500
    lineHeight: 1.4
    letterSpacing: "0.06em"
rounded:
  kit: "3px"
  md: "6px"
  lg: "8px"
  xl: "12px"
  full: "9999px"
spacing:
  gutter-mobile: "16px"
  gutter: "24px"
  row: "16px"
  section-top: "40px"
  section-bottom: "56px"
  container: "1200px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.lg}"
    padding: "8px 16px"
    height: "42px"
  button-primary-hover:
    backgroundColor: "{colors.ink-2}"
  button-primary-disabled:
    backgroundColor: "{colors.ink-3}"
  button-secondary:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.lg}"
    padding: "8px 14px"
  select-field:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.lg}"
    padding: "8px 36px 8px 12px"
  segmented-control:
    backgroundColor: "{colors.wash}"
    rounded: "{rounded.lg}"
    padding: "4px"
    height: "42px"
  segmented-option-active:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
  nav-tab:
    textColor: "{colors.ink-3}"
    typography: "{typography.body-sm}"
    padding: "0 12px"
    height: "64px"
  nav-tab-active:
    textColor: "{colors.ink}"
  proof-panel:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.xl}"
  kit-strip:
    rounded: "{rounded.kit}"
    width: "10px"
    height: "14px"
---

# Design System: Teamsheet

## Overview

**Creative North Star: "The Claim and its Proof"**

Teamsheet is a bright, near-white reading surface where every verdict is set down next to the evidence for it. A display-size outcome ("Arsenal to win") and large tabular probability numerals form the claim; a column of hairline-ruled rows (Elo gap, form points, expected goal difference, over/under) forms the proof. The system is built from one neutral scale running from warm off-white (canvas) to near-black (ink), one geometric sans (Satoshi), and hairline rules in place of shadowed cards.

Colour is withheld so data can carry it. Club kit colours are the only colour that describes football; they appear as two-colour kit strips beside club names, as the fills of the 1X2 probability strip, and as player discs on the pitch. A single lime ring marks the primary action and the "this one" state (likeliest outcome, production model, active quick pick). Everything else is ink on paper.

Interaction is focus-by-recession: selecting a player or row keeps it at full strength while the rest drop back in opacity, and selected detail expands in place under the content it belongs to rather than opening a dialog.

**Key Characteristics:**
- Near-white neutral scale, ink text, no tinted surfaces beyond the wash grey.
- Hairline rules (1px, line) separate rows and sections; cards are rare and borderless of shadow.
- One sans (Satoshi 400/500/700) with tabular figures on every number.
- Lime appears only as a small ring, an underline, or a caret; never as a fill.
- Club kit colours are the data colour.

## Colors

A monochrome warm-neutral scale with one restrained lime accent and three semantic signals; club kit colours (from `frontend/src/utils/teamUtils.ts`) supply all categorical colour.

### Primary
- **Ink** (ink): Primary text, primary button fill, active tab underline, focus outline, pitch shooter marker, range-slider accent.
- **Lime Ring** (lime): The single accent. Drawn as a 12px ring (2px border) inside the Predict and Run buttons, on the wordmark mark, beside the likeliest outcome, beside the production model and "model better" cells in Benchmarks, as the active quick-pick underline (2px decoration), and as the shot cone in the freeze-frame pitch.
- **Lime Ink** (lime-ink): Text caret colour in inputs; the dark partner of lime where lime would be illegible.
- **Lime Selection** (lime-selection): Text selection background only.

### Neutral
- **Canvas** (canvas): Page background, and the translucent (90%) sticky top bar.
- **Paper** (paper): Fields, secondary buttons, active segmented option, expanded detail panels, tooltips.
- **Wash** (wash): Segmented-control track, row hover and selected-row fill, icon-button hover, skeleton base, empty bar tracks.
- **Line** (line): Hairline rules between rows and sections, panel borders.
- **Line Strong** (line-strong): Field and secondary-button borders, chart zero lines, range track, draw swatch, scrollbar thumb.
- **Ink 2 / Ink 3 / Ink 4** (ink-2, ink-3, ink-4): Secondary text and proof labels / tertiary text, captions, table labels, inactive tabs / disabled and quiet separators (the "v" between two numbers), "checking" status dot.

### Semantic
- **Pos** (pos): Backend online dot, promoted-club note, positive betting edge, home-win points in the explorer scatter.
- **Neg** (neg): Errors (text and 25%-alpha border), offline dot, away-win points, defenders in the freeze frame.
- **Warn** (warn): Historical/what-if notes on non-active clubs, goalkeeper in the freeze frame.

### Named Rules
**The Kit Colour Rule.** Club kit colours are the only colour that identifies a side. A club is always shown with its kit strip; probability fills and player discs use the club's colour, with text on top chosen by `inkOn()` for contrast.

**The Ring Not Fill Rule.** Lime is a ring, an underline, or a caret. It never fills a button, a surface, or a bar.

## Typography

**Display Font:** Satoshi (self-hosted woff2 at 400, 500, 700; with ui-sans-serif, system-ui fallback)
**Body Font:** Satoshi
**Label/Mono Font:** Satoshi for labels; ui-monospace is configured but not used for UI.

**Character:** One tight geometric sans carrying both the large claim and the small proof. Hierarchy comes from size, weight (regular vs medium vs semibold) and ink step, not from a second family.

### Hierarchy
- **Display** (600, 2.5rem rising to 3.5rem at sm, 1.05, -0.035em): The verdict headline on the predictor ("Arsenal to win").
- **Headline** (600, 2rem rising to 2.5rem at sm, 1.1, -0.035em): Page titles via the shared PageHeader.
- **Numeral** (600, 2rem rising to 2.75rem at sm, line-height 1, -0.02em, tabular): The three 1X2 probabilities; the % sign drops to 0.55em in ink-3 at weight 500.
- **Title** (600, 1.25rem, -0.02em): Section titles ("Prices", "Player impact").
- **Body** (400, 15px, 1.5): Base reading size; proof values at 15px weight 500.
- **Body small** (400/500, 14px): Controls, tables, proof labels, captions under titles.
- **Label** (500, 11px, 0.06em, uppercase, ink-3): Table column headers and sortable column buttons only.

### Named Rules
**The Tabular Figures Rule.** Every number on screen uses tabular figures (`.num`: `font-variant-numeric: tabular-nums`) so columns and side-by-side comparisons align.

**The One Uppercase Rule.** Uppercase appears only in the 11px table label. No uppercase headings or eyebrows elsewhere.

## Layout

A single centred column, max 1200px, with 16px side gutters on phones and 24px from sm. The sticky top bar is 64px tall; on phones the four tabs move to their own horizontally scrolling row under it.

The predictor's first viewport is a 12-column split at lg: the claim takes 7 columns, the proof list 5, with a 64px gap (48px stacked below lg). The fixture picker is one row at lg (home select, swap, away select, horizon control, Predict) and collapses to a 3-column then 1-column grid.

Sections are separated by a hairline top rule with 40px above content and 56px below (Section primitive). Proof rows are 16px vertical, divided by hairlines. Table rows run 10–14px vertical padding with 70%-alpha hairlines. Squad tables sit side by side at lg.

## Elevation & Depth

Flat by default. Depth is conveyed by hairline borders, the wash grey, and opacity recession, not shadows. The proof panel (`.panel`) adds a quiet radial ground: white at the top centre fading to #F6F6F4 at the edges, inside a 1px line border.

### Shadow Vocabulary
- **Thumb** (`box-shadow: 0 1px 2px rgba(12,13,14,0.08)`): The active option in a segmented control only.
- **Float** (`box-shadow: 0 4px 16px -4px rgba(12,13,14,0.12)`): Chart hover tooltip only.

### Named Rules
**The Hairline Rule.** Separate with a 1px line rule, not with a shadow. A shadow is allowed only on something that physically sits on top: a segmented thumb or a floating tooltip.

## Shapes

Gently rounded controls (8px) and larger framed panels (12px); small icon buttons and segmented options at 6px. Status dots, player discs, bar segments and the lime ring are fully round. The kit strip is a 10×14px two-colour rectangle at 3px with an inset 10% black ring, the system's one fixed silhouette. The wordmark mark is a 28px ink square at 7px holding a lime ring.

## Components

### Buttons
- **Shape:** gently rounded (8px).
- **Primary:** ink fill, paper text, 14px weight 500, 8px × 16px (42px tall in the picker). Carries the 12px lime ring as its leading mark; while loading the ring is replaced by a spinner.
- **Hover / Focus:** fills shift to ink-2 over 150ms; global focus is a 2px ink outline offset 2px.
- **Secondary:** paper fill, 1px line-strong border, ink text; border goes to ink on hover. Disabled at 50% opacity.
- **Icon button:** transparent, ink-3 icon; wash fill and ink icon on hover.

### Segmented control
- Wash track at 8px with 4px padding; options are text at 14px. Active option is a paper thumb at 6px with the Thumb shadow and weight 500.

### Inputs / Fields
- **Style:** one native select treatment everywhere (`.field`): paper, 1px line-strong border, 8px radius, 14px weight 500, a drawn ink-3 chevron at right.
- **Focus:** border shifts to ink, no glow. Hover shifts the border to ink-4.
- **Range:** 4px line-strong track, ink accent.

### Navigation
- Wordmark left (returns Home), four text tabs, status right. The status dot opens the data-freshness popover (pos complete, warn needs attention, neg offline). Tabs are 14px ink-3; active is ink weight 500 with a 2px ink underline at the bar's bottom edge. Status is an 8px dot (pos online, neg offline, ink-4 checking) beside 12px ink-3 text.

### Proof rows
- A definition list in hairline rows: 14px ink-2 label on the left, 15px weight 500 tabular value on the right, optional 12px ink-3 note beneath. Two-sided values read "1722 v 1546" with the "v" in ink-4.

### Probability strip
- Three rounded-full segments 10px tall with 3px gaps, widths summing to 100%, filled with the home kit colour, line-strong for the draw, and the away kit colour. Widths animate over 700ms ease-out.

### Pitch and selection
- Player discs (28–32px, kit colour, 2px paper ring; ink ring when selected) on a grass pitch (`Turf.tsx`) with white markings and white labels. Selecting a player drops every other disc to 30% and every other table row to 45% opacity; the selection's details expand in place below in a paper panel at 12px.

### Shot maps (FotMob views)
- One drawing, `fotmob/Pitch.tsx`: metres on a 105 x 68 pitch with white markings on grass (`Turf.tsx`: mowing bands, faint texture, goal nets). Shot maps show the attacking half vertically (goal at the top); match drawings show the full pitch with the home side attacking right, in both the shot map and the line-ups.
- A shot is a disc sized by xG (radius 0.45 + 1.5 x sqrt(xG) metres): a goal is filled with the side's kit colour inside a white ring, any other shot is a white disc with a kit-colour ring, a blocked shot has a dashed ring. Goals are drawn last. Selecting a shot recedes the others to 28% and opens its proof rows (and the goal-mouth view when FotMob records where it crossed the line) beside the map.
- Above 400 shots a map opens as a density grid instead (3 m cells, ink at 6-90% opacity by count, goals as small white discs with an ink ring), with a "Density / Every shot" segmented control.
- Line-ups: kit-colour discs with the shirt number (text colour from `inkOn()`), surname and FotMob rating beneath.

### Notes
- Error: paper with neg text and 25%-alpha neg border at 8px, optional secondary "Try again". Loading: spinner and ink-3 text, or the shimmer skeleton (wash to #EAEAE7).

### Charts
- Built with Recharts inside `ChartFrame` (`frontend/src/components/explorer/charts.tsx`): a 17px title, one takeaway sentence computed from the data, the chart, a 12px source line, and a "Show values" table twin. No chart ships without its table.
- Club series use the kit colour (`seriesColours` resolves clashes to the secondary kit colour, then ink steps); colour follows the club, never its rank. Unselected clubs recede to #E4E4E1 lines or 25–30% opacity.
- Results use a diverging trio: home win pos, draw ink-4, away win neg. Single-series bars are ink. Gridlines are #EEEEEB hairlines, axes line-strong, ticks 11px ink-3.
- Bars cap at 18–22px with 4px rounded data ends; lines 2–2.5px; dots carry a 2px paper ring. Tooltips use the Float shadow.

### Motion
- One boot moment: the splash draws the lime ring, then fills a 1X2 strip, then blurs out (first-ever visit holds 1.5s; later visits leave when data arrives).
- Views settle in with `view-in` (10px rise, 4px blur, 520ms expo-out); detail opens in place with `unfold` (clip-path reveal); popovers use `pop-in`. Probability strips and dot plots animate from rest when they scroll into view; landing numerals count up once.
- Everything collapses under reduced motion.

## Do's and Don'ts

### Do:
- **Do** pair every headline number with the evidence that produced it, in hairline proof rows beside it.
- **Do** show a club with its kit strip, and use kit colours for any side-specific fill.
- **Do** set every number in tabular figures.
- **Do** mark the primary action and the single "chosen" item with the lime ring (12px, 2px border).
- **Do** focus by recession: dim the unselected (30–45% opacity) and expand detail in place.
- **Do** respect reduced motion; all animation collapses to 0.01ms.

### Don't:
- **Don't** use shadowed white cards for grouping; use a hairline rule or the radial `.panel` frame.
- **Don't** fill surfaces, buttons, or bars with lime.
- **Don't** introduce a second typeface or uppercase headings.
- **Don't** add colour for decoration; colour means a club or a status.
- **Don't** show placeholder or invented values, crests, or player photos (PRODUCT.md commitment).
