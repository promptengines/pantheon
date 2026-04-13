// Pantheon Dashboard — client app.
//
// Served directly from serve.py on localhost:8901. All mutations require
// the backend; this is intentionally a localhost-only control plane.

const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '']);
const API_BASE = LOCAL_HOSTS.has(location.hostname)
  ? ''                          // same-origin, served by serve.py
  : 'http://localhost:8901';    // remote host → call local backend

const API = {
  status:      API_BASE + '/api/status',
  presets:     API_BASE + '/api/presets',
  providers:   API_BASE + '/api/providers',
  switch:      API_BASE + '/api/switch',
  restart:     API_BASE + '/api/restart',
  applyPolicy: API_BASE + '/api/apply-policy',
  policyRead:  API_BASE + '/api/policy',
  policyStack: API_BASE + '/api/policy/default-stack',
  docs:        API_BASE + '/api/docs',
  deityMd:     (path) => API_BASE + '/api/deity-md?path=' + encodeURIComponent(path),
  deityMdPost: API_BASE + '/api/deity-md',
  benchScorecard: API_BASE + '/api/benchmarks/scorecard',
  benchDeity:  (id) => API_BASE + '/api/benchmarks/deity/' + encodeURIComponent(id),
  benchRun:    API_BASE + '/api/benchmarks/runs',
  spend:       (w) => API_BASE + '/api/spend?window=' + encodeURIComponent(w),
  spendByProvider: (w) => API_BASE + '/api/spend/by-provider?window=' + encodeURIComponent(w),
  spendTimeseries: (d) => API_BASE + '/api/spend/timeseries?days=' + (d || 30),
  heartbeats:  API_BASE + '/api/heartbeats',
};

// Timeseries cache — one fetch per refresh, shared by Deity and Provider tabs.
let _spendTimeseries = null;
async function getSpendTimeseries() {
  if (_spendTimeseries) return _spendTimeseries;
  try {
    _spendTimeseries = await fetchJSON(API.spendTimeseries(30));
  } catch {
    _spendTimeseries = { days: [], deities: {}, providers: {} };
  }
  return _spendTimeseries;
}
function clearSpendTimeseries() { _spendTimeseries = null; }

const grid = document.getElementById('grid');
const tpl = document.getElementById('card-template');
const refreshBtn = document.getElementById('refresh-btn');
const restartAllBtn = document.getElementById('restart-all-btn');
const collapseAllBtn = document.getElementById('collapse-all-btn');
const summaryRunning = document.getElementById('summary-running');
const summaryCost24h = document.getElementById('summary-cost24h');
const summaryUpdated = document.getElementById('summary-updated');
const providersGrid = document.getElementById('providers-grid');
const sidebarList = document.getElementById('sidebar-list');
const sidebar = document.getElementById('sidebar');
const sidebarToggle = document.getElementById('sidebar-toggle');

let presets = [];
let presetProviders = [];   // [{id, label, tier, model_count}, ...]

// ─── Sidebar collapse persistence ────────────────────────────────────────────
const SIDEBAR_KEY = 'pantheon.sidebar.collapsed.v1';
try {
  if (localStorage.getItem(SIDEBAR_KEY) === '1') sidebar.classList.add('collapsed');
} catch {}
sidebarToggle.addEventListener('click', () => {
  const on = sidebar.classList.toggle('collapsed');
  try { localStorage.setItem(SIDEBAR_KEY, on ? '1' : '0'); } catch {}
});

// ─── Collapsed-card persistence ──────────────────────────────────────────────
// Cards are rebuilt on every 15s refresh, so we persist which profiles are
// collapsed in localStorage and re-apply after render.

const COLLAPSED_KEY = 'pantheon.collapsed.v1';
function loadCollapsed() {
  try { return new Set(JSON.parse(localStorage.getItem(COLLAPSED_KEY) || '[]')); }
  catch { return new Set(); }
}
function saveCollapsed(set) {
  try { localStorage.setItem(COLLAPSED_KEY, JSON.stringify([...set])); } catch {}
}
let collapsedProfiles = loadCollapsed();

// ─── Fetch helpers ───────────────────────────────────────────────────────────

async function fetchJSON(url, opts = {}) {
  let res;
  try {
    res = await fetch(url, opts);
  } catch (err) {
    const netErr = new Error('backend unreachable');
    netErr.isNetworkError = true;
    throw netErr;
  }
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`${res.status} ${res.statusText} — ${text.slice(0, 300)}`);
  }
  return res.json();
}

function showBackendBanner(show) {
  const el = document.getElementById('backend-banner');
  if (el) el.hidden = !show;
  const target = document.getElementById('banner-target');
  if (target) target.textContent = API_BASE || location.origin;
}

// ─── Formatters ──────────────────────────────────────────────────────────────

function fmtUSD(n) {
  if (n === null || n === undefined || isNaN(n)) return '—';
  const abs = Math.abs(n);
  if (abs < 0.01 && abs > 0) return '<$0.01';
  return (n < 0 ? '-$' : '$') + abs.toFixed(2);
}

function fmtTokens(n) {
  if (!n) return '0';
  if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M';
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'k';
  return String(n);
}

// Cost grammar ─────────────────────────────────────────────────────────
// Money cells get color (actual=gold, implied=purple, $0=ghost) and a
// magnitude weight (sm < $1, md < $10, lg ≥ $10) so the eye lands on
// large numbers automatically. Returns class string for the cell.
function moneyClass(value, role /* 'actual' | 'implied' */) {
  if (!value || value === 0) return `money-zero`;
  const cls = role === 'actual' ? 'money-actual' : 'money-implied';
  return cls;
}
function moneyMag(value) {
  const v = Math.abs(value || 0);
  if (v === 0) return '';
  if (v >= 10) return 'lg';
  if (v >= 1)  return 'md';
  return 'sm';
}
function paintMoney(cell, value, role) {
  if (!cell) return;
  cell.textContent = (value === 0 || value == null) ? '$0' : fmtUSD(value);
  cell.className = 'ag-cell ' + moneyClass(value, role);
  const mag = moneyMag(value);
  if (mag) cell.dataset.mag = mag;
  else delete cell.dataset.mag;
}

