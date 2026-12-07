# REFERENCE.md — Smart Expense Tracker

The look: a **stone ledger**. A warm stone page, white cards, ink-black figures,
and one green that only ever means "do this". Calm, like a good paper ledger:
the numbers lead, the chrome stays quiet.

Chosen 2026-12-07 from four directions (stone ledger, till receipt, bank
statement, big figure after dark). Every value below is sampled from the code
(`frontend/src/index.css`, `App.css`), not from memory.

## 1. Colours (light / dark) and what each is for

| Token            | Light     | Dark      | Job |
|------------------|-----------|-----------|-----|
| --bg             | #f4f3f1   | #121212   | The page ground |
| --surface        | #ffffff   | #1c1c1e   | Cards and lists sit on it |
| --raised         | #ebe8e3   | #2c2c2e   | Day header rows, active tab, your chat bubbles |
| --text           | #1c1917   | #f5f5f4   | Ink: all text and every money figure |
| --muted          | #625d57   | #a6a19b   | Secondary text: dates, categories, hints |
| --border         | #e7e4df   | #2c2c2e   | Card edges and row dividers (decorative) |
| --control-border | #7d776f   | #807b75   | Inputs, outline buttons, chips (3:1+) |
| --accent         | #1f6f48   | #4cc38a   | THE green: primary buttons only |
| --accent-text    | #ffffff   | #0b0f0c   | Text on a green button |
| --data           | #1c1917   | #f5f5f4   | Chart lines and bars: ink, never green |
| --error          | #b42318   | #f0697f   | Errors, as text |
| --warning        | #8a4b08   | #f0b429   | Budget "likely over", as text |
| --cat-1…8, --cat-neutral | dataviz palette | its dark steps | The Add page donut only, colour-blind validated |

Every text colour is 4.5:1 or better on --bg, --surface and --raised (controls 3:1+).

## 2. Type, sizes, spacing

- One family: **Geist** (system-ui fallback). No second typeface.
- Sizes: h1 28px/700 · h2 19px/650 · emphasis 17px · body 16px ·
  buttons and secondary 15px · meta 14px · smallest 13px. Nothing below 13px.
- Money always uses tabular figures; totals are bold ink.
- Spacing: 4 · 8 · 12 · 16 · 20 · 24 (2 / 6 / 10 / 14 only for fine optical fixes).
  Page side margin 20px.
- Corners: cards 8px; buttons, inputs and chips 6px.
- Every tap target is at least 44px tall.

## 3. App icon

A white receipt with three lines on a rounded square (corner radius 112 of 512),
in the app's green **#1f6f48**. The manifest's theme colour is the same green.
The receipt sits well inside the square: keep that clear space, so the maskable
version survives any crop.

## 4. Five things this app never does

1. Green on anything that isn't an action: no green totals, bars or chart lines.
2. GBP and MYR in one figure, or a "+" between them. Always "£… · RM …".
3. Red and green for more/less. An arrow plus the word "more" or "less".
4. Decoration: coloured card-edge strips, tinted pills behind words, gradients,
   emoji as icons, shadows on anything that doesn't float.
5. Money worked out in the browser. Every sum shown comes from SQL.

## 5. Done right, in full: the Expenses list

Heading "Your spending" (h1, 28px). Month arrows with the month name (19px).
One row of outline chips (6px corners); the selected chip is solid ink, not green.
Below: the month total in bold ink, "£180.70 · RM 42.20", with "spent in December"
in --muted beside it. Then ONE white card (8px corners, --border edge) holding the
whole month. Each day is a --raised header row: "Sun 6 Dec" in muted 14px on the
left, the day's SQL total in ink on the right. Under it are the expense rows:
merchant in 600 ink, category in muted 14px below, amount bold with tabular
figures on the right, a 1px --border between rows. No green anywhere on the
screen, because nothing on it is an action.
