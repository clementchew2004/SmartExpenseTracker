# DESIGN.md — build rules (read REFERENCE.md first)

REFERENCE.md says what is allowed. This file says how to build with it.

## 1. Tokens, by job

Defined in `frontend/src/index.css`; hex values in REFERENCE.md §1.

| Job | Token |
|---|---|
| Ground | --bg |
| Card | --surface |
| Quiet fill (header rows, active tab) | --raised |
| Ink | --text |
| Secondary text | --muted |
| Divider | --border |
| Control edge | --control-border |
| Action | --accent (+ --accent-text) |
| Figures in charts | --data |
| States | --error, --warning |
| Donut only | --cat-1…8, --cat-neutral |

Never write a hex in a component: always a token.

## 2. Type scale (Geist only)

28/700 page title (h1) · 19/650 section (h2) · 17 emphasis · 16 body ·
15 buttons, secondary · 14 meta · 13 smallest.
Money: `font-variant-numeric: tabular-nums`; totals 700, ink.

## 3. Spacing scale

4 · 8 · 12 · 16 · 20 · 24. Page padding 20. Between sections 24.
Inside a card 16–20. Between rows: a 1px --border, no gap.

## 4. Components in use, and what each is for

- **Primary button**: green, 44px tall, 6px corners. One per screen area, the
  main action (Read it, Save, Ask).
- **Secondary button**: transparent, --control-border outline, ink text.
  Everything else (Edit, Skip, Change).
- **Small button**: secondary at 15px/600, inside cards and rows.
- **Input row**: an input and its button on one line (quick-add, ask).
- **Chip**: outline, 6px corners; selected = solid ink (never green).
- **Toggle** (GBP/MYR, theme): one outlined group; active = solid ink.
- **Card**: --surface, --border edge, 8px corners, 16–20 padding.
  One card per job; never a card inside a card.
- **Grouped list** (Expenses): one card; a --raised header row per group with
  its SQL total on the right; rows divided by --border.
- **Month nav**: ‹ Month Year › with 44px arrow buttons; the name opens the
  month picker.
- **Budget bar**: 12px, --border track; fill by tone: ok = ink,
  warn = --warning, over = --error, planned = --muted. The words say the
  verdict too.
- **Charts**: ink lines and bars (--data); budget/pace as a dashed --muted line;
  an unfinished month dashed and labelled "so far". A screen-reader table under
  every chart.
- **Change rows**: arrow + amount + "more"/"less", one ink bar colour.
- **Notice / undo bar**: floats above the tab bar, one action button.
- **Chat bubble**: the only floating button, on Insights only.
- **Tab bar**: four tabs; active = --raised fill + ink.

## 5. Decision log

Every design choice from now on gets a dated line here.

- 2026-10-26 Colour-blind-safe donut palette; Bills and Other share grey.
- 2026-12-06 Green is for actions only; totals, bars and lines are ink.
- 2026-12-06 More/less in words with an arrow, never red/green.
- 2026-12-06 Expenses: one list, with day totals and a month total from SQL.
- 2026-12-06 Monthly chart starts at your first month; this month dashed, "so far".
- 2026-12-07 Chat stays a bubble, on Insights only (your preference).
- 2026-12-07 Direction A, stone ledger, chosen over receipt, statement and
  big-figure-dark.
- 2026-12-07 Icon and manifest moved from the old teal to the app green.