// Sparkline — tiny inline SVG, area + line. Color inherits via currentColor
// so we recolor by adding spark-actual / spark-implied to the wrapper.
function sparklineSVG(values, opts = {}) {
  const w = opts.w || 60, h = opts.h || 16, pad = 1;
  const arr = (values && values.length) ? values : [0, 0];
  const max = Math.max(...arr, 0.0001);
  const n = arr.length;
  const xs = arr.map((_, i) => pad + (i / Math.max(1, n - 1)) * (w - pad * 2));
  const ys = arr.map(v => h - pad - (v / max) * (h - pad * 2));
  const pts = xs.map((x, i) => `${x.toFixed(1)},${ys[i].toFixed(1)}`).join(' ');
  const area = `${pad},${h - pad} ${pts} ${(w - pad).toFixed(1)},${h - pad}`;
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true">
    <polygon points="${area}" fill="currentColor" opacity="0.18"/>
    <polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linejoin="round" stroke-linecap="round"/>
  </svg>`;
}
function paintSpark(slot, values, role) {
  if (!slot) return;
  const hasData = values && values.some(v => v > 0);
  const roleCls = role === 'actual' ? 'spark-actual' : 'spark-implied';
  slot.className = 'ag-trend ' + (hasData ? roleCls : 'spark-empty');
  slot.innerHTML = sparklineSVG(values || [], { w: 60, h: 16 });
  if (hasData) {
    const total = values.reduce((a, b) => a + b, 0);
    const peak = Math.max(...values);
    slot.title = `30d total ${fmtUSD(total)} · peak day ${fmtUSD(peak)}`;
  } else {
    slot.title = 'No activity in the last 30 days';
  }
}

function ageText(ts) {
  if (!ts) return '—';
  const d = new Date(ts.replace(' ', 'T'));
  const diff = (Date.now() - d.getTime()) / 1000;
  if (diff < 60)    return Math.floor(diff) + 's ago';
  if (diff < 3600)  return Math.floor(diff / 60) + 'm ago';
  if (diff < 86400) return Math.floor(diff / 3600) + 'h ago';
  return Math.floor(diff / 86400) + 'd ago';
}

// ─── Presets ─────────────────────────────────────────────────────────────────

async function loadPresets() {
  try {
    const data = await fetchJSON(API.presets);
    presets = data.presets || [];
    presetProviders = data.providers || [];
  } catch {
    presets = [];
    presetProviders = [];
  }
}

// Provider dropdown: one row per known provider (from PROVIDER_META) plus a
// "custom" escape hatch. Each provider label carries its tier so the user
// can see "subscription / OAuth / API" at a glance without opening the
// Providers tab.
function providerOptions(currentProvider) {
  const tierBadge = t =>
    t === 'subscription' ? ' · subscription'
    : t === 'oauth'      ? ' · OAuth'
    : t === 'api'        ? ' · API'
    : '';
  const known = new Set(presetProviders.map(p => p.id));
  const opts = presetProviders.map(p => {
    const sel = p.id === currentProvider ? 'selected' : '';
    return `<option value="${p.id}" ${sel}>${escapeHTML(p.label)}${tierBadge(p.tier)}</option>`;
  });
  // If the Deity's current provider isn't in our preset list (e.g.
  // openai-codex for H_D/Thoth/Metis), surface it as a disabled selected
  // entry so the user isn't misled into thinking they're on a preset.
  if (currentProvider && !known.has(currentProvider)) {
    opts.unshift(
      `<option value="_nopreset" selected disabled>${escapeHTML(currentProvider)} · not in presets (use custom below)</option>`
    );
  }
  opts.push(`<option value="_custom">— custom (use fields below) —</option>`);
  return opts.join('');
}

// Model dropdown: one row per preset under the chosen provider. Value is the
// preset index so the apply-btn handler can look up base_url + provider in
// one step. First option is a placeholder when nothing matches current.
function modelOptionsFor(providerId, currentModel) {
  const rows = presets
    .map((p, i) => ({ p, i }))
    .filter(x => x.p.provider === providerId);
  if (!rows.length) {
    return `<option value="" disabled selected>no models listed for this provider</option>`;
  }
  let sawCurrent = false;
  const opts = rows.map(({ p, i }) => {
    const isCurrent = p.model === currentModel;
    if (isCurrent) sawCurrent = true;
    const tierHint = p.tier === 'free' ? ' :free'
                   : p.tier === 'paid' ? ' · paid'
                   : '';
    return `<option value="${i}" ${isCurrent ? 'selected' : ''}>${escapeHTML(p.label)}${tierHint}${isCurrent ? ' ← current' : ''}</option>`;
  });
  if (!sawCurrent) {
    opts.unshift(`<option value="" selected>— choose a model —</option>`);
  }
  return opts.join('');
}

// ─── Providers panel ─────────────────────────────────────────────────────────

// Cache of the latest deity list so we can cross-reference which ones
// are using each provider on the Providers tab.
let lastDeities = [];

// Window state for the Providers tab. Re-fetched on toggle; topbar refresh
// (15s) re-renders against the same window without re-fetching unless the
// user changed it.
let providersWindow = '24h';

async function renderProviders() {
  try {
    // Two endpoints: /api/providers (auth + balance state) and
    // /api/spend/by-provider?window=… (spend rollup with allocation).
    // Merge by id so each card has both.
    const [statusData, spendData, ts] = await Promise.all([
      fetchJSON(API.providers),
      fetchJSON(API.spendByProvider(providersWindow)),
      getSpendTimeseries(),
    ]);
    const authProviders = (statusData && statusData.providers) || [];
    const spendProviders = (spendData && spendData.providers) || [];
    const totals = (spendData && spendData.totals) || { implied_usd: 0, actual_usd: 0 };

    // Top-bar pill: pantheon-wide totals for window. Color follows the
    // cost grammar — gold for Actual, purple for Implied.
    const totalsPill = document.getElementById('providers-totals-pill');
    if (totalsPill) {
      totalsPill.innerHTML =
        `<span class="money-actual"><strong>${fmtUSD(totals.actual_usd || 0)}</strong> actual</span>` +
        `<span class="pill-divider">·</span>` +
        `<span class="money-implied">${fmtUSD(totals.implied_usd || 0)} implied</span>`;
    }

    // Index auth/balance by id.
    const authById = Object.fromEntries(authProviders.map(p => [p.id, p]));

    const tsProviders = (ts && ts.providers) || {};

    providersGrid.innerHTML = spendProviders.map(p => {
      const auth = authById[p.id] || {};
      const series = tsProviders[p.id] || { actual: [], implied: [] };

      // Kind dot — single canonical health/billing indicator next to name.
      // gold = metered (out-of-pocket), grey = flat-seat (overhead).
      const isFlatSeat = !!p.flat_cost_30d_usd;
      const kindDotCls = p.is_metered ? 'kind-dot-metered' : 'kind-dot-seat';
      const kindLabel  = p.is_metered ? 'metered API' : (isFlatSeat ? 'flat seat' : p.kind);
      const kindBadge  = `<span class="kind-dot ${kindDotCls}" title="${kindLabel}"></span><span class="kind-dot-label">${kindLabel}</span>`;

      const dashLink = p.dashboard_url
        ? `<a class="btn ghost small" href="${escapeAttr(p.dashboard_url)}" target="_blank" rel="noopener" title="Open this provider's account dashboard in a new tab">Open dashboard ↗</a>`
        : '';

      // Tile composition driven by kind:
      //   metered → Actual (always) + Implied (only if any :free hit)
      //   flat-seat → Implied (always) + Seat fee
      // Sessions + Tokens always present.
      const showImpliedTile = !p.is_metered || p.implied_total_usd > 0;
      const showActualTile  = p.is_metered;
      const showSeatTile    = isFlatSeat;

      const tile = (label, value, role, title, sub = '') => {
        const cls = (value > 0 ? `money-${role}` : 'money-zero');
        const mag = moneyMag(value);
        const magAttr = mag ? ` data-mag="${mag}"` : '';
        return `
          <div class="prov-spend-cell" title="${escapeAttr(title)}">
            <span class="prov-spend-label">${label}</span>
            <span class="prov-spend-val ${cls}"${magAttr}>${value > 0 ? fmtUSD(value) : '$0'}</span>
            ${sub ? `<span class="prov-spend-sub">${sub}</span>` : ''}
          </div>`;
      };

      const usageTiles = [
        showActualTile ? tile(
          'Actual', p.actual_total_usd, 'actual',
          'Out-of-pocket $ charged on this metered API in the selected window.'
        ) : '',
        showImpliedTile ? tile(
          'Implied', p.implied_total_usd, 'implied',
          isFlatSeat
            ? 'Retail value of usage covered by the flat-seat subscription.'
            : 'Retail value of `:free` model usage on this metered API.'
        ) : '',
        showSeatTile ? `
          <div class="prov-spend-cell" title="Flat subscription fee for this provider, prorated to the selected window. Paid regardless of usage.">
            <span class="prov-spend-label">Seat fee (${providersWindow})</span>
            <span class="prov-spend-val money-seat">${fmtUSD(p.seat_fee_window_usd || 0)}</span>
            <span class="prov-spend-sub">$${p.flat_cost_30d_usd}/mo</span>
          </div>` : '',
        `<div class="prov-spend-cell">
           <span class="prov-spend-label">Sessions · Tokens</span>
           <span class="prov-spend-val">${p.sessions_total || 0} <span class="prov-spend-sub-inline">·</span> ${fmtTokens(p.tokens_total || 0)}</span>
         </div>`,
      ].join('');

      // Sparklines — only render when relevant given the kind. Two compact
      // strips below the tiles; one for actual (gold), one for implied (purple).
      const sparkLine = (role) => {
        const values = series[role] || [];
        const total  = values.reduce((a, b) => a + b, 0);
        const peak   = values.length ? Math.max(...values) : 0;
        const cls    = role === 'actual' ? 'spark-actual' : 'spark-implied';
        const dim    = total > 0 ? '' : 'spark-empty';
        return `<div class="prov-spark ${cls} ${dim}" title="30d ${role}: total ${fmtUSD(total)} · peak ${fmtUSD(peak)}">
                  <span class="prov-spark-label">${role}</span>
                  ${sparklineSVG(values, { w: 130, h: 18 })}
                  <span class="prov-spark-total">${fmtUSD(total)}</span>
                </div>`;
      };
      const sparkBlock = `<div class="prov-spark-row">
        ${showActualTile  ? sparkLine('actual')  : ''}
        ${showImpliedTile ? sparkLine('implied') : ''}
      </div>`;

      const spendBlock = `
        <div class="prov-spend-row">${usageTiles}</div>
        ${sparkBlock}
      `;

      // Per-Deity breakdown — collapse the column that's irrelevant for
      // this provider. Metered: show Actual; flat-seat: show Implied. If a
      // metered provider has free + paid for the same Deity, both show.
      const deityRows = (p.deities || []).map(d => {
        const cells = [];
        if (showActualTile) {
          const v = d.actual_usd;
          const cls = v > 0 ? 'money-actual' : 'money-zero';
          const mag = moneyMag(v); const ma = mag ? ` data-mag="${mag}"` : '';
          cells.push(`<span class="prov-deity-money ${cls}"${ma}>${v > 0 ? fmtUSD(v) : '·'}</span>`);
        }
        if (showImpliedTile) {
          const v = d.implied_usd;
          const cls = v > 0 ? 'money-implied' : 'money-zero';
          const mag = moneyMag(v); const ma = mag ? ` data-mag="${mag}"` : '';
          cells.push(`<span class="prov-deity-money ${cls}"${ma}>${v > 0 ? fmtUSD(v) : '·'}</span>`);
        }
        return `
          <li class="prov-deity-row" style="grid-template-columns: 22px minmax(80px, 1fr) 1fr ${cells.map(() => '70px').join(' ')};">
            <span class="prov-deity-emoji">${escapeHTML(d.emoji)}</span>
            <span class="prov-deity-name">${escapeHTML(d.display)}</span>
            <span class="prov-deity-sess muted tiny">${d.sessions} sess · ${fmtTokens(d.tokens)}</span>
            ${cells.join('')}
          </li>`;
      }).join('');

      const headerCells = [];
      if (showActualTile)  headerCells.push(`<span class="muted tiny prov-col-h money-actual-soft">actual</span>`);
      if (showImpliedTile) headerCells.push(`<span class="muted tiny prov-col-h money-implied-soft">implied</span>`);
      const deityBlock = (p.deities || []).length
        ? `<div class="prov-deity-block">
             <div class="prov-deity-head" style="grid-template-columns: 22px minmax(80px, 1fr) 1fr ${headerCells.map(() => '70px').join(' ')};">
               <span class="muted tiny">Deity</span>
               <span></span>
               <span></span>
               ${headerCells.join('')}
             </div>
             <ul class="prov-deity-list">${deityRows}</ul>
           </div>`
        : `<div class="prov-deity-block muted tiny">No Pantheon activity in this window.${isFlatSeat ? ' Seat fee is being paid regardless.' : ''}</div>`;

      // Auth state — secondary now, rendered as a small footer tag.
      let authBadge = '';
      if (p.id === 'openrouter' && auth.balance && auth.balance.ok) {
        const bal = auth.balance;
        const cls = bal.over_limit ? 'err' : (bal.remaining_usd < 2 ? 'warn' : 'ok');
        authBadge = `<span class="auth-badge auth-${cls}" title="OpenRouter credit balance">${fmtUSD(bal.remaining_usd)} credits</span>`;
      } else if (auth.kind === 'oauth') {
        authBadge = `<span class="auth-badge auth-ok">linked (OAuth)</span>`;
      } else if (auth.kind === 'subscription' && auth.key_present !== false) {
        authBadge = `<span class="auth-badge auth-ok">subscription active</span>`;
      } else if (auth.key_present === false && auth.key_env_var) {
        authBadge = `<span class="auth-badge auth-warn">rotate key (${escapeHTML(auth.key_env_var)})</span>`;
      } else if (auth.key_present === true) {
        authBadge = `<span class="auth-badge auth-ok">key loaded</span>`;
      }

      return `<div class="provider-card-wide" data-id="${escapeAttr(p.id)}">
        <div class="prov-head-bar">
          <div class="prov-head-left">
            <strong class="prov-name">${escapeHTML(p.label)}</strong>
            ${kindBadge}
          </div>
          ${dashLink}
        </div>
        ${spendBlock}
        ${deityBlock}
        <div class="prov-foot">${authBadge}</div>
      </div>`;
    }).join('');
  } catch (err) {
    providersGrid.innerHTML = `<div class="muted tiny">providers error: ${escapeHTML(err.message)}</div>`;
  }
}

// Window toggle on the Providers tab — uses the same DOM pattern as the
// $-pill popover so the markup is consistent.
{
  const toggle = document.getElementById('providers-window-toggle');
  if (toggle) {
    toggle.querySelectorAll('.spend-win').forEach(btn => {
      btn.addEventListener('click', () => {
        providersWindow = btn.dataset.window;
        toggle.querySelectorAll('.spend-win').forEach(b => b.classList.toggle('active', b === btn));
        renderProviders();
      });
    });
  }
}

// ─── Card rendering ──────────────────────────────────────────────────────────

function badgeEl(kind) {
  const label = { subscription: 'Subscription', oauth: 'OAuth', api: 'API', unknown: '?' }[kind] || kind;
  return `<span class="kind-badge kind-${kind}">${label}</span>`;
}

function fillSlot(node, slotName, model, provider, providerKind, inherited) {
  const el = node.querySelector(`.slot[data-slot="${slotName}"]`);
  el.querySelector('.slot-model').textContent = model || '<missing>';
  const prov = el.querySelector('.slot-provider-name');
  prov.textContent = provider ? `· ${provider}` : '';
  el.querySelector('.kind-badge').outerHTML = badgeEl(providerKind || 'unknown');
  if (inherited) {
    el.classList.add('inherited');
    el.querySelector('.slot-label').insertAdjacentHTML(
      'beforeend', ' <span class="hint inherited-hint">(inherits chat)</span>'
    );
  }
}

function renderCard(d) {
  const node = tpl.content.firstElementChild.cloneNode(true);
  node.dataset.profile = d.profile;
  node.dataset.running = String(!!d.gateway.running);
  node.dataset.drifted = String(!!d.model_stack.drifted);

  if (collapsedProfiles.has(d.profile)) {
    node.classList.add('collapsed');
  }

  const header = node.querySelector('.card-header');
  const toggle = () => {
    const isCollapsed = node.classList.toggle('collapsed');
    header.setAttribute('aria-expanded', String(!isCollapsed));
    if (isCollapsed) collapsedProfiles.add(d.profile);
    else             collapsedProfiles.delete(d.profile);
    saveCollapsed(collapsedProfiles);
  };
  header.addEventListener('click', (e) => {
    // Avoid toggling when clicking inside any nested interactive elements
    // (unlikely here since controls live below the body, but safe).
    if (e.target.closest('button, a, input, select, textarea')) return;
    toggle();
  });
  header.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); }
  });
  header.setAttribute('aria-expanded', String(!collapsedProfiles.has(d.profile)));

  node.querySelector('.emoji').textContent = d.emoji || '·';
  // Header title: keep the short display name only (e.g. "H_D"). The full
  // name was causing the title to wrap into 2 lines and collide with the
  // chat-model headline in the next column. Full name still accessible as
  // a tooltip.
  const nameEl = node.querySelector('.deity-name');
  nameEl.textContent = d.display;
  if (d.full_name && d.full_name !== d.display) nameEl.title = d.full_name;
  node.querySelector('.deity-role').textContent = d.role;

  // Acting = gateway running (telegram/council live).
  // Dormant = provisioned and channelable, but no live gateway.
  // Acting = gateway running (telegram/council live).
  // Dormant = provisioned and channelable, but no live gateway.
  const gwText = d.gateway.running
    ? `Acting · ${d.gateway.uptime || ''}${d.gateway.memory_mb ? ' · ' + d.gateway.memory_mb + ' MB' : ''}`
    : 'Dormant · channelable';
  node.querySelector('.gateway-text').textContent = gwText;

  // Headline — always visible, useful in collapsed state.
  const s0 = d.model_stack;
  node.querySelector('.card-headline').textContent = s0.chat_model || '—';
  const a0 = d.activity || {};
  const cost24 = fmtUSD(a0.cost_24h);
  const sess24 = a0.sessions_24h || 0;
  node.querySelector('.card-headline-sub').textContent =
    `${sess24} sess · ${cost24} · 24h`;

  const s = s0;

  // Model stack
  fillSlot(node, 'chat',        s.chat_model,        s.chat_provider,        s.chat_provider_kind,        false);
  fillSlot(node, 'compression', s.compression_model, s.compression_provider, s.compression_provider_kind, s.compression_inherited);
  fillSlot(node, 'delegation',  s.delegation_model,  s.delegation_provider,  s.delegation_provider_kind,  s.delegation_inherited);

  // Activity matrix — Tokens / Implied / Actual × 24h / 7d / 30d + 30d
  // sparkline. Money cells are color-coded (gold=Actual, purple=Implied,
  // ghost=$0) and weighted by magnitude so the eye lands on large numbers.
  const a = d.activity || {};
  const setText = (name, val) => {
    const el = node.querySelector(`[data-metric="${name}"]`);
    if (el) el.textContent = val;
  };
  setText('tokens_24h', fmtTokens(a.tokens_24h));
  setText('tokens_7d',  fmtTokens(a.tokens_7d));
  setText('tokens_30d', fmtTokens(a.tokens_30d));
  paintMoney(node.querySelector('[data-metric="implied_24h"]'), a.cost_24h_implied, 'implied');
  paintMoney(node.querySelector('[data-metric="implied_7d"]'),  a.cost_7d_implied,  'implied');
  paintMoney(node.querySelector('[data-metric="implied_30d"]'), a.cost_30d_implied, 'implied');
  paintMoney(node.querySelector('[data-metric="actual_24h"]'),  a.actual_24h,  'actual');
  paintMoney(node.querySelector('[data-metric="actual_7d"]'),   a.actual_7d,   'actual');
  paintMoney(node.querySelector('[data-metric="actual_30d"]'),  a.actual_30d,  'actual');
  setText('last_active', a.last_active ? `${ageText(a.last_active)} · ${a.last_active}` : '—');

  // 30d sparklines — async fetched once per refresh, then painted into
  // the trend column for Implied + Actual rows.
  getSpendTimeseries().then(ts => {
    const series = (ts.deities && ts.deities[d.profile]) || { actual: [], implied: [] };
    paintSpark(node.querySelector('.ag-trend[data-spark="actual"]'),  series.actual,  'actual');
    paintSpark(node.querySelector('.ag-trend[data-spark="implied"]'), series.implied, 'implied');
  });

  // Realm / telegram
  node.querySelector('.realm').textContent = d.realm + (d.realm_exists ? '' : '  (missing)');
  const tg = d.telegram || {};
  node.querySelector('.telegram').innerHTML = tg.configured
    ? `<span style="color:var(--green)">configured</span>${tg.allowed_users ? ' · ' + tg.allowed_users : ''}`
    : '<span style="color:var(--muted)">not configured</span>';

  // Heartbeats + local crons.
  //
  // Two sources, both surfaced so drift is visible:
  //   - d.heartbeats   → canonical registry (portal/registry/heartbeats.yaml)
  //                      maintained by H_D; what SHOULD run.
  //   - d.cron         → local Hermes cron/ directory; what the gateway is
  //                      actually wired to run.
  //
  // We reconcile by (schedule + name) and label each row. A registry entry
  // with no local match = "registered, not wired". A local entry with no
  // registry match = "untracked" — worth a glance.
  const registered = d.heartbeats || [];
  const localCrons = d.cron || [];

  function matches(reg, local) {
    // Loose match: same schedule AND (name contains reg.id OR reg.name contains local.name).
    if (!reg || !local) return false;
    if (reg.schedule && local.schedule && reg.schedule !== local.schedule) return false;
    const regKey = (reg.id || reg.name || '').toLowerCase();
    const locKey = (local.name || '').toLowerCase();
    return regKey && locKey && (regKey.includes(locKey) || locKey.includes(regKey.slice(0, 8)));
  }
  const paired = registered.map(r => ({
    kind: 'registry',
    reg: r,
    local: localCrons.find(l => matches(r, l)) || null,
  }));
  const pairedLocals = new Set(paired.filter(p => p.local).map(p => p.local));
  const untrackedLocals = localCrons
    .filter(l => !pairedLocals.has(l))
    .map(l => ({ kind: 'local', reg: null, local: l }));
  const rows = [...paired, ...untrackedLocals];

  node.querySelector('.cron-count').textContent = rows.length;
  const cronList = node.querySelector('.cron-list');
  cronList.innerHTML = rows.length
    ? rows.map(row => {
        if (row.kind === 'registry') {
          const r = row.reg;
          const wiredBadge = row.local
            ? '<span class="hb-badge hb-wired">registered · wired</span>'
            : '<span class="hb-badge hb-unwired">registered · not wired</span>';
          const pri = r.priority ? `<span class="hb-pri hb-pri-${escapeAttr(r.priority)}">${escapeHTML(r.priority)}</span>` : '';
          const deliver = r.deliver ? `<span class="muted tiny">→ ${escapeHTML(r.deliver)}</span>` : '';
          const status = r.status ? `<span class="muted tiny">status: ${escapeHTML(r.status)}</span>` : '';
          const src = r.source ? `<span class="muted tiny">src: ${escapeHTML(r.source)}</span>` : '';
          return `
            <li class="hb-row hb-registry">
              <div class="cron-head">
                <strong>${escapeHTML(r.name || r.id || '—')}</strong>
                ${r.schedule ? `<code>${escapeHTML(r.schedule)}</code>` : ''}
                ${pri}
                ${wiredBadge}
              </div>
              ${r.description ? `<div class="cron-prompt muted tiny">${escapeHTML(r.description)}</div>` : ''}
              ${r.output ? `<div class="muted tiny">output: <code>${escapeHTML(r.output)}</code></div>` : ''}
              <div class="hb-meta">${deliver} ${status} ${src}</div>
            </li>
          `;
        } else {
          const c = row.local;
          return `
            <li class="hb-row hb-local">
              <div class="cron-head">
                <strong>${escapeHTML(c.name || '—')}</strong>
                ${c.schedule ? `<code>${escapeHTML(c.schedule)}</code>` : ''}
                <span class="hb-badge hb-untracked">local · untracked</span>
                ${c.enabled !== null && c.enabled !== undefined ? `<span class="muted tiny">enabled=${c.enabled}</span>` : ''}
              </div>
              ${c.prompt ? `<div class="cron-prompt muted tiny">${escapeHTML(c.prompt)}${c.prompt.length >= 180 ? '…' : ''}</div>` : ''}
              <div class="muted tiny">${escapeHTML(c.path || '')} · mtime ${escapeHTML(c.mtime || '')}</div>
            </li>
          `;
        }
      }).join('')
    : '<li class="muted tiny">(none registered or wired)</li>';

  // Recent messages
  const msgs = a.recent_messages || [];
  node.querySelector('.msg-count').textContent = msgs.length;
  const msgList = node.querySelector('.message-list');
  msgList.innerHTML = msgs.length
    ? msgs.map(m => `
        <li class="msg msg-${m.role}">
          <div class="msg-head">
            <span class="msg-role">${m.role}${m.tool_name ? ` · ${m.tool_name}` : ''}</span>
            <span class="muted tiny">${m.source || '—'} · ${ageText(m.timestamp)}</span>
          </div>
          <div class="msg-content">${escapeHTML(m.content)}${m.truncated ? '…' : ''}</div>
        </li>
      `).join('')
    : '<li class="muted tiny">(no messages yet)</li>';

  // Deity.md button
  const mdBtn = node.querySelector('.view-deity-md-btn');
  if (d.deity_md && d.deity_md.exists) {
    mdBtn.disabled = false;
    mdBtn.textContent = 'View / edit deity.md';
    mdBtn.addEventListener('click', () => openDeityMdModal(d.deity_md.path, d.display));
  } else {
    mdBtn.textContent = 'deity.md (not found)';
  }

  // Clickable model stack slots. Each slot row opens the shared slot-switch
  // modal with context pre-filled (Deity + slot + current model) — replaces
  // the old bulky "Switch chat model" controls that sat below the card body.
  const slotEls = node.querySelectorAll('.slot[data-slot]');
  const slotContext = {
    chat:        { model: s.chat_model,        provider: s.chat_provider        },
    compression: { model: s.compression_model, provider: s.compression_provider },
    delegation:  { model: s.delegation_model,  provider: s.delegation_provider  },
  };
  slotEls.forEach(el => {
    el.classList.add('slot-clickable');
    el.setAttribute('role', 'button');
    el.setAttribute('tabindex', '0');
    el.setAttribute('title', 'Click to switch this slot');
    const open = () => openSlotSwitch({
      profile: d.profile,
      display: d.display,
      slot: el.dataset.slot,
      current: slotContext[el.dataset.slot] || {},
    });
    el.addEventListener('click', open);
    el.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); }
    });
  });

  const applyPolicyBtn = node.querySelector('.apply-policy-btn');
  const restartBtn = node.querySelector('.restart-btn');
  const statusLine = node.querySelector('.card-status');

  applyPolicyBtn.addEventListener('click', async () => {
    // Reset-to-policy always restarts — it's a deliberate, Deity-wide action
    // that's only useful if the gateway reloads with the new config.
    applyPolicyBtn.disabled = true;
    setStatus(statusLine, 'pending', 'applying default policy stack…');
    try {
      const resp = await fetchJSON(API.applyPolicy, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({profile: d.profile, restart: true}),
      });
      const ap = resp.apply || {};
      if (!ap.ok) {
        setStatus(statusLine, 'err', `policy apply failed: ${ap.error || '?'}`);
      } else {
        const rs = resp.restart;
        const chat = ap.applied && ap.applied.chat ? ap.applied.chat.model : '?';
        setStatus(statusLine, rs && rs.ok ? 'ok' : 'err',
          rs && rs.ok ? `policy applied · chat=${chat} · restarted pid ${rs.pid}`
                      : `policy applied · chat=${chat} (restart failed)`);
      }
    } catch (err) {
      setStatus(statusLine, 'err', err.message);
    } finally {
      applyPolicyBtn.disabled = false;
      setTimeout(refresh, 600);
    }
  });

  restartBtn.addEventListener('click', async () => {
    restartBtn.disabled = true;
    setStatus(statusLine, 'pending', `restarting gateway…`);
    try {
      const resp = await fetchJSON(API.restart, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({profile: d.profile}),
      });
      if (resp.ok) {
        setStatus(statusLine, 'ok', `gateway restarted · pid ${resp.pid}`);
      } else {
        setStatus(statusLine, 'err', `restart failed: ${resp.error || '?'}`);
      }
    } catch (err) {
      setStatus(statusLine, 'err', err.message);
    } finally {
      restartBtn.disabled = false;
      setTimeout(refresh, 600);
    }
  });

  return node;
}

function setStatus(el, cls, msg) {
  el.className = `status-line ${cls}`;
  el.textContent = msg;
}

// ─── Slot-switch modal (shared across cards) ────────────────────────────────
//
// Clicking Chat / Compression / Delegation on any card opens this one modal
// with per-slot context. The same modal also exposes:
//   - "Add a new model to this provider" (collapsed expander)
//   - "Use custom model / provider" (collapsed expander)
//   - Restart-after toggle
// Only the Chat label is hardcoded in slot-switch.sh's output, so the API
// receives `slot` = chat | compression | delegation and targets that alone.

const slotModal = document.getElementById('slot-switch-modal');
const slotTitle = document.getElementById('slot-switch-title');
const slotSub = document.getElementById('slot-switch-sub');
const slotProviderSel = document.getElementById('slot-provider-select');
const slotModelSel = document.getElementById('slot-model-select');
const slotAddDetails = document.querySelector('.slot-add-model-details');
const slotAddId = document.getElementById('slot-add-id');
const slotAddLabel = document.getElementById('slot-add-label');
const slotAddBaseUrl = document.getElementById('slot-add-baseurl');
const slotAddSave = document.getElementById('slot-add-save');
const slotAddStatus = document.getElementById('slot-add-status');
const slotCustomDetails = document.querySelector('.slot-custom-details');
const slotCustomModel = document.getElementById('slot-custom-model');
const slotCustomProvider = document.getElementById('slot-custom-provider');
const slotCustomBaseUrl = document.getElementById('slot-custom-baseurl');
const slotRestartToggle = document.getElementById('slot-restart-toggle');
const slotSwitchSave = document.getElementById('slot-switch-save');
const slotSwitchStatus = document.getElementById('slot-switch-status');

let pendingSlotSwitch = null;  // { profile, display, slot, current: {model, provider} }

function syncSlotAddBaseUrl() {
  const pid = slotProviderSel.value;
  const meta = presetProviders.find(p => p.id === pid);
  slotAddBaseUrl.placeholder = meta
    ? `base URL (default: ${meta.default_base_url || '(none — OAuth)'})`
    : 'base URL';
  if (!slotAddBaseUrl.value && meta) slotAddBaseUrl.value = meta.default_base_url || '';
}

function rebuildSlotModelList() {
  const v = slotProviderSel.value;
  if (v === '_custom') {
    slotModelSel.disabled = true;
    slotModelSel.innerHTML = '<option value="" disabled selected>— use custom fields below —</option>';
    if (slotCustomDetails) slotCustomDetails.open = true;
  } else if (v === '_nopreset') {
    slotModelSel.disabled = true;
    slotModelSel.innerHTML = '<option value="" disabled selected>— not in presets —</option>';
  } else {
    slotModelSel.disabled = false;
    slotModelSel.innerHTML = modelOptionsFor(v, pendingSlotSwitch?.current?.model);
  }
  syncSlotAddBaseUrl();
}

function openSlotSwitch(ctx) {
  pendingSlotSwitch = ctx;
  const niceSlot = { chat: 'Chat', compression: 'Compression', delegation: 'Delegation' }[ctx.slot] || ctx.slot;
  slotTitle.textContent = `Switch ${niceSlot} — ${ctx.display}`;
  slotSub.innerHTML = `current: <code class="mono">${escapeHTML(ctx.current.model || '—')}</code> <span class="muted tiny">@ ${escapeHTML(ctx.current.provider || '—')}</span>`;

  slotProviderSel.innerHTML = providerOptions(ctx.current.provider);
  rebuildSlotModelList();

  // Reset modal form state.
  slotAddDetails.open = false;
  slotCustomDetails.open = false;
  slotAddId.value = '';
  slotAddLabel.value = '';
  slotAddBaseUrl.value = '';
  slotCustomModel.value = '';
  slotCustomProvider.value = '';
  slotCustomBaseUrl.value = '';
  setStatus(slotSwitchStatus, '', '');
  setStatus(slotAddStatus, '', '');
  slotRestartToggle.checked = true;

  slotModal.hidden = false;
}

slotModal.addEventListener('click', (e) => {
  if (e.target.hasAttribute('data-close')) slotModal.hidden = true;
});
slotProviderSel.addEventListener('change', rebuildSlotModelList);

slotAddSave.addEventListener('click', async () => {
  const providerId = slotProviderSel.value;
  if (providerId === '_custom' || providerId === '_nopreset') {
    setStatus(slotAddStatus, 'err', 'pick a known provider first'); return;
  }
  const modelId = slotAddId.value.trim();
  if (!modelId) { setStatus(slotAddStatus, 'err', 'model id required'); return; }
  slotAddSave.disabled = true;
  setStatus(slotAddStatus, 'pending', 'saving…');
  try {
    const resp = await fetchJSON(API.presets, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        provider: providerId,
        model: modelId,
        label: slotAddLabel.value.trim() || undefined,
        base_url: slotAddBaseUrl.value.trim() || undefined,
      }),
    });
    if (!resp.ok) { setStatus(slotAddStatus, 'err', resp.error || 'save failed'); return; }
    await loadPresets();
    // Re-render model list with the new entry selected.
    slotModelSel.innerHTML = modelOptionsFor(providerId, modelId);
    slotAddId.value = '';
    slotAddLabel.value = '';
    slotAddDetails.open = false;
    setStatus(slotAddStatus, 'ok',
      resp.added ? `added "${modelId}"` :
      resp.already_exists ? `already in ${resp.already_exists} presets` : 'saved');
  } catch (err) {
    setStatus(slotAddStatus, 'err', err.message);
  } finally {
    slotAddSave.disabled = false;
  }
});

slotSwitchSave.addEventListener('click', async () => {
  if (!pendingSlotSwitch) return;
  const providerId = slotProviderSel.value;
  let payload;
  if (providerId === '_custom') {
    const m = slotCustomModel.value.trim();
    const p = slotCustomProvider.value.trim();
    const b = slotCustomBaseUrl.value.trim();
    if (!m || !p) { setStatus(slotSwitchStatus, 'err', 'custom model + provider required'); return; }
    payload = { profile: pendingSlotSwitch.profile, model: m, provider: p, base_url: b,
                slot: pendingSlotSwitch.slot, restart: slotRestartToggle.checked };
  } else {
    if (!slotModelSel.value) { setStatus(slotSwitchStatus, 'err', 'choose a model'); return; }
    const p = presets[parseInt(slotModelSel.value, 10)];
    if (!p) { setStatus(slotSwitchStatus, 'err', 'invalid model selection'); return; }
    payload = { profile: pendingSlotSwitch.profile, model: p.model, provider: p.provider,
                base_url: p.base_url, slot: pendingSlotSwitch.slot, restart: slotRestartToggle.checked };
  }

  slotSwitchSave.disabled = true;
  setStatus(slotSwitchStatus, 'pending', `switching ${pendingSlotSwitch.slot} → ${payload.model}…`);
  try {
    const resp = await fetchJSON(API.switch, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
    });
    const sw = resp.switch || {};
    if (!sw.ok) {
      setStatus(slotSwitchStatus, 'err', `switch failed: ${sw.error || sw.stderr || '?'}`);
      return;
    }
    const rs = resp.restart;
    if (payload.restart && rs && rs.ok) {
      setStatus(slotSwitchStatus, 'ok', `switched · gateway restarted pid ${rs.pid}`);
    } else if (payload.restart && rs) {
      setStatus(slotSwitchStatus, 'err', `switched, but restart failed: ${rs.error || '?'}`);
    } else {
      setStatus(slotSwitchStatus, 'ok', 'switched (no restart)');
    }
    setTimeout(() => { slotModal.hidden = true; refresh(); }, 900);
  } catch (err) {
    setStatus(slotSwitchStatus, 'err', err.message);
  } finally {
    slotSwitchSave.disabled = false;
  }
});

function escapeHTML(s) {
  if (!s) return '';
  return String(s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// ─── Deity.md modal ──────────────────────────────────────────────────────────

const mdModal = document.getElementById('md-modal');
const mdTitle = document.getElementById('md-modal-title');
const mdPathEl = document.getElementById('md-modal-path');
const mdViewer = document.getElementById('md-viewer');
const mdEditor = document.getElementById('md-editor');
const mdEditBtn = document.getElementById('md-edit-btn');
const mdSaveBtn = document.getElementById('md-save-btn');
const mdCancelBtn = document.getElementById('md-cancel-btn');
const mdStatus = document.getElementById('md-status');

let mdCurrentPath = null;

function closeMdModal() {
  mdModal.hidden = true;
  mdEditor.hidden = true;
  mdViewer.hidden = false;
  mdEditBtn.hidden = false;
  mdSaveBtn.hidden = true;
  mdCancelBtn.hidden = true;
  mdStatus.textContent = '';
  mdCurrentPath = null;
}

async function openDeityMdModal(path, displayName) {
  mdCurrentPath = path;
  mdTitle.textContent = `${displayName} — deity.md`;
  mdPathEl.textContent = path;
  mdViewer.textContent = 'Loading…';
  mdViewer.hidden = false;
  mdEditor.hidden = true;
  mdEditBtn.hidden = false;
  mdSaveBtn.hidden = true;
  mdCancelBtn.hidden = true;
  mdStatus.textContent = '';
  mdModal.hidden = false;

  try {
    const data = await fetchJSON(API.deityMd(path));
    mdViewer.textContent = data.content;
    mdEditor.value = data.content;
  } catch (err) {
    mdViewer.textContent = `Error: ${err.message}`;
  }
}

mdModal.addEventListener('click', (e) => {
  if (e.target.hasAttribute('data-close')) closeMdModal();
});

mdEditBtn.addEventListener('click', () => {
  mdViewer.hidden = true;
  mdEditor.hidden = false;
  mdEditBtn.hidden = true;
  mdSaveBtn.hidden = false;
  mdCancelBtn.hidden = false;
  mdEditor.focus();
});

mdCancelBtn.addEventListener('click', () => {
  mdEditor.value = mdViewer.textContent;
  mdViewer.hidden = false;
  mdEditor.hidden = true;
  mdEditBtn.hidden = false;
  mdSaveBtn.hidden = true;
  mdCancelBtn.hidden = true;
  mdStatus.textContent = '';
});

mdSaveBtn.addEventListener('click', async () => {
  mdSaveBtn.disabled = true;
  setStatus(mdStatus, 'pending', 'saving…');
  try {
    const resp = await fetchJSON(API.deityMdPost, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({path: mdCurrentPath, content: mdEditor.value}),
    });
    if (resp.ok) {
      setStatus(mdStatus, 'ok', `saved · backup at ${resp.backup.split('/').pop()}`);
      mdViewer.textContent = mdEditor.value;
      setTimeout(() => {
        mdViewer.hidden = false;
        mdEditor.hidden = true;
        mdEditBtn.hidden = false;
        mdSaveBtn.hidden = true;
        mdCancelBtn.hidden = true;
      }, 900);
    } else {
      setStatus(mdStatus, 'err', resp.error || 'save failed');
    }
  } catch (err) {
    setStatus(mdStatus, 'err', err.message);
  } finally {
    mdSaveBtn.disabled = false;
  }
});

// ─── Refresh loop ────────────────────────────────────────────────────────────

async function refresh() {
  try {
    clearSpendTimeseries();
    // Fetch status + heartbeats registry in parallel. Registry is small
    // (~38 entries, <20KB) and we reuse the run every 15s; no caching layer.
    const [status, hbResp] = await Promise.all([
      fetchJSON(API.status),
      fetchJSON(API.heartbeats).catch(err => ({ ok: false, error: err.message })),
    ]);
    showBackendBanner(false);
    const deities = status.deities || [];
    const summary = status.summary || {};
    // Merge canonical heartbeats into each Deity so renderCard has everything
    // it needs in one shot.
    const hbByProfile = (hbResp && hbResp.ok && hbResp.by_profile) ? hbResp.by_profile : {};
    for (const d of deities) {
      d.heartbeats = hbByProfile[d.profile] || [];
    }
    lastDeities = deities;    // cached for the Providers tab cross-reference

    // Re-render providers only while that tab is visible; on the Deities
    // tab it's hidden so we save the API hit.
    if (activeTab === 'providers') renderProviders();

    const acting = summary.gateways_running || 0;
    const total = summary.deity_count || 0;
    summaryRunning.textContent = `${acting} acting · ${total - acting} dormant`;
    summaryRunning.className = 'pill ' + (acting === total ? 'ok' : 'warn');

    // Top-bar cost pill: billable cost only (the honest metered number).
    // Subscription + OAuth sessions have $0 marginal cost by design and are
    // surfaced in the tooltip, not conflated into the headline.
    const bill24 = summary.total_cost_24h_billable || 0;
    summaryCost24h.textContent = fmtUSD(bill24) + ' 24h';
    summaryCost24h.className = 'pill ' + (bill24 > 5 ? 'warn' : (bill24 > 0 ? 'ok' : ''));
    summaryCost24h.title =
      `24h billable: ${fmtUSD(bill24)}\n` +
      `24h tokens:   ${fmtTokens(summary.total_tokens_24h)}\n` +
      `All-time billable: ${fmtUSD(summary.total_cost_total)}\n` +
      `(Subscription/OAuth session tokens are covered — no per-token cost.)`;

    summaryUpdated.textContent = new Date().toLocaleTimeString();

    grid.innerHTML = '';
    for (const d of deities) grid.appendChild(renderCard(d));
    if (!deities.length) {
      grid.innerHTML = '<div class="loading">No Deity profiles found at ~/.hermes/</div>';
    }

    renderSidebar(deities);
  } catch (err) {
    if (err.isNetworkError) {
      showBackendBanner(true);
      grid.innerHTML = `<div class="loading">Waiting for local backend at ${API_BASE || location.origin}…</div>`;
    } else {
      grid.innerHTML = `<div class="loading">Error: ${err.message}</div>`;
    }
  }
}

refreshBtn.addEventListener('click', refresh);

collapseAllBtn.addEventListener('click', () => {
  const cards = grid.querySelectorAll('.card');
  if (!cards.length) return;
  // If any card is expanded, collapse all. Otherwise expand all.
  const anyExpanded = [...cards].some(c => !c.classList.contains('collapsed'));
  cards.forEach(c => {
    const profile = c.dataset.profile;
    if (anyExpanded) {
      c.classList.add('collapsed');
      collapsedProfiles.add(profile);
    } else {
      c.classList.remove('collapsed');
      collapsedProfiles.delete(profile);
    }
    const h = c.querySelector('.card-header');
    if (h) h.setAttribute('aria-expanded', String(!c.classList.contains('collapsed')));
  });
  saveCollapsed(collapsedProfiles);
  collapseAllBtn.textContent = anyExpanded ? 'Expand all' : 'Collapse all';
});

const bannerRetry = document.getElementById('banner-retry');
if (bannerRetry) bannerRetry.addEventListener('click', refresh);

restartAllBtn.addEventListener('click', async () => {
  if (!confirm('Restart every Deity gateway? Active sessions may be interrupted.')) return;
  restartAllBtn.disabled = true;
  restartAllBtn.textContent = 'Restarting…';
  try {
    await fetchJSON(API.restart, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({profile: 'all'}),
    });
  } catch (err) {
    alert('Restart-all failed: ' + err.message);
  } finally {
    restartAllBtn.disabled = false;
    restartAllBtn.textContent = 'Restart all';
    setTimeout(refresh, 2000);
  }
});

// ─── Sidebar rendering ───────────────────────────────────────────────────────

function renderSidebar(deities) {
  if (!deities || !deities.length) {
    sidebarList.innerHTML = '<li class="muted tiny" style="padding: 10px 14px;">No deities</li>';
    return;
  }
  // Subscription + OAuth providers run on covered seats — billed flat, no
  // per-token cost. Show those purple; mark per-token API providers amber so
  // the sidebar reads at a glance "where is my $ leaking".
  const COVERED_PROVIDERS = new Set(['opencode-go', 'nous', 'openai-codex']);

  // Friendly provider labels — fall back to provider id if not in our preset
  // catalogue (which is loaded from /api/presets).
  const provLabel = (id) => {
    const m = presetProviders.find(p => p.id === id);
    return m ? m.label.toLowerCase() : (id || '?');
  };

  // Strip the vendor prefix from model ids — `moonshotai/kimi-k2.6` →
  // `kimi-k2.6`, `anthropic/claude-sonnet-4.6` → `claude-sonnet-4.6`. The
  // user's mental model is "which provider gives me access to this model",
  // not "who originally trained it" — so the slash-prefix is noise here.
  const stripVendor = (m) => {
    if (!m) return '';
    const s = String(m);
    const i = s.lastIndexOf('/');
    return i >= 0 ? s.slice(i + 1) : s;
  };

  sidebarList.innerHTML = deities.map(d => {
    const acting = !!d.gateway.running;
    const a = d.activity || {};
    // Sidebar cost mirrors the topbar pill: billable-only. The raw
    // `cost_24h` is misleading on covered providers because Hermes records a
    // per-token retail estimate even when the seat is flat-rate. Subscription
    // / OAuth sessions show "incl." instead so it's obvious the seat is in
    // use without conflating it with leakage.
    const billable = a.cost_24h_billable || 0;
    const sessTotal = (a.sessions_24h_billable || 0) + (a.sessions_24h_included || 0);
    let costText = '—';
    if (billable > 0)        costText = fmtUSD(billable);
    else if (sessTotal > 0)  costText = 'incl.';
    else                     costText = '—';

    const s = d.model_stack || {};
    const chatModel = s.chat_model || '';
    const chatProv = s.chat_provider || '';
    const providerKind = COVERED_PROVIDERS.has(chatProv) ? 'covered' : (chatProv ? 'paid' : 'unknown');
    const stackLine = chatModel
      ? `<span class="sb-stack sb-prov-${providerKind}" title="${escapeAttr(chatProv + ' · ' + chatModel)}">
           <span class="sb-prov-name">${escapeHTML(provLabel(chatProv))}</span>
           <span class="sb-stack-sep">·</span>
           <span class="sb-model-name">${escapeHTML(stripVendor(chatModel))}</span>
         </span>`
      : '<span class="sb-stack muted">— no model —</span>';
    return `
      <li class="sb-item" data-profile="${escapeAttr(d.profile)}" title="${escapeAttr(d.display + ' — ' + d.role)}">
        <span class="sb-emoji">${escapeHTML(d.emoji || '·')}</span>
        <span class="sb-dot ${acting ? 'acting' : 'dormant'}"></span>
        <div class="sb-full">
          <span class="sb-name">${escapeHTML(d.display)}</span>
          <span class="sb-blurb">${acting ? 'Acting' : 'Dormant'} · ${escapeHTML(d.role || '')}</span>
          ${stackLine}
        </div>
        <span class="sb-metrics">${costText}</span>
      </li>
    `;
  }).join('');

  sidebarList.querySelectorAll('.sb-item').forEach(el => {
    el.addEventListener('click', () => {
      const profile = el.dataset.profile;
      if (activeTab !== 'deities') switchTab('deities');
      const card = document.querySelector(`.card[data-profile="${CSS.escape(profile)}"]`);
      if (!card) return;
      card.classList.remove('collapsed');
      collapsedProfiles.delete(profile);
      saveCollapsed(collapsedProfiles);
      card.scrollIntoView({behavior: 'smooth', block: 'start'});
      sidebarList.querySelectorAll('.sb-item.active').forEach(e => e.classList.remove('active'));
      el.classList.add('active');
    });
  });
}

// ─── Tabs ────────────────────────────────────────────────────────────────────

const tabButtons = document.querySelectorAll('.tab');
const tabPanels = document.querySelectorAll('.tab-panel');
let activeTab = 'deities';

function switchTab(name) {
  activeTab = name;
  tabButtons.forEach(b => {
    const on = b.dataset.tab === name;
    b.classList.toggle('active', on);
    b.setAttribute('aria-selected', String(on));
  });
  tabPanels.forEach(p => {
    const on = p.dataset.tabPanel === name;
    p.classList.toggle('active', on);
    p.hidden = !on;
  });
  if (name === 'policies')   loadPolicy();
  if (name === 'docs')       loadDocs();
  if (name === 'providers')  renderProviders();
  if (name === 'benchmarks') loadBenchmarks();
}
tabButtons.forEach(b => b.addEventListener('click', () => switchTab(b.dataset.tab)));

// ─── Model Policies tab ──────────────────────────────────────────────────────

let policyCache = null;  // remembers last fetched stack so Reset works

function slotEditor(name, label, slot) {
  const s = slot || {model: '', provider: '', base_url: ''};
  return `
    <div class="slot-edit" data-slot="${name}">
      <div class="slot-edit-label">${label}</div>
      <label class="slot-edit-field">
        <span>model</span>
        <input type="text" data-field="model" value="${escapeAttr(s.model)}" />
      </label>
      <label class="slot-edit-field">
        <span>provider</span>
        <input type="text" data-field="provider" value="${escapeAttr(s.provider)}" />
      </label>
      <label class="slot-edit-field">
        <span>base_url</span>
        <input type="text" data-field="base_url" value="${escapeAttr(s.base_url)}" placeholder="(empty for OAuth providers)" />
      </label>
    </div>
  `;
}

function escapeAttr(s) {
  if (s === null || s === undefined) return '';
  return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
}

// Very light markdown-ish renderer — headings (### / ####), tables, code blocks,
// inline `code`. Good enough for rendering model-policy.md sections without pulling
// in a full markdown lib.
function renderMarkdownLite(text) {
  const lines = text.split('\n');
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];

    // Fenced code block
    if (line.startsWith('```')) {
      const lang = line.slice(3).trim();
      const buf = [];
      i++;
      while (i < lines.length && !lines[i].startsWith('```')) { buf.push(lines[i]); i++; }
      i++; // skip closing fence
      out.push(`<pre class="md-code" data-lang="${escapeAttr(lang)}">${escapeHTML(buf.join('\n'))}</pre>`);
      continue;
    }

    // Table
    if (line.startsWith('|') && lines[i + 1] && /^\|[-:\s|]+\|$/.test(lines[i + 1])) {
      const header = line.split('|').slice(1, -1).map(s => s.trim());
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].startsWith('|')) {
        rows.push(lines[i].split('|').slice(1, -1).map(s => s.trim()));
        i++;
      }
      out.push(
        `<table class="md-table"><thead><tr>${header.map(h => `<th>${renderInline(h)}</th>`).join('')}</tr></thead>` +
        `<tbody>${rows.map(r => `<tr>${r.map(c => `<td>${renderInline(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`
      );
      continue;
    }

    // Headings
    if (line.startsWith('### ')) { out.push(`<h4 class="md-h4">${renderInline(line.slice(4))}</h4>`); i++; continue; }
    if (line.startsWith('#### ')) { out.push(`<h5 class="md-h5">${renderInline(line.slice(5))}</h5>`); i++; continue; }

    // Blockquote
    if (line.startsWith('> ')) {
      const buf = [];
      while (i < lines.length && lines[i].startsWith('> ')) { buf.push(lines[i].slice(2)); i++; }
      out.push(`<blockquote class="md-quote">${renderInline(buf.join(' '))}</blockquote>`);
      continue;
    }

    // Horizontal rule
    if (/^---+$/.test(line.trim())) { out.push('<hr class="md-hr">'); i++; continue; }

    // Unordered list
    if (/^\s*-\s+/.test(line)) {
      const buf = [];
      while (i < lines.length && /^\s*-\s+/.test(lines[i])) {
        buf.push(`<li>${renderInline(lines[i].replace(/^\s*-\s+/, ''))}</li>`); i++;
      }
      out.push(`<ul class="md-ul">${buf.join('')}</ul>`);
      continue;
    }

    // Blank line
    if (line.trim() === '') { out.push(''); i++; continue; }

    // Paragraph — collect until blank
    const buf = [line];
    i++;
    while (i < lines.length && lines[i].trim() !== ''
      && !lines[i].startsWith('|') && !lines[i].startsWith('```')
      && !lines[i].startsWith('### ') && !lines[i].startsWith('#### ')
      && !lines[i].startsWith('> ') && !/^\s*-\s+/.test(lines[i])
      && !/^---+$/.test(lines[i].trim())) {
      buf.push(lines[i]); i++;
    }
    out.push(`<p class="md-p">${renderInline(buf.join(' '))}</p>`);
  }
  return out.filter(Boolean).join('\n');
}

