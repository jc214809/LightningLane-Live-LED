"""The settings page's stylesheet, inline in every page: the setup hotspot has no internet to fetch one from."""

STYLE = """
/* The logo's storybook night: navy and indigo, with gold. */
:root {
  --navy: #0e1440; --indigo: #2b1d63; --gold: #f2b84b; --gold-lt: #ffe6a6; --led-bg: #04061a;
  --bg: #f4f2fa; --surface: #fff; --surface-2: #f8f6fd; --border: #e4e0f0; --border-strong: #cfc9e2;
  --text: #151a3f; --text-2: #454a6e; --text-3: #6b6f8f;
  --accent: #3a2d8f; --accent-hover: #2b2070; --accent-soft: #ece8fb; --on-accent: #fff;
  --primary-bg: linear-gradient(135deg, var(--navy), var(--indigo)); --primary-text: var(--gold-lt);
  --good: #067647; --good-bg: #ecfdf3; --good-line: #abefc6;
  --bad: #b42318; --bad-bg: #fef3f2; --bad-line: #fecdca;
  --warn: #93370d; --warn-bg: #fffaeb; --warn-line: #fedf89;
  --shadow: 0 1px 2px rgba(14, 20, 64, .06), 0 1px 3px rgba(14, 20, 64, .08);
  color-scheme: light dark;
}
@media (prefers-color-scheme: dark) { :root {
  --bg: #0a0d26; --surface: #121638; --surface-2: #181d45; --border: #262b58; --border-strong: #383e72;
  --text: #eef0fb; --text-2: #bcc0dc; --text-3: #8d92b5;
  --accent: #f2b84b; --accent-hover: #ffd27a; --accent-soft: #2c2748; --on-accent: #0e1440;
  --primary-bg: linear-gradient(135deg, #ffd27a, #f2b84b); --primary-text: #0e1440;
  --good: #75e0a7; --good-bg: #0c2a1c; --good-line: #14532d;
  --bad: #fda29b; --bad-bg: #2d1412; --bad-line: #5c1f1a;
  --warn: #fec84b; --warn-bg: #2b2110; --warn-line: #5c4313;
  --shadow: 0 1px 2px rgba(0, 0, 0, .45);
} }
.serif, .page-head h1, .brand-name, .auth h1 { font-family: ui-serif, "Iowan Old Style", Georgia, "Noto Serif", serif; }
* { box-sizing: border-box; }
html { scroll-padding-top: 84px; }
body { margin: 0; background: var(--bg); color: var(--text); -webkit-font-smoothing: antialiased;
  font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2;
  stroke-linecap: round; stroke-linejoin: round; flex: none; }
h1, h2, h3, p { margin: 0; }
a { color: var(--accent); }

/* Top bar: always the logo's night sky, a scatter of stars, a gold edge */
.topbar { position: sticky; top: 0; z-index: 20; color: #eef0fb; border-bottom: 1px solid rgba(242, 184, 75, .45);
  background: radial-gradient(1.6px 1.6px at 12% 30%, #fff8 50%, transparent 51%),
              radial-gradient(1.6px 1.6px at 38% 70%, #fff6 50%, transparent 51%),
              radial-gradient(2px 2px at 61% 25%, #fff9 50%, transparent 51%),
              radial-gradient(1.6px 1.6px at 79% 62%, #fff6 50%, transparent 51%),
              radial-gradient(1.6px 1.6px at 92% 22%, #fff7 50%, transparent 51%),
              linear-gradient(120deg, var(--navy), var(--indigo)); }
.topbar-in { max-width: 1080px; margin: 0 auto; padding: 0 16px; height: 60px;
  display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
.mark { width: 38px; height: 38px; border-radius: 10px; overflow: hidden; flex: none;
  box-shadow: 0 0 0 1px rgba(242, 184, 75, .5); }
.mark img { width: 100%; height: 100%; display: block; }
.brand-name { font-style: italic; font-weight: 600; font-size: 19px; color: var(--gold-lt); line-height: 1.1;
  white-space: nowrap; }
.brand-sub { color: #c9cdea; font-size: 10px; font-weight: 650; letter-spacing: .3em; text-transform: uppercase; }
.brand-sub::before, .brand-sub::after { content: "\\2726"; color: var(--gold); margin: 0 .45em; letter-spacing: 0; }
.top-meta { display: flex; align-items: center; gap: 8px; }
.chip { display: inline-flex; align-items: center; gap: 6px; height: 28px; padding: 0 10px; border-radius: 999px;
  border: 1px solid var(--border); background: var(--surface-2); color: var(--text-2); font-size: 13px;
  font-weight: 500; white-space: nowrap; }
.chip svg { width: 14px; height: 14px; }
.chip.warn { color: var(--warn); background: var(--warn-bg); border-color: var(--warn-line); }
.chip.good { color: var(--good); background: var(--good-bg); border-color: var(--good-line); }
.topbar .chip { background: rgba(255, 255, 255, .08); border-color: rgba(255, 255, 255, .18); color: #e6e8f7; }
.topbar .chip.warn { color: #fec84b; border-color: #fec84b66; background: #fec84b1a; }
.topbar .chip.good { color: #75e0a7; border-color: #75e0a766; background: #75e0a71a; }
.topbar form { margin: 0; }
.topbar button { height: 28px; padding: 0 10px; font-size: 13px; }
.topbar .ghost { color: var(--gold-lt); }
.topbar .ghost:hover { background: rgba(255, 255, 255, .1); }
/* The board's name stays on a phone: a long one is cut short rather than pushing Sign out off the bar. */
.top-meta, .chip.board { min-width: 0; }
.chip.board span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.topbar form, .chip.warn { flex: none; }
/* No room on a phone for both badges: in setup mode the board's name gives way. */
@media (max-width: 520px) { .brand-sub, .chip.board:has(+ .chip.warn) { display: none; } .brand { flex: none; } }

/* Layout */
.shell { max-width: 1080px; margin: 0 auto; padding: 28px 16px 128px; display: grid; gap: 32px; }
@media (min-width: 960px) { .shell { grid-template-columns: 200px minmax(0, 1fr); } }
.toc { display: none; }
@media (min-width: 960px) {
  .toc { display: block; position: sticky; top: 88px; align-self: start; }
  .toc a { display: flex; align-items: center; gap: 10px; padding: 7px 10px; border-radius: 8px;
    color: var(--text-2); text-decoration: none; font-weight: 500; font-size: 14px; }
  .toc a:hover { background: var(--surface); color: var(--text); }
  .toc a.on { background: var(--accent-soft); color: var(--accent); box-shadow: inset 2px 0 0 var(--gold); }
  .toc svg { width: 16px; height: 16px; }
}
.page-head { margin-bottom: 20px; }
.page-head h1 { font-size: 28px; font-weight: 600; font-style: italic; letter-spacing: -.02em; }
.page-head h1::after { content: " \\2726"; color: var(--gold); font-style: normal; font-size: .7em; vertical-align: .2em; }
.page-head p { color: var(--text-2); margin-top: 4px; }
.stack { display: grid; gap: 20px; }
.stack.before { margin-bottom: 20px; }

/* Cards */
.card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; box-shadow: var(--shadow); }
.card-head { display: flex; gap: 14px; align-items: flex-start; padding: 18px 20px; border-bottom: 1px solid var(--border); }
.card-icon { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; flex: none;
  background: linear-gradient(135deg, var(--navy), var(--indigo)); color: var(--gold);
  box-shadow: inset 0 0 0 1px rgba(242, 184, 75, .35); }
.card-head h2 { font-size: 16px; font-weight: 650; letter-spacing: -.01em; }
.card-head p { color: var(--text-3); font-size: 13.5px; margin-top: 2px; }
.card-body { padding: 4px 20px 18px; }
details.card > summary { list-style: none; cursor: pointer; border-bottom: 0; border-radius: 14px; }
details.card > summary::-webkit-details-marker { display: none; }
details.card[open] > summary { border-bottom: 1px solid var(--border); border-radius: 14px 14px 0 0; }
.chev { margin-left: auto; align-self: center; color: var(--text-3); transition: transform .15s; }
details[open] .chev { transform: rotate(180deg); }
.card-body h3 { font-size: 12px; font-weight: 650; text-transform: uppercase; letter-spacing: .06em;
  color: var(--text-3); margin: 22px 0 4px; }

/* Fields */
.field { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); gap: 6px 28px;
  padding: 16px 0; border-top: 1px solid var(--border); align-items: start; }
.card-body > .field:first-child, .card-body > h3 + .field, .notice + .field { border-top: 0; }
.field.inline { grid-template-columns: minmax(0, 1fr) auto; align-items: center; }
.field-label label, .label { font-weight: 550; display: inline-block; }
.hint { color: var(--text-3); font-size: 13px; margin-top: 3px; }
.label-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
@media (max-width: 640px) { .field { grid-template-columns: 1fr; } .field.inline { grid-template-columns: 1fr auto; } }
input[type=text], input[type=password], input[type=number], input[type=date], input[type=time], select {
  width: 100%; height: 40px; font: inherit; color: var(--text); background: var(--surface);
  padding: 0 12px; border: 1px solid var(--border-strong); border-radius: 8px;
  transition: border-color .15s, box-shadow .15s; }
/* iOS Safari gives date and time boxes a width of their own, which pushes them out of their column. */
input[type=date], input[type=time] { -webkit-appearance: none; appearance: none; display: block; min-width: 0; }
input::-webkit-date-and-time-value { margin: 0; text-align: left; line-height: 38px; }  /* the 40px box, less its border */
input::placeholder { color: var(--text-3); }
select { appearance: none; padding-right: 34px; background-repeat: no-repeat; background-position: right 11px center;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%238b94a5' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E"); }
input:hover, select:hover { border-color: var(--text-3); }
input:focus, select:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 14px; }
.pair { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); gap: 10px; align-items: center; }
.pair span { color: var(--text-3); font-size: 13px; }
.below { margin-top: 8px; }
.volume { display: flex; gap: 12px; align-items: center; }
.volume input[type=range] { flex: 1; min-width: 0; accent-color: var(--accent); }
.volume input[type=number] { width: 5.5em; flex: none; }
.buttons { display: flex; flex-wrap: wrap; gap: 8px; }
.volume-status:empty { display: none; }
.volume-status[data-ok="false"] { color: var(--bad); }
.pill { display: inline-flex; align-items: center; gap: 4px; padding: 1px 8px; border-radius: 999px; font-size: 12px;
  font-weight: 550; background: var(--surface-2); color: var(--text-3); border: 1px solid var(--border); }
.pill.ok { color: var(--good); background: var(--good-bg); border-color: var(--good-line); }
.pill svg { width: 12px; height: 12px; }

/* Switches */
.switch { appearance: none; margin: 0; width: 42px; height: 24px; border-radius: 999px; position: relative;
  background: var(--border-strong); cursor: pointer; transition: background .15s; flex: none; }
.switch::after { content: ""; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%;
  background: #fff; box-shadow: 0 1px 2px rgba(0, 0, 0, .3); transition: transform .15s; }
.switch:checked { background: var(--accent); }
.switch:checked::after { transform: translateX(18px); }
.switch:focus-visible { outline: none; box-shadow: 0 0 0 3px var(--accent-soft), 0 0 0 1px var(--accent); }

/* Ride-down alerts: the switch and its screens in one box */
.ride-group { border: 1px solid var(--border-strong); border-radius: 12px; margin-top: 8px; overflow: hidden; }
.ride-group > .field { border: 0; background: var(--surface-2); padding: 14px; }
.ride-screens { padding: 2px 14px 10px 28px; border-top: 1px solid var(--border); }
.ride-screen { display: grid; grid-template-columns: 112px minmax(0, 1fr) auto; gap: 12px; align-items: center; padding: 8px 0; }
.ride-screen .led { padding: 4px; border-radius: 7px; }
.ride-screen .led img { width: 104px; height: 52px; }
.ride-screen-text label { font-weight: 550; display: block; }
.ride-screen-text .hint { display: block; margin-top: 0; }
.ride-group:has(#ride_down_alerts:not(:checked)) .ride-screens { display: none; }

/* Park chips, numbered in the order the board shows them */
.park-chips { list-style: none; margin: 0; padding: 16px 0 4px; display: flex; flex-wrap: wrap; gap: 8px;
  counter-reset: park; }
.park-chip { counter-increment: park; display: inline-flex; align-items: center; gap: 6px; height: 36px;
  padding: 0 4px 0 6px; border-radius: 999px; border: 1px solid var(--accent); background: var(--accent-soft);
  color: var(--text); font-weight: 550; max-width: 100%; }
.park-chip::before { content: counter(park); width: 22px; height: 22px; border-radius: 50%; display: grid;
  place-items: center; flex: none; background: var(--primary-bg); color: var(--primary-text); font-size: 12px; font-weight: 650; }
.park-chip.unknown { border-color: var(--bad-line); background: var(--bad-bg); color: var(--bad); }
.park-chip.unknown::before { background: var(--bad); }
.park-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
/* The X ticks the park's remove box, as a trip's does: gone from the page, and from config.json on save. */
.park-chip:has(.chip-x input:checked) { display: none; }
.chip-btn, .chip-x { position: relative; width: 28px; height: 28px; padding: 0; border-radius: 50%; display: grid;
  place-items: center; color: var(--text-3); background: transparent; cursor: pointer; flex: none; }
.chip-btn:hover { color: var(--accent); background: var(--surface); }
.chip-x:hover { color: var(--bad); background: var(--surface); }
.chip-btn svg, .chip-x svg { width: 15px; height: 15px; }
.chip-x input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.chip-x:has(input:focus-visible) { box-shadow: 0 0 0 3px var(--accent-soft), 0 0 0 1px var(--accent); }
.park-chip:first-child .chip-btn { display: none; }
.add-row { display: flex; gap: 8px; }
.add-row input { flex: 1; min-width: 0; }
.field-error { color: var(--bad); font-size: 13px; margin-top: 6px; }

/* Trips */
.schedule { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; padding: 4px 0 8px; }
.schedule-wrap[hidden] { display: none; }
.schedule-note { margin: 0 0 10px; }
@media (max-width: 640px) { .schedule { grid-template-columns: 1fr 1fr; } }
.trips { display: grid; gap: 10px; padding-top: 16px; }
.trip { position: relative; display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr) minmax(0, 1fr);
  gap: 12px; align-items: end; padding: 14px 44px 14px 14px; border: 1px solid var(--border); border-radius: 10px;
  background: var(--surface-2); }
/* The X ticks the trip's remove box; a removed trip is gone from the page, and from config.json on save. */
.trip:has(.trip-x input:checked) { display: none; }
@media (max-width: 640px) { .trip { grid-template-columns: 1fr 1fr; } .trip .wide { grid-column: 1 / -1; } }
.mini { display: block; font-size: 12.5px; font-weight: 550; color: var(--text-2); margin-bottom: 5px; }
.trip-x { position: absolute; top: 8px; right: 8px; width: 28px; height: 28px; border-radius: 8px; display: grid;
  place-items: center; color: var(--text-3); cursor: pointer; transition: background .15s, color .15s; }
.trip-x:hover { color: var(--bad); background: var(--bad-bg); }
.trip-x input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.trip-x svg { width: 16px; height: 16px; }
.trip-x:has(input:focus-visible) { box-shadow: 0 0 0 3px var(--accent-soft), 0 0 0 1px var(--accent); }

/* Shows */
.share { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 0 0 16px; }
.share-status { color: var(--text-2); font-size: 13px; }
.share-status.bad { color: var(--bad); }
.table-wrap { overflow-x: auto; margin: 6px 0 14px; }
table.odds { width: 100%; border-collapse: collapse; font-size: 14px; }
.odds th, .odds td { text-align: left; padding: 9px 10px; border-top: 1px solid var(--border); vertical-align: top; }
.odds thead th { border-top: 0; font-size: 12px; font-weight: 600; color: var(--text-3); white-space: nowrap; }
.odds th button { background: none; border: 0; padding: 2px 4px; margin: -2px -4px; font: inherit; color: inherit;
  cursor: pointer; border-radius: 4px; }
.odds th button:hover { color: var(--text); }
.odds th button:focus-visible { outline: 2px solid var(--accent); }
/* Only the sorted column says which way. CSS escapes need a doubled backslash in this Python string: a
   single one is Python's octal escape, and "\\2195" once reached the browser as a control character and "95". */
.odds th[aria-sort=ascending] button::after { content: " \\25B2"; }
.odds th[aria-sort=descending] button::after { content: " \\25BC"; }
.odds td:nth-child(2) { font-weight: 550; min-width: 150px; }
.odds td input[type=number] { width: 92px; }
.odds .none { color: var(--text-3); }
.odds th:last-child, .odds td:last-child { width: 100%; }
.odds tfoot th, .odds tfoot td { border-top: 2px solid var(--border-strong); font-weight: 600; }
.odds .total-sub { font-weight: 400; font-size: 12px; color: var(--text-3); }
.odds .over { color: var(--bad); }
.rides-cell { display: flex; align-items: flex-start; gap: 12px; }
.ride-names { flex: 1; min-width: 160px; color: var(--text-2); line-height: 1.4; padding-top: 4px; }
.ride-names.none { color: var(--text-3); }
.ride-names .ride { display: block; }  /* one ride per line */
.odds .add-rides { flex: none; margin-left: auto; width: 30px; height: 30px; padding: 0; display: inline-grid;
  place-items: center; }
.odds .add-rides svg { width: 16px; height: 16px; }
.odds tr.ride-row td { border-top: 0; padding: 0 10px 14px; }
.ride-pick { border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; background: var(--surface-2); }
.ride-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 10px; }
.ride-bar.ride-foot { margin: 12px 0 0; justify-content: flex-end; }
.ride-pick input[type=search] { width: 100%; max-width: 320px; }
.odds .add-rides[aria-expanded=true] svg { transform: rotate(45deg); }
.ride-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px 20px; align-items: start; }
.ride-pick h4 { margin: 0 0 6px; font-size: 12px; color: var(--text-3); text-transform: uppercase; letter-spacing: .04em; }
.ride-pick label { display: flex; gap: 8px; align-items: center; padding: 3px 0; font-weight: 400; }
.ride-pick label[hidden], .ride-park[hidden], .ride-pick p[hidden] { display: none; }
.ride-pick p { margin: 0; color: var(--text-3); }
.shows { display: grid; padding-top: 6px; }
.show { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 12px 24px; align-items: center;
  padding: 14px 0; border-top: 1px solid var(--border); }
.show:first-child { border-top: 0; }
.show-name { font-weight: 550; }
.show-ctl { display: flex; align-items: center; gap: 22px; }
.show-ctl select { width: 120px; }
.show-ctl label { display: flex; flex-direction: column; align-items: flex-start; gap: 5px; }
.show-ctl label .mini { margin: 0; }
@media (max-width: 640px) { .show { grid-template-columns: 1fr; } }

/* Buttons */
button, .btn { font: inherit; font-weight: 600; display: inline-flex; align-items: center; justify-content: center;
  gap: 8px; height: 40px; padding: 0 16px; border-radius: 9px; cursor: pointer; border: 1px solid transparent;
  transition: background .15s, border-color .15s; }
.primary { background: var(--primary-bg); color: var(--primary-text); box-shadow: var(--shadow); }
.primary:hover { background: var(--primary-bg); filter: brightness(1.12); }
.primary:disabled { opacity: .7; cursor: progress; }
.secondary { background: var(--surface); color: var(--text); border-color: var(--border-strong); box-shadow: var(--shadow); }
.secondary:hover { background: var(--surface-2); }
.secondary:disabled { opacity: .55; cursor: not-allowed; }
.changes { margin: 0 0 12px; }
.changes ul { margin: 6px 0 0; padding-left: 0; list-style: none; display: grid; gap: 4px; font-size: 14px; }
.changes li { display: flex; gap: 8px; }
.changes li a, .changes li .mono { flex: none; min-width: 3.2em; color: var(--text-3); }
.changes .note { display: block; margin-top: 1px; }
.notice .changes { margin: 8px 0 0; }
.ghost { background: transparent; color: var(--accent); padding: 0 10px; }
.ghost:hover { background: var(--accent-soft); }
button:focus-visible, summary:focus-visible, a:focus-visible { outline: none; box-shadow: 0 0 0 3px var(--accent-soft), 0 0 0 1px var(--accent); }
.block { width: 100%; }

/* Notices */
.notice { display: flex; gap: 12px; align-items: flex-start; padding: 12px 14px; border-radius: 10px;
  border: 1px solid; margin-bottom: 16px; font-size: 14px; }
.notice svg { margin-top: 1px; }
.notice ul { margin: 4px 0 0; padding-left: 18px; }
.notice.good { color: var(--good); background: var(--good-bg); border-color: var(--good-line); }
.notice.bad { color: var(--bad); background: var(--bad-bg); border-color: var(--bad-line); }
.notice.warn { color: var(--warn); background: var(--warn-bg); border-color: var(--warn-line); }
.notice.info { color: var(--text-2); background: var(--surface-2); border-color: var(--border); }
.notice.info svg { color: var(--accent); }
.card-body > .notice { margin: 16px 0 0; }
.notice.new { color: var(--text); background: var(--accent-soft); border-color: var(--accent); }
.notice.new svg { color: var(--accent); }
.notice .when { color: var(--text-3); font-weight: 400; }
#update-check { margin-top: 14px; }  /* room between the channel picker and Check, and what the check found */
.steps { list-style: none; margin: 10px 0; padding: 0; display: grid; gap: 6px; }
.steps li { display: flex; align-items: center; gap: 10px; color: var(--text-3); }
.steps li::before { content: ""; flex: none; width: 8px; height: 8px; border-radius: 50%; border: 2px solid currentColor; }
.steps li.done { color: var(--good); }
.steps li.done::before { background: currentColor; }
.steps li.now { color: var(--text); font-weight: 600; }
.steps li.now::before { border-color: var(--accent); background: var(--accent); animation: beat 1.2s ease-in-out infinite; }
.steps li.failed { color: var(--bad); font-weight: 600; }
.steps li.failed::before { background: currentColor; }
@keyframes beat { 50% { opacity: .3; } }
@media (prefers-reduced-motion: reduce) { .steps li.now::before { animation: none; } }

/* Save bar */
.savebar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 20; border-top: 1px solid rgba(242, 184, 75, .5);
  background: color-mix(in srgb, var(--surface) 90%, transparent); backdrop-filter: saturate(1.4) blur(10px); }
.savebar-in { max-width: 1080px; margin: 0 auto; padding: 12px 16px; display: flex; align-items: center;
  justify-content: space-between; gap: 16px; }
.save-buttons { display: flex; flex-direction: row-reverse; gap: 10px; flex: none; }
.save-buttons [aria-disabled] { opacity: .7; cursor: progress; }
@media (max-width: 520px) { .savebar .status { display: none; } .save-buttons { flex: 1; } .save-buttons button { flex: 1; } }
.status { display: flex; align-items: center; gap: 8px; color: var(--text-3); font-size: 13.5px; }
.dot { width: 8px; height: 8px; border-radius: 50%; background: var(--good); flex: none; }
.status.dirty { color: var(--text); font-weight: 550; }
.status.dirty .dot { background: #f79009; }

/* Sign-in and message pages */
.center { min-height: calc(100vh - 60px); display: grid; place-items: center; padding: 32px 16px; }
.auth { width: 100%; max-width: 420px; padding: 28px; }
.auth-icon { width: 48px; height: 48px; border-radius: 14px; display: grid; place-items: center; margin-bottom: 18px;
  background: linear-gradient(135deg, var(--navy), var(--indigo)); color: var(--gold);
  box-shadow: inset 0 0 0 1px rgba(242, 184, 75, .35); }
.auth-icon svg { width: 24px; height: 24px; }
.auth h1 { font-size: 21px; font-weight: 600; letter-spacing: -.02em; }
/* Sign-in: the logo and wordmark crown the card. */
.auth-hero { display: grid; justify-items: center; gap: 10px; margin: -4px 0 20px; text-align: center; }
.auth-hero img { width: 76px; height: 76px; border-radius: 19px; box-shadow: 0 6px 20px rgba(14, 20, 64, .3); }
.auth-hero .brand-name { color: var(--accent); font-size: 24px; }
@media (prefers-color-scheme: dark) { .auth-hero .brand-name { color: var(--gold-lt); } }
.auth-hero .brand-sub { color: var(--text-3); }
.auth.signin h1, .auth.signin > p { text-align: center; }

/* What the board draws, on the page: the LED panel's black, its pixels kept sharp */
.led { background: var(--led-bg); border-radius: 10px; padding: 6px; display: inline-block; line-height: 0;
  box-shadow: inset 0 0 0 1px rgba(242, 184, 75, .25), 0 1px 3px rgba(14, 20, 64, .25); }
.led img { image-rendering: pixelated; display: block; border-radius: 3px; width: 128px; height: 64px; }
.preview-label { font-size: 12px; color: var(--text-3); margin-top: 6px; text-align: center; }
.previews { display: flex; gap: 18px; flex-wrap: wrap; align-items: center; padding: 16px 0 4px; }
.previews .led img { transition: filter .2s, transform .3s; }
.previews .hint { max-width: 320px; margin: 0; }
.previews [hidden] { display: none; }
.board-now { padding: 16px 20px; }
.now-head { display: flex; gap: 8px 14px; align-items: center; justify-content: space-between; flex-wrap: wrap; }
.board-now h2 { font-size: 16.5px; font-weight: 650; }
.board-now p { color: var(--text-3); font-size: 13px; margin-top: 10px; }
.board-now .now-note { color: var(--text-2); font-size: 13.5px; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px 18px; margin: 12px 0 0;
  padding-top: 12px; border-top: 1px solid var(--border); }
.facts dt { font-size: 12px; font-weight: 650; text-transform: uppercase; letter-spacing: .06em; color: var(--text-3); }
.facts dd { margin: 2px 0 0; font-size: 14px; font-weight: 600; color: var(--text); overflow-wrap: anywhere; }
.beat { display: inline-flex; align-items: center; gap: 8px; font-weight: 600; color: var(--good); }
.beat::before { content: ""; width: 9px; height: 9px; border-radius: 50%; background: currentColor;
  box-shadow: 0 0 0 4px var(--good-bg); animation: beat 2s ease-in-out infinite; }
.beat.quiet { color: var(--warn); } .beat.quiet::before { box-shadow: 0 0 0 4px var(--warn-bg); animation: none; }
.beat.none { color: var(--text-3); } .beat.none::before { box-shadow: none; animation: none; }
@media (prefers-reduced-motion: reduce) { .beat::before { animation: none; } }
.park-chips { gap: 12px; }
.park-chip { height: auto; border-radius: 12px; padding: 6px 6px 6px 8px; gap: 10px; }
.park-chip .led { padding: 3px; border-radius: 7px; }
.park-chip .led img { width: 64px; height: 32px; }
.noland { width: 64px; height: 32px; display: grid; place-items: center; font-size: 10px; color: #8d92b5;
  line-height: 1.2; text-align: center; }
.park-chip .led [hidden] { display: none; }
.countdown { display: flex; align-items: center; gap: 16px; margin: 16px 0 4px; flex-wrap: wrap; }
.countdown .led { padding: 10px 18px; line-height: 1.15; text-align: center; min-width: 140px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.countdown .big { display: block; color: #ffd23c; font-size: 26px; font-weight: 700; text-shadow: 0 0 8px rgba(255, 210, 60, .6); }
.countdown .line { display: block; color: #9fd8ff; font-size: 12px; letter-spacing: .08em; text-shadow: 0 0 6px rgba(159, 216, 255, .5); }
.countdown .hint { max-width: 360px; margin: 0; }
.trip.next { border-color: var(--gold); box-shadow: inset 3px 0 0 var(--gold); }
.trip .tag { position: absolute; top: -9px; left: 12px; font-size: 11px; font-weight: 650; padding: 0 8px;
  border-radius: 999px; background: var(--gold); color: #0e1440; }
.cast { list-style: none; margin: 0; padding: 16px 0 14px; display: flex; flex-wrap: wrap; gap: 6px; }
.cast li { font-size: 12.5px; padding: 2px 10px; border-radius: 999px; background: var(--surface-2);
  border: 1px solid var(--border); color: var(--text-2); }
.auth > p { color: var(--text-2); margin: 6px 0 22px; }
.step { display: flex; gap: 12px; padding: 16px 0; border-top: 1px solid var(--border); }
.step-n { width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; flex: none;
  background: var(--surface-2); border: 1px solid var(--border-strong); font-size: 12.5px; font-weight: 650; color: var(--text-2); }
.step-body { flex: 1; min-width: 0; }
.step-body p { color: var(--text-3); font-size: 13.5px; margin: 2px 0 12px; }
input.pin { height: 56px; text-align: center; font-size: 26px; font-weight: 650; letter-spacing: .5em;
  padding-left: .5em; font-variant-numeric: tabular-nums; margin-bottom: 12px; }
"""  # noqa: E501  (served as written: a stylesheet, not Python)
