// ── The illustrated header's picture, for the cards and the panel ─────────────
// Functions only: the card's and the panel's scripts both carry this module and can be loaded by the same page, where a
// second top-level const of the same name would be an error (a function may be declared again).

// A rooftop at dusk, 230 × 80 (x 200 to 430), drawn from the right of the banner: the city, a satellite dish and, on the
// parapet, a big screen showing the state of the subscriptions: a mosaic of channels with the LIVE sign (playing), a dark
// screen in standby (idle) or a red cross (offline). No ids, so that two cards on a page never share one.
export function iptvRooftopSvg(state, night) {
  var k = (day, dark) => (night ? dark : day);
  var playing = state !== 'offline' && state !== 'idle';
  var dark = '<rect x="323.5" y="7.5" width="93" height="47" fill="#0d1016" rx="1"/><path d="M323.5 7.5h41.85l-18.6 47h-23.25Z" fill="#fff" opacity=".05"/>';
  var screen;
  if (state === 'offline') {
    screen = `${dark}<g class="tv-x"><circle cx="370" cy="31" r="11" fill="#e5383b" stroke="#fff" stroke-width="1.5"/><path d="M365.8 26.800l8.4 8.400M374.2 26.800l-8.4 8.4" stroke="#fff" stroke-width="2.7" stroke-linecap="round"/></g>`;
  } else if (state === 'idle') {
    screen = `${dark}<text x="370" y="34" text-anchor="middle" font-size="7.5" font-weight="700" font-family="sans-serif" fill="#8b98a8">STANDBY</text>`;
  } else {
    screen = `<rect x="325" y="9" width="29" height="21" fill="#3fa7e0" rx="0.8"/>
      <path d="M325 30v-6q8 -6 15 -2t14 -2v10Z" fill="#8ccb6d"/>
      <circle cx="332" cy="16" r="2.5" fill="#fff"/>
      <rect x="325" y="31.5" width="29" height="21" fill="#e2574c" rx="0.8"/>
      <path d="M325 52.5v-6q8 -6 15 -2t14 -2v10Z" fill="#ffd98a"/>
      <circle cx="332" cy="38.5" r="2.5" fill="#fff"/>
      <rect x="326.5" y="33" width="6" height="3.5" fill="#000" rx="0.8" opacity=".45"/>
      <rect x="355.5" y="9" width="29" height="21" fill="#27377a" rx="0.8"/>
      <path d="M355.5 30l9 -11l7 7l6 -5l7 9Z" fill="#ff9d6b"/>
      <circle cx="377.5" cy="15" r="2.2" fill="#ffe9a8"/>
      <rect x="357" y="10.5" width="6" height="3.5" fill="#000" rx="0.8" opacity=".45"/>
      <rect x="355.5" y="31.5" width="29" height="21" fill="#6f4bc0" rx="0.8"/>
      <path d="M355.5 52.5l9 -11l7 7l6 -5l7 9Z" fill="#ffb3dc"/>
      <circle cx="377.5" cy="37.5" r="2.2" fill="#ffe9a8"/>
      <rect x="357" y="33" width="6" height="3.5" fill="#000" rx="0.8" opacity=".45"/>
      <rect x="386" y="9" width="29" height="21" fill="#2f8f4a" rx="0.8"/>
      <path d="M400.5 9v21" stroke="#fff" stroke-width="0.9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="400.5" cy="19.5" r="4.5" fill="none" stroke="#fff" stroke-width=".9"/>
      <rect x="387.5" y="10.5" width="6" height="3.5" fill="#000" rx="0.8" opacity=".45"/>
      <rect x="386" y="31.5" width="29" height="21" fill="#e8890c" rx="0.8"/>
      <path d="M386 52.5v-6q8 -6 15 -2t14 -2v10Z" fill="#fff0c9"/>
      <circle cx="393" cy="38.5" r="2.5" fill="#fff"/>
      <rect x="387.5" y="33" width="6" height="3.5" fill="#000" rx="0.8" opacity=".45"/>
      <g class="tv-show"><rect x="324.5" y="8.5" width="30" height="22" fill="none" rx="1" stroke="#4ade80" stroke-width="1.8"/></g>
      <g class="tv-live"><rect x="326.5" y="10.5" width="14" height="5.5" rx="1" fill="#e5383b"/><text x="333.5" y="14.7" text-anchor="middle" font-size="4.2" font-weight="700" font-family="sans-serif" fill="#fff">LIVE</text></g>`;
  }
  return `<svg class="scene ${state}" viewBox="200 0 230 80" preserveAspectRatio="xMaxYMax slice" aria-hidden="true" focusable="false">
    ${night ? `<circle cx="240" cy="16" r="19.5" fill="${k("#ffb56b", "#dfe8ff")}" opacity="${k("0.21", "0.14")}"/><circle cx="240" cy="16" r="6.5" fill="#f1ecd2"/><g fill="#d6cfae" opacity=".8"><circle cx="238" cy="14.5" r="1.56"/><circle cx="242.2" cy="17.4" r="1.95"/><circle cx="239.4" cy="19.4" r="0.97"/></g>` : `<ellipse cx="240" cy="40" rx="40" ry="34" fill="${k("#ffb56b", "#dfe8ff")}" opacity="${k("0.21", "0.14")}"/>`}
    <rect x="210" y="56" width="20" height="24" fill="${k("#c98a9c", "#2b3556")}"/>
    <rect x="213" y="60" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="222" y="60" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="213" y="67" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="222" y="67" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="213" y="74" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="222" y="74" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="232" y="48" width="18" height="32" fill="${k("#b57a92", "#243050")}"/>
    <rect x="235" y="52" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="243" y="52" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="235" y="59" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="243" y="59" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="235" y="66" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="243" y="66" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="404" y="40" width="26" height="40" fill="${k("#c98a9c", "#2b3556")}"/>
    <rect x="407" y="44" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="419" y="44" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="407" y="51" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="419" y="51" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="407" y="58" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="419" y="58" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="252" y="60" width="22" height="20" fill="${k("#b57a92", "#243050")}"/>
    <rect x="255" y="64" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="265" y="64" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="255" y="71" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="265" y="71" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="255" y="78" width="3.5" height="4" fill="#ffd86b"/>
    <rect x="265" y="78" width="3.5" height="4" fill="${k("#a86a84", "#1c2644")}"/>
    <rect x="268" y="62" width="162" height="18" fill="${k("#a25843", "#4e3128")}"/>
    <rect x="264" y="59" width="170" height="4" fill="${k("#d98a6b", "#6b463b")}" rx="1"/>
    <path d="M292 60V38" stroke="#7b8794" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <g transform="rotate(-28 292 36)"><ellipse cx="292" cy="36" rx="17" ry="8" fill="${k("#f4f6f8", "#aeb8c6")}" stroke="#8b98a8"/><ellipse cx="292" cy="34.5" rx="13" ry="5" fill="${k("#d5dde5", "#8b97a7")}"/><path d="M292 34V20" stroke="#7b8794" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round"/><circle cx="292" cy="19" r="2.6" fill="#e5383b"/></g>
    ${playing ? `<g class="tv-wave"><path d="M280 14q-7 -1 -10 5M277 7q-11 0 -16 9" stroke="${k("#e5383b", "#ff8a8a")}" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>` : ''}
    <path d="M310 60V30M302 34h16M304 40h12M306 46h8" stroke="${k("#59636f", "#9fb0c8")}" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="322" y="6" width="96" height="50" fill="#14101f" rx="2.5"/>
    <path d="M340 56v4M400 56v4" stroke="#24303d" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    ${screen}
    <circle class="tv-led" cx="370" cy="54.8" r="1" fill="${playing ? '#4ade80' : state === 'idle' ? '#ffa600' : '#e5383b'}"/>
  </svg>`;
}

// The dusk sky, the night one, and the gravel of the roof under the picture.
export function iptvRooftopStyle() {
  return `
    .banner { background: linear-gradient(#ffeede, #f2a98f); }
    .banner.night { background: linear-gradient(#1a2143, #3d3560); }
    .banner .ground { background: linear-gradient(#9aa5b1, #7f8b98); }
    .banner.night .ground { background: linear-gradient(#3b4350, #2b323d); }
    .banner .scene { overflow: hidden; }
    .tv-show { animation: tv-show 4s ease-in-out infinite; }
    .tv-wave { animation: tv-show 2s ease-in-out infinite; }
    .scene.idle .tv-led { animation: tv-led 3s ease-in-out infinite; }
    @keyframes tv-show { 50% { opacity: .2; } }
    @keyframes tv-led { 50% { opacity: .25; } }
    @media (prefers-reduced-motion: reduce) { .tv-show, .tv-wave, .tv-led { animation: none !important; } }
`;
}

// The picture fades in right of the header's text, whatever its length and the card's width: --sf0 and --sf1 are where
// the fade starts and ends in the picture. `limit`: the share of the picture the text may cover at most.
export function fitScene(root, text, limit) {
  const banner = root?.querySelector?.(".banner");
  const box = banner?.querySelector?.(".scene")?.getBoundingClientRect?.();
  if (!box?.width || !banner.style?.setProperty) return;
  let end = 0;
  for (const n of banner.querySelectorAll(text)) {
    const range = document.createRange();
    range.selectNodeContents(n);
    end = Math.max(end, Math.min(n.getBoundingClientRect().right, range.getBoundingClientRect().right));
  }
  const from = Math.round(Math.min(Math.max(end - box.left - 4, 0), box.width * limit));
  banner.style.setProperty("--sf0", `${from}px`);
  banner.style.setProperty("--sf1", `${from + Math.round(box.width * 0.15)}px`);
}