function renderInline(s) {
  let t = escapeHTML(s);
  // bold **x**, italic *x*, inline `code`, links [txt](url)
  t = t.replace(/`([^`]+)`/g, '<code class="md-inline-code">$1</code>');
  t = t.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  t = t.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  return t;
}

async function loadPolicy() {
  const editor = document.getElementById('policy-stack-editor');
  const sectionsEl = document.getElementById('policy-sections');
  const meta = document.getElementById('policy-meta');
  const openLink = document.getElementById('policy-open-md');

  editor.innerHTML = '<div class="muted tiny">Loading…</div>';
  sectionsEl.innerHTML = '';

  try {
    const data = await fetchJSON(API.policyRead);
    if (!data.ok) throw new Error(data.error || 'policy load failed');
    policyCache = JSON.parse(JSON.stringify(data.default_stack || {}));
    meta.innerHTML = `Last updated <strong>${escapeHTML(data.last_updated || '?')}</strong> · ${escapeHTML(data.authority || '')}<br>
                      <span class="muted tiny">${escapeHTML(data.path || '')}</span>`;
    openLink.href = 'file://' + encodeURI(data.path);

    const ds = data.default_stack || {};
    editor.innerHTML = slotEditor('chat',        'Chat (primary inference)',        ds.chat)
                     + slotEditor('compression', 'Compression (summarization)',     ds.compression)
                     + slotEditor('delegation',  'Delegation (subagent tasks)',     ds.delegation);
    document.getElementById('policy-stack-save').disabled = false;
    setStatus(document.getElementById('policy-stack-status'), 'muted', '');

    // Render other sections (skip the one we already show as an editor)
    const skip = new Set(['Canonical Default Stack']);
    sectionsEl.innerHTML = (data.sections || [])
      .filter(s => !skip.has(s.title))
      .map(s => `
        <details class="policy-section" ${/(Rules|Active Models|Model Roster|Selection Policy)/.test(s.title) ? 'open' : ''}>
          <summary><h3>${escapeHTML(s.title)}</h3></summary>
          <div class="md-body">${renderMarkdownLite(s.body)}</div>
        </details>
      `).join('');
  } catch (err) {
    editor.innerHTML = `<div class="muted tiny" style="color:var(--red)">Error: ${escapeHTML(err.message)}</div>`;
  }
}

document.getElementById('policy-stack-save').addEventListener('click', async () => {
  const readSlot = (name) => {
    const el = document.querySelector(`.slot-edit[data-slot="${name}"]`);
    return {
      model:    el.querySelector('[data-field="model"]').value.trim(),
      provider: el.querySelector('[data-field="provider"]').value.trim(),
      base_url: el.querySelector('[data-field="base_url"]').value.trim(),
    };
  };
  const payload = {
    chat:        readSlot('chat'),
    compression: readSlot('compression'),
    delegation:  readSlot('delegation'),
  };
  const st = document.getElementById('policy-stack-status');
  const btn = document.getElementById('policy-stack-save');
  btn.disabled = true;
  setStatus(st, 'pending', 'writing to model-policy.md…');
  try {
    const resp = await fetchJSON(API.policyStack, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
    });
    if (resp.ok) {
      setStatus(st, 'ok', `saved · backup at ${resp.backup.split('/').pop()}`);
      policyCache = JSON.parse(JSON.stringify(payload));
    } else {
      setStatus(st, 'err', resp.error || 'save failed');
    }
  } catch (err) {
    setStatus(st, 'err', err.message);
  } finally {
    btn.disabled = false;
  }
});

document.getElementById('policy-stack-reset').addEventListener('click', () => {
  if (!policyCache) return;
  const write = (name, slot) => {
    if (!slot) return;
    const el = document.querySelector(`.slot-edit[data-slot="${name}"]`);
    if (!el) return;
    el.querySelector('[data-field="model"]').value    = slot.model || '';
    el.querySelector('[data-field="provider"]').value = slot.provider || '';
    el.querySelector('[data-field="base_url"]').value = slot.base_url || '';
  };
  write('chat', policyCache.chat);
  write('compression', policyCache.compression);
  write('delegation', policyCache.delegation);
  setStatus(document.getElementById('policy-stack-status'), 'muted', 'reset to last loaded values');
});

// ─── Benchmarks tab ─────────────────────────────────────────────────────────

// The scorecard shows role-fitness / regression / cost-per-pass per Deity.
// Clicking a card opens an inline drill-down with per-task run history.
// "Record run" opens a modal that appends a JSON line to runs.jsonl.

const benchGrid = document.getElementById('bench-grid');
const benchDrill = document.getElementById('bench-drilldown');
const benchDrillBody = document.getElementById('bench-drill-body');
const benchDrillTitle = document.getElementById('bench-drill-title');
const benchDrillSub = document.getElementById('bench-drill-sub');
const benchDrillClose = document.getElementById('bench-drill-close');
const benchSummaryPill = document.getElementById('benchmarks-summary-pill');

const benchRunModal = document.getElementById('bench-run-modal');
const benchRunTitle = document.getElementById('bench-run-title');
const benchRunSub = document.getElementById('bench-run-sub');
const benchRunSave = document.getElementById('bench-run-save');
const benchRunStatus = document.getElementById('bench-run-status');
let pendingBenchRun = null;  // { deity, task_id, display, title }

function fitnessClass(score) {
  if (score === null || score === undefined) return 'none';
  if (score >= 85) return 'ok';
  if (score >= 70) return 'warn';
  return 'err';
}

function fmtDelta(d) {
  if (d === null || d === undefined) return '';
  if (d === 0) return '±0';
  const sign = d > 0 ? '▲' : '▼';
  return `${sign} ${Math.abs(d).toFixed(1)} pts`;
}

async function loadBenchmarks() {
  benchGrid.innerHTML = '<div class="loading">Loading scorecard…</div>';
  try {
    const data = await fetchJSON(API.benchScorecard);
    const cards = data.cards || [];
    const sum = data.summary || {};

    benchSummaryPill.textContent = sum.pantheon_fitness !== null && sum.pantheon_fitness !== undefined
      ? `Pantheon fitness: ${sum.pantheon_fitness} · ${sum.total_runs} runs`
      : `No runs yet`;

    if (!cards.length) {
      benchGrid.innerHTML = '<div class="muted tiny">No task catalogue found. See <code>benchmarks/tasks.json</code>.</div>';
      return;
    }

    benchGrid.innerHTML = cards.map(c => {
      const fit = c.role_fitness;
      const cls = fitnessClass(fit);
      const trend = (c.fitness_trend || []).map(v => `<span class="bench-spark" style="height:${Math.max(2, Math.round(v * 0.32))}px" title="${v}"></span>`).join('');
      const delta = c.regression_delta;
      const deltaCls = delta === null || delta === undefined ? '' : (delta >= 0 ? 'ok' : (delta >= -5 ? 'warn' : 'err'));
      const regLine = delta !== null && delta !== undefined
        ? `<div class="bench-regression ${deltaCls}">${fmtDelta(delta)} vs prior stack
             <div class="muted tiny">${escapeHTML(c.regression_stack_prev || '')} → ${escapeHTML(c.regression_stack_curr || '')}</div>
           </div>`
        : `<div class="bench-regression muted tiny">no prior stack for comparison yet</div>`;

      const cpp = c.cost_per_pass_usd;
      const cppText = cpp === null || cpp === undefined
        ? '—'
        : (cpp === 0 ? 'incl.' : fmtUSD(cpp));

      const robustness = c.robustness;
      const robustPct = robustness === null || robustness === undefined ? '—' : `${Math.round(robustness * 100)}%`;

      const lastRun = c.last_run_at ? ageText(c.last_run_at) : 'never';

      const passingBadge = c.tasks_with_runs
        ? `<span class="bench-pass-badge ${c.tasks_passing === c.tasks_with_runs ? 'ok' : (c.tasks_passing === 0 ? 'err' : 'warn')}">
             ${c.tasks_passing}/${c.tasks_with_runs} passing</span>`
        : `<span class="bench-pass-badge none">no runs yet</span>`;

      return `<article class="bench-card" data-deity="${escapeAttr(c.deity)}">
        <header class="bench-card-head">
          <div class="bench-card-title">
            <strong>${escapeHTML(c.deity_display)}</strong>
            <span class="muted tiny">${escapeHTML(c.domain || '')}</span>
          </div>
          ${passingBadge}
        </header>
        <div class="bench-fitness ${cls}">
          <div class="bench-fitness-num">${fit !== null && fit !== undefined ? fit : '—'}</div>
          <div class="bench-fitness-label muted tiny">role fitness</div>
          <div class="bench-sparkline" title="Last ${(c.fitness_trend||[]).length} runs">${trend}</div>
        </div>
        ${regLine}
        <dl class="bench-kv">
          <dt>Cost / pass</dt><dd>${cppText}</dd>
          <dt>Robustness</dt><dd>${robustPct}</dd>
          <dt>Last run</dt><dd>${lastRun}</dd>
          <dt>Tasks</dt><dd>${c.tasks_with_runs}/${c.tasks_total} run</dd>
        </dl>
      </article>`;
    }).join('');

    benchGrid.querySelectorAll('.bench-card').forEach(el => {
      el.addEventListener('click', () => openBenchDrilldown(el.dataset.deity));
    });
  } catch (err) {
    benchGrid.innerHTML = `<div class="muted tiny" style="color:var(--red)">Error: ${escapeHTML(err.message)}</div>`;
  }
}

async function openBenchDrilldown(deity) {
  benchDrill.hidden = false;
  benchDrillBody.innerHTML = '<div class="loading">Loading…</div>';
  benchDrillTitle.textContent = deity;
  benchDrill.scrollIntoView({behavior: 'smooth', block: 'start'});

  try {
    const data = await fetchJSON(API.benchDeity(deity));
    if (!data.ok) {
      benchDrillBody.innerHTML = `<div class="muted tiny" style="color:var(--red)">${escapeHTML(data.error || 'drill-down failed')}</div>`;
      return;
    }
    benchDrillTitle.textContent = `${data.deity_display} — benchmark detail`;
    benchDrillSub.textContent = `${data.all_runs_count} total runs · ${data.tasks.length} task(s) in catalogue`;

    benchDrillBody.innerHTML = data.tasks.map(tb => {
      const t = tb.task;
      const runs = tb.runs || [];
      const latest = tb.latest;

      const rubric = (t.rubric || []).map(r =>
        `<li><strong>${escapeHTML(r.id)}</strong> <span class="muted tiny">w=${r.weight}</span> — ${escapeHTML(r.checks)}</li>`
      ).join('');

      const history = runs.length
        ? runs.slice().reverse().map(r => {
            const pass = r.pass ? '<span class="run-pass ok">pass</span>' : '<span class="run-pass err">fail</span>';
            const score = typeof r.score === 'number' ? r.score.toFixed(2) : '—';
            const cost = (typeof r.cost_usd === 'number' && r.cost_usd > 0) ? fmtUSD(r.cost_usd) : 'incl.';
            const stack = r.model_stack ? `${escapeHTML(r.model_stack.chat || '?')} @ ${escapeHTML(r.model_stack.chat_provider || '?')}` : '—';
            const ts = r.ts ? `${ageText(r.ts)} · ${escapeHTML(r.ts)}` : '—';
            const notes = r.notes ? `<div class="muted tiny run-notes">${escapeHTML(r.notes)}</div>` : '';
            return `<li class="run-row">
              ${pass}
              <span class="run-score">${score}</span>
              <span class="run-stack mono tiny">${stack}</span>
              <span class="run-cost muted tiny">${cost}</span>
              <span class="run-ts muted tiny">${ts}</span>
              ${notes}
            </li>`;
          }).join('')
        : '<li class="muted tiny">(no runs yet)</li>';

      return `<section class="bench-task-block ${t.critical ? 'critical' : ''}">
        <header class="bench-task-head">
          <div>
            <strong>${escapeHTML(t.title)}</strong>
            ${t.critical ? '<span class="crit-badge">critical</span>' : ''}
            <div class="muted tiny">${escapeHTML(t.task_id)} · grading: ${escapeHTML(t.grading_mode || '?')}</div>
          </div>
          <button class="btn primary small bench-record-btn"
                  data-deity="${escapeAttr(data.deity)}"
                  data-task-id="${escapeAttr(t.task_id)}"
                  data-task-title="${escapeAttr(t.title)}"
                  data-deity-display="${escapeAttr(data.deity_display)}">
            Record run
          </button>
        </header>
        <p class="bench-task-desc">${escapeHTML(t.description || '')}</p>
        <details class="bench-rubric">
          <summary>Rubric (${(t.rubric || []).length})</summary>
          <ul>${rubric}</ul>
        </details>
        <details class="bench-history" ${runs.length ? 'open' : ''}>
          <summary>Run history <span class="muted tiny">(${runs.length})</span></summary>
          <ul class="run-list">${history}</ul>
        </details>
      </section>`;
    }).join('');

    benchDrillBody.querySelectorAll('.bench-record-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        openBenchRunModal({
          deity: btn.dataset.deity,
          task_id: btn.dataset.taskId,
          title: btn.dataset.taskTitle,
          display: btn.dataset.deityDisplay,
        });
      });
    });
  } catch (err) {
    benchDrillBody.innerHTML = `<div class="muted tiny" style="color:var(--red)">Error: ${escapeHTML(err.message)}</div>`;
  }
}

benchDrillClose.addEventListener('click', () => { benchDrill.hidden = true; });

function openBenchRunModal({deity, task_id, title, display}) {
  pendingBenchRun = {deity, task_id, display, title};
  benchRunTitle.textContent = `Record run — ${display}`;
  benchRunSub.textContent = `${title}  ·  ${task_id}`;
  benchRunModal.hidden = false;
  setStatus(benchRunStatus, '', '');
  document.getElementById('bench-run-score').value = '0.80';
  document.getElementById('bench-run-cost').value = '0';
  document.getElementById('bench-run-duration').value = '0';
  document.getElementById('bench-run-notes').value = '';
  document.getElementById('bench-run-pass').value = 'true';
}

benchRunModal.addEventListener('click', (e) => {
  if (e.target.hasAttribute('data-close')) benchRunModal.hidden = true;
});

benchRunSave.addEventListener('click', async () => {
  if (!pendingBenchRun) return;
  const pass = document.getElementById('bench-run-pass').value === 'true';
  const score = parseFloat(document.getElementById('bench-run-score').value || '0');
  const cost = parseFloat(document.getElementById('bench-run-cost').value || '0');
  const duration = parseFloat(document.getElementById('bench-run-duration').value || '0');
  const notes = document.getElementById('bench-run-notes').value.trim();

  // Capture the Deity's live stack from the cached /api/status data.
  const deityRow = lastDeities.find(d => d.profile === pendingBenchRun.deity);
  const s = deityRow ? deityRow.model_stack || {} : {};
  const model_stack = {
    chat: s.chat_model, chat_provider: s.chat_provider,
    compression: s.compression_model, compression_provider: s.compression_provider,
    delegation: s.delegation_model, delegation_provider: s.delegation_provider,
  };

  const payload = {
    deity: pendingBenchRun.deity,
    task_id: pendingBenchRun.task_id,
    pass: pass,
    score: score,
    cost_usd: cost,
    duration_s: duration,
    model_stack,
    grader: 'manual:principal',
    notes: notes || undefined,
  };

  benchRunSave.disabled = true;
  setStatus(benchRunStatus, 'pending', 'saving…');
  try {
    const resp = await fetchJSON(API.benchRun, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
    });
    if (resp.ok) {
      setStatus(benchRunStatus, 'ok', `saved · ${resp.run_id}`);
      setTimeout(() => {
        benchRunModal.hidden = true;
        openBenchDrilldown(pendingBenchRun.deity);
        loadBenchmarks();
      }, 600);
    } else {
      setStatus(benchRunStatus, 'err', resp.error || 'save failed');
    }
  } catch (err) {
    setStatus(benchRunStatus, 'err', err.message);
  } finally {
    benchRunSave.disabled = false;
  }
});

// ─── Docs tab ────────────────────────────────────────────────────────────────

async function loadDocs() {
  const root = document.getElementById('docs-catalog');
  root.innerHTML = '<div class="muted tiny">Loading…</div>';
  try {
    const data = await fetchJSON(API.docs);
    const cats = data.categories || [];
    if (!cats.length) {
      root.innerHTML = '<div class="muted tiny">No docs found.</div>';
      return;
    }
    root.innerHTML = cats.map(c => `
      <div class="docs-category">
        <h3 class="docs-category-title">${escapeHTML(c.category)}</h3>
        <div class="docs-cards">
          ${c.docs.map(d => `
            <button class="doc-card ${d.exists ? '' : 'missing'}" data-path="${escapeAttr(d.path)}" data-title="${escapeAttr(d.title)}" ${d.exists ? '' : 'disabled'}>
              <div class="doc-card-head">
                <strong>${escapeHTML(d.title)}</strong>
                <span class="muted tiny">${d.exists ? fmtKb(d.size_bytes) : 'missing'}</span>
              </div>
              <div class="doc-card-blurb">${escapeHTML(d.blurb)}</div>
              ${d.exists ? `<div class="muted tiny doc-card-path">${escapeHTML(d.path)} · ${escapeHTML(d.mtime || '')}</div>` : ''}
            </button>
          `).join('')}
        </div>
      </div>
    `).join('');

    root.querySelectorAll('.doc-card:not([disabled])').forEach(btn => {
      btn.addEventListener('click', () => openDocReader(btn.dataset.path, btn.dataset.title));
    });
  } catch (err) {
    root.innerHTML = `<div class="muted tiny" style="color:var(--red)">Error: ${escapeHTML(err.message)}</div>`;
  }
}

function fmtKb(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return bytes + ' B';
  return (bytes / 1024).toFixed(1) + ' KB';
}

async function openDocReader(path, title) {
  const reader = document.getElementById('doc-reader');
  const body = document.getElementById('doc-reader-body');
  const titleEl = document.getElementById('doc-reader-title');
  const pathEl = document.getElementById('doc-reader-path');
  titleEl.textContent = title;
  pathEl.textContent = path;
  body.innerHTML = '<div class="muted tiny">Loading…</div>';
  reader.hidden = false;
  reader.scrollIntoView({behavior: 'smooth', block: 'start'});
  try {
    const data = await fetchJSON(API.deityMd(path));
    body.innerHTML = renderMarkdownLite(data.content || '');
  } catch (err) {
    body.innerHTML = `<div class="muted tiny" style="color:var(--red)">Error: ${escapeHTML(err.message)}</div>`;
  }
}

document.getElementById('doc-reader-close').addEventListener('click', () => {
  document.getElementById('doc-reader').hidden = true;
});

// ─── Spend popover ──────────────────────────────────────────────────────────
//
// The topbar $ pill opens a two-pane popover: left = per-Deity list for the
// selected window (24h/7d/30d), right = model/provider breakdown for whichever
// Deity is currently selected. Cached by window so re-opening is instant; hit
// the backend lazily on open and when the user toggles the window.

const spendPopover = document.getElementById('spend-popover');
const spendList = document.getElementById('spend-deity-list');
const spendDetail = document.getElementById('spend-detail');
const spendTotals = document.getElementById('spend-totals');
const spendWinBtns = spendPopover.querySelectorAll('.spend-win');

let spendWindow = '24h';
let spendCache = {};          // window → full payload
let spendSelected = null;     // deity profile currently expanded

async function loadSpend(window) {
  if (!spendCache[window]) {
    spendList.innerHTML = '<li class="loading">Loading…</li>';
    try {
      spendCache[window] = await fetchJSON(API.spend(window));
    } catch (err) {
      spendList.innerHTML = `<li class="muted tiny" style="color:var(--red)">Error: ${escapeHTML(err.message)}</li>`;
      return;
    }
  }
  renderSpend(spendCache[window]);
}

function renderSpend(data) {
  const t = data.totals || {};
  spendTotals.innerHTML =
    `<strong>${fmtUSD(t.billable || 0)}</strong> billable` +
    (t.included > 0 ? ` · ${fmtUSD(t.included)} incl.` : '') +
    ` · ${t.sessions || 0} sess · ${fmtTokens(t.tokens || 0)} tok`;

  const deities = data.deities || [];
  const anyActivity = deities.some(d => d.sessions_billable + d.sessions_included > 0);
  if (!anyActivity) {
    spendList.innerHTML = '<li class="muted tiny" style="padding:10px 14px;">No sessions in this window.</li>';
    spendDetail.innerHTML = '<div class="muted tiny spend-hint">No activity to break down.</div>';
    return;
  }

  spendList.innerHTML = deities.map(d => {
    const total = d.cost_billable || 0;
    const sessTotal = d.sessions_billable + d.sessions_included;
    const costCell = total > 0
      ? `<span class="spend-cost">${fmtUSD(total)}</span>`
      : (sessTotal > 0
          ? `<span class="spend-cost muted">incl.</span>`
          : `<span class="spend-cost muted">—</span>`);
    const active = spendSelected === d.profile ? 'active' : '';
    const dim = sessTotal === 0 ? 'dim' : '';
    return `<li class="spend-row ${active} ${dim}" data-profile="${escapeAttr(d.profile)}">
      <span class="spend-emoji">${escapeHTML(d.emoji || '·')}</span>
      <span class="spend-name">${escapeHTML(d.display)}</span>
      <span class="spend-sess muted tiny">${sessTotal || 0}</span>
      ${costCell}
    </li>`;
  }).join('');

  spendList.querySelectorAll('.spend-row').forEach(el => {
    el.addEventListener('click', () => {
      spendSelected = el.dataset.profile;
      spendList.querySelectorAll('.spend-row').forEach(r => r.classList.toggle('active', r.dataset.profile === spendSelected));
      renderSpendDetail(data.deities.find(d => d.profile === spendSelected));
    });
  });

  // Keep previous selection if it still has activity; else auto-select the
  // first Deity with activity so the right pane isn't empty on first open.
  if (!spendSelected || !deities.find(d => d.profile === spendSelected)) {
    const first = deities.find(d => d.sessions_billable + d.sessions_included > 0);
    if (first) {
      spendSelected = first.profile;
      const row = spendList.querySelector(`.spend-row[data-profile="${CSS.escape(spendSelected)}"]`);
      if (row) row.classList.add('active');
    }
  }
  if (spendSelected) {
    renderSpendDetail(deities.find(d => d.profile === spendSelected));
  }
}

function renderSpendDetail(d) {
  if (!d) { spendDetail.innerHTML = '<div class="muted tiny spend-hint">—</div>'; return; }
  const rows = (d.breakdown || []).map(b => {
    const cost = b.billing === 'billable'
      ? `<span class="sd-cost">${fmtUSD(b.cost_usd)}</span>`
      : `<span class="sd-cost muted">incl.</span>`;
    return `<li class="sd-row sd-${b.billing}">
      <div class="sd-stack">
        <strong class="mono">${escapeHTML(b.model)}</strong>
        <span class="muted tiny">@ ${escapeHTML(b.provider)}</span>
      </div>
      <div class="sd-meta">
        <span class="muted tiny">${b.sessions} sess · ${fmtTokens(b.tokens)} tok</span>
        ${cost}
      </div>
    </li>`;
  }).join('');

  const noActivity = !d.breakdown || d.breakdown.length === 0;
  spendDetail.innerHTML = `
    <div class="sd-head">
      <span class="sd-emoji">${escapeHTML(d.emoji || '·')}</span>
      <strong>${escapeHTML(d.display)}</strong>
      <span class="muted tiny">${d.sessions_billable + d.sessions_included} sessions</span>
    </div>
    ${noActivity
      ? '<div class="muted tiny spend-hint">No sessions for this Deity in this window.</div>'
      : `<ul class="sd-list">${rows}</ul>`}
  `;
}

summaryCost24h.addEventListener('click', (e) => {
  e.stopPropagation();
  const open = !spendPopover.hidden;
  if (open) { spendPopover.hidden = true; return; }
  // Fresh fetch each open — numbers drift every 15s from the main refresh.
  // Within a single open session, window-toggle clicks stay cached.
  spendCache = {};
  spendPopover.hidden = false;
  loadSpend(spendWindow);
});

spendWinBtns.forEach(btn => {
  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    spendWindow = btn.dataset.window;
    spendWinBtns.forEach(b => b.classList.toggle('active', b === btn));
    loadSpend(spendWindow);
  });
});

// Click outside closes it.
document.addEventListener('click', (e) => {
  if (spendPopover.hidden) return;
  if (spendPopover.contains(e.target)) return;
  if (e.target === summaryCost24h) return;
  spendPopover.hidden = true;
});

(async () => {
  await loadPresets();
  await refresh();
  setInterval(refresh, 15000);
})();
