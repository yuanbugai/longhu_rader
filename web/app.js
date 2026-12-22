/* 龙虎雷达前端：纯原生 JS，无外部依赖。 */

(() => {
  "use strict";

  const WINDOW_OPTIONS = [7, 14, 30];
  const NAV_ITEMS = [
    { id: "stocks", label: "热门股" },
    { id: "seats", label: "游资席位" },
    { id: "holdings", label: "我的持仓" },
    { id: "limit-up", label: "打板" },
    { id: "records", label: "每日记录" },
    { id: "method", label: "方法说明" },
  ];
  const ESC_MAP = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const ICONS = {
    flame:
      '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    users:
      '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    layers:
      '<path d="m12 2 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
    activity: '<path d="M3 3v18h18"/><path d="m7 14 4-4 3 3 5-6"/>',
    refresh:
      '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 12A9 9 0 0 1 18.5 5.8L21 8"/><path d="M21 3v5h-5"/><path d="M3 21v-5h5"/>',
    bell:
      '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/>',
    image:
      '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
    upload:
      '<path d="M12 21V9"/><path d="m7 14 5-5 5 5"/><path d="M5 3h14"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    download: '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/>',
    close: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    check: '<path d="m20 6-11 11-5-5"/>',
    alert:
      '<path d="M10.3 3.7 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.7a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    database:
      '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
    chevron: '<path d="m9 18 6-6-6-6"/>',
    arrowUpRight: '<path d="M7 17 17 7"/><path d="M7 7h10v10"/>',
    calendar:
      '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
    chart: '<path d="M4 19V5"/><path d="m7 15 4-4 4 3 5-7"/>',
    phone:
      '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M10.5 18.5h3"/>',
    qr: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM19.5 14H21v1.5h-1.5zM14 19.5h1.5V21H14zM18 18h3v3h-3z"/>',
    wifi: '<path d="M2.5 9a15 15 0 0 1 19 0"/><path d="M5.5 12.5a10 10 0 0 1 13 0"/><path d="M8.5 16a5 5 0 0 1 7 0"/><path d="M12 19.5h.01"/>',
    copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
    external: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    trash: '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/>',
  };

  /* ------------------------------------------------------------------------
     基础工具
     ------------------------------------------------------------------------ */

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const byId = (id) => document.getElementById(id);

  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ESC_MAP[ch]);
  }

  function attr(value) {
    return esc(value);
  }

  function icon(name, size = 16) {
    const content = ICONS[name] || ICONS.info;
    return `<span class="icon" style="font-size:${Number(size) || 16}px" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${content}</svg></span>`;
  }

  function num(value) {
    const n = Number(value);
    return Number.isFinite(n) ? n : 0;
  }

  function fmtPrice(value) {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    return Number.isFinite(n) ? n.toFixed(2) : "—";
  }

  function fmtCost(value) {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    return Number.isFinite(n) ? n.toFixed(3) : "—";
  }

  function fmtShares(value) {
    const n = Number(value);
    return Number.isFinite(n) ? Math.round(n).toLocaleString("zh-CN") : "—";
  }

  function fmtMoney(value, options = {}) {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";
    const abs = Math.abs(n);
    let out;
    if (abs >= 1e8) {
      out = `${(abs / 1e8).toFixed(2)}亿`;
    } else if (abs >= 1e4) {
      if (options.precise) {
        out = `${(abs / 1e4).toFixed(2)}万`;
      } else if (abs >= 1e6) {
        out = `${(abs / 1e4).toFixed(0)}万`;
      } else {
        out = `${(abs / 1e4).toFixed(1)}万`;
      }
    } else {
      out = `${options.precise ? abs.toFixed(2) : abs.toFixed(0)}元`;
    }
    if (n < 0) return `-${out}`;
    if (options.signed && n > 0) return `+${out}`;
    return out;
  }

  function fmtPct(value, digits = 2) {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";
    const sign = n > 0 ? "+" : "";
    return `${sign}${n.toFixed(digits)}%`;
  }

  function fmtWin(value) {
    if (value === null || value === undefined) return "—";
    const n = Number(value);
    return Number.isFinite(n) ? `${n.toFixed(1)}%` : "—";
  }

  function trendClass(value) {
    const n = Number(value);
    if (!Number.isFinite(n) || Math.abs(n) < 1e-9) return "flat";
    return n > 0 ? "up" : "down";
  }

  function shortDate(value) {
    if (!value) return "—";
    return String(value).slice(5, 10);
  }

  function dotDate(value) {
    if (!value) return "—";
    return String(value).slice(0, 10).replace(/-/g, ".");
  }

  function fmtTimestamp(value) {
    if (!value) return "—";
    return String(value).slice(5, 16).replace("T", " ");
  }

  function fmtFullTimestamp(value) {
    if (!value) return "—";
    return String(value).slice(0, 16).replace("T", " ");
  }

  function marketName(market) {
    return { SH: "沪市", SZ: "深市", BJ: "北交所" }[String(market || "").toUpperCase()] || "A股";
  }

  function windowLabel(days) {
    return `近${days}日`;
  }

  function durationText(start, finish) {
    if (!start || !finish) return "—";
    const ms = new Date(finish).getTime() - new Date(start).getTime();
    if (!Number.isFinite(ms) || ms < 0) return "—";
    if (ms < 1000) return "<1s";
    if (ms < 60000) return `${Math.round(ms / 1000)}s`;
    return `${Math.floor(ms / 60000)}m${Math.round((ms % 60000) / 1000)}s`;
  }

  function triggerLabel(trigger) {
    const raw = String(trigger || "");
    if (raw === "manual") return "手动更新";
    if (raw === "startup") return "启动补更";
    if (raw === "task") return "系统计划任务";
    if (raw === "seed") return "初始化回溯";
    if (raw.startsWith("scheduler-")) return `自动调度 ${raw.replace("scheduler-", "")}`;
    return raw || "未知触发";
  }

  function syncStatusLabel(status) {
    return { success: "成功", empty: "无新数据", error: "失败" }[status] || status || "—";
  }

  function confidenceChip(conf) {
    const text = String(conf || "未标注");
    let cls = "chip-gold";
    if (text === "高") cls = "chip-red";
    else if (text === "传闻") cls = "chip-neutral";
    else if (text === "历史") cls = "chip-neutral";
    return `<span class="chip ${cls}">${esc(text)}</span>`;
  }

  function aliasTag(alias, extraClass = "") {
    if (!alias) return "";
    return `<span class="alias-tag ${extraClass}">${esc(alias)}</span>`;
  }

  function statusChip(status, label) {
    let cls = "chip-gold";
    if (status === "holding") cls = "chip-red";
    else if (status === "closed" || status === "no_buy" || status === "no_price") cls = "chip-neutral";
    return `<span class="chip ${cls}">${esc(label || status || "—")}</span>`;
  }

  function netCostState(position) {
    const net = position && position.net_weighted_cost;
    const fifo = position && position.fifo_cost;
    if (net === null || net === undefined || net === "") return "invalid";
    const n = Number(net);
    if (!Number.isFinite(n)) return "invalid";
    if (fifo !== null && fifo !== undefined && Number(fifo) > 0) {
      const f = Number(fifo);
      if (n <= 0 || n < f * 0.5 || n > f * 2) return "anomaly";
    }
    return "normal";
  }

  function loadSavedWindow() {
    try {
      const saved = Number(localStorage.getItem("lhb-radar-window"));
      return WINDOW_OPTIONS.includes(saved) ? saved : 30;
    } catch (_err) {
      return 30;
    }
  }

  function saveWindow(days) {
    try {
      localStorage.setItem("lhb-radar-window", String(days));
    } catch (_err) {
      /* ignore */
    }
  }

  function debounce(fn, wait = 80) {
    let timer = null;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), wait);
    };
  }

  const TOKEN_STORAGE_KEY = "lhb-radar-access-token";

  function loadAccessToken() {
    try {
      return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
    } catch (_err) {
      return "";
    }
  }

  function saveAccessToken(token) {
    try {
      if (token) localStorage.setItem(TOKEN_STORAGE_KEY, token);
      else localStorage.removeItem(TOKEN_STORAGE_KEY);
    } catch (_err) {
      /* ignore */
    }
  }

  function extractAccessTokenFromUrl() {
    try {
      const url = new URL(location.href);
      const token = (url.searchParams.get("token") || "").trim();
      if (!token) return;
      state.accessToken = token;
      saveAccessToken(token);
      url.searchParams.delete("token");
      history.replaceState(null, "", `${url.pathname}${url.search}${url.hash}`);
    } catch (_err) {
      /* ignore */
    }
  }

  const state = {
    view: null,
    windowDays: loadSavedWindow(),
    meta: null,
    sync: { running: false },
    overview: null,
    seats: null,
    records: null,
    limitUp: null,
    limitUpTab: "auction",
    limitUpDate: "",
    limitUpLoading: false,
    loaded: { stocks: false, holdings: false, seats: false, records: false, "limit-up": false, method: false },
    viewLoading: false,
    viewError: null,
    loadToken: 0,
    filters: { stocksQ: "", stocksSort: "hot", seatsQ: "", seatsSort: "activity" },
    drawer: null,
    drawerToken: 0,
    seatShowAll: false,
    seatSort: "default",
    methodSample: { loading: false, data: null, error: null, token: 0 },
    pollTimer: null,
    pollBusy: false,
    quoteTimer: null,
    quoteCode: null,
    quoteToken: 0,
    extraTimer: null,
    extraCode: null,
    extraToken: 0,
    liveProbTimer: null,
    liveProbCode: null,
    liveProbToken: 0,
    anomalyTimer: null,
    anomalyToken: 0,
    anomalyStarted: false,
    anomalyData: null,
    anomalyWindowDays: null,
    anomalyBaseline: null,
    anomalyBaselineFingerprint: "",
    anomalyBaselineTotal: 0,
    anomalyAlertSeq: 0,
    marketStatus: null,
    marketStatusTimer: null,
    marketStatusToken: 0,
    marketStatusStarted: false,
    marketAnomalyBaseline: null,
    marketAnomalyDismissed: {},
    signalTimer: null,
    signalToken: 0,
    signalStarted: false,
    signalData: null,
    signalWindowDays: null,
    holdings: null,
    holdingsTimer: null,
    holdingsToken: 0,
    holdingsRefreshing: false,
    holdingAlertTimer: null,
    holdingAlertToken: 0,
    holdingAlertStarted: false,
    holdingAlertLoading: false,
    holdingAlertData: null,
    holdingAlertError: "",
    holdingAlertBaseline: null,
    holdingAlertBaselineFingerprint: "",
    holdingAlertBaselineTotal: 0,
    holdingMaBaseline: null,
    holdingMaFingerprint: "",
    holdingIntelligence: null,
    holdingIntelligenceTimer: null,
    holdingIntelligenceToken: 0,
    holdingIntelligenceLoading: false,
    holdingIntelligenceError: "",
    holdingIntelligenceDetail: null,
    holdingIntelligenceDetailToken: 0,
    stockDetailIntelligence: null,
    stockDetailIntelligenceTimer: null,
    stockDetailIntelligenceToken: 0,
    holdingImport: null,
    holdingImportToken: 0,
    holdingImportSaving: false,
    holdingEditor: null,
    holdingSaving: false,
    holdingSearchTimer: null,
    holdingSearchToken: 0,
    limitUpTimer: null,
    notificationPermission:
      typeof window.Notification !== "undefined" && window.isSecureContext !== false
        ? window.Notification.permission
        : "unsupported",
    topbarStamp: null,
    lastFocus: null,
    accessToken: loadAccessToken(),
    authRequired: false,
    health: null,
    isLocalClient: false,
    lanInfoAvailable: false,
    phoneInfo: null,
    phoneUrlIndex: 0,
    phoneToken: 0,
  };

  /* ------------------------------------------------------------------------
     API 与 toast
     ------------------------------------------------------------------------ */

  async function api(path, options = {}) {
    const init = {
      method: options.method || "GET",
      cache: "no-store",
      headers: { Accept: "application/json", ...(options.headers || {}) },
    };
    if (state.accessToken) {
      init.headers["X-Access-Token"] = state.accessToken;
    }
    if (options.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = typeof options.body === "string" ? options.body : JSON.stringify(options.body);
    }
    let response;
    try {
      response = await fetch(path, init);
    } catch (err) {
      throw new Error("无法连接到本地服务，请确认龙虎雷达窗口仍在运行");
    }
    let payload = null;
    const text = await response.text();
    if (text) {
      try {
        payload = JSON.parse(text);
      } catch (_err) {
        payload = null;
      }
    }
    if (!response.ok) {
      const error = new Error((payload && payload.error) || `请求失败（${response.status}）`);
      error.status = response.status;
      error.payload = payload;
      if (response.status === 401 && payload && payload.code === "pairing_required") {
        error.pairing = true;
        enterAuthScreen("配对码已失效或已更换，请重新输入电脑端显示的配对码。");
      }
      throw error;
    }
    return payload;
  }

  function toast(message, type = "info", duration = 4200) {
    const root = byId("toast-root");
    if (!root) return;
    const iconName = type === "success" ? "check" : type === "error" ? "alert" : "info";
    const el = document.createElement("div");
    el.className = `toast is-${type}`;
    el.innerHTML = `${icon(iconName, 16)}<div>${esc(message)}</div>`;
    root.appendChild(el);
    while (root.children.length > 4) root.removeChild(root.firstChild);
    setTimeout(() => {
      el.classList.add("is-leaving");
      setTimeout(() => el.remove(), 240);
    }, Math.max(1600, duration));
  }

  /* ------------------------------------------------------------------------
     手机配对与手机访问弹窗
     ------------------------------------------------------------------------ */

  function showAuthError(message) {
    const errorEl = byId("auth-error");
    if (!errorEl) return;
    errorEl.textContent = message || "";
    errorEl.hidden = !message;
  }

  function enterAuthScreen(message = "") {
    const root = byId("auth-root");
    if (!root) return;
    if (state.authRequired && root.querySelector(".auth-screen")) {
      showAuthError(message);
      return;
    }
    state.authRequired = true;
    if (state.pollTimer) {
      clearTimeout(state.pollTimer);
      state.pollTimer = null;
    }
    if (state.phoneInfo) closePhoneModal();
    if (state.drawer) closeDrawerDom(false);
    document.body.classList.add("no-scroll");
    root.innerHTML = `
      <div class="auth-screen" role="dialog" aria-modal="true" aria-labelledby="auth-title">
        <div class="auth-card">
          <div class="auth-brand">
            <span class="brand-mark">龙</span>
            <span class="auth-brand-copy">
              <strong>龙虎雷达</strong>
              <small>PRIVATE ACCESS</small>
            </span>
          </div>
          <div class="auth-kicker">PAIRING REQUIRED</div>
          <h1 class="auth-title" id="auth-title">这台设备需要配对</h1>
          <p class="auth-desc">请输入电脑端“手机访问”中显示的配对码。配对成功后，这台设备会被记住。</p>
          <p class="auth-error" id="auth-error" role="alert" ${message ? "" : "hidden"}>${esc(message)}</p>
          <form class="auth-form" data-auth-form autocomplete="off">
            <label for="auth-token">配对码</label>
            <input id="auth-token" name="token" type="text" inputmode="text" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" maxlength="128" placeholder="例如 K7M2P9QX4T" />
            <button class="btn btn-primary auth-submit" type="submit">配对并进入</button>
          </form>
          <p class="auth-hint">配对码显示在运行服务的电脑上：点击页面顶部“手机访问”查看。电脑和手机应连接同一个 Wi-Fi。若把本软件部署到公网，请务必通过 HTTPS 访问。</p>
          <div class="auth-footer">${icon("shield", 13)} 配对码只保存在自己的设备上</div>
        </div>
      </div>`;
    const input = root.querySelector("#auth-token");
    if (input) {
      try {
        input.focus({ preventScroll: true });
      } catch (_err) {
        /* ignore */
      }
    }
  }

  async function submitAuthForm(form) {
    const input = form.querySelector('input[name="token"]');
    const button = form.querySelector('button[type="submit"]');
    const code = input ? String(input.value || "").trim() : "";
    if (!code) {
      showAuthError("请输入配对码。");
      input && input.focus();
      return;
    }
    if (button) {
      button.disabled = true;
      button.innerHTML = '<span class="spinner"></span>正在验证…';
    }
    showAuthError("");
    try {
      const response = await fetch("/api/health", {
        cache: "no-store",
        headers: { Accept: "application/json", "X-Access-Token": code },
      });
      const payload = await response.json();
      if (payload && payload.needs_pairing === false) {
        state.accessToken = code;
        saveAccessToken(code);
        location.reload();
        return;
      }
      showAuthError("配对码不正确，请核对电脑端显示的最新配对码。");
    } catch (_err) {
      showAuthError("无法连接服务，请确认电脑上的龙虎雷达仍在运行。");
    } finally {
      if (button) {
        button.disabled = false;
        button.textContent = "配对并进入";
      }
    }
  }

  function closePhoneModal() {
    state.phoneInfo = null;
    state.phoneToken += 1;
    const root = byId("modal-root");
    if (root) root.innerHTML = "";
    if (!state.drawer && !state.authRequired) document.body.classList.remove("no-scroll");
  }

  async function loadPhoneInfo() {
    const token = ++state.phoneToken;
    state.phoneInfo = { loading: true, data: null, error: null };
    renderPhoneModal();
    try {
      const data = await api("/api/lan-info");
      if (token !== state.phoneToken || !state.phoneInfo) return;
      state.phoneInfo = { loading: false, data, error: null };
      state.phoneUrlIndex = 0;
    } catch (err) {
      if (token !== state.phoneToken || !state.phoneInfo) return;
      state.phoneInfo = { loading: false, data: null, error: err.message || "加载失败" };
    }
    renderPhoneModal();
  }

  function openPhoneModal() {
    state.phoneInfo = { loading: true, data: null, error: null };
    document.body.classList.add("no-scroll");
    renderPhoneModal();
    loadPhoneInfo();
  }

  function selectedPhoneUrl(info) {
    const urls = (info && info.data && info.data.urls) || [];
    if (!urls.length) return null;
    const index = Math.min(Math.max(0, state.phoneUrlIndex), urls.length - 1);
    return urls[index];
  }

  function paintPhoneQr() {
    const box = byId("phone-qr");
    const info = state.phoneInfo;
    const selected = selectedPhoneUrl(info);
    if (!box || !selected) return;
    if (typeof window.qrcode !== "function") {
      box.innerHTML = `<div class="qr-fallback">二维码组件未加载，<br />请手动输入配对码。</div>`;
      return;
    }
    try {
      const qr = window.qrcode(0, "M");
      qr.addData(selected.pair_url);
      qr.make();
      box.innerHTML = qr.createSvgTag({
        cellSize: 6,
        margin: 12,
        scalable: true,
        alt: { text: "龙虎雷达手机访问二维码" },
      });
    } catch (_err) {
      box.innerHTML = `<div class="qr-fallback">二维码生成失败，<br />请手动输入地址与配对码。</div>`;
    }
  }

  function renderPhoneModal() {
    const root = byId("modal-root");
    if (!root) return;
    const info = state.phoneInfo;
    if (!info) {
      root.innerHTML = "";
      return;
    }
    let body = "";
    if (info.loading) {
      body = `<div class="phone-loading"><div class="skeleton skeleton-card" style="height:240px"></div><div class="skeleton skeleton-line" style="margin-top:14px"></div><div class="skeleton skeleton-line" style="width:70%"></div></div>`;
    } else if (info.error) {
      body = `
        <div class="panel empty-state phone-empty">
          <div class="empty-icon">${icon("alert", 24)}</div>
          <h3 class="empty-title">无法读取手机访问信息</h3>
          <p class="empty-text">${esc(info.error)}</p>
          <div class="empty-actions"><button class="btn btn-sm btn-primary" type="button" data-action="retry-phone">${icon("refresh", 13)}重新读取</button></div>
        </div>`;
    } else if (!info.data.lan_mode) {
      body = `
        <div class="phone-local">
          <div class="phone-local-icon">${icon("phone", 25)}</div>
          <h3>当前是“仅本机模式”</h3>
          <p>要把页面开放给 iPhone，请用手机访问模式重新启动：</p>
          <ul>
            <li><b>Windows：</b>关闭窗口后，双击包内的 <b>启动龙虎雷达.bat</b>（手机访问模式）</li>
            <li><b>源码 / macOS / Linux：</b>在项目目录执行 <code>python app.py --lan</code> 或 <code>bash start.sh</code></li>
          </ul>
          <p>启动后，手机与电脑连接同一个 Wi-Fi，再点击顶部“手机访问”扫描二维码。Windows 防火墙弹窗时请选择“允许专用网络访问”。</p>
          <p class="phone-note">如果希望离开家也能在 iPhone 上使用，需要把本软件部署到可公网访问的 HTTPS 服务器；项目已附带 Docker 部署文件。</p>
        </div>`;
    } else {
      const data = info.data;
      const urls = data.urls || [];
      const selected = selectedPhoneUrl(info);
      const urlChips = urls
        .map(
          (item, index) => `
            <button class="phone-url-chip ${urls.length > 1 && index === state.phoneUrlIndex ? "is-active" : ""}" type="button" data-action="select-phone-url" data-index="${index}" ${urls.length > 1 ? "" : "disabled"}>
              ${esc(item.url)}
            </button>`
        )
        .join("");
      body = `
        ${urls.length ? `
          <div class="phone-layout">
            <div class="phone-qr-col">
              <div class="qr-box" id="phone-qr"><div class="qr-loading"><span class="spinner"></span></div></div>
              <div class="qr-caption">用 iPhone 相机扫码</div>
            </div>
            <div class="phone-info-col">
              <div class="phone-code-label">配对码</div>
              <div class="phone-code-row">
                <code class="phone-code" id="phone-code">${esc(data.token || "—")}</code>
                <button class="btn btn-sm btn-ghost" type="button" data-action="copy-token">${icon("copy", 13)}复制</button>
              </div>
              <div class="phone-url-title">手机访问地址</div>
              <div class="phone-url-list">${urlChips}</div>
              ${selected ? `
                <div class="phone-url-row">
                  <code class="phone-url-text">${esc(selected.pair_url)}</code>
                  <button class="btn btn-sm btn-ghost" type="button" data-action="copy-phone-url">${icon("copy", 13)}复制链接</button>
                </div>` : ""}
              <ol class="phone-steps">
                <li>让 iPhone 与这台电脑连接同一个 Wi-Fi。</li>
                <li>用 iPhone 相机扫描二维码，在 Safari 中打开。</li>
                <li>点 Safari 分享按钮 → <b>添加到主屏幕</b>，以后可像 App 一样打开。</li>
              </ol>
            </div>
          </div>
          <div class="phone-foot">
            <div class="phone-warning">${icon("shield", 14)}<span>首次打开需要在手机上输入或扫描配对码；同一 Wi-Fi 下的其他人没有配对码就无法读取数据。如果 Windows 防火墙询问，请允许“专用网络”。</span></div>
            ${data.token_fixed
              ? '<span class="phone-fixed-note">配对码由环境变量固定</span>'
              : `<button class="btn btn-sm btn-ghost" type="button" data-action="rotate-token">${icon("refresh", 13)}更换配对码</button>`}
          </div>
          ${urls.length > 1 ? `<p class="phone-note">检测到多个网络地址，请选择 iPhone 与电脑处于同一网络的那个；不确定时优先尝试第一个 192.168 / 10. / 172.16–31 开头的地址。</p>` : ""}
          <p class="phone-note">离开家使用？把本软件运行在公网 HTTPS 服务器上（见 README 的 Docker 部署），然后用同一套页面访问。</p>
        ` : `
          <div class="phone-local">
            <div class="phone-local-icon">${icon("wifi", 25)}</div>
            <h3>没有检测到局域网 IPv4 地址</h3>
            <p>请检查电脑是否已连接 Wi-Fi 或网线，然后重新读取。</p>
            <div class="empty-actions"><button class="btn btn-sm btn-primary" type="button" data-action="retry-phone">${icon("refresh", 13)}重新检测</button></div>
          </div>`}`;
    }
    root.innerHTML = `
      <div class="modal-overlay" data-action="close-phone" role="presentation"></div>
      <section class="modal-card phone-modal" role="dialog" aria-modal="true" aria-labelledby="phone-title">
        <div class="modal-head">
          <div>
            <div class="drawer-kicker">MOBILE ACCESS</div>
            <h2 class="modal-title" id="phone-title">在 iPhone 上使用</h2>
          </div>
          <button class="icon-btn" type="button" data-action="close-phone" aria-label="关闭手机访问">${icon("close", 16)}</button>
        </div>
        <div class="modal-body">${body}</div>
      </section>`;
    if (info.data && info.data.lan_mode) paintPhoneQr();
  }

  async function rotatePhoneToken() {
    if (!window.confirm("更换后，已经配对的手机需要重新扫码或输入新配对码。继续吗？")) return;
    try {
      const data = await api("/api/lan/rotate-token", { method: "POST", body: {} });
      if (!state.phoneInfo) return;
      state.phoneInfo = { loading: false, data, error: null };
      state.phoneUrlIndex = 0;
      renderPhoneModal();
      toast("配对码已更换，请让手机重新扫码或输入新配对码", "success", 4200);
    } catch (err) {
      toast(err.message || "更换配对码失败", "error");
    }
  }

  async function copyText(text, successMessage = "已复制") {
    const value = String(text || "");
    if (!value) return;
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(value);
        toast(successMessage, "success", 2000);
        return;
      }
    } catch (_err) {
      /* try fallback */
    }
    try {
      const area = document.createElement("textarea");
      area.value = value;
      area.style.position = "fixed";
      area.style.left = "-9999px";
      area.style.top = "0";
      area.setAttribute("readonly", "");
      document.body.appendChild(area);
      area.select();
      const ok = document.execCommand("copy");
      area.remove();
      if (ok) {
        toast(successMessage, "success", 2000);
      } else {
        toast("复制失败，请手动选择文本复制", "error");
      }
    } catch (_err) {
      toast("复制失败，请手动选择文本复制", "error");
    }
  }

  /* ------------------------------------------------------------------------
     路由
     ------------------------------------------------------------------------ */

  function getRoute() {
    const raw = location.hash.replace(/^#\/?/, "");
    let parts = raw.split("/").filter(Boolean);
    parts = parts.map((part) => {
      try {
        return decodeURIComponent(part);
      } catch (_err) {
        return part;
      }
    });
    if (parts[0] === "stock" && parts[1]) {
      return { view: "stocks", drawer: { type: "stock", id: parts[1] } };
    }
    if (parts[0] === "seat" && parts[1]) {
      return { view: "seats", drawer: { type: "seat", id: parts[1] } };
    }
    if (NAV_ITEMS.some((item) => item.id === parts[0])) {
      return { view: parts[0], drawer: null };
    }
    return { view: "stocks", drawer: null };
  }

  async function handleRouteChange() {
    const route = getRoute();
    const viewChanged = state.view !== route.view;
    const sameDrawer =
      state.drawer &&
      route.drawer &&
      state.drawer.type === route.drawer.type &&
      state.drawer.id === route.drawer.id;
    if (!sameDrawer) closeDrawerDom(false);
    if (state.holdingEditor && !state.holdingSaving) closeHoldingEditor();
    if (state.holdingImport && !state.holdingImportSaving) closeHoldingImport();
    if (route.view !== "stocks") stopTradeSignalPolling();
    if (route.view !== "stocks") {
      state.marketStatusStarted = false;
      if (state.marketStatusTimer) clearTimeout(state.marketStatusTimer);
      state.marketStatusTimer = null;
      state.marketStatusToken += 1;
    }
    if (route.view !== "limit-up" && state.limitUpTimer) {
      clearTimeout(state.limitUpTimer);
      state.limitUpTimer = null;
    }
    if (route.view !== "holdings") {
      stopHoldingsPolling();
      stopHoldingAlertPolling();
      state.holdingMaBaseline = null;
      state.holdingMaFingerprint = "";
      clearHoldingAlerts();
    }
    state.view = route.view;
    state.topbarStamp = null;
    if (viewChanged) {
      renderTopbar(true);
      if (route.view === "method") {
        state.viewLoading = false;
        state.viewError = null;
        state.loaded.method = true;
        renderView();
        loadMethodSample(false);
        renderTopbar(true);
      } else {
        await loadCurrentView();
      }
      if (route.view === "stocks") startMarketStatusPolling();
    } else if (route.drawer && !state.loaded[route.view] && !state.viewLoading) {
      await loadCurrentView();
    } else {
      renderTopbar(true);
      if (route.view === "stocks") startMarketStatusPolling();
    }
    if (route.drawer) {
      const already = state.drawer && state.drawer.type === route.drawer.type && state.drawer.id === route.drawer.id;
      if (!already) await openDrawerByRoute(route.drawer);
    }
  }

  function navigateDrawer(type, id) {
    const hash = type === "stock" ? `#/stock/${encodeURIComponent(id)}` : `#/seat/${encodeURIComponent(id)}`;
    if (location.hash === hash) {
      openDrawerByRoute({ type, id });
    } else {
      location.hash = hash;
    }
  }

  function closeDrawerUI() {
    const base = `#/${state.view || "stocks"}`;
    if (location.hash !== base) location.hash = base;
    else closeDrawerDom(true);
  }

  function supportsSystemNotifications() {
    return typeof window.Notification !== "undefined" && window.isSecureContext !== false;
  }

  function renderHoldingAlertsIfVisible() {
    if (state.view === "holdings") renderHoldingAlertsPanel();
    else if (state.view === "limit-up") renderLimitUpView();
  }

  function syncNotificationPermission() {
    if (!supportsSystemNotifications()) {
      if (state.notificationPermission !== "unsupported") {
        state.notificationPermission = "unsupported";
        renderTopbar(true);
        renderHoldingAlertsIfVisible();
      }
      return;
    }
    const permission = window.Notification.permission;
    if (permission !== state.notificationPermission) {
      state.notificationPermission = permission;
      renderTopbar(true);
      renderHoldingAlertsIfVisible();
    }
  }

  async function requestNotificationPermission() {
    if (!supportsSystemNotifications()) {
      toast("当前页面无法使用系统通知，请在本机通过 localhost 或 127.0.0.1 打开。", "error", 6200);
      return;
    }
    const current = window.Notification.permission;
    state.notificationPermission = current;
    if (current === "denied") {
      renderTopbar(true);
      renderHoldingAlertsIfVisible();
      toast("浏览器已拒绝通知。请在地址栏左侧的网站权限中把“通知”改为“允许”，然后刷新页面。", "error", 8000);
      return;
    }
    if (current === "granted") {
      renderTopbar(true);
      renderHoldingAlertsIfVisible();
      return;
    }
    let permission = "default";
    try {
      permission = await window.Notification.requestPermission();
    } catch (_err) {
      permission = window.Notification.permission;
    }
    state.notificationPermission = permission;
    renderTopbar(true);
    renderHoldingAlertsIfVisible();
    if (permission === "granted") {
      toast("后台通知已开启：网页切到后台或最小化后，新异动仍会弹出系统通知。", "success", 5200);
    } else if (permission === "denied") {
      toast("未获得通知权限。页面内右下角提示仍会保留。", "info", 5200);
    } else {
      toast("尚未允许通知，可再次点击“开启后台通知”。", "info", 4200);
    }
  }

  function notificationControlHtml() {
    const permission = state.notificationPermission;
    if (permission === "unsupported") return "";
    const label =
      permission === "granted" ? "后台通知已开" : permission === "denied" ? "通知已禁用" : "开启后台通知";
    const title =
      permission === "granted"
        ? "浏览器系统通知已开启：网页在后台时，新异动会弹出系统通知"
        : permission === "denied"
        ? "浏览器已拒绝通知；点击查看开启方法"
        : "开启浏览器系统通知：网页在后台时也能收到新异动弹窗";
    if (permission === "granted") {
      return `<span class="btn btn-notify is-on" title="${attr(title)}" role="status">${icon("bell", 14)}<span class="notify-label">${label}</span></span>`;
    }
    return `<button class="btn btn-notify ${permission === "denied" ? "is-off" : ""}" type="button" data-action="enable-notifications" title="${attr(title)}" aria-label="${attr(title)}">${icon("bell", 14)}<span class="notify-label">${label}</span></button>`;
  }

  /* ------------------------------------------------------------------------
     顶栏 / 页脚 / 视图框架
     ------------------------------------------------------------------------ */

  function renderMarketStatusModal(status, anomalies, previousStatus) {
    const root = byId("market-alert-root");
    if (!root) return;
    const items = Array.isArray(status.items) ? status.items : [];
    const anomalyHtml = anomalies.map((item) => `<div class="market-alert-row is-${attr(item.tone)}"><span class="market-alert-mark">${item.tone === "down" ? "↓" : "↑"}</span><span><b>${esc(item.name)}</b><small>${esc(item.label)}</small></span><strong class="${trendClass(item.change_pct)}">${fmtPct(item.change_pct)}</strong></div>`).join("");
    const indexHtml = items.map((item) => `<div class="market-alert-index"><span>${esc(item.name)}</span><b class="${trendClass(item.change_pct)}">${fmtPrice(item.price)} <em>${fmtPct(item.change_pct)}</em></b></div>`).join("");
    const shift = previousStatus && previousStatus.key !== status.status.key
      ? `<p class="market-alert-shift">大盘状态变化：${esc(previousStatus.label)} → <b>${esc(status.status.label)}</b></p>`
      : "";
    root.innerHTML = `<div class="market-alert-overlay" data-action="close-market-alert" role="presentation"><section class="market-alert-modal" role="dialog" aria-modal="true" aria-labelledby="market-alert-title" data-market-alert-card><button class="market-alert-close" type="button" data-action="close-market-alert" aria-label="关闭提醒">×</button><div class="market-alert-kicker">MARKET STATUS ALERT · ${esc(fmtTimestamp(status.generated_at))}</div><h2 id="market-alert-title">${esc(status.status.label)}</h2>${shift}<div class="market-alert-list">${anomalyHtml || `<p class="market-alert-shift">大盘状态发生变化，请留意市场风险与波动。</p>`}</div><div class="market-alert-indices">${indexHtml}</div><p class="market-alert-disclaimer">${esc(status.disclaimer || "大盘状态仅作行情观察，不构成投资建议。")}</p><button class="btn btn-primary market-alert-confirm" type="button" data-action="close-market-alert">我知道了</button></section></div>`;
  }

  function closeMarketAlert() {
    const root = byId("market-alert-root");
    if (root && root.querySelector("[data-market-alert-card]")) root.innerHTML = "";
  }

  function dismissMarketAlert() {
    const baseline = state.marketAnomalyBaseline;
    if (baseline && baseline.anomalies) {
      for (const key of baseline.anomalies.keys()) state.marketAnomalyDismissed[key] = true;
    }
    closeMarketAlert();
  }

  function processMarketStatus(status) {
    if (!status || !status.status) return;
    const previous = state.marketAnomalyBaseline;
    const currentAnomalies = new Map((status.anomalies || []).map((item) => [item.key, item]));
    for (const key of Object.keys(state.marketAnomalyDismissed)) {
      if (!currentAnomalies.has(key)) delete state.marketAnomalyDismissed[key];
    }
    if (!previous) {
      state.marketAnomalyBaseline = { status: status.status, anomalies: currentAnomalies };
      return;
    }
    const newAnomalies = Array.from(currentAnomalies.entries())
      .filter(([key, item]) => (!previous.anomalies.has(key) || previous.anomalies.get(key).label !== item.label) && !state.marketAnomalyDismissed[key])
      .map(([, item]) => item);
    const statusChanged = previous.status.key !== status.status.key;
    if (newAnomalies.length || statusChanged) renderMarketStatusModal(status, newAnomalies, statusChanged ? previous.status : null);
    state.marketAnomalyBaseline = { status: status.status, anomalies: currentAnomalies };
  }

  function stopMarketStatusPolling() {
    if (state.marketStatusTimer) clearTimeout(state.marketStatusTimer);
    state.marketStatusTimer = null;
    state.marketStatusStarted = false;
    state.marketStatusToken += 1;
  }

  async function fetchMarketStatus(token) {
    try {
      const status = await api("/api/market-status");
      if (token !== state.marketStatusToken) return;
      state.marketStatus = status;
      processMarketStatus(status);
      state.topbarStamp = null;
      renderTopbar(true);
    } catch (_err) {
      if (token === state.marketStatusToken && !state.marketStatus) {
        state.marketStatus = { status: { key: "unknown", label: "指数数据暂不可用" }, items: [], anomalies: [], disclaimer: "行情接口暂不可用，页面稍后自动重试。" };
        renderTopbar(true);
      }
    }
    if (token === state.marketStatusToken) {
      state.marketStatusTimer = setTimeout(() => fetchMarketStatus(token), 15000);
    }
  }

  function startMarketStatusPolling() {
    if (state.marketStatusStarted) return;
    state.marketStatusStarted = true;
    const token = ++state.marketStatusToken;
    fetchMarketStatus(token);
  }

  function renderTopbar(force = false) {
    const meta = state.meta;
    const sync = state.sync || {};
    const running = !!sync.running;
    const stamp = JSON.stringify([
      state.view,
      state.windowDays,
      running,
      sync.step || "",
      sync.error || "",
      meta && meta.latest_data_date,
      meta && meta.last_success_at,
      state.isLocalClient,
      state.lanInfoAvailable,
      state.notificationPermission,
      state.marketStatus && state.marketStatus.generated_at,
      state.marketStatus && state.marketStatus.status && state.marketStatus.status.key,
    ]);
    if (!force && stamp === state.topbarStamp) return;
    state.topbarStamp = stamp;
    const nav = NAV_ITEMS.map(
      (item) =>
        `<a class="nav-link ${state.view === item.id ? "is-active" : ""}" href="#/${item.id}" ${
          state.view === item.id ? 'aria-current="page"' : ""
        }>${item.label}</a>`
    ).join("");
    const windowOptions = WINDOW_OPTIONS.map(
      (days) =>
        `<option value="${days}" ${state.windowDays === days ? "selected" : ""}>${windowLabel(days)}</option>`
    ).join("");
    const chipValue = running
      ? "进行中"
      : meta && meta.latest_data_date
      ? shortDate(meta.latest_data_date)
      : "—";
    const chipTitle = running
      ? `同步中：${sync.step || "处理中"}`
      : meta && meta.last_success_at
      ? `最近成功同步：${fmtFullTimestamp(meta.last_success_at)}`
      : "尚未同步";
    const phoneButton = state.lanInfoAvailable
      ? `<button class="btn btn-top-phone" type="button" data-action="open-phone" aria-label="手机访问" title="手机访问">
          ${icon("phone", 14)}<span>手机访问</span>
        </button>`
      : "";
    const notificationButton = notificationControlHtml();
    const market = state.marketStatus;
    const marketStatus = market && market.status ? market.status : { key: "loading", label: "读取大盘…" };
    const marketItems = Array.isArray(market && market.items) ? market.items : [];
    const marketChip = marketItems.map((item) => `<span class="market-index-chip ${trendClass(item.change_pct)}"><b>${esc(item.name)}</b><strong>${fmtPct(item.change_pct)}</strong></span>`).join("");
    byId("topbar").innerHTML = `
      <div class="topbar-inner">
        <a class="brand" href="#/stocks" aria-label="龙虎雷达首页">
          <span class="brand-mark">龙</span>
          <span class="brand-copy">
            <span class="brand-name">龙虎雷达</span>
            <span class="brand-sub">DRAGON · TIGER RADAR</span>
          </span>
        </a>
        <nav class="main-nav" aria-label="主导航">${nav}</nav>
        <div class="top-actions">
          <span class="data-chip ${running ? "is-syncing" : ""}" title="${attr(chipTitle)}">
            <i class="dot"></i>
            <span class="data-chip-label">${running ? "同步中" : "数据日"}</span>
            <strong class="data-chip-value">${esc(chipValue)}</strong>
          </span>
          <div class="market-status-chip is-${attr(marketStatus.key)}" title="${attr(market ? market.disclaimer : "正在获取指数行情")}">
            <span class="market-status-dot"></span><b>大盘</b><strong>${esc(marketStatus.label)}</strong>${marketChip}
            ${market && market.partial ? '<span class="market-status-partial">部分指数</span>' : ""}
          </div>
          ${phoneButton}
          ${notificationButton}
          <label class="window-control" title="切换回看窗口">
            <span>回看</span>
            <select data-window-select aria-label="回看窗口">${windowOptions}</select>
          </label>
          <button class="btn btn-sync" type="button" data-action="sync" ${running ? "disabled" : ""} aria-label="立即更新龙虎榜数据">
            ${running ? '<span class="spinner" aria-hidden="true"></span>' : icon("refresh", 14)}
            <span>${running ? "同步中" : "更新"}</span>
          </button>
        </div>
      </div>`;
  }

  function renderFooter() {
    const footer = byId("footer");
    if (!footer) return;
    footer.innerHTML = `
      <div class="footer-inner">
        <div>
          <b>龙虎游资成本雷达</b> · 本地运行，数据保存在本机 SQLite · 数据来源：东方财富公开龙虎榜、腾讯证券日K行情
        </div>
        <div class="footer-right">
          估算成本 ≠ 真实持仓成本 · 仅用于公开数据研究，不构成投资建议
        </div>
      </div>`;
  }

  function renderLoadingView(view) {
    if (view === "method") {
      return `<div class="view loading-view"><div class="skeleton skeleton-card" style="height:190px"></div><div class="skeleton skeleton-card" style="height:230px;margin-top:16px"></div></div>`;
    }
    return `
      <div class="view loading-view">
        <div class="skeleton skeleton-card" style="height:278px"></div>
        <div class="stat-grid" aria-hidden="true">
          ${Array.from({ length: 4 })
            .map(() => `<div class="skeleton skeleton-card" style="height:106px"></div>`)
            .join("")}
        </div>
        <div class="panel" style="margin-top:18px;padding:24px">
          <div class="skeleton skeleton-line skeleton-title"></div>
          ${Array.from({ length: 5 })
            .map(() => `<div class="skeleton skeleton-line skeleton-row" style="margin-left:0;margin-right:0"></div>`)
            .join("")}
        </div>
      </div>`;
  }

  function renderErrorView(message) {
    return `
      <div class="view">
        <div class="panel empty-state">
          <div class="empty-icon">${icon("alert", 25)}</div>
          <h2 class="empty-title">页面加载失败</h2>
          <p class="empty-text">${esc(message || "请稍后重试。")}</p>
          <div class="empty-actions">
            <button class="btn btn-primary" type="button" data-action="retry-view">${icon("refresh", 14)}重新加载</button>
          </div>
        </div>
      </div>`;
  }

  function renderNoDataView() {
    const running = !!state.sync.running;
    const meta = state.meta || {};
    return `
      <div class="view">
        <div class="page-head">
          <div class="page-head-main">
            <div class="page-kicker">DRAGON · TIGER RADAR</div>
            <h1 class="page-title">龙虎游资成本雷达</h1>
            <p class="page-desc">自 ${esc(dotDate(meta.tracking_start || "2026-12-16"))} 起逐日记录龙虎榜，估算知名游资席位在热门股上的成本区间。第一次打开需要先拉取近一个月的龙虎榜底稿，通常只需半分钟。</p>
          </div>
        </div>
        <div class="panel empty-state">
          <div class="empty-icon">${running ? '<span class="spinner"></span>' : icon("database", 25)}</div>
          <h2 class="empty-title">${running ? "正在拉取并整理龙虎榜数据" : "还没有可用数据"}</h2>
          <p class="empty-text">${running ? esc(state.sync.step || "请稍候…") : "点击下方按钮立即拉取。若当前是非交易日或盘后数据尚未发布，页面会保留已有记录并在后续时段重试。"}</p>
          <div class="empty-actions">
            <button class="btn btn-primary" type="button" data-action="sync" ${running ? "disabled" : ""}>${running ? '<span class="spinner"></span>同步中' : `${icon("refresh", 14)}立即拉取数据`}</button>
          </div>
        </div>
      </div>`;
  }

  /* ------------------------------------------------------------------------
     视图数据加载
     ------------------------------------------------------------------------ */

  async function loadMeta() {
    try {
      state.meta = await api("/api/meta");
    } catch (_err) {
      /* 保留旧 meta，不中断主视图 */
    }
  }

  async function loadStatus() {
    try {
      const payload = await api("/api/status");
      if (payload && payload.sync) state.sync = payload.sync;
    } catch (_err) {
      /* ignore */
    }
  }

  function startLimitUpPolling() {
    if (state.limitUpTimer) clearTimeout(state.limitUpTimer);
    if (state.view !== "limit-up") return;
    state.limitUpTimer = setTimeout(async () => {
      state.limitUpTimer = null;
      if (state.view !== "limit-up") return;
      try {
        const dateQuery = state.limitUpDate ? `?date=${encodeURIComponent(state.limitUpDate)}` : "";
        state.limitUp = await api(`/api/limit-up${dateQuery}`);
        renderLimitUpView();
      } catch (_err) {
        /* keep the last board visible and try again */
      }
      startLimitUpPolling();
    }, 15000);
  }

  async function loadCurrentView() {
    const token = ++state.loadToken;
    const view = state.view;
    stopHoldingsPolling();
    stopHoldingAlertPolling();
    if (state.limitUpTimer) clearTimeout(state.limitUpTimer);
    state.limitUpTimer = null;
    resetHoldingsIntelligence();
    state.viewLoading = true;
    state.viewError = null;
    renderView();
    try {
      let payload = null;
      if (view === "stocks") {
        payload = await api(`/api/overview?window=${state.windowDays}`);
      } else if (view === "holdings") {
        payload = await api("/api/holdings");
      } else if (view === "limit-up") {
        const dateQuery = state.limitUpDate ? `?date=${encodeURIComponent(state.limitUpDate)}` : "";
        payload = await api(`/api/limit-up${dateQuery}`);
      } else if (view === "seats") {
        payload = await api(`/api/seats?window=${state.windowDays}`);
      } else if (view === "records") {
        payload = await api("/api/records");
      }
      if (token !== state.loadToken) return;
      if (view === "stocks") state.overview = payload;
      if (view === "holdings") state.holdings = payload;
      if (view === "limit-up") state.limitUp = payload;
      if (view === "seats") state.seats = payload;
      if (view === "records") state.records = payload;
      state.loaded[view] = true;
    } catch (err) {
      if (token !== state.loadToken) return;
      state.viewError = err.message || "加载失败";
      state.loaded[view] = false;
    }
    if (token !== state.loadToken) return;
    state.viewLoading = false;
    renderView();
    renderTopbar(true);
    if (view === "holdings" && token === state.loadToken && state.view === "holdings") {
      startHoldingsPolling();
      startHoldingAlertPolling();
      startHoldingsIntelligence();
    } else if (view === "limit-up" && token === state.loadToken && state.view === "limit-up") {
      startLimitUpPolling();
    }
  }

  function renderView() {
    const main = byId("main");
    if (!main) return;
    if (state.viewLoading) {
      main.innerHTML = renderLoadingView(state.view);
      return;
    }
    if (state.viewError) {
      main.innerHTML = renderErrorView(state.viewError);
      return;
    }
    if (state.view === "stocks") {
      renderDashboard();
    } else if (state.view === "holdings") {
      renderHoldingsView();
    } else if (state.view === "limit-up") {
      renderLimitUpView();
    } else if (state.view === "seats") {
      renderSeatsView();
    } else if (state.view === "records") {
      renderRecordsView();
    } else if (state.view === "method") {
      renderMethodView();
    }
  }

  /* ------------------------------------------------------------------------
     热门股首页
     ------------------------------------------------------------------------ */

  function statCard(iconName, tone, label, valueHtml, sub, valueClass = "") {
    return `
      <div class="stat-card">
        <div class="stat-icon ${tone}">${icon(iconName, 18)}</div>
        <div class="stat-body">
          <div class="stat-label">${esc(label)}</div>
          <div class="stat-value ${valueClass}">${valueHtml}</div>
          <div class="stat-sub">${esc(sub)}</div>
        </div>
      </div>`;
  }

  function stopIntradayMarketPolling() {
    if (state.anomalyTimer) clearTimeout(state.anomalyTimer);
    state.anomalyTimer = null;
    state.anomalyToken += 1;
    state.anomalyStarted = false;
  }

  function renderIntradayMarketPanelHtml() {
    return `
      <section class="panel suggestion-panel anomaly-panel" id="intraday-market-panel">
        <div class="panel-head suggestion-head">
          <div>
            <div class="panel-kicker">INTRADAY MOVERS</div>
            <h2 class="panel-title">单日盘中异动</h2>
            <p class="panel-sub" id="intraday-market-sub">当前窗口热门股 · 价格类盘口异动 · 正在读取盘口…</p>
          </div>
          <span class="section-count" id="intraday-market-count">…</span>
        </div>
        <div id="intraday-market-body"><div class="mini-empty">正在读取今日盘口异动…</div></div>
        <div class="suggestion-foot" id="intraday-market-foot">数据来源：东方财富盘口异动；仅作盘面描述，不构成投资建议。</div>
      </section>`;
  }

  function renderIntradayMarketPanel(data) {
    const body = byId("intraday-market-body");
    if (!body) return;
    const sub = byId("intraday-market-sub");
    const count = byId("intraday-market-count");
    const foot = byId("intraday-market-foot");
    const items = Array.isArray(data.items) ? data.items : [];
    const toneClasses = { up: "chip-red", down: "chip-green", warn: "chip-gold" };
    const previousList = body.querySelector(".anomaly-list");
    const previousScrollTop = previousList ? previousList.scrollTop : 0;
    const rows = items
      .map((item, index) => {
        const tags = Array.isArray(item.tags) ? item.tags : [];
        const visibleTags = tags.slice(0, 3);
        const extraCount = Math.max(0, tags.length - visibleTags.length);
        const tagHtml =
          visibleTags
            .map(
              (tag) =>
                `<span class="chip ${toneClasses[tag.tone] || "chip-neutral"}" title="${attr(`${tag.label || "异动"} · ${tag.time || "—"} · ${num(tag.count)}次`)}">${esc(tag.label || "异动")}</span>`
            )
            .join("") +
          (extraCount ? `<span class="chip chip-neutral">+${extraCount}</span>` : "");
        return `
          <button class="anomaly-row" type="button" data-action="open-stock" data-code="${attr(item.code)}" aria-label="查看 ${attr(item.name || item.code)} 的盘中异动">
            <span class="suggestion-rank">${String(index + 1).padStart(2, "0")}</span>
            <span class="suggestion-main">
              <span class="suggestion-name">${esc(item.name || item.code)} <small>${esc(item.code)}</small></span>
              <span class="suggestion-meta">最新 ${esc(item.latest_time || "—")} · 今日 ${num(item.event_count)} 次异动</span>
            </span>
            <span class="anomaly-tags">${tagHtml}</span>
          </button>`;
      })
      .join("");
    const unavailable = !items.length && data.partial;
    body.innerHTML = items.length
      ? `<div class="suggestion-list anomaly-list">${rows}</div>`
      : `<div class="mini-empty">${unavailable ? "盘口异动数据源暂时不可用，稍后自动重试。" : "今日暂未发现满足口径的盘中价格异动。"}</div>`;
    const currentList = body.querySelector(".anomaly-list");
    if (currentList && previousScrollTop) currentList.scrollTop = previousScrollTop;
    if (sub) {
      const when = fmtTimestamp(data.generated_at);
      sub.textContent = `当前窗口热门股 ${num(data.universe)} 只 · 价格类盘口异动 · 按最新异动时间排序 · 盘口数据截至 ${when}`;
    }
    if (count) count.textContent = `共 ${num(data.total)} 只`;
    if (foot) {
      const partial = data.partial ? "部分异动类型暂不可用。" : "";
      foot.textContent = `${data.disclaimer || "盘口异动仅作盘面描述，不构成投资建议。"} ${partial}数据来源：${data.source || "东方财富盘口异动"}。`;
    }
  }

  function renderIntradayMarketError() {
    const body = byId("intraday-market-body");
    if (body) {
      body.innerHTML = `<div class="mini-empty">盘中异动数据暂时不可用，稍后自动重试。</div>`;
    }
    const sub = byId("intraday-market-sub");
    if (sub) sub.textContent = "当前窗口热门股 · 盘中异动数据暂时不可用";
    const count = byId("intraday-market-count");
    if (count) count.textContent = "—";
  }

  async function fetchIntradayMarket(token) {
    const requestedWindow = state.windowDays;
    try {
      const data = await api(`/api/intraday-anomalies?window=${requestedWindow}`);
      if (token !== state.anomalyToken) return;
      if (requestedWindow === state.windowDays) {
        state.anomalyData = data;
        state.anomalyWindowDays = requestedWindow;
        renderIntradayMarketPanel(data);
        processIntradayAlerts(data);
      }
    } catch (_err) {
      if (token !== state.anomalyToken) return;
      if (requestedWindow === state.windowDays) renderIntradayMarketError();
    }
    if (token !== state.anomalyToken) return;
    state.anomalyTimer = setTimeout(() => fetchIntradayMarket(token), 30000);
  }

  function startIntradayMarketPolling() {
    stopIntradayMarketPolling();
    state.anomalyStarted = true;
    const token = state.anomalyToken;
    fetchIntradayMarket(token);
  }

  function clearIntradayAlerts() {
    const dock = byId("intraday-alert-root");
    if (dock) dock.innerHTML = "";
  }

  function dismissIntradayAlertCard(code) {
    const dock = byId("intraday-alert-root");
    if (!dock || !code) return;
    Array.from(dock.querySelectorAll(".intraday-alert")).forEach((node) => {
      if (node.dataset.alertCode === code) node.remove();
    });
  }

  function showSystemNotification(alert, options = {}) {
    if (!supportsSystemNotifications() || window.Notification.permission !== "granted") return;
    const inBackground =
      document.visibilityState === "hidden" ||
      (typeof document.hasFocus === "function" && !document.hasFocus());
    if (!inBackground) return;
    const extra = alert.extra > 0 ? ` 等 ${alert.extra + 1} 类` : "";
    const count = alert.newCount > 1 ? ` · 新增 ${alert.newCount} 次` : "";
    const title = options.title || `盘中异动 · ${alert.name || alert.code}`;
    const tag = options.tag || `lhb-anomaly-${alert.code}`;
    const kicker = options.kicker ? `${options.kicker} · ` : "";
    const dockId = options.dockId || "intraday-alert-root";
    try {
      const notification = new window.Notification(title, {
        body: `${alert.code} · ${kicker}${alert.label || "价格异动"}${extra}${count} · 最新 ${alert.time || "—"} · 点击查看股票详情`,
        icon: "/icons/icon-192.png",
        tag,
        renotify: true,
      });
      notification.onclick = () => {
        try {
          window.focus();
        } catch (_err) {
          /* ignore */
        }
        notification.close();
        if (alert.code) {
          const dock = byId(dockId);
          if (dock) {
            Array.from(dock.querySelectorAll("[data-alert-code]")).forEach((node) => {
              if (node.dataset.alertCode === alert.code) node.remove();
            });
          }
          navigateDrawer("stock", alert.code);
        }
      };
    } catch (_err) {
      /* 页面内提示仍会保留；操作系统拒绝系统通知时不影响主流程。 */
    }
  }

  function showIntradayAlert(alert) {
    const dock = byId("intraday-alert-root");
    if (!dock || !alert || !alert.code) return;
    Array.from(dock.querySelectorAll(".intraday-alert")).forEach((node) => {
      if (node.dataset.alertCode === alert.code) node.remove();
    });
    const tone = ["up", "down", "warn"].includes(alert.tone) ? alert.tone : "warn";
    const extraText = alert.extra > 0 ? ` 等 ${alert.extra + 1} 类` : "";
    const countText = alert.newCount > 1 ? ` · 新增 ${alert.newCount} 次` : "";
    const card = document.createElement("div");
    card.className = `intraday-alert is-${tone}`;
    card.dataset.alertCode = alert.code;
    card.innerHTML = `
      <button class="intraday-alert-close" type="button" data-action="dismiss-intraday-alert" aria-label="关闭盘中异动提示">${icon("close", 12)}</button>
      <button class="intraday-alert-main" type="button" data-action="open-anomaly" data-code="${attr(alert.code)}" aria-label="查看 ${attr(alert.name || alert.code)} 的股票详情">
        <span class="intraday-alert-kicker"><i></i>盘中异动 · ${esc(alert.time || "—")}</span>
        <span class="intraday-alert-title">${esc(alert.name || alert.code)} <small>${esc(alert.code)}</small></span>
        <span class="intraday-alert-event">${esc(alert.label || "价格异动")}${esc(extraText)}${esc(countText)}</span>
        <span class="intraday-alert-hint">点击进入股票详情页 ${icon("chevron", 12)}</span>
      </button>`;
    dock.appendChild(card);
    while (dock.children.length > 3) dock.removeChild(dock.firstChild);
    showSystemNotification(alert);
  }

  function processIntradayAlerts(data) {
    if (!data || data.partial) return;
    const current = new Map();
    for (const item of data.items || []) {
      const code = String(item.code || "");
      if (!code) continue;
      for (const tag of item.tags || []) {
        current.set(`${code}|${tag.label || ""}`, {
          count: num(tag.count),
          code,
          name: item.name || code,
          label: tag.label || "价格异动",
          tone: tag.tone || "warn",
          time: tag.time || "",
        });
      }
    }
    const total = Array.from(current.values()).reduce((sum, entry) => sum + entry.count, 0);
    const sessionDate = String(data.generated_at || "").slice(0, 10);
    const fingerprint = [
      state.windowDays,
      data.scope_as_of || "",
      data.window_start || "",
      data.window_end || "",
      sessionDate,
    ].join("|");
    if (!state.anomalyBaseline || state.anomalyBaselineFingerprint !== fingerprint) {
      state.anomalyBaseline = current;
      state.anomalyBaselineFingerprint = fingerprint;
      state.anomalyBaselineTotal = total;
      clearIntradayAlerts();
      return;
    }
    if (state.anomalyBaselineTotal >= 50 && total < state.anomalyBaselineTotal * 0.5) {
      state.anomalyBaseline = current;
      state.anomalyBaselineTotal = total;
      clearIntradayAlerts();
      return;
    }
    const previous = state.anomalyBaseline;
    const groups = new Map();
    for (const [key, entry] of current) {
      const before = previous.get(key);
      const delta = entry.count - (before ? before.count : 0);
      if (delta <= 0) continue;
      const group = groups.get(entry.code) || {
        code: entry.code,
        name: entry.name,
        tags: [],
      };
      group.tags.push({ ...entry, delta });
      groups.set(entry.code, group);
    }
    const alerts = [];
    for (const group of groups.values()) {
      const tags = group.tags.sort((a, b) => String(b.time).localeCompare(String(a.time)));
      const latest = tags[0];
      alerts.push({
        code: group.code,
        name: group.name,
        label: latest.label,
        tone: latest.tone,
        time: latest.time,
        delta: latest.delta,
        extra: tags.length - 1,
        newCount: tags.reduce((sum, tag) => sum + tag.delta, 0),
      });
    }
    alerts.sort((a, b) => String(b.time).localeCompare(String(a.time)));
    const picked = alerts.slice(0, 3).reverse();
    for (const alert of picked) showIntradayAlert(alert);
    state.anomalyBaseline = current;
    state.anomalyBaselineTotal = total;
  }

  function stopTradeSignalPolling() {
    if (state.signalTimer) clearTimeout(state.signalTimer);
    state.signalTimer = null;
    state.signalToken += 1;
    state.signalStarted = false;
  }

  function renderTradeSignalPanelHtml() {
    return `
      <section class="panel trade-signal-panel" id="trade-signal-panel">
        <div class="panel-head">
          <div>
            <div class="panel-kicker">INTRADAY BUY / SELL SIGNALS</div>
            <h2 class="panel-title">盘中买卖提示</h2>
            <p class="panel-sub" id="trade-signal-sub">当前窗口热门股 · 实时价格与主力资金流 · 正在计算…</p>
          </div>
          <span class="section-count" id="trade-signal-count">…</span>
        </div>
        <div id="trade-signal-body"><div class="mini-empty">正在计算盘中买卖提示…</div></div>
        <div class="suggestion-foot" id="trade-signal-foot">信号仅作盘面形态提示，不构成投资建议。</div>
      </section>`;
  }

  function renderTradeSignalWindow(side, section, options = {}) {
    const isBuy = side === "buy";
    const previous = !!options.previous;
    const date = options.date || "";
    const items = Array.isArray(section.items) ? section.items : [];
    const rows = items
      .map((item, index) => {
        const mainNet = num(item.main_net);
        const chips = [];
        if (isBuy) {
          chips.push(
            item.is_limit_up
              ? `<span class="chip chip-red">封涨停</span>`
              : `<span class="chip chip-red">涨幅 ${fmtPct(item.change_pct)}</span>`
          );
          chips.push(`<span class="chip chip-gold">距日高 ${num(item.pullback_pct).toFixed(2)}%</span>`);
          chips.push(`<span class="chip chip-red">主力净流入 ${fmtMoney(mainNet)}</span>`);
        } else {
          chips.push(`<span class="chip chip-red">最高 ${num(item.high_gain_pct).toFixed(2)}%</span>`);
          chips.push(`<span class="chip chip-green">回落 ${num(item.pullback_pct).toFixed(2)}%</span>`);
          chips.push(`<span class="chip chip-green">主力净流出 ${fmtMoney(Math.abs(mainNet))}</span>`);
        }
        const priceLabel = previous ? "收盘" : "现价";
        const hasToday =
          previous &&
          item.today_change_pct !== null &&
          item.today_change_pct !== undefined &&
          item.today_price !== null &&
          item.today_price !== undefined;
        const todayHtml = previous
          ? hasToday
            ? `<span class="trade-signal-today" title="今日实时对比">今日 <b>${fmtPrice(item.today_price)}</b> <em class="${trendClass(item.today_change_pct)}">${fmtPct(item.today_change_pct)}</em></span>`
            : `<span class="trade-signal-today is-missing">今日 —</span>`
          : "";
        return `
          <button class="trade-signal-row" type="button" data-action="open-stock" data-code="${attr(item.code)}" aria-label="查看 ${attr(item.name || item.code)} 的股票详情">
            <span class="trade-signal-rank">${String(index + 1).padStart(2, "0")}</span>
            <span class="trade-signal-main">
              <span class="trade-signal-name">${esc(item.name || item.code)} <small>${esc(item.code)}</small></span>
              <span class="trade-signal-meta">${priceLabel} <b>${fmtPrice(item.price)}</b> <em class="${trendClass(item.change_pct)}">${fmtPct(item.change_pct)}</em>${todayHtml}</span>
            </span>
            <span class="trade-signal-tags">${chips.join("")}</span>
          </button>`;
      })
      .join("");
    const mark = isBuy ? "提示买入" : "提示卖出";
    const dateTag = previous && date ? `<span class="trade-signal-date-tag">前一日 ${esc(date)}</span>` : "";
    const kicker = previous
      ? isBuy
        ? "PREVIOUS · CONSENSUS"
        : "PREVIOUS · DIVERGENCE"
      : isBuy
      ? "CONSENSUS · STRONG RISE"
      : "DIVERGENCE · SELL RISK";
    const subtitle = previous
      ? isBuy
        ? "前一交易日收盘口径 · 一致 · 强势冲高 · 主力净流入"
        : "前一交易日收盘口径 · 分歧严重 · 冲高回落 · 主力出货"
      : isBuy
      ? "一致 · 强势冲高 · 主力净流入"
      : "分歧严重 · 冲高回落 · 主力出货";
    const emptyText = isBuy
      ? `${previous ? "前一交易日" : "当前"}没有同时满足“强势冲高 + 主力净流入”的热门股。`
      : `${previous ? "前一交易日" : "当前"}没有同时满足“冲高回落 + 主力净流出”的热门股。`;
    const criteria = previous
      ? isBuy
        ? "口径（前一日日K近似）：涨幅≥4% · 距日高≤1.2% · 收盘≥均价近似值 · 主力净流入"
        : "口径（前一日日K近似）：最高涨幅≥4% · 自高回落≥2.5% · 回吐≥45% · 收盘<均价近似值 · 主力净流出≥0.5%成交额"
      : isBuy
      ? "口径：涨幅≥4% · 距日高≤1.2% · 不破分时均价 · 主力净流入"
      : "口径：最高涨幅≥4% · 自高回落≥2.5% · 回吐≥45% · 跌破均价 · 主力净流出≥0.5%成交额";
    return `
      <section class="trade-signal-window is-${side} ${previous ? "is-previous" : ""}">
        <div class="trade-signal-window-head">
          <div>
            <div class="trade-signal-kicker">${kicker}</div>
            <h3 class="trade-signal-title">${mark}${dateTag}</h3>
            <div class="trade-signal-window-sub">${subtitle}</div>
          </div>
          <span class="trade-signal-count">${items.length} 只</span>
        </div>
        ${rows ? `<div class="trade-signal-list">${rows}</div>` : `<div class="trade-signal-empty">${emptyText}</div>`}
        <div class="trade-signal-criteria" title="${attr(section.criteria || criteria)}">${criteria}</div>
      </section>`;
  }

  function renderTradeSignalPrevious(previous, todayBuyCount, todaySellCount) {
    if (!previous) return "";
    if (previous.error) {
      return `<div class="trade-signal-compare-error mini-empty">${esc(previous.error)}</div>`;
    }
    const buy = previous.buy || {};
    const sell = previous.sell || {};
    const date = previous.date || "";
    if (!date) {
      return `<div class="trade-signal-compare-error mini-empty">暂无上一交易日日K数据，无法生成前一日对比。</div>`;
    }
    const prevBuyCount = num(buy.count);
    const prevSellCount = num(sell.count);
    const partialNote = previous.partial ? " 部分候选的资金流数据缺失，前一日结果可能不完整。" : "";
    return `
      <div class="trade-signal-compare">
        <div>
          <div class="trade-signal-compare-kicker">PREVIOUS TRADING DAY · COMPARISON</div>
          <div class="trade-signal-compare-title">前一交易日对比 <span>${esc(date)}</span></div>
        </div>
        <div class="trade-signal-compare-stats">
          <span class="trade-signal-compare-chip is-buy">买入 今日 ${todayBuyCount} / 前日 ${prevBuyCount}</span>
          <span class="trade-signal-compare-chip is-sell">卖出 今日 ${todaySellCount} / 前日 ${prevSellCount}</span>
        </div>
      </div>
      <div class="trade-signal-compare-note">${esc(previous.note || "")}${esc(partialNote)}</div>
      <div class="trade-signal-grid is-previous">
        ${renderTradeSignalWindow("buy", buy, { previous: true, date })}
        ${renderTradeSignalWindow("sell", sell, { previous: true, date })}
      </div>`;
  }

  function renderTradeSignalPanel(data) {
    const body = byId("trade-signal-body");
    if (!body) return;
    const buy = data.buy || {};
    const sell = data.sell || {};
    const flowAttempts = num(data.flow_attempt_count);
    const flowFailures = num(data.flow_failure_count);
    const flowUnavailable = flowAttempts > 0 && flowFailures >= flowAttempts;
    const todayHtml = flowUnavailable
      ? `<div class="mini-empty">主力资金流数据暂时不可用，买卖提示暂不计算，稍后自动重试。</div>`
      : `<div class="trade-signal-grid">${renderTradeSignalWindow("buy", buy)}${renderTradeSignalWindow("sell", sell)}</div>`;
    const previousHtml = renderTradeSignalPrevious(data.previous, num(buy.count), num(sell.count));
    body.innerHTML = `${todayHtml}${previousHtml}`;
    const sub = byId("trade-signal-sub");
    if (sub) {
      sub.textContent = `当前窗口热门股 ${num(data.universe)} 只 · 实时价格与主力资金流 · 数据截至 ${fmtTimestamp(data.generated_at)}`;
    }
    const count = byId("trade-signal-count");
    if (count) count.textContent = flowUnavailable ? "—" : `买入 ${num(buy.count)} · 卖出 ${num(sell.count)}`;
    const foot = byId("trade-signal-foot");
    if (foot) {
      const partial = data.partial ? " 部分候选的资金流数据暂时不可用，结果可能不完整。" : "";
      const previousSource = data.previous
        ? `；前一日对比：${data.previous.source || "本机日K + 新浪历史资金流向"}`
        : "";
      foot.textContent = `${data.disclaimer || "信号仅作盘面形态提示，不构成投资建议。"} ${partial}数据来源：${data.source || "腾讯证券 + 新浪财经"}${previousSource}；约每分钟刷新。`;
    }
  }

  function renderTradeSignalError() {
    const body = byId("trade-signal-body");
    if (body) {
      body.innerHTML = `<div class="mini-empty">盘中买卖提示暂时不可用，稍后自动重试。</div>`;
    }
    const sub = byId("trade-signal-sub");
    if (sub) sub.textContent = "当前窗口热门股 · 盘中买卖提示暂时不可用";
    const count = byId("trade-signal-count");
    if (count) count.textContent = "—";
  }

  async function fetchTradeSignals(token) {
    const requestedWindow = state.windowDays;
    try {
      const data = await api(`/api/trade-signals?window=${requestedWindow}`);
      if (token !== state.signalToken) return;
      if (requestedWindow === state.windowDays) {
        state.signalData = data;
        state.signalWindowDays = requestedWindow;
        renderTradeSignalPanel(data);
      }
    } catch (_err) {
      if (token !== state.signalToken) return;
      if (requestedWindow === state.windowDays) renderTradeSignalError();
    }
    if (token !== state.signalToken) return;
    state.signalTimer = setTimeout(() => fetchTradeSignals(token), 60000);
  }

  function startTradeSignalPolling() {
    stopTradeSignalPolling();
    if (state.view !== "stocks") return;
    state.signalStarted = true;
    const token = state.signalToken;
    fetchTradeSignals(token);
  }

  function renderDashboard() {
    const main = byId("main");
    const ov = state.overview;
    const meta = state.meta || {};
    if (!ov || ov.empty) {
      main.innerHTML = renderNoDataView();
      return;
    }
    const summary = ov.summary || {};
    const baseMeta = ov.base_meta || {};
    const trackingStart = meta.tracking_start || baseMeta.tracking_start || "";
    const snapshotDays = num(baseMeta.snapshot_days);
    const progress = Math.min(100, Math.max(4, (snapshotDays / 20) * 100));
    const wLabel = windowLabel(state.windowDays);
    const heroLedger = `
      <div class="hero-ledger">
        <div class="ledger-head">
          <span class="ledger-kicker">TRACKING LEDGER</span>
          <span class="ledger-live"><i></i>持续记录中</span>
        </div>
        <div class="ledger-main">
          <div class="ledger-label">已记录交易日</div>
          <div class="ledger-days"><strong>${snapshotDays}</strong><span>个交易日</span></div>
        </div>
        <div class="ledger-progress"><i style="width:${progress}%"></i></div>
        <div class="ledger-foot">起点 ${esc(dotDate(trackingStart))} · 数据日 ${esc(dotDate(ov.as_of))}</div>
        <div class="ledger-rows">
          <div class="ledger-row"><span>股票池</span><b>${num(summary.hot_stocks)} 只热门</b></div>
          <div class="ledger-row"><span>活跃席位</span><b>${num(summary.active_seats)} 个</b></div>
          <div class="ledger-row"><span>成本组合</span><b>${num(summary.famous_positions)} 个</b></div>
        </div>
      </div>`;
    const stats = `
      <div class="stat-grid">
        ${statCard("flame", "", "热点股池", `${num(summary.hot_stocks)}`, `${wLabel} · 全部上榜 ${num(summary.lhb_stocks)} 只`)}
        ${statCard("users", "", "活跃知名游资", `${num(summary.active_aliases)}`, `关联 ${num(summary.active_seats)} 个营业部席位`)}
        ${statCard("layers", "is-red", "可估算成本组合", `${num(summary.famous_positions)}`, `其中 ${num(summary.holding_positions)} 个仍有估算持仓`)}
        ${statCard(
          "activity",
          "is-green",
          "最新数据日游资净买入",
          `${fmtMoney(summary.today_famous_net_amt, { signed: true })}`,
          `${shortDate(ov.as_of)} · ${num(summary.today_famous_events)} 条知名游资席位记录`,
          trendClass(summary.today_famous_net_amt)
        )}
      </div>`;
    const suggestionPanel = renderTechnicalSuggestionsPanel(ov.technical_suggestions || {});
    const stockTools = `
      <label class="search-box">
        ${icon("search", 14)}
        <input type="search" value="${attr(state.filters.stocksQ)}" placeholder="搜索股票 / 游资" data-filter="stocks" aria-label="搜索股票或游资" />
      </label>
      <select class="select-control" data-sort="stocks" aria-label="热门股排序">
        ${stockSortOptions()}
      </select>
      <a class="btn btn-sm btn-ghost" href="/api/export/positions.csv?window=${state.windowDays}" title="导出当前窗口全部成本估算">${icon("download", 14)}导出 CSV</a>`;
    const stockFilterBar = `
      <div class="stock-filter-bar">
        <div class="stock-filter-label">
          ${icon("search", 13)}
          <span>快速搜索股票</span>
          <b class="stock-filter-count-text" id="stock-filter-count"></b>
        </div>
        <div class="panel-tools stock-filter-tools">
          <div class="quick-search">
            <label class="search-box">
              ${icon("search", 14)}
              <input type="search" value="${attr(state.filters.stocksQ)}" placeholder="搜索股票 / 游资" data-filter="stocks" data-quick-search autocomplete="off" aria-label="搜索股票或游资" />
            </label>
            <div class="stock-search-pop" data-stock-pop hidden></div>
          </div>
        </div>
      </div>`;
    const stockPanel = `
      <section class="panel stock-panel">
        <div class="panel-head">
          <div>
            <div class="panel-kicker">HOT STOCKS · ${esc(windowLabel(state.windowDays).toUpperCase())}</div>
            <h2 class="panel-title">知名游资热门股</h2>
            <p class="panel-sub">${esc(ov.window_start)} 至 ${esc(ov.as_of)} · 热度综合参与游资数、成交活跃度与时效性</p>
          </div>
          <div class="panel-tools">${stockTools}</div>
        </div>
        <div class="list-head" aria-hidden="true">
          <span>排名</span>
          <span>股票</span>
          <span>现价</span>
          <span>游资净买</span>
          <span>热度</span>
          <span>主要席位成本</span>
          <span>最近</span>
        </div>
        <div class="list-body" id="stock-list-body"></div>
        <div class="list-foot">
          <span>共 <strong id="stock-list-count">0</strong> 只</span>
          <span>点击任意股票，查看席位成本与事件流水</span>
        </div>
      </section>`;
    const todayMoves = (ov.today_moves || []).slice(0, 5);
    const todayRows = todayMoves.length
      ? todayMoves
          .map((move) => {
            const stocks = (move.stocks || []).slice(0, 2);
            const stockText = stocks
              .map((s) => `<b>${esc(s.name)}</b> ${fmtMoney(s.net_amt, { signed: true })}`)
              .join(" · ");
            const more = (move.stocks || []).length > 2 ? ` 等${move.stocks.length}只` : "";
            return `
              <button class="move-row" type="button" data-action="open-seat" data-alias="${attr(move.alias)}">
                <div class="move-top">
                  ${aliasTag(move.alias)}
                  <span class="move-amount ${trendClass(move.net_amt)}">${fmtMoney(move.net_amt, { signed: true })}</span>
                </div>
                <div class="move-stocks">${stockText}${more}</div>
              </button>`;
          })
          .join("")
      : `<div class="mini-empty">最新数据日暂无知名字段动向</div>`;
    const todayCard = `
      <section class="panel side-card">
        <div class="side-head">
          <div>
            <div class="side-kicker">LATEST MOVES</div>
            <h2 class="side-title">最新数据日动向</h2>
            <div class="side-date">${esc(dotDate(ov.as_of))} · 净买入口径</div>
          </div>
        </div>
        <div class="side-body">${todayRows}</div>
      </section>`;
    const seatTops = (ov.seat_rows || []).slice(0, 6);
    const seatRows = seatTops.length
      ? seatTops
          .map((seat, index) => {
            const t1 = (seat.forward && seat.forward.t1) || { n: 0, win_rate: null };
            const winText = t1.n > 0 ? `次日 ${fmtWin(t1.win_rate)} · ${t1.n}次` : "窗口内暂无次日样本";
            const akaText = (seat.aka || []).length ? ` · 兼称 ${seat.aka.join("、")}` : "";
            return `
              <button class="seat-rank-row" type="button" data-action="open-seat" data-alias="${attr(seat.alias)}">
                <span class="seat-rank-index">${String(index + 1).padStart(2, "0")}</span>
                <span class="seat-rank-main">
                  <span class="seat-rank-name">${esc(seat.alias)}</span>
                  <span class="seat-rank-style">${esc(seat.style || "知名游资")}${esc(akaText)}</span>
                </span>
                <span class="seat-rank-metrics">
                  <span class="seat-rank-net ${trendClass(seat.net_amt)}">${fmtMoney(seat.net_amt, { signed: true })}</span>
                  <span class="seat-rank-sub">${esc(winText)}</span>
                </span>
              </button>`;
          })
          .join("")
      : `<div class="mini-empty">窗口内暂无活跃游资</div>`;
    const seatsCard = `
      <section class="panel side-card">
        <div class="side-head">
          <div>
            <div class="side-kicker">ACTIVE SEATS</div>
            <h2 class="side-title">活跃游资榜</h2>
            <div class="side-date">按区间买卖成交额排序</div>
          </div>
          <a class="side-link" href="#/seats">查看全部 ${icon("chevron", 12)}</a>
        </div>
        <div class="side-body">${seatRows}</div>
      </section>`;
    main.innerHTML = `
      <div class="view view-dashboard">
        <section class="hero">
          <div class="hero-copy">
            <div class="eyebrow">DRAGON &amp; TIGER · COST RADAR</div>
            <h1 class="hero-title">沿着游资的<span class="hero-accent">成本线</span>，<br />看清热门股的筹码重心。</h1>
            <p class="hero-desc">自 ${esc(dotDate(trackingStart))} 起逐日记录龙虎榜。用 FIFO 剩余持仓与净买入加权两种口径，还原知名游资席位在热门股上的成本区间，并把每一次上榜留成可回看的证据。</p>
            <div class="hero-tags">
              <span class="hero-tag"><i></i>双口径成本</span>
              <span class="hero-tag"><i></i>${esc(wLabel)}滚动回看</span>
              <span class="hero-tag"><i></i>盘后自动更新</span>
              <span class="hero-tag"><i></i>本地数据持久化</span>
            </div>
          </div>
          ${heroLedger}
        </section>
        ${stats}
        ${stockFilterBar}
        ${renderTradeSignalPanelHtml()}
        <div class="dashboard-layout">
          <div class="main-stack">
            ${renderIntradayMarketPanelHtml()}
            ${suggestionPanel}
            ${stockPanel}
          </div>
          <aside class="side-stack">
            ${todayCard}
            ${seatsCard}
          </aside>
        </div>
      </div>`;
    renderStockListBody();
    if (
      state.anomalyData &&
      state.anomalyWindowDays === state.windowDays &&
      (!state.overview || state.anomalyData.scope_as_of === state.overview.as_of)
    ) {
      renderIntradayMarketPanel(state.anomalyData);
    }
    if (
      state.signalData &&
      state.signalWindowDays === state.windowDays &&
      (!state.overview || state.signalData.scope_as_of === state.overview.as_of)
    ) {
      renderTradeSignalPanel(state.signalData);
    }
    startIntradayMarketPolling();
    startTradeSignalPolling();
  }

  function renderTechnicalSuggestionsPanel(suggestions) {
    const items = Array.isArray(suggestions.items) ? suggestions.items : [];
    const total = num(suggestions.total) || items.length;
    const asOf = suggestions.as_of ? shortDate(suggestions.as_of) : "—";
    const rows = items.length
      ? items
          .map((item, index) => {
            const signalKey = item.macd_signal_key === "buy" ? "buy" : "hold";
            const signalClass = signalKey === "buy" ? "chip chip-red" : "chip chip-gold";
            return `
              <button class="suggestion-row" type="button" data-action="open-stock" data-code="${attr(item.code)}" aria-label="查看 ${attr(item.name)} 的游资成本">
                <span class="suggestion-rank">${String(index + 1).padStart(2, "0")}</span>
                <span class="suggestion-main">
                  <span class="suggestion-name">${esc(item.name || item.code)} <small>${esc(item.code)}</small></span>
                  <span class="suggestion-meta">MACD ${esc(item.macd_signal || "—")} · ${esc(item.ma_alignment || "—")}</span>
                </span>
                <span class="${signalClass}">${esc(item.macd_signal || "—")}</span>
                <span class="suggestion-price">
                  <b>${fmtPrice(item.price)}</b>
                  <em class="${trendClass(item.change_rate)}">${fmtPct(item.change_rate)}</em>
                </span>
                <span class="suggestion-heat">热度 ${Number(num(item.hot_score)).toFixed(1)}</span>
              </button>`;
          })
          .join("")
      : `<div class="mini-empty">当前没有满足条件的热门股</div>`;
    return `
      <section class="panel suggestion-panel">
        <div class="panel-head suggestion-head">
          <div>
            <div class="panel-kicker">TECHNICAL WATCH</div>
            <h2 class="panel-title">建议偏多持有</h2>
            <p class="panel-sub">近30日热门股 · MACD 买入/偏多持有且均线非空头排列 · 数据日 ${esc(asOf)} · 按热度排序</p>
          </div>
          <span class="section-count">共 ${total} 只</span>
        </div>
        <div class="suggestion-list">${rows}</div>
        <div class="suggestion-foot">${esc(suggestions.disclaimer || "技术指标规则化筛选，存在滞后性，不构成投资建议。")}</div>
      </section>`;
  }

  function stockSortOptions() {
    const options = [
      ["hot", "热度优先"],
      ["net", "游资净买"],
      ["turnover", "游资成交"],
      ["change", "当日涨幅"],
    ];
    return options
      .map(
        ([value, label]) =>
          `<option value="${value}" ${state.filters.stocksSort === value ? "selected" : ""}>${label}</option>`
      )
      .join("");
  }

  function getVisibleStocks() {
    const ov = state.overview;
    let rows = ov && !ov.empty ? [...(ov.stock_rows || [])] : [];
    const q = state.filters.stocksQ.trim().toLowerCase();
    if (q) {
      rows = rows.filter((row) => {
        const hay = [
          row.code,
          row.name,
          ...((row.famous_aliases || []).map((a) => a.alias)),
          ...((row.famous_aliases || []).flatMap((a) => a.aka || [])),
        ]
          .join(" ")
          .toLowerCase();
        return hay.includes(q);
      });
    }
    const sorters = {
      hot: (a, b) => num(b.hot_score) - num(a.hot_score) || num(b.famous_net_amt) - num(a.famous_net_amt),
      net: (a, b) => num(b.famous_net_amt) - num(a.famous_net_amt) || num(b.hot_score) - num(a.hot_score),
      turnover: (a, b) => num(b.famous_turnover) - num(a.famous_turnover),
      change: (a, b) => num(b.change_rate) - num(a.change_rate),
    };
    rows.sort(sorters[state.filters.stocksSort] || sorters.hot);
    return rows;
  }

  function stockRowHtml(row, index) {
    const lead = row.lead_position;
    let leadHtml = `<span class="lead-sub">窗口内暂无可用成本估算</span>`;
    if (lead) {
      const costText = lead.fifo_cost !== null && lead.fifo_cost !== undefined ? fmtPrice(lead.fifo_cost) : "—";
      const pnl =
        lead.fifo_pnl_pct !== null && lead.fifo_pnl_pct !== undefined
          ? `<span class="lead-pnl num ${trendClass(lead.fifo_pnl_pct)}">${fmtPct(lead.fifo_pnl_pct)}</span>`
          : "";
      const netState = netCostState(lead);
      const netText =
        netState === "invalid"
          ? "净额口径失效"
          : `${netState === "anomaly" ? "对话口径异常" : "对话口径"} ${fmtPrice(lead.net_weighted_cost)}`;
      leadHtml = `
        <span class="lead-line">
          ${aliasTag(lead.alias)}
          <span class="lead-cost num">FIFO ${costText}</span>
          ${pnl}
        </span>
        <span class="lead-sub">${esc(netText)} · ${esc(lead.seat_note || lead.seat_confidence || "席位估算")}</span>`;
    }
    const flowSub = `${(row.famous_aliases || []).length} 路游资 · ${num(row.famous_events_count)} 条席位记录`;
    const hot = Math.max(0, Math.min(100, num(row.hot_score)));
    return `
      <button class="stock-row" type="button" data-action="open-stock" data-code="${attr(row.code)}" aria-label="查看 ${attr(row.name)} 的游资成本">
        <span class="cell-rank ${index < 3 ? "is-top" : ""}">${String(index + 1).padStart(2, "0")}</span>
        <span class="cell-stock">
          <span class="stock-name">${esc(row.name)}</span>
          <span class="stock-code">${esc(row.code)} · ${esc(marketName(row.market))} · ${num(row.lhb_days)}次上榜</span>
        </span>
        <span class="cell-price">
          <span class="price-main">${fmtPrice(row.price)}</span>
          <span class="price-change ${trendClass(row.change_rate)}">${fmtPct(row.change_rate)}</span>
        </span>
        <span class="cell-flow">
          <span class="flow-main ${trendClass(row.famous_net_amt)}">${fmtMoney(row.famous_net_amt, { signed: true })}</span>
          <span class="flow-sub">${esc(flowSub)}</span>
        </span>
        <span class="cell-hot">
          <span class="hot-number">${hot.toFixed(1)}</span>
          <span class="hot-bar"><i style="width:${hot}%"></i></span>
        </span>
        <span class="cell-lead">${leadHtml}</span>
        <span class="cell-date">${shortDate(row.last_lhb_date)}${icon("chevron", 12)}</span>
      </button>`;
  }

  function renderStockListBody() {
    const container = byId("stock-list-body");
    if (!container) return;
    const ov = state.overview;
    const allCount = ov && !ov.empty ? (ov.stock_rows || []).length : 0;
    const rows = getVisibleStocks();
    if (!rows.length) {
      container.innerHTML = `
        <div class="list-no-result">
          <p>${state.filters.stocksQ ? "没有找到匹配的股票或游资。" : "当前窗口内暂无知名游资热门股。"}</p>
          ${
            state.filters.stocksQ
              ? '<button class="btn btn-sm btn-ghost" type="button" data-action="clear-stocks-filter">清除搜索</button>'
              : ""
          }
        </div>`;
    } else {
      container.innerHTML = rows.map((row, index) => stockRowHtml(row, index)).join("");
    }
    const countEl = byId("stock-list-count");
    if (countEl) {
      countEl.textContent = state.filters.stocksQ ? `${rows.length} / ${allCount}` : String(rows.length);
    }
    const filterCount = byId("stock-filter-count");
    if (filterCount) {
      filterCount.textContent = state.filters.stocksQ ? `匹配 ${rows.length} 只` : `共 ${rows.length} 只`;
    }
    renderStockSearchPop(rows);
  }

  const QUICK_SEARCH_LIMIT = 8;

  function renderStockSearchPop(rows) {
    const pop = document.querySelector("[data-stock-pop]");
    if (!pop) return;
    const query = state.filters.stocksQ.trim();
    if (!query) {
      pop.hidden = true;
      pop.innerHTML = "";
      return;
    }
    const list = (rows || getVisibleStocks()).slice(0, QUICK_SEARCH_LIMIT);
    if (!list.length) {
      pop.innerHTML = `<div class="quick-search-empty">没有匹配的股票或游资</div>`;
      pop.hidden = false;
      return;
    }
    pop.innerHTML = list
      .map((row) => {
        const change = num(row.change_rate);
        const aliases = (row.famous_aliases || [])
          .map((item) => item.alias)
          .filter(Boolean)
          .slice(0, 2)
          .join("、");
        return `
          <button class="quick-search-item" type="button" data-action="open-stock" data-code="${attr(row.code)}">
            <span class="quick-search-main">
              <b>${esc(row.name || row.code)}</b>
              <em>${esc(row.code)}</em>
              ${aliases ? `<span class="quick-search-alias">${esc(aliases)}</span>` : ""}
            </span>
            <span class="quick-search-meta">
              <span class="num ${trendClass(change)}">${fmtPrice(row.close)} ${fmtPct(change)}</span>
              <span class="quick-search-net ${trendClass(row.famous_net_amt)}">${fmtMoney(row.famous_net_amt, { signed: true })}</span>
            </span>
          </button>`;
      })
      .join("");
    pop.hidden = false;
  }

  function firstQuickSearchCode() {
    const item = document.querySelector("[data-stock-pop] .quick-search-item");
    return item ? item.dataset.code : "";
  }

  function hideStockSearchPop() {
    const pop = document.querySelector("[data-stock-pop]");
    if (pop) pop.hidden = true;
  }

  /* ------------------------------------------------------------------------
     游资席位页
     ------------------------------------------------------------------------ */

  function renderSeatsView() {
    const main = byId("main");
    const seats = state.seats;
    if (!seats || seats.empty) {
      main.innerHTML = renderNoDataView();
      return;
    }
    const rows = seats.rows || [];
    const aliasCount = rows.length;
    const seatCount = rows.reduce((sum, row) => sum + num(row.seat_count), 0);
    main.innerHTML = `
      <div class="view">
        <div class="page-head">
          <div class="page-head-main">
            <div class="page-kicker">HOT MONEY SEATS</div>
            <h1 class="page-title">活跃游资席位</h1>
            <p class="page-desc">按公开报道整理的知名游资标签。窗口内上榜越多，代表该席位在这段时间越活跃；标签为估算归并，不等于官方账户归属。</p>
            <div class="page-meta-line">
              <span class="meta-chip">${esc(windowLabel(state.windowDays))}</span>
              <span class="meta-chip"><b>${esc(seats.window_start || "—")}</b> 至 <b>${esc(seats.as_of || "—")}</b></span>
              <span class="meta-chip"><b>${aliasCount}</b> 位活跃游资</span>
              <span class="meta-chip"><b>${seatCount}</b> 个活跃营业部席位</span>
            </div>
          </div>
        </div>
        <section class="panel seat-panel">
          <div class="panel-head">
            <div>
              <div class="panel-kicker">ACTIVE LIST</div>
              <h2 class="panel-title">谁在这一个月里最活跃</h2>
              <p class="panel-sub">次日与5日胜率只统计窗口内净买入事件，样本较小，仅作观察。</p>
            </div>
            <div class="panel-tools">
              <label class="search-box">
                ${icon("search", 14)}
                <input type="search" value="${attr(state.filters.seatsQ)}" placeholder="搜索游资 / 营业部" data-filter="seats" aria-label="搜索游资或营业部" />
              </label>
              <select class="select-control" data-sort="seats" aria-label="游资排序">
                ${seatSortOptions()}
              </select>
            </div>
          </div>
          <div class="seat-list" id="seat-list-body"></div>
          <div class="list-foot">
            <span>共 <strong id="seat-list-count">0</strong> 位游资</span>
            <span>点击任意游资，查看其股票成本与操作流水</span>
          </div>
        </section>
      </div>`;
    renderSeatListBody();
  }

  function seatSortOptions() {
    const options = [
      ["activity", "活跃度优先"],
      ["net", "净买入优先"],
      ["events", "上榜次数"],
      ["win", "次日胜率"],
    ];
    return options
      .map(
        ([value, label]) =>
          `<option value="${value}" ${state.filters.seatsSort === value ? "selected" : ""}>${label}</option>`
      )
      .join("");
  }

  function getVisibleSeats() {
    let rows = state.seats && !state.seats.empty ? [...(state.seats.rows || [])] : [];
    const q = state.filters.seatsQ.trim().toLowerCase();
    if (q) {
      rows = rows.filter((row) => {
        const hay = [
          row.alias,
          row.style,
          ...(row.aka || []),
          ...((row.seats || []).map((s) => s.dept_name)),
        ]
          .join(" ")
          .toLowerCase();
        return hay.includes(q);
      });
    }
    const winOf = (row) => {
      const t1 = row.forward && row.forward.t1;
      return t1 && t1.n > 0 && t1.win_rate !== null ? num(t1.win_rate) : -Infinity;
    };
    const sorters = {
      activity: (a, b) => num(b.activity) - num(a.activity),
      net: (a, b) => num(b.net_amt) - num(a.net_amt),
      events: (a, b) => num(b.events_count) - num(a.events_count),
      win: (a, b) => winOf(b) - winOf(a) || num(b.events_count) - num(a.events_count),
    };
    rows.sort(sorters[state.filters.seatsSort] || sorters.activity);
    return rows;
  }

  function seatRowHtml(row, index) {
    const topSeat = (row.seats || [])[0];
    const t1 = (row.forward && row.forward.t1) || { n: 0, win_rate: null };
    const t5 = (row.forward && row.forward.t5) || { n: 0, win_rate: null };
    const branches = (row.seats || [])
      .slice(0, 2)
      .map((s) => s.dept_name)
      .join(" / ");
    const winValue = t1.n > 0 ? fmtWin(t1.win_rate) : "—";
    return `
      <button class="seat-row" type="button" data-action="open-seat" data-alias="${attr(row.alias)}">
        <span class="seat-index">${String(index + 1).padStart(2, "0")}</span>
        <span class="seat-main">
          <span class="seat-name-line">
            <span class="seat-name">${esc(row.alias)}</span>
            ${(row.aka || []).map((aka) => `<span class="chip chip-gold">兼称 ${esc(aka)}</span>`).join("")}
            <span class="seat-style">${esc(row.style || "知名游资")}</span>
          </span>
          <span class="seat-branches">${esc(branches || (topSeat && topSeat.dept_name) || "—")}</span>
          <span class="seat-facts">
            <span><b>${num(row.events_count)}</b> 次上榜</span>
            <span><b>${num(row.stock_count)}</b> 只股票</span>
            <span><b>${num(row.seat_count)}</b> 个席位</span>
            ${row.flags && row.flags.length ? `<span>${esc(row.flags[0])}</span>` : ""}
          </span>
        </span>
        <span class="seat-metric metric-activity">
          <span class="seat-metric-label">区间成交额</span>
          <b class="seat-metric-value num">${fmtMoney(row.activity)}</b>
          <span class="seat-metric-sub">买卖合计</span>
        </span>
        <span class="seat-metric metric-net">
          <span class="seat-metric-label">区间净买入</span>
          <b class="seat-metric-value num ${trendClass(row.net_amt)}">${fmtMoney(row.net_amt, { signed: true })}</b>
          <span class="seat-metric-sub">${num(row.stock_count)} 只标的</span>
        </span>
        <span class="seat-metric metric-win">
          <span class="seat-metric-label">次日胜率</span>
          <b class="seat-metric-value num">${winValue}</b>
          <span class="seat-metric-sub">${t1.n > 0 ? `n=${t1.n} · 5日 ${t5.n > 0 ? fmtWin(t5.win_rate) : "—"}` : "暂无完整样本"}</span>
        </span>
        <span class="seat-arrow">${icon("chevron", 16)}</span>
      </button>`;
  }

  function renderSeatListBody() {
    const container = byId("seat-list-body");
    if (!container) return;
    const rows = getVisibleSeats();
    const allCount = state.seats && !state.seats.empty ? (state.seats.rows || []).length : 0;
    if (!rows.length) {
      container.innerHTML = `
        <div class="list-no-result">
          <p>${state.filters.seatsQ ? "没有匹配的游资或营业部。" : "当前窗口内暂无活跃游资。"}</p>
          ${
            state.filters.seatsQ
              ? '<button class="btn btn-sm btn-ghost" type="button" data-action="clear-seats-filter">清除搜索</button>'
              : ""
          }
        </div>`;
    } else {
      container.innerHTML = rows.map((row, index) => seatRowHtml(row, index)).join("");
    }
    const countEl = byId("seat-list-count");
    if (countEl) countEl.textContent = state.filters.seatsQ ? `${rows.length} / ${allCount}` : String(rows.length);
  }

  /* ------------------------------------------------------------------------
     每日记录页
     ------------------------------------------------------------------------ */

  function syncBannerHtml() {
    const sync = state.sync || {};
    if (sync.running) {
      return `<div class="sync-banner"><span class="spinner"></span><div><strong>正在同步：</strong>${esc(sync.step || "处理中…")}<br /><span>同步期间页面仍可浏览，完成后会自动刷新。</span></div></div>`;
    }
    if (sync.error) {
      return `<div class="sync-banner is-error">${icon("alert", 16)}<div><strong>上次同步失败：</strong>${esc(sync.error)}</div></div>`;
    }
    return "";
  }

  function renderRecordsView() {
    const main = byId("main");
    const rec = state.records;
    const meta = state.meta || {};
    if (!rec) {
      main.innerHTML = renderNoDataView();
      return;
    }
    const base = rec.base_meta || {};
    const trackingStart = base.tracking_start || meta.tracking_start || "";
    const latest = base.latest_data_date || rec.as_of || "—";
    const coverageStart = base.coverage_start || "—";
    const coverageEnd = base.coverage_end || "—";
    const running = !!state.sync.running;
    const dates = (rec.dates || []).map((item) => {
      return `
        <div class="date-tile ${item.tracked ? "is-tracked" : ""}">
          <div class="date-top">
            <strong>${esc(shortDate(item.trade_date))}</strong>
            <span class="date-tag">${item.tracked ? "正式记录" : "回溯底稿"}</span>
          </div>
          <div class="date-meta">
            <b>${num(item.stock_count)}</b> 股 · <b>${num(item.famous_event_count)}</b> 条游资<br />
            席位事件 <b>${num(item.seat_event_count)}</b> 条
          </div>
        </div>`;
    }).join("");
    const logs = (rec.sync_logs || []).map((log) => {
      const cls = log.status === "success" ? "" : log.status === "error" ? "is-error" : "is-empty";
      const iconName = log.status === "success" ? "check" : log.status === "error" ? "alert" : "clock";
      const range = log.start_date || log.end_date ? `${shortDate(log.start_date)} 至 ${shortDate(log.end_date)}` : "—";
      return `
        <div class="log-row">
          <span class="log-status ${cls}">${icon(iconName, 14)}</span>
          <div class="log-main">
            <div class="log-title">
              <span>${esc(triggerLabel(log.trigger))}</span>
              <span class="range">${esc(range)}</span>
              <span class="chip ${log.status === "success" ? "chip-green" : log.status === "error" ? "chip-red" : "chip-gold"}">
                <i class="status-dot ${log.status === "success" ? "" : log.status === "error" ? "is-error" : "is-empty"}"></i>${esc(syncStatusLabel(log.status))}
              </span>
            </div>
            <p class="log-message">${esc(log.message || "—")}</p>
            <p class="log-message">耗时 ${durationText(log.started_at, log.finished_at)} · 触发：${esc(log.trigger || "—")}</p>
          </div>
          <div class="log-time">${esc(fmtTimestamp(log.finished_at))}</div>
        </div>`;
    }).join("");
    const slots = (rec.schedule_slots || []).map((slot) => `<span class="slot">${esc(slot)}</span>`).join("");
    const trackedCount = num(base.snapshot_days);
    const recordedDays = (rec.dates || []).filter((d) => d.tracked).length;
    main.innerHTML = `
      <div class="view">
        <div class="page-head">
          <div class="page-head-main">
            <div class="page-kicker">RECORDS &amp; PIPELINE</div>
            <h1 class="page-title">记录与更新</h1>
            <p class="page-desc">数据自 ${esc(dotDate(trackingStart))} 起正式逐日留档；此前的近一个月作为回溯底稿，用来计算滚动成本。每次同步都会写入更新日志，并重建对应交易日的成本快照。</p>
            <div class="page-meta-line">
              <span class="meta-chip">最新数据日 <b>${esc(latest)}</b></span>
              <span class="meta-chip">已生成快照 <b>${trackedCount}</b> 天</span>
              <span class="meta-chip">数据覆盖 <b>${esc(coverageStart)}</b> 至 <b>${esc(coverageEnd)}</b></span>
            </div>
          </div>
          <div class="page-head-actions">
            <button class="btn btn-primary btn-wide" type="button" data-action="sync" ${running ? "disabled" : ""}>
              ${running ? '<span class="spinner"></span>同步中' : `${icon("refresh", 14)}立即更新`}
            </button>
            <button class="btn btn-ghost btn-wide" type="button" data-action="backfill" ${running ? "disabled" : ""}>
              ${icon("database", 14)}补采近30日
            </button>
          </div>
        </div>
        ${syncBannerHtml()}
        <div class="record-grid">
          <section class="panel coverage-panel">
            <div class="panel-head">
              <div>
                <div class="panel-kicker">DATA COVERAGE</div>
                <h2 class="panel-title">交易日覆盖</h2>
                <p class="panel-sub">${num(recordedDays)} 个正式记录交易日 · 共 ${num((rec.dates || []).length)} 个有数据的交易日</p>
              </div>
            </div>
            <div class="coverage-body">
              <div class="date-grid">${dates || '<div class="mini-empty">暂无日期记录</div>'}</div>
              <div class="coverage-note">
                ${icon("info", 14)}
                <div>高亮卡片为正式记录日（${esc(dotDate(trackingStart))} 起），淡色卡片为启动时回溯的近30日底稿。正式记录日由系统按日生成成本快照，回溯底稿只用于滚动计算。</div>
              </div>
            </div>
          </section>
          <section class="panel schedule-panel">
            <div class="panel-head">
              <div>
                <div class="panel-kicker">SCHEDULE</div>
                <h2 class="panel-title">自动更新策略</h2>
                <p class="panel-sub">工作日盘后拉取；若数据未发布，后续时段继续重试。</p>
              </div>
            </div>
            <div class="schedule-body">
              <dl class="schedule-list">
                <div class="schedule-row"><dt>记录起点</dt><dd>${esc(trackingStart)}</dd></div>
                <div class="schedule-row"><dt>数据覆盖</dt><dd>${esc(coverageStart)} 至 ${esc(coverageEnd)}</dd></div>
                <div class="schedule-row"><dt>最新数据日</dt><dd>${esc(latest)}</dd></div>
                <div class="schedule-row"><dt>下一次内置更新</dt><dd>${esc(fmtFullTimestamp(rec.next_run))}</dd></div>
                <div class="schedule-row"><dt>每日盘后时段</dt><dd><span class="slot-list">${slots}</span></dd></div>
                <div class="schedule-row"><dt>最近成功同步</dt><dd>${esc(fmtFullTimestamp(base.last_success_at))}</dd></div>
              </dl>
              <div class="coverage-note">
                ${icon("clock", 14)}
                <div>关闭窗口后如需继续自动更新，可运行 <b>install_daily_task.bat</b> 注册 Windows 计划任务；下次打开页面会自动补更。</div>
              </div>
            </div>
          </section>
        </div>
        <section class="panel record-logs">
          <div class="panel-head">
            <div>
              <div class="panel-kicker">SYNC HISTORY</div>
              <h2 class="panel-title">更新日志</h2>
              <p class="panel-sub">最近 ${num((rec.sync_logs || []).length)} 次同步记录</p>
            </div>
          </div>
          <div class="log-list">${logs || '<div class="mini-empty">还没有同步记录</div>'}</div>
        </section>
      </div>`;
  }

  /* ------------------------------------------------------------------------
     方法说明页
     ------------------------------------------------------------------------ */

  function renderMethodView() {
    const main = byId("main");
    const meta = state.meta || {};
    const roster = meta.roster || { aliases: [] };
    const rosterCards = (roster.aliases || [])
      .map(
        (item) => `
          <div class="roster-card">
            <div class="roster-head">
              <span class="roster-name">${esc(item.alias)}</span>
              ${(item.aka || []).map((aka) => `<span class="chip chip-gold">兼称 ${esc(aka)}</span>`).join("")}
              <span class="roster-style">${esc(item.style || "")}</span>
            </div>
            <div class="roster-seats">
              ${(item.seats || [])
                .map(
                  (seat) => `
                    <div class="roster-seat">
                      <div class="roster-seat-name">${esc(seat.name)}</div>
                      <div class="roster-seat-meta">
                        ${confidenceChip(seat.confidence)}
                        ${seat.note ? `<span>${esc(seat.note)}</span>` : ""}
                        ${seat.basis ? `<span>· ${esc(seat.basis)}</span>` : ""}
                      </div>
                    </div>`
                )
                .join("")}
            </div>
          </div>`
      )
      .join("");
    main.innerHTML = `
      <div class="view">
        <div class="page-head">
          <div class="page-head-main">
            <div class="page-kicker">METHODOLOGY</div>
            <h1 class="page-title">方法、口径与边界</h1>
            <p class="page-desc">龙虎榜只公布买入前五和卖出前五的金额，不公布数量与成交均价。所以这里的“持仓成本”全部是估算值，不是一个可以精确复现的真实底牌。</p>
          </div>
        </div>
        <section class="method-lead">
          <h2 class="method-lead-title">成本是估算，<br />不是底牌。</h2>
          <p class="method-lead-text">同一份龙虎榜，用<b>剩余持仓</b>和<b>净额加权</b>两种口径会得到不同的成本。前者更接近“卖出之后还剩下什么”，后者更接近对话中“把净买入按金额加权”的机械算法。本工具把两种结果并列摆出来，并明确标出区间外老仓、净额口径失效等风险，而不是只给你一个看似精确的数字。</p>
        </section>
        <section class="method-grid">
          <article class="formula-card is-primary">
            <div class="formula-label"><span>PRIMARY · 剩余持仓</span><span class="chip chip-red">本软件主口径</span></div>
            <h3 class="formula-title">FIFO 剩余持仓成本</h3>
            <div class="formula-box">成本<sub>FIFO</sub> =<br />Σ(剩余批次股数 × 买入日收盘价)<br />÷ Σ(剩余批次股数)</div>
            <p class="formula-note">用当日收盘价把买入额、卖出额折算成股数；卖出先冲减历史批次（A股 T+1），最后对剩余批次加权。能比较贴近地反映“当前还看得见的持仓”。</p>
          </article>
          <article class="formula-card">
            <div class="formula-label"><span>DIALOGUE · 净额加权</span><span class="chip chip-gold">对话口径</span></div>
            <h3 class="formula-title">净买入加权成本</h3>
            <div class="formula-box">成本<sub>净额</sub> =<br />Σ(净买入额<sub>t</sub> × 收盘价<sub>t</sub>)<br />÷ Σ(净买入额<sub>t</sub>)</div>
            <p class="formula-note">卖出作为负权重参与计算，净买入合计≤0 时失效。大额高位兑现会把成本“机械拉低”，所以它只是一种参考口径，不能单独当作真实成本。</p>
          </article>
          <article class="formula-card">
            <div class="formula-label"><span>CROSS-CHECK · 买入均价</span><span class="chip">交叉校验</span></div>
            <h3 class="formula-title">买入加权成本</h3>
            <div class="formula-box">成本<sub>买入</sub> =<br />Σ(买入额<sub>t</sub> × 收盘价<sub>t</sub>)<br />÷ Σ(买入额<sub>t</sub>)</div>
            <p class="formula-note">只统计买入、忽略卖出，用来判断“这个席位在这个区间里平均追在什么价位”。</p>
          </article>
        </section>
        <section class="panel method-section">
          <div class="panel-head">
            <div>
              <div class="panel-kicker">PIPELINE</div>
              <h2 class="panel-title">数据如何变成成本</h2>
              <p class="panel-sub">每一步都在本机完成，原始龙虎榜、席位和价格数据保存在 SQLite。</p>
            </div>
          </div>
          <div class="method-section-body">
            <div class="pipeline">
              <div class="pipeline-step"><span>01 · FETCH</span><b>盘后采集</b><small>拉取个股龙虎榜与买卖前五席位明细。</small></div>
              <div class="pipeline-step"><span>02 · DEDUPE</span><b>去重归并</b><small>同一股票同日多榜取主披露；同席位多榜保留一条。</small></div>
              <div class="pipeline-step"><span>03 · COST</span><b>三口径估算</b><small>FIFO、净额加权、买入加权同时计算。</small></div>
              <div class="pipeline-step"><span>04 · SNAPSHOT</span><b>每日留档</b><small>自记录起点起逐日生成可回看的成本快照。</small></div>
            </div>
            <div class="sample-card" id="method-sample">${renderMethodSampleHtml()}</div>
          </div>
        </section>
        <section class="panel method-section">
          <div class="panel-head">
            <div>
              <div class="panel-kicker">LABELING</div>
              <h2 class="panel-title">知名游资标签口径</h2>
              <p class="panel-sub">${esc(roster.note || "根据公开报道整理，仅作估算归并。")}${roster.version ? ` 当前标签版本：${esc(roster.version)}。` : ""}</p>
            </div>
          </div>
          <div class="method-section-body">
            <div class="roster-grid">${rosterCards || '<div class="mini-empty">尚无标签</div>'}</div>
          </div>
        </section>
        <section class="panel method-section">
          <div class="panel-head">
            <div>
              <div class="panel-kicker">LIMITS</div>
              <h2 class="panel-title">这些数字不能告诉你什么</h2>
              <p class="panel-sub">估算越精细，越需要把假设说清楚。</p>
            </div>
          </div>
          <div class="method-section-body">
            <div class="limit-grid">
              <div class="limit-item">${icon("info", 15)}<div><b>收盘价不是成交均价</b><span>龙虎榜没有成交明细。用当日收盘价代替，会把盘中高抛低吸的差异抹平。</span></div></div>
              <div class="limit-item">${icon("layers", 15)}<div><b>席位里可能有多路资金</b><span>同一营业部可能容纳多个账户、多个策略，标签只是估算归并。</span></div></div>
              <div class="limit-item">${icon("clock", 15)}<div><b>区间之前的老仓不可见</b><span>系统从回溯起点开始计算。如果之前已有持仓，卖出可能超出可见买入，页面会提示“区间前老仓”。</span></div></div>
              <div class="limit-item">${icon("database", 15)}<div><b>只看得见上榜的前五名</b><span>未达到披露标准的交易日、席位排名之外的成交，都无法纳入。</span></div></div>
              <div class="limit-item">${icon("alert", 15)}<div><b>多日榜会带来口径偏差</b><span>同一股票同日有单日榜、三日榜时，取买卖金额最大的主披露，三日榜可能包含前几天的成交。</span></div></div>
              <div class="limit-item">${icon("activity", 15)}<div><b>胜率不是未来收益</b><span>次日/5日胜率只是窗口内样本的收盘价统计，不能外推为稳定跟买收益。</span></div></div>
            </div>
          </div>
        </section>
        <div class="disclaimer-box">
          <strong>风险提示：</strong>本工具基于交易所公开龙虎榜信息进行估算，成本、剩余持仓市值、胜率均为研究性统计，不构成任何投资建议。游资可能分仓、对倒、跨日兑现，估算结果与真实成本存在系统性偏差。请独立判断，谨慎决策。
          ${meta.sources && meta.sources.lhb_url ? ` 数据来源：<a href="${attr(meta.sources.lhb_url)}" target="_blank" rel="noopener noreferrer">${esc(meta.sources.lhb || "东方财富公开龙虎榜")}</a>。` : ""}
        </div>
      </div>`;
    if (!state.methodSample.data && !state.methodSample.loading && !state.methodSample.error) {
      loadMethodSample(false);
    }
  }

  function renderMethodSampleHtml() {
    const sample = state.methodSample;
    if (sample.loading) {
      return `<div class="skeleton skeleton-line skeleton-title"></div><div class="skeleton skeleton-line" style="width:80%"></div>`;
    }
    if (sample.error || !sample.data) {
      return `<div class="sample-top"><div><h3 class="sample-title">口径校验：中京电子 × 国新证券北京分公司</h3><p class="sample-sub">样例暂时不可用：${esc(sample.error || "没有数据")}</p></div></div>`;
    }
    const data = sample.data;
    const pos = (data.positions || []).find((p) => String(p.dept_name || "").includes("国新证券"));
    if (!pos) {
      return `<div class="sample-top"><div><h3 class="sample-title">口径校验：中京电子 × 国新证券北京分公司</h3><p class="sample-sub">当前数据里没有找到这个样例。随着数据每日更新，样例席位可能换到别的字段。</p></div></div>`;
    }
    return `
      <div class="sample-top">
        <div>
          <h3 class="sample-title">口径校验：中京电子 × 国新证券北京分公司</h3>
          <p class="sample-sub">对话复核 · 截至 ${esc(data.as_of)} · ${esc(windowLabel(30))}窗口（${esc(data.window_start)} 至 ${esc(data.as_of)}）· ${num(pos.events_count)} 条席位记录</p>
        </div>
        <button class="btn btn-sm btn-ghost" type="button" data-action="open-stock" data-code="002579">${icon("arrowUpRight", 13)}打开个股</button>
      </div>
      <div class="sample-metrics">
        <div class="sample-metric"><span>FIFO 剩余持仓成本</span><b>${fmtPrice(pos.fifo_cost)}</b></div>
        <div class="sample-metric"><span>净额加权 · 对话口径</span><b>${fmtPrice(pos.net_weighted_cost)}</b></div>
        <div class="sample-metric"><span>买入加权 · 交叉校验</span><b>${fmtPrice(pos.buy_weighted_cost)}</b></div>
      </div>
      <p class="sample-cap">这段对话里反复出现的“约 14.57 元”，对应的是上方的「对话口径」，与买入加权（约 14.51 元）很接近。FIFO 会把 11 月 23 日高位卖出的低位筹码先冲减掉，剩下的更多是 12 月 10 日与 12 月 16 日的追高筹码，所以得到更高的剩余成本。两种口径没有谁“错”，只是回答的问题不同。</p>`;
  }

  async function loadMethodSample(force = false) {
    if (!force && (state.methodSample.loading || state.methodSample.data)) return;
    if (state.methodSample.loading) return;
    const token = ++state.methodSample.token;
    state.methodSample = { loading: true, data: null, error: null, token };
    updateMethodSampleDom();
    try {
      const data = await api("/api/stocks/002579?window=30&as_of=2026-12-16");
      if (token !== state.methodSample.token) return;
      state.methodSample = { loading: false, data, error: null, token };
    } catch (err) {
      if (token !== state.methodSample.token) return;
      state.methodSample = { loading: false, data: null, error: err.message || "加载失败", token };
    }
    updateMethodSampleDom();
  }

  function updateMethodSampleDom() {
    const container = byId("method-sample");
    if (container) container.innerHTML = renderMethodSampleHtml();
  }

  /* ------------------------------------------------------------------------
     我的持仓
     ------------------------------------------------------------------------ */

  function stopHoldingAlertPolling() {
    if (state.holdingAlertTimer) clearTimeout(state.holdingAlertTimer);
    state.holdingAlertTimer = null;
    state.holdingAlertToken += 1;
    state.holdingAlertStarted = false;
    state.holdingAlertLoading = false;
  }

  function clearHoldingAlerts() {
    const dock = byId("holding-alert-root");
    if (dock) dock.innerHTML = "";
  }

  function holdingAlertFingerprint(data) {
    const codes = Array.isArray(data && data.holding_codes)
      ? data.holding_codes.map((code) => String(code || "")).filter(Boolean).sort()
      : [];
    const sessionDate = String((data && data.generated_at) || "").slice(0, 10);
    return `${sessionDate}|${codes.join(",")}`;
  }

  function holdingAlertForCode(code) {
    const items =
      state.holdingAlertData && Array.isArray(state.holdingAlertData.items)
        ? state.holdingAlertData.items
        : [];
    return items.find((item) => String(item.code || "") === String(code || "")) || null;
  }

  function renderHoldingRowAlertHtml(code) {
    const item = holdingAlertForCode(code);
    if (!item) {
      if (state.holdingAlertError && state.holdingAlertData) {
        return `<span class="holding-row-alert-empty is-warn">本次刷新失败</span>`;
      }
      if (state.holdingAlertLoading && !state.holdingAlertData) {
        return `<span class="holding-row-alert-empty">正在监听…</span>`;
      }
      if (state.holdingAlertData) {
        return `<span class="holding-row-alert-empty">暂无重点异动</span>`;
      }
      return `<span class="holding-row-alert-empty">等待监听</span>`;
    }
    const high = item.priority === "high";
    const directionClass =
      item.direction === "risk"
        ? "is-risk"
        : item.direction === "opportunity"
          ? "is-opportunity"
          : "is-watch";
    const tags = Array.isArray(item.tags) ? item.tags : [];
    const tagHtml = tags
      .slice(0, 3)
      .map(
        (tag) =>
          `<span class="holding-row-alert-tag">${esc(tag.label || "盘口异动")}${num(tag.count) > 1 ? `×${num(tag.count)}` : ""}</span>`
      )
      .join("");
    return `
      <button class="holding-row-alert ${high ? "is-high" : "is-normal"} ${directionClass}" type="button" data-action="open-stock" data-code="${attr(item.code)}" title="${attr(`最新 ${item.latest_time || "—"} · ${item.latest_label || "盘口异动"} · 今日 ${num(item.event_count)} 次`)}">
        <span class="holding-row-alert-head"><b>${high ? "高优先级" : "重点关注"}</b><span>${esc(item.latest_time || "—")}</span></span>
        <span class="holding-row-alert-main">${esc(item.latest_label || "盘口异动")} · 今日 ${num(item.event_count)} 次</span>
        <span class="holding-row-alert-tags">${tagHtml}</span>
      </button>`;
  }

  function syncHoldingRowAlerts() {
    document.querySelectorAll("[data-holding-row-alert]").forEach((cell) => {
      const code = cell.dataset.holdingRowAlert;
      if (code) cell.innerHTML = renderHoldingRowAlertHtml(code);
    });
  }

  function renderHoldingAlertsPanel() {
    const panel = byId("holding-alerts-panel");
    if (!panel) return;
    const data = state.holdingAlertData;
    const items = data && Array.isArray(data.items) ? data.items : [];
    const loading = !!state.holdingAlertLoading;
    const error = state.holdingAlertError || "";
    const waiting = loading && !data;
    const statusText = error ? "自动重试" : waiting ? "建立监听" : "监听中";
    const statusClass = error ? "is-error" : waiting ? "is-loading" : "is-live";
    const universe = data
      ? num(data.universe)
      : num(state.holdings && state.holdings.summary && state.holdings.summary.count);
    const total = data ? num(data.total) : items.length;
    const highTotal = data
      ? num(data.high_priority_total)
      : items.filter((item) => item.priority === "high").length;
    const notificationText =
      state.notificationPermission === "granted"
        ? "后台系统通知已开启"
        : state.notificationPermission === "unsupported"
          ? "当前仅支持页内提醒"
          : "后台系统通知未开启";
    const toneClasses = { up: "chip-red", down: "chip-green", warn: "chip-gold" };
    const rows = items
      .map((item) => {
        const tags = Array.isArray(item.tags) ? item.tags : [];
        const tagHtml = tags
          .slice(0, 4)
          .map((tag) => {
            const label = tag.label || "盘口异动";
            const title = `${label} · ${tag.time || "—"} · ${num(tag.count)} 次`;
            return `<span class="chip ${toneClasses[tag.tone] || "chip-neutral"}" title="${attr(title)}">${esc(label)}${num(tag.count) > 1 ? ` ×${num(tag.count)}` : ""}</span>`;
          })
          .join("");
        const priorityClass = item.priority === "high" ? "is-high" : "is-normal";
        const directionClass =
          item.direction === "risk"
            ? "is-risk"
            : item.direction === "opportunity"
              ? "is-opportunity"
              : "is-watch";
        const priorityText = item.priority_label || (item.priority === "high" ? "高优先级" : "重点关注");
        return `
          <button class="holding-alert-row ${priorityClass} ${directionClass}" type="button" data-action="open-stock" data-code="${attr(item.code)}" aria-label="查看 ${attr(item.name || item.code)} 的持仓重点异动">
            <span class="holding-alert-row-icon">${icon(item.priority === "high" ? "alert" : "activity", 15)}</span>
            <span class="holding-alert-row-copy">
              <span class="holding-alert-row-title">${esc(item.name || item.code)} <small>${esc(item.code)}</small></span>
              <span class="holding-alert-row-meta">最新 ${esc(item.latest_time || "—")} · ${esc(item.latest_label || "盘口异动")} · 今日 ${num(item.event_count)} 次</span>
              <span class="holding-alert-row-tags">${tagHtml}</span>
            </span>
            <span class="holding-alert-row-priority">${esc(priorityText)}</span>
          </button>`;
      })
      .join("");

    let bodyHtml;
    if (!data && waiting) {
      bodyHtml = `<div class="mini-empty">正在读取当前持仓的重点盘口异动…</div>`;
    } else if (!data && error) {
      bodyHtml = `<div class="mini-empty">持仓重点异动数据暂时不可用，稍后自动重试。</div>`;
    } else if (!items.length) {
      bodyHtml = `<div class="mini-empty">当前持仓今日暂未出现重点盘口异动。</div>`;
    } else {
      bodyHtml = `<div class="holding-alerts-list">${rows}</div>`;
    }
    if (data && error) {
      bodyHtml = `<div class="holding-alerts-warning">本次刷新失败，暂时显示上次结果。</div>${bodyHtml}`;
    }

    const when = data ? `更新于 ${fmtTimestamp(data.generated_at)}` : "等待首次结果";
    const sub = data
      ? `仅监听当前持仓 ${universe} 只 · 今日 ${total} 只出现重点异动 · ${when}`
      : `仅监听当前持仓 ${universe} 只 · 正在连接盘口异动数据`;
    const partial = data && data.partial ? " 部分异动类型暂时不可用。" : "";
    const disclaimer = (data && data.disclaimer) || "盘口异动只描述已经发生的盘面事件，不构成投资建议。";
    const source = (data && data.source) || "东方财富盘口异动";
    const summaryText = data
      ? `今日 ${total} 条 · 重点 ${highTotal} 条`
      : notificationText;
    panel.innerHTML = `
      <div class="panel-head holding-alerts-head">
        <div>
          <div class="panel-kicker">PORTFOLIO INTRADAY ALERTS</div>
          <h2 class="panel-title">持仓重点异动</h2>
          <p class="panel-sub">${esc(sub)}</p>
        </div>
        <div class="holding-alert-listen ${statusClass}">
          <span class="holding-alert-live"><i></i>${esc(statusText)}</span>
          <small>${esc(summaryText)}</small>
        </div>
      </div>
      <div class="holding-alerts-body">${bodyHtml}</div>
      <div class="suggestion-foot">${esc(disclaimer)}${esc(partial)} 数据来源：${esc(source)}；${esc(when)}；${esc(notificationText)}；每 30 秒检查新增事件。</div>`;
    syncHoldingRowAlerts();
  }

  function showHoldingAlert(alert, kind = "intraday") {
    const dock = byId("holding-alert-root");
    if (!dock || !alert || !alert.code) return;
    const isMa = kind === "ma";
    const title = isMa ? "持仓均线提醒" : "持仓重点异动";
    Array.from(dock.querySelectorAll(".holding-alert")).forEach((node) => {
      if (node.dataset.alertCode === alert.code && node.dataset.alertKind === kind) node.remove();
    });
    const tone = ["up", "down", "warn"].includes(alert.tone) ? alert.tone : "warn";
    const priority = alert.priority === "high" ? "high" : "normal";
    const priorityText = alert.priority_label || (priority === "high" ? "重点关注" : "盘中异动");
    const extraText = alert.extra > 0 ? ` 等 ${alert.extra + 1} 类` : "";
    const countText = alert.newCount > 1 ? ` · 新增 ${alert.newCount} 次` : "";
    const card = document.createElement("div");
    card.className = `holding-alert is-${tone} is-${priority}`;
    card.dataset.alertCode = alert.code;
    card.dataset.alertKind = kind;
    card.innerHTML = `
      <button class="holding-alert-close" type="button" data-action="dismiss-holding-alert" aria-label="关闭${title}">${icon("close", 12)}</button>
      <button class="holding-alert-main" type="button" data-action="open-holding-alert" data-code="${attr(alert.code)}" aria-label="查看 ${attr(alert.name || alert.code)} 的${title}">
        <span class="holding-alert-kicker">${icon(isMa ? "activity" : "target", 12)}<b>${title}</b><span>${esc(alert.time || "—")}</span></span>
        <span class="holding-alert-title">${esc(alert.name || alert.code)} <small>${esc(alert.code)}</small></span>
        <span class="holding-alert-event"><span>${esc(alert.label || "盘口异动")}${esc(extraText)}${esc(countText)}</span><em>${esc(priorityText)}</em></span>
        <span class="holding-alert-hint">点击查看持仓股票详情${icon("chevron", 12)}</span>
      </button>`;
    dock.appendChild(card);
    while (dock.children.length > 3) dock.removeChild(dock.firstChild);
    showSystemNotification(alert, {
      title: `${title} · ${alert.name || alert.code}`,
      tag: `lhb-holding-${kind}-${alert.code}-${alert.label || "alert"}`,
      kicker: title,
      dockId: "holding-alert-root",
    });
  }

  function processHoldingMaAlerts(data) {
    const items = Array.isArray(data && data.items) ? data.items : [];
    const codes = items.map((item) => String(item.code || "")).filter(Boolean).sort();
    const fingerprint = codes.join(",");
    const previous = state.holdingMaBaseline;
    const current = new Map();
    for (const code of codes) {
      const item = items.find((row) => String(row.code || "") === code);
      const before = previous && previous.get(code);
      if (before) current.set(code, before);
      const technical = item && item.technical;
      if (!item || !item.quote_available || item.quote_stale || !technical || technical.is_stale_quote) continue;
      const price = Number(technical.current_price ?? item.price);
      if (!Number.isFinite(price) || price <= 0) continue;
      const averages = Array.isArray(technical.moving_averages)
        ? technical.moving_averages
        : [];
      const positions = { ...(before && before.positions ? before.positions : {}) };
      const crossed = [];
      for (const period of [5, 10]) {
        const average = averages.find((entry) => Number(entry.period) === period);
        const value = Number(average && average.value);
        if (!Number.isFinite(value) || value <= 0) continue;
        const position = price >= value ? "above" : "below";
        const oldPosition = before && before.positions ? before.positions[period] : null;
        if (oldPosition && oldPosition !== position) {
          crossed.push({
            period,
            position,
            value,
            label: `${position === "above" ? "上穿" : "跌破"}${period}日均线`,
          });
        }
        positions[period] = position;
      }
      current.set(code, { name: item.name || code, positions });
      if (previous && fingerprint === state.holdingMaFingerprint && crossed.length) {
        const hasBreakdown = crossed.some((entry) => entry.position === "below");
        const timestamp = String(item.quote_timestamp || "");
        showHoldingAlert(
          {
            code,
            name: item.name || code,
            label: crossed.map((entry) => entry.label).join("、"),
            tone: hasBreakdown ? "down" : "up",
            priority: "high",
            priority_label: hasBreakdown ? "均线下破" : "均线上穿",
            time: timestamp.slice(11, 16) || "盘中",
          },
          "ma"
        );
      }
    }
    state.holdingMaBaseline = current;
    state.holdingMaFingerprint = fingerprint;
  }

  function processHoldingAlerts(data) {
    if (!data || data.partial) return;
    const current = new Map();
    for (const item of data.items || []) {
      const code = String(item.code || "");
      if (!code) continue;
      for (const tag of item.tags || []) {
        const key = `${code}|${tag.type_code || tag.label || ""}`;
        current.set(key, {
          count: num(tag.count),
          code,
          name: item.name || code,
          label: tag.label || "盘口异动",
          tone: tag.tone || item.latest_tone || "warn",
          time: tag.time || "",
          typeCode: tag.type_code || "",
          priority: tag.priority || item.priority || "medium",
          priorityRank: num(tag.priority_rank || (tag.priority === "high" ? 2 : 1)),
          priorityLabel: tag.priority_label || item.priority_label || "重点关注",
          direction: tag.direction || item.direction || "watch",
        });
      }
    }
    const total = Array.from(current.values()).reduce((sum, entry) => sum + entry.count, 0);
    const fingerprint = holdingAlertFingerprint(data);
    if (
      !state.holdingAlertBaseline ||
      state.holdingAlertBaselineFingerprint !== fingerprint
    ) {
      state.holdingAlertBaseline = current;
      state.holdingAlertBaselineFingerprint = fingerprint;
      state.holdingAlertBaselineTotal = total;
      clearHoldingAlerts();
      return;
    }
    if (state.holdingAlertBaselineTotal >= 50 && total < state.holdingAlertBaselineTotal * 0.5) {
      state.holdingAlertBaseline = current;
      state.holdingAlertBaselineTotal = total;
      clearHoldingAlerts();
      return;
    }

    const previous = state.holdingAlertBaseline;
    const groups = new Map();
    for (const [key, entry] of current) {
      const before = previous.get(key);
      const delta = entry.count - (before ? before.count : 0);
      if (delta <= 0) continue;
      const group = groups.get(entry.code) || {
        code: entry.code,
        name: entry.name,
        tags: [],
      };
      group.tags.push({ ...entry, delta });
      groups.set(entry.code, group);
    }
    const alerts = [];
    for (const group of groups.values()) {
      const tags = group.tags.sort(
        (a, b) =>
          b.priorityRank - a.priorityRank ||
          String(b.time).localeCompare(String(a.time)) ||
          b.delta - a.delta
      );
      const primary = tags[0];
      alerts.push({
        code: group.code,
        name: group.name,
        label: primary.label,
        tone: primary.tone,
        time: primary.time,
        delta: primary.delta,
        extra: tags.length - 1,
        newCount: tags.reduce((sum, tag) => sum + tag.delta, 0),
        priority: primary.priority,
        priorityRank: primary.priorityRank,
        priorityLabel: primary.priorityLabel,
        direction: primary.direction,
      });
    }
    alerts.sort(
      (a, b) =>
        b.priorityRank - a.priorityRank ||
        String(b.time).localeCompare(String(a.time))
    );
    for (const alert of alerts.slice(0, 2).reverse()) showHoldingAlert(alert);
    state.holdingAlertBaseline = current;
    state.holdingAlertBaselineTotal = total;
  }

  async function fetchHoldingAlerts(token) {
    state.holdingAlertLoading = true;
    try {
      const data = await api("/api/holdings/intraday-alerts");
      if (token !== state.holdingAlertToken || state.view !== "holdings") return;
      state.holdingAlertLoading = false;
      state.holdingAlertError = "";
      state.holdingAlertData = data;
      renderHoldingAlertsPanel();
      processHoldingAlerts(data);
    } catch (err) {
      if (token !== state.holdingAlertToken || state.view !== "holdings") return;
      state.holdingAlertLoading = false;
      state.holdingAlertError = err.message || "持仓重点异动暂时不可用";
      renderHoldingAlertsPanel();
    }
    if (token !== state.holdingAlertToken || state.view !== "holdings") return;
    state.holdingAlertTimer = setTimeout(() => {
      state.holdingAlertTimer = null;
      fetchHoldingAlerts(token);
    }, 30000);
  }

  function startHoldingAlertPolling() {
    stopHoldingAlertPolling();
    if (state.view !== "holdings") return;
    state.holdingAlertStarted = true;
    state.holdingAlertLoading = true;
    renderHoldingAlertsPanel();
    const token = state.holdingAlertToken;
    fetchHoldingAlerts(token);
  }

  function resetHoldingAlertPolling() {
    stopHoldingAlertPolling();
    state.holdingAlertData = null;
    state.holdingAlertError = "";
    state.holdingAlertBaseline = null;
    state.holdingAlertBaselineFingerprint = "";
    state.holdingAlertBaselineTotal = 0;
    clearHoldingAlerts();
    if (state.view === "holdings") startHoldingAlertPolling();
  }

  function stopHoldingsPolling() {
    if (state.holdingsTimer) clearTimeout(state.holdingsTimer);
    state.holdingsTimer = null;
    state.holdingsToken += 1;
  }

  function startHoldingsPolling() {
    if (state.holdingsTimer) clearTimeout(state.holdingsTimer);
    if (state.view !== "holdings") return;
    state.holdingsTimer = setTimeout(() => {
      state.holdingsTimer = null;
      refreshHoldingsData().catch(() => {});
    }, 30000);
  }

  async function refreshHoldingsData({ manual = false, intelligence = false } = {}) {
    if (state.view !== "holdings") return false;
    stopHoldingsPolling();
    const token = state.holdingsToken;
    state.holdingsRefreshing = true;
    try {
      const data = await api("/api/holdings");
      if (token !== state.holdingsToken || state.view !== "holdings") return false;
      state.holdings = data;
      state.loaded.holdings = true;
      state.viewError = null;
      state.viewLoading = false;
      renderHoldingsView();
      if (manual) {
        startHoldingAlertPolling();
        toast("持仓行情已刷新", "success", 2400);
      }
      if (manual || intelligence) startHoldingsIntelligence();
      return true;
    } catch (err) {
      if (token !== state.holdingsToken || state.view !== "holdings") return false;
      if (manual) toast(err.message || "刷新持仓失败", "error", 4200);
      return false;
    } finally {
      state.holdingsRefreshing = false;
      if (token === state.holdingsToken && state.view === "holdings") startHoldingsPolling();
    }
  }

  function holdingIntelligenceMap() {
    const map = new Map();
    const items =
      state.holdingIntelligence && Array.isArray(state.holdingIntelligence.items)
        ? state.holdingIntelligence.items
        : [];
    for (const item of items) {
      if (item && item.code) map.set(item.code, item);
    }
    return map;
  }

  function prioritizeHoldingConcepts(concepts) {
    const priorities = [
      "DeepSeek",
      "华为昇腾",
      "华为鲲鹏",
      "鸿蒙",
      "东数西算",
      "算力",
      "人工智能",
      "机器人",
      "信创",
      "芯片",
      "半导体",
      "低空经济",
      "商业航天",
      "固态电池",
      "创新药",
      "量子",
    ];
    return concepts
      .map((label, index) => {
        const lower = String(label).toLowerCase();
        const priorityIndex = priorities.findIndex((term) =>
          lower.includes(term.toLowerCase())
        );
        return { label, index, priorityIndex: priorityIndex < 0 ? 999 : priorityIndex };
      })
      .sort((a, b) => a.priorityIndex - b.priorityIndex || a.index - b.index)
      .map((item) => item.label);
  }

  function renderHoldingIntelligenceChips(item) {
    const entry = holdingIntelligenceMap().get(item.code);
    const concepts = entry && Array.isArray(entry.concepts) ? entry.concepts : [];
    const announcements =
      entry && Array.isArray(entry.announcements) ? entry.announcements : [];
    if (concepts.length) {
      const visible = prioritizeHoldingConcepts(concepts).slice(0, 3);
      return `
        <div class="holding-concept-line" aria-label="${attr(`${item.name || item.code} 所属概念`)}">
          ${visible
            .map(
              (concept) =>
                `<button class="holding-concept-chip" type="button" data-action="open-stock-intelligence" data-code="${attr(item.code)}" title="${attr(`查看 ${concept} 所属概念与公司公告`)}">${esc(concept)}</button>`
            )
            .join("")}
          <button class="holding-concept-more" type="button" data-action="open-stock-intelligence" data-code="${attr(item.code)}" title="${attr(`查看 ${item.name || item.code} 的全部概念与公司公告`)}">${concepts.length > 3 ? `全部 ${concepts.length}` : announcements.length ? `公告 ${announcements.length}` : "详情"}</button>
        </div>`;
    }
    if (state.holdingIntelligenceLoading) {
      return `<div class="holding-concept-line"><span class="holding-concept-state">概念加载中…</span></div>`;
    }
    const label = state.holdingIntelligenceError || (entry && entry.errors && entry.errors[0]);
    return `
      <div class="holding-concept-line">
        <button class="holding-concept-more" type="button" data-action="open-stock-intelligence" data-code="${attr(item.code)}" title="${attr(label || "查看所属概念与公司公告")}">${label ? "概念暂不可用" : "查看概念与公告"}</button>
      </div>`;
  }

  function stopHoldingsIntelligenceTimer() {
    if (state.holdingIntelligenceTimer) clearTimeout(state.holdingIntelligenceTimer);
    state.holdingIntelligenceTimer = null;
  }

  async function fetchHoldingsIntelligence(token) {
    try {
      const data = await api("/api/holdings/intelligence");
      if (token !== state.holdingIntelligenceToken || state.view !== "holdings") return;
      state.holdingIntelligence = data;
      state.holdingIntelligenceLoading = false;
      state.holdingIntelligenceError = "";
      renderHoldingsView();
    } catch (err) {
      if (token !== state.holdingIntelligenceToken || state.view !== "holdings") return;
      state.holdingIntelligenceLoading = false;
      state.holdingIntelligenceError = err.message || "概念与公告暂时不可用";
      renderHoldingsView();
    }
    if (token !== state.holdingIntelligenceToken || state.view !== "holdings") return;
    stopHoldingsIntelligenceTimer();
    state.holdingIntelligenceTimer = setTimeout(() => {
      state.holdingIntelligenceTimer = null;
      startHoldingsIntelligence();
    }, 300000);
  }

  function startHoldingsIntelligence() {
    stopHoldingsIntelligenceTimer();
    state.holdingIntelligenceToken += 1;
    if (state.view !== "holdings") return;
    state.holdingIntelligenceLoading = true;
    state.holdingIntelligenceError = "";
    const token = state.holdingIntelligenceToken;
    fetchHoldingsIntelligence(token);
  }

  function resetHoldingsIntelligence() {
    closeStockIntelligenceModal();
    stopHoldingsIntelligenceTimer();
    state.holdingIntelligenceToken += 1;
    state.holdingIntelligenceDetailToken += 1;
    state.holdingIntelligence = null;
    state.holdingIntelligenceLoading = false;
    state.holdingIntelligenceError = "";
    state.holdingIntelligenceDetail = null;
  }

  function currentStockDetailCode() {
    return state.drawer &&
      state.drawer.type === "stock" &&
      state.drawer.data &&
      state.drawer.data.stock
      ? state.drawer.data.stock.code
      : "";
  }

  function stopStockDetailIntelligenceTimer() {
    if (state.stockDetailIntelligenceTimer) {
      clearTimeout(state.stockDetailIntelligenceTimer);
    }
    state.stockDetailIntelligenceTimer = null;
  }

  function resetStockDetailIntelligence() {
    stopStockDetailIntelligenceTimer();
    state.stockDetailIntelligenceToken += 1;
    state.stockDetailIntelligence = null;
  }

  function renderStockDetailIntelligenceSlot() {
    const code = currentStockDetailCode();
    if (!code) return "";
    const current =
      state.stockDetailIntelligence && state.stockDetailIntelligence.code === code
        ? state.stockDetailIntelligence
        : null;
    const data = (current && current.data) || {};
    const concepts = Array.isArray(data.concepts) ? data.concepts : [];
    const announcements = Array.isArray(data.announcements) ? data.announcements : [];
    const errors = Array.isArray(data.errors) ? data.errors : [];
    if (concepts.length) {
      const visible = prioritizeHoldingConcepts(concepts).slice(0, 3);
      return `
        <div class="stock-detail-intel-line">
          <span class="stock-detail-intel-label">所属概念</span>
          <div class="holding-concept-line">
            ${visible
              .map(
                (concept) =>
                  `<button class="holding-concept-chip" type="button" data-action="open-stock-intelligence" data-code="${attr(code)}" title="${attr(`查看 ${concept} 所属概念与公司公告`)}">${esc(concept)}</button>`
              )
              .join("")}
            ${
              concepts.length > 3
                ? `<button class="holding-concept-more" type="button" data-action="open-stock-intelligence" data-code="${attr(code)}">全部 ${concepts.length}</button>`
                : ""
            }
            ${
              announcements.length
                ? `<button class="holding-concept-more" type="button" data-action="open-stock-intelligence" data-code="${attr(code)}">公告 ${announcements.length}</button>`
                : concepts.length <= 3
                  ? `<button class="holding-concept-more" type="button" data-action="open-stock-intelligence" data-code="${attr(code)}">详情</button>`
                  : ""
            }
          </div>
        </div>`;
    }
    if (current && current.loading) {
      return `
        <div class="stock-detail-intel-line">
          <span class="stock-detail-intel-label">所属概念</span>
          <span class="holding-concept-state">概念加载中…</span>
        </div>`;
    }
    const label =
      (current && current.error) ||
      errors[0] ||
      (announcements.length ? `最新 ${announcements.length} 条官方公告` : "");
    return `
      <div class="stock-detail-intel-line">
        <span class="stock-detail-intel-label">所属概念</span>
        <div class="holding-concept-line">
          <button class="holding-concept-more" type="button" data-action="open-stock-intelligence" data-code="${attr(code)}" title="${attr(label || "查看所属概念与公司公告")}">${label ? (announcements.length ? "概念暂不可用 · 查看公告" : "概念暂不可用") : "查看概念与公告"}</button>
        </div>
      </div>`;
  }

  async function fetchStockDetailIntelligence(code, token) {
    let data = null;
    let error = "";
    try {
      data = await api(`/api/stocks/${encodeURIComponent(code)}/intelligence`);
    } catch (err) {
      error =
        err.status === 404
          ? "服务版本尚未更新，请重启龙虎雷达后重试"
          : err.message || "概念与公告暂时不可用";
    }
    if (
      token !== state.stockDetailIntelligenceToken ||
      currentStockDetailCode() !== code
    ) {
      return;
    }
    const previous =
      state.stockDetailIntelligence && state.stockDetailIntelligence.code === code
        ? state.stockDetailIntelligence.data
        : null;
    state.stockDetailIntelligence = {
      code,
      data: data || previous || null,
      loading: false,
      error,
    };
    const slot = byId("stock-detail-intel-slot");
    if (slot) slot.innerHTML = renderStockDetailIntelligenceSlot();
    stopStockDetailIntelligenceTimer();
    state.stockDetailIntelligenceTimer = setTimeout(() => {
      state.stockDetailIntelligenceTimer = null;
      if (
        token === state.stockDetailIntelligenceToken &&
        currentStockDetailCode() === code
      ) {
        startStockDetailIntelligence(code, { preserve: true });
      }
    }, 300000);
  }

  function startStockDetailIntelligence(code, { preserve = false } = {}) {
    stopStockDetailIntelligenceTimer();
    if (!code || currentStockDetailCode() !== code) return;
    const previous =
      preserve &&
      state.stockDetailIntelligence &&
      state.stockDetailIntelligence.code === code
        ? state.stockDetailIntelligence.data
        : null;
    state.stockDetailIntelligenceToken += 1;
    const token = state.stockDetailIntelligenceToken;
    state.stockDetailIntelligence = {
      code,
      data: previous,
      loading: true,
      error: "",
    };
    const slot = byId("stock-detail-intel-slot");
    if (slot) slot.innerHTML = renderStockDetailIntelligenceSlot();
    fetchStockDetailIntelligence(code, token);
  }

  function safeExternalHttpsUrl(value) {
    try {
      const url = new URL(String(value || ""));
      const official =
        url.protocol === "https:" &&
        url.hostname === "static.cninfo.com.cn" &&
        /^\/finalpage\/\d{4}-\d{2}-\d{2}\/\d+\.pdf$/i.test(url.pathname);
      return official ? url.href : "";
    } catch (_err) {
      return "";
    }
  }

  function closeStockIntelligenceModal() {
    if (!state.holdingIntelligenceDetail) return;
    state.holdingIntelligenceDetail = null;
    state.holdingIntelligenceDetailToken += 1;
    const root = byId("modal-root");
    if (root && !state.phoneInfo) root.innerHTML = "";
    if (
      !state.drawer &&
      !state.authRequired &&
      !state.phoneInfo &&
      !state.holdingEditor &&
      !state.holdingImport
    ) {
      document.body.classList.remove("no-scroll");
    }
  }

  function renderStockIntelligenceModal() {
    const current = state.holdingIntelligenceDetail;
    if (!current) return;
    const root = byId("modal-root");
    if (!root) return;
    const data = current.data || {};
    const concepts = Array.isArray(data.concepts) ? data.concepts : [];
    const points = Array.isArray(data.profile_points) ? data.profile_points : [];
    const announcements = Array.isArray(data.announcements) ? data.announcements : [];
    const errors = Array.isArray(data.errors) ? data.errors : [];
    const name = data.name || current.name || current.code;
    const meta = [
      data.industry ? `行业 ${data.industry}` : "",
      data.region || "",
      concepts.length ? `${concepts.length} 个概念` : "",
      announcements.length ? `${announcements.length} 条公告` : "",
    ].filter(Boolean);
    const conceptHtml = concepts.length
      ? `<div class="stock-intel-concept-cloud">${concepts
          .map((concept) => `<span class="stock-intel-concept">${esc(concept)}</span>`)
          .join("")}</div>`
      : `<div class="stock-intel-empty">${current.loading ? "正在加载概念信息…" : "暂未取得概念分类。"}</div>`;
    let profileHtml = "";
    if (points.length) {
      profileHtml = `<div class="stock-intel-points">${points
        .map(
          (point) => `
            <article class="stock-intel-point">
              <div class="stock-intel-point-meta">${esc(point.category || "业务说明")}</div>
              <h3>${esc(point.title || point.category || "业务说明")}</h3>
              <p>${esc(point.content || "")}</p>
            </article>`
        )
        .join("")}</div>`;
    } else if (current.loading) {
      profileHtml = `<div class="stock-intel-loading"><span class="loading-dot"></span>正在加载主营业务与竞争力说明…</div>`;
    } else {
      profileHtml = `<div class="stock-intel-empty">暂未取得业务说明。</div>`;
    }
    const announcementRows = announcements
      .map((announcement) => {
        const url = safeExternalHttpsUrl(announcement.url);
        if (!url) return "";
        return `
          <a class="stock-intel-announcement" href="${attr(url)}" target="_blank" rel="noopener noreferrer">
            <span class="stock-intel-announcement-main">
              <b>${esc(announcement.title || "公司公告")}</b>
              <small>${esc(announcement.date || "日期未知")} · 巨潮资讯网官方原文</small>
            </span>
            ${icon("external", 14)}
          </a>`;
      })
      .join("");
    root.innerHTML = `
      <div class="modal-overlay" data-action="close-stock-intelligence" role="presentation"></div>
      <section class="modal-card stock-intel-modal" role="dialog" aria-modal="true" aria-labelledby="stock-intel-title">
        <div class="modal-head">
          <div>
            <div class="drawer-kicker">CONCEPT & OFFICIAL FILINGS</div>
            <h2 class="modal-title" id="stock-intel-title">${esc(name)} <span class="stock-intel-code">${esc(current.code)}</span></h2>
            <div class="stock-intel-meta">${meta.map((part) => `<span>${esc(part)}</span>`).join("")}</div>
          </div>
          <button class="icon-btn" type="button" data-action="close-stock-intelligence" aria-label="关闭概念与公告">${icon("close", 16)}</button>
        </div>
        <div class="modal-body stock-intel-body">
          ${current.error ? `<div class="stock-intel-warning">${esc(current.error)}</div>` : ""}
          ${errors.length ? `<div class="stock-intel-warning">${esc(errors.join("；"))}；已显示可用内容。</div>` : ""}
          <section class="stock-intel-section">
            <div class="stock-intel-section-head">
              <h3>所属概念</h3>
              <span>东方财富分类</span>
            </div>
            ${conceptHtml}
          </section>
          <section class="stock-intel-section">
            <div class="stock-intel-section-head">
              <h3>主营业务与竞争力</h3>
              <span>公司 F10 资料，非实时新闻</span>
            </div>
            ${profileHtml}
          </section>
          <section class="stock-intel-section">
            <div class="stock-intel-section-head">
              <h3>最新公司公告</h3>
              <span>点击打开巨潮资讯网 PDF 原文</span>
            </div>
            ${announcementRows || `<div class="stock-intel-empty">${current.loading ? "正在加载公司公告…" : "最近没有可展示的公司公告。"}</div>`}
          </section>
          <p class="stock-intel-disclaimer">${esc(data.disclaimer || "信息来自公开披露渠道，不构成投资建议。")}</p>
        </div>
      </section>`;
  }

  async function fetchStockIntelligence(code, token) {
    try {
      const data = await api(`/api/stocks/${encodeURIComponent(code)}/intelligence`);
      if (
        token !== state.holdingIntelligenceDetailToken ||
        !state.holdingIntelligenceDetail ||
        state.holdingIntelligenceDetail.code !== code
      ) {
        return;
      }
      state.holdingIntelligenceDetail = {
        code,
        name:
          data.name && data.name !== code
            ? data.name
            : state.holdingIntelligenceDetail.name || code,
        loading: false,
        error: "",
        data,
      };
      renderStockIntelligenceModal();
    } catch (err) {
      if (
        token !== state.holdingIntelligenceDetailToken ||
        !state.holdingIntelligenceDetail ||
        state.holdingIntelligenceDetail.code !== code
      ) {
        return;
      }
      state.holdingIntelligenceDetail.loading = false;
      state.holdingIntelligenceDetail.error =
        err.status === 404
          ? "服务版本尚未更新，请重启龙虎雷达后重试"
          : err.message || "概念与公告暂时不可用";
      renderStockIntelligenceModal();
    }
  }

  function openStockIntelligence(code) {
    const holding =
      state.holdings && (state.holdings.items || []).find((item) => item.code === code);
    const entry = holdingIntelligenceMap().get(code);
    const detailEntry =
      state.stockDetailIntelligence && state.stockDetailIntelligence.code === code
        ? state.stockDetailIntelligence.data
        : null;
    const drawerStock =
      state.drawer &&
      state.drawer.type === "stock" &&
      state.drawer.data &&
      state.drawer.data.stock &&
      state.drawer.data.stock.code === code
        ? state.drawer.data.stock
        : null;
    const name =
      (drawerStock && drawerStock.name) ||
      (detailEntry && detailEntry.name) ||
      (holding && holding.name) ||
      (entry && entry.name) ||
      code;
    state.holdingIntelligenceDetailToken += 1;
    const token = state.holdingIntelligenceDetailToken;
    state.holdingIntelligenceDetail = {
      code,
      name,
      loading: !detailEntry,
      error: "",
      data: detailEntry
        ? { ...detailEntry, name: detailEntry.name || name }
        : entry
        ? {
            ...entry,
            boards: [],
            profile_points: [],
            partial: false,
            disclaimer: "",
          }
        : {
            code,
            name,
            industry: "",
            region: "",
            concepts: [],
            announcements: [],
            profile_points: [],
            errors: [],
            disclaimer: "",
          },
    };
    document.body.classList.add("no-scroll");
    renderStockIntelligenceModal();
    fetchStockIntelligence(code, token);
  }

  function holdingSignalChips(item) {
    const chips = [];
    if (item.quote_stale) {
      chips.push(`<span class="chip chip-neutral" title="${attr(`行情时间 ${item.quote_timestamp || "—"}`)}">上一交易日</span>`);
    }
    const flowText =
      item.main_net !== null && item.main_net !== undefined
        ? `，主力净额 ${fmtMoney(item.main_net, { signed: true })}`
        : "";
    if (item.signal === "sell") {
      chips.push(`<span class="chip chip-green" title="${attr(`冲高回落且主力净流出${flowText}`)}">卖出提示</span>`);
    } else if (item.signal === "buy") {
      chips.push(`<span class="chip chip-red" title="${attr(`强势冲高且主力净流入${flowText}`)}">买入提示</span>`);
    } else if (item.structure === "sell") {
      chips.push(`<span class="chip chip-gold" title="价格形态冲高回落，但资金流尚未确认">冲高回落</span>`);
    } else if (item.structure === "buy") {
      chips.push(`<span class="chip chip-gold" title="价格形态强势冲高，但资金流尚未确认">强势冲高</span>`);
    }
    return chips.join("");
  }

  function renderHoldingRow(item) {
    const changeTone = trendClass(item.change_pct);
    const price = item.quote_available ? fmtPrice(item.price) : "—";
    const change = item.change_pct === null || item.change_pct === undefined ? "—" : fmtPct(item.change_pct);
    const review = item.review && typeof item.review === "object" ? item.review : {};
    const verdictKey = ["hold", "watch", "caution", "exit"].includes(review.key) ? review.key : "watch";
    const verdictLabel = review.label || "持有观察";
    const reasons = Array.isArray(review.reasons) ? review.reasons : [];
    const reasonTones = ["positive", "neutral", "caution", "risk"];
    const reasonHtml = reasons
      .slice(0, 3)
      .map(
        (reason) =>
          `<span class="holding-reason is-${reasonTones.includes(reason.tone) ? reason.tone : "neutral"}">${esc(reason.text || "")}</span>`
      )
      .join("");
    const advice = review.advice || "";
    return `
      <div class="holding-row ${item.quote_available ? "" : "is-unpriced"} holding-row-${verdictKey}">
        <div class="holding-cell holding-stock" data-label="股票">
          <button class="holding-stock-link" type="button" data-action="open-stock" data-code="${attr(item.code)}" aria-label="查看 ${attr(item.name || item.code)} 的股票详情">
            <span class="holding-name">${esc(item.name || item.code)}</span>
            <span class="holding-stock-code">${esc(item.code)}</span>
          </button>
          <span class="holding-stock-meta">${holdingSignalChips(item)}</span>
          ${renderHoldingIntelligenceChips(item)}
        </div>
        <div class="holding-cell holding-price" data-label="现价 / 今日">
          <b>${price}</b>
          <span class="${changeTone}">${change}</span>
        </div>
        <div class="holding-cell holding-review-cell" data-label="持有判断">
          <div class="holding-review is-${verdictKey}" title="${attr(advice)}">
            <div class="holding-review-head">
              <span class="holding-verdict-badge is-${verdictKey}">${esc(verdictLabel)}</span>
              <span class="holding-review-score">评分 ${num(review.score)}</span>
            </div>
            <div class="holding-review-reasons">${reasonHtml || `<span class="holding-reason is-neutral">${esc(review.summary || "暂无明确方向信号，暂以观察为主")}</span>`}</div>
            <span class="holding-review-advice">${esc(advice)}</span>
          </div>
        </div>
        <div class="holding-cell holding-alert-cell-wrap" data-label="盘中提醒" data-holding-row-alert="${attr(item.code)}">${renderHoldingRowAlertHtml(item.code)}</div>
        <div class="holding-cell holding-actions" data-label="操作">
          <button class="holding-icon-btn" type="button" data-action="edit-holding" data-code="${attr(item.code)}" title="修改 ${attr(item.name || item.code)} 的持仓" aria-label="修改 ${attr(item.name || item.code)} 的持仓">${icon("edit", 14)}</button>
          <button class="holding-icon-btn is-danger" type="button" data-action="delete-holding" data-code="${attr(item.code)}" title="删除 ${attr(item.name || item.code)} 的持仓" aria-label="删除 ${attr(item.name || item.code)} 的持仓">${icon("trash", 14)}</button>
        </div>
      </div>`;
  }

  function renderLimitUpItem(item, tabKey) {
    const pct = item.change_pct === null || item.change_pct === undefined ? "—" : fmtPct(item.change_pct);
    const auctionPct = item.auction_change_pct === null || item.auction_change_pct === undefined ? "—" : fmtPct(item.auction_change_pct);
    const main = tabKey === "sprint"
      ? `${item.distance_pct ?? "—"}% 距涨停`
      : tabKey === "auction"
        ? `竞价 ${auctionPct}`
        : item.board_label || item.limit_stats || item.sector || "—";
    return `
      <div class="limit-up-row">
        <button class="limit-up-row-open" type="button" data-action="open-stock" data-code="${attr(item.code)}" aria-label="查看${attr(item.name || item.code)}详情">
          <span class="limit-up-stock"><b>${esc(item.name || item.code)}</b><span><code>${esc(item.code)}</code>${item.sector ? ` · ${esc(item.sector)}` : ""}</span></span>
        </button>
        <div class="limit-up-price"><b>${item.price == null ? "—" : fmtPrice(item.price)}</b><span class="${trendClass(item.change_pct)}">${pct}</span></div>
        <div class="limit-up-main"><b>${esc(main)}</b><span>${tabKey === "zt" ? `封单 ${fmtMoney(item.seal_fund)}` : tabKey === "zb" ? `炸板 ${num(item.broken_count)} 次` : `成交 ${fmtMoney(item.amount)}`}</span></div>
        <div class="limit-up-meta"><span>${item.first_seal_time ? `首次 ${esc(item.first_seal_time)}` : "实时"}</span><span>${item.turnover == null ? "换手 —" : `换手 ${num(item.turnover).toFixed(2)}%`}</span></div>
      </div>`;
  }

  function renderLimitUpView() {
    const data = state.limitUp || {};
    const tabs = data.tabs && typeof data.tabs === "object" ? data.tabs : {};
    const tabKeys = ["auction", "zt", "sprint", "lianban", "zb", "qs"];
    const active = tabKeys.includes(state.limitUpTab) ? state.limitUpTab : "auction";
    const tab = tabs[active] || { label: active, count: 0, items: [] };
    const items = Array.isArray(tab.items) ? tab.items : [];
    const dateText = data.date || "—";
    const tabHtml = tabKeys.map((key) => {
      const current = tabs[key] || { label: key, count: 0 };
      return `<button class="limit-up-tab ${key === active ? "is-active" : ""}" type="button" data-action="limit-up-tab" data-tab="${attr(key)}">${esc(current.label)} <b>${num(current.count)}</b></button>`;
    }).join("");
    const rows = items.length ? items.map((item) => renderLimitUpItem(item, active)).join("") : `<div class="mini-empty">当前分类暂无数据。</div>`;
    const main = byId("main");
    if (!main) return;
    main.innerHTML = `
      <div class="view limit-up-view">
        <div class="page-head">
          <div class="page-head-main">
            <div class="page-kicker">LIMIT-UP RADAR</div>
            <h1 class="page-title">打板</h1>
            <p class="page-desc">按竞价、涨停板、冲刺涨停、连板池、炸板池和强势股池观察当日短线情绪，功能对齐通达信“打板”页的核心盘面视角。</p>
            <div class="page-meta-line"><span class="meta-chip">数据日 <b>${esc(dateText)}</b></span><span class="meta-chip">更新于 <b>${esc(data.generated_at || "—")}</b></span><span class="meta-chip">${data.is_today ? "盘中实时" : "历史回看"}</span></div>
          </div>
          <div class="page-head-actions"><button class="btn" type="button" data-action="refresh-limit-up">${icon("refresh", 14)}刷新</button></div>
        </div>
        <section class="panel limit-up-panel">
          <div class="limit-up-tabs">${tabHtml}</div>
          <div class="limit-up-head"><span>股票</span><span>现价 / 涨跌</span><span>核心指标</span><span>盘面信息</span></div>
          <div class="limit-up-list">${rows}</div>
          <div class="suggestion-foot">${esc(data.note || "")} ${esc(data.disclaimer || "")}</div>
        </section>
      </div>`;
  }

  function renderHoldingsView() {
    const main = byId("main");
    const data = state.holdings;
    if (!main) return;
    if (!data) {
      main.innerHTML = renderNoDataView();
      return;
    }
    processHoldingMaAlerts(data);
    const summary = data.summary || {};
    const items = Array.isArray(data.items) ? data.items : [];
    const count = items.length;
    const observations =
      data.analysis && Array.isArray(data.analysis.observations) ? data.analysis.observations : [];
    const generated = data.generated_at ? fmtTimestamp(data.generated_at) : "—";
    const head = `
      <div class="page-head">
        <div class="page-head-main">
          <div class="page-kicker">MY PORTFOLIO</div>
          <h1 class="page-title">我的持仓</h1>
          <p class="page-desc">只看股票是否还值得继续持有：结合盘口结构、主力资金流与日线技术指标给出持有判断，并在盘中出现急拉、跳水、涨跌停开板等异动时重点提醒；持仓数据仅保存在本机。</p>
          <div class="page-meta-line">
            <span class="meta-chip">共 <b>${count}</b> 只</span>
            <span class="meta-chip">行情截至 <b>${esc(generated)}</b></span>
            <span class="meta-chip">每 30 秒自动刷新</span>
          </div>
        </div>
        <div class="page-head-actions">
          <button class="btn" type="button" data-action="refresh-holdings">${icon("refresh", 14)}刷新行情</button>
          <button class="btn" type="button" data-action="open-holding-import">${icon("image", 14)}截图同步</button>
          <button class="btn btn-primary" type="button" data-action="open-holding-editor">${icon("plus", 14)}添加持仓</button>
        </div>
      </div>`;
    if (!count) {
      main.innerHTML = `
        <div class="view holdings-view">
          ${head}
          <section class="panel empty-state">
            <div class="empty-icon">${icon("target", 25)}</div>
            <h2 class="empty-title">还没有录入持仓</h2>
            <p class="empty-text">搜索并选择要关注的股票名称即可添加，不需要录入股数或成本；这里会分析是否还值得继续持有，并在盘中异动时重点提醒。</p>
            <div class="empty-actions">
              <button class="btn btn-primary" type="button" data-action="open-holding-editor">${icon("plus", 14)}添加第一笔持仓</button>
              <button class="btn" type="button" data-action="open-holding-import">${icon("image", 14)}通过截图同步</button>
            </div>
          </section>
        </div>`;
      return;
    }
    const reviewCounts = summary.review_counts || {};
    const holdCount = num(reviewCounts.hold);
    const watchCount = num(reviewCounts.watch);
    const cautionCount = num(reviewCounts.caution);
    const exitCount = num(reviewCounts.exit);
    const stats = `
      <div class="stat-grid holdings-stats">
        ${statCard("layers", "", "持仓股票", `${count} 只`, `已获取 ${num(data.priced_count)} 只实时行情`)}
        ${statCard("target", "is-red", "继续持有", `${holdCount} 只`, `另有 ${watchCount} 只持有观察`, "is-up")}
        ${statCard("activity", "", "谨慎持有", `${cautionCount} 只`, "信号转弱，需重点盯盘", "")}
        ${statCard("alert", "is-green", "考虑退出", `${exitCount} 只`, "触发风险信号，优先复核", "is-down")}
      </div>`;
    const rows = items.map(renderHoldingRow).join("");
    const verdictMeta = [
      { key: "hold", label: "继续持有", tone: "is-positive" },
      { key: "watch", label: "持有观察", tone: "is-neutral" },
      { key: "caution", label: "谨慎持有", tone: "is-caution" },
      { key: "exit", label: "考虑退出", tone: "is-risk" },
    ];
    const mix = verdictMeta
      .map((meta) => {
        const value = num(reviewCounts[meta.key]);
        const width = count ? Math.min(100, Math.max(0, (value / count) * 100)) : 0;
        return `
          <div class="holding-mix-row holding-verdict-row ${meta.tone}">
            <span class="holding-mix-name">${esc(meta.label)}</span>
            <span class="holding-mix-bar"><i style="width:${width}%"></i></span>
            <b>${value} 只</b>
          </div>`;
      })
      .join("");
    const notes = observations.length
      ? `<ul class="holding-note-list">${observations.map((text) => `<li>${esc(text)}</li>`).join("")}</ul>`
      : `<div class="mini-empty">暂无可进一步分析的持有风险或结构提示。</div>`;
    const footParts = [];
    if (num(data.unpriced_count)) footParts.push(`${num(data.unpriced_count)} 只持仓暂无实时行情，现价与持有判断暂未计算。`);
    if (num(data.flow_failure_count)) footParts.push(`${num(data.flow_failure_count)} 只持仓的主力资金流数据暂不可用，相关买卖信号未计算。`);
    if (num(data.technical_failure_count)) footParts.push(`${num(data.technical_failure_count)} 只持仓的日线技术指标暂不可用，持有判断仅按盘口与资金流计算。`);
    if (data.quote_error) footParts.push(data.quote_error);
    main.innerHTML = `
      <div class="view holdings-view">
        ${head}
        ${stats}
        <section class="panel holding-alerts-panel" id="holding-alerts-panel"></section>
        <section class="panel holdings-panel">
          <div class="panel-head">
            <div>
              <div class="panel-kicker">POSITIONS</div>
              <h2 class="panel-title">持仓明细</h2>
              <p class="panel-sub">按“持有判断”从最需要关注到最稳健排序；判断综合盘口结构、主力资金流和日线技术指标，仅作研究参考，不构成投资建议。</p>
            </div>
            <span class="section-count">${count} 只</span>
          </div>
          <div class="holding-head">
            <span>股票</span><span>现价 / 今日</span><span>持有判断</span><span>盘中提醒</span><span>操作</span>
          </div>
          <div class="holding-list">${rows}</div>
          <div class="suggestion-foot">${esc(data.disclaimer || "持有判断基于公开行情与规则化指标，仅作研究参考，不构成投资建议。")} ${footParts.length ? esc(footParts.join(" ")) : ""} 数据来源：${esc(data.source || "腾讯证券 + 新浪财经")}。</div>
        </section>
        <section class="panel holdings-analysis-panel">
          <div class="panel-head">
            <div>
              <div class="panel-kicker">PORTFOLIO NOTES</div>
              <h2 class="panel-title">组合观察</h2>
              <p class="panel-sub">持有判断分布与规则化盘口信号，帮助你快速定位最需要关注的持仓。</p>
            </div>
            <span class="section-count">共 ${count} 只</span>
          </div>
          <div class="holdings-insights">
            <div class="holding-insight-card">
              <div class="holding-insight-title">持有判断分布</div>
              <div class="holding-mix-list">${mix}</div>
            </div>
            <div class="holding-insight-card">
              <div class="holding-insight-title">观察要点</div>
              ${notes}
            </div>
          </div>
        </section>
      </div>`;
    renderHoldingAlertsPanel();
  }

  function holdingSearchResultsHtml(editor) {
    if (!editor.dropdownOpen) return "";
    if (editor.searchLoading) return `<div class="holding-search-empty">正在搜索…</div>`;
    if (editor.searchError) return `<div class="holding-search-empty is-error">${esc(editor.searchError)}</div>`;
    const results = Array.isArray(editor.results) ? editor.results : [];
    if (!results.length) {
      if (!String(editor.query || "").trim()) return "";
      return `<div class="holding-search-empty">未找到匹配的 A 股，请换一个关键词。</div>`;
    }
    return results
      .map(
        (item) => `
          <button class="holding-search-option" type="button" data-action="pick-holding-stock" data-code="${attr(item.code)}" data-name="${attr(item.name)}">
            <span class="holding-search-option-name">${esc(item.name)}</span>
            <span class="holding-search-option-code">${esc(item.code)}</span>
          </button>`
      )
      .join("");
  }

  function renderHoldingSearchBox() {
    const editor = state.holdingEditor;
    const resultsEl = byId("holding-search-results");
    if (editor && resultsEl) resultsEl.innerHTML = holdingSearchResultsHtml(editor);
    const pickedEl = byId("holding-search-picked");
    if (editor && pickedEl) {
      pickedEl.innerHTML = editor.code
        ? `已选：<b>${esc(editor.name || editor.code)}</b> <code>${esc(editor.code)}</code>`
        : "支持中文名称、拼音或 6 位代码搜索；只需选择股票，不需要填写成本和股数。";
    }
  }

  function renderHoldingEditor() {
    const editor = state.holdingEditor;
    if (!editor) return;
    const root = byId("modal-root");
    if (!root) return;
    const editing = editor.mode === "edit";
    const title = editing ? `修改持仓${editor.name ? ` · ${esc(editor.name)}` : ""}` : "添加持仓";
    root.innerHTML = `
      <div class="modal-overlay" data-action="close-holding-editor" role="presentation"></div>
      <section class="modal-card holding-modal" role="dialog" aria-modal="true" aria-labelledby="holding-editor-title">
        <div class="modal-head">
          <div>
            <div class="drawer-kicker">PORTFOLIO POSITION</div>
            <h2 class="modal-title" id="holding-editor-title">${title}</h2>
          </div>
          <button class="icon-btn" type="button" data-action="close-holding-editor" aria-label="关闭持仓编辑">${icon("close", 16)}</button>
        </div>
        <div class="modal-body">
          <form class="holding-form" data-holding-form autocomplete="off">
            <div class="holding-form-grid">
              <label class="holding-field holding-search-field">
                <span>股票名称 / 代码</span>
                <input id="holding-search" name="query" type="text" autocomplete="off" data-holding-search value="${attr(editor.query || "")}" placeholder="输入股票名称、拼音或代码，例如 海能达" required />
                <div class="holding-search-results" id="holding-search-results">${holdingSearchResultsHtml(editor)}</div>
              </label>
            </div>
            <p class="holding-search-picked" id="holding-search-picked"></p>
            <p class="holding-form-hint">持仓只记录股票本身，不需要填写成本和股数；同一股票只保留一条记录。页面只关注是否还值得继续持有以及盘中异动提醒，数据保存在本机。</p>
            <p class="holding-form-error" id="holding-form-error" role="alert" hidden></p>
            <div class="holding-form-actions">
              <button class="btn" type="button" data-action="close-holding-editor">取消</button>
              <button class="btn btn-primary" type="submit">${editing ? "保存修改" : "添加持仓"}</button>
            </div>
          </form>
        </div>
      </section>`;
    renderHoldingSearchBox();
    const target = byId("holding-search");
    if (target) {
      try {
        target.focus({ preventScroll: true });
      } catch (_err) {
        /* ignore */
      }
    }
  }

  async function runHoldingSearch(query) {
    const editor = state.holdingEditor;
    if (!editor) return;
    const clean = String(query || "").trim();
    const token = ++state.holdingSearchToken;
    if (!clean) {
      editor.results = [];
      editor.searchLoading = false;
      editor.searchError = "";
      renderHoldingSearchBox();
      return;
    }
    editor.searchLoading = true;
    editor.searchError = "";
    renderHoldingSearchBox();
    try {
      const data = await api(`/api/stock-search?q=${encodeURIComponent(clean)}&limit=8`);
      if (token !== state.holdingSearchToken || !state.holdingEditor) return;
      editor.searchLoading = false;
      editor.results = Array.isArray(data.items) ? data.items : [];
      renderHoldingSearchBox();
    } catch (err) {
      if (token !== state.holdingSearchToken || !state.holdingEditor) return;
      editor.searchLoading = false;
      editor.searchError = err.message || "股票搜索暂时不可用";
      renderHoldingSearchBox();
    }
  }

  function openHoldingEditor(code = null) {
    const editing = code
      ? state.holdings && (state.holdings.items || []).find((item) => item.code === code)
      : null;
    if (code && !editing) {
      toast("未找到该持仓记录，请先刷新", "error", 3600);
      return;
    }
    if (state.holdingSearchTimer) clearTimeout(state.holdingSearchTimer);
    state.holdingSearchTimer = null;
    state.holdingSearchToken += 1;
    const query = editing ? editing.name || editing.code : "";
    state.holdingEditor = {
      mode: editing ? "edit" : "add",
      code: editing ? editing.code : "",
      name: editing ? editing.name || "" : "",
      query,
      selectedQuery: query,
      results: [],
      searchLoading: false,
      searchError: "",
      dropdownOpen: false,
    };
    state.holdingSaving = false;
    document.body.classList.add("no-scroll");
    renderHoldingEditor();
  }

  function closeHoldingEditor() {
    if (state.holdingSaving) return;
    if (state.holdingSearchTimer) clearTimeout(state.holdingSearchTimer);
    state.holdingSearchTimer = null;
    state.holdingSearchToken += 1;
    state.holdingEditor = null;
    const root = byId("modal-root");
    if (root && !state.phoneInfo) root.innerHTML = "";
    if (!state.drawer && !state.authRequired && !state.phoneInfo) {
      document.body.classList.remove("no-scroll");
    }
  }

  async function submitHoldingForm(form) {
    if (state.holdingSaving || !state.holdingEditor) return;
    const errorEl = form.querySelector("#holding-form-error");
    const showError = (message) => {
      if (!errorEl) return;
      errorEl.hidden = false;
      errorEl.textContent = message;
    };
    if (errorEl) errorEl.hidden = true;
    const editor = state.holdingEditor;
    const rawQuery = String(form.querySelector('[name="query"]')?.value || "").trim();
    if (!rawQuery) {
      showError("请输入股票名称或 6 位代码。");
      return;
    }
    let code = "";
    let name = "";
    if (/^\d{6}$/.test(rawQuery)) {
      code = rawQuery;
      name = editor.name && editor.query === editor.selectedQuery ? editor.name : "";
    } else if (editor.code && rawQuery === editor.selectedQuery) {
      code = editor.code;
      name = editor.name || "";
    } else {
      const buttonBusy = form.querySelector('button[type="submit"]');
      if (buttonBusy) {
        buttonBusy.disabled = true;
        buttonBusy.textContent = "匹配中…";
      }
      try {
        const data = await api(`/api/stock-search?q=${encodeURIComponent(rawQuery)}&limit=8`);
        const items = Array.isArray(data.items) ? data.items : [];
        const exact = items.find((item) => item.name === rawQuery || item.code === rawQuery);
        if (exact) {
          code = exact.code;
          name = exact.name;
        } else if (items.length === 1) {
          code = items[0].code;
          name = items[0].name;
        } else {
          if (state.holdingEditor) {
            state.holdingEditor.results = items;
            state.holdingEditor.dropdownOpen = true;
            state.holdingEditor.searchLoading = false;
            state.holdingEditor.searchError = "";
            renderHoldingSearchBox();
          }
          if (buttonBusy) {
            buttonBusy.disabled = false;
            buttonBusy.textContent = editor.mode === "edit" ? "保存修改" : "添加持仓";
          }
          showError(items.length ? "匹配到多只股票，请从下拉建议中选择。" : "未找到该股票，请检查名称或改用 6 位代码。");
          return;
        }
      } catch (err) {
        if (buttonBusy) {
          buttonBusy.disabled = false;
          buttonBusy.textContent = editor.mode === "edit" ? "保存修改" : "添加持仓";
        }
        showError(err.message || "股票搜索暂时不可用，请稍后重试。");
        return;
      }
    }
    if (!/^\d{6}$/.test(code)) {
      showError("未能识别股票代码，请从下拉建议中选择。");
      return;
    }
    const button = form.querySelector('button[type="submit"]');
    if (button) {
      button.disabled = true;
      button.textContent = "保存中…";
    }
    state.holdingSaving = true;
    try {
      const result = await api("/api/holdings", {
        method: "POST",
        body: { code, name: name || undefined },
      });
      state.holdingSaving = false;
      closeHoldingEditor();
      toast(result.created ? "持仓已添加" : "持仓已更新", "success", 3000);
      const refreshed = await refreshHoldingsData({ intelligence: true });
      if (!refreshed) toast("持仓已保存，但行情暂时无法刷新，稍后自动重试。", "info", 4600);
      resetHoldingAlertPolling();
    } catch (err) {
      state.holdingSaving = false;
      if (button) {
        button.disabled = false;
        button.textContent = state.holdingEditor && state.holdingEditor.mode === "edit" ? "保存修改" : "添加持仓";
      }
      if (state.holdingEditor) showError(err.message || "保存失败，请重试");
      else toast(err.message || "保存失败，请重试", "error", 4200);
    }
  }

  async function deleteHolding(code) {
    if (!code) return;
    const item = state.holdings && (state.holdings.items || []).find((entry) => entry.code === code);
    const label = item ? `${item.name || item.code}（${code}）` : code;
    if (!window.confirm(`删除 ${label} 的持仓记录？此操作不可恢复。`)) return;
    try {
      await api("/api/holdings/delete", { method: "POST", body: { code } });
      toast("持仓记录已删除", "success", 2800);
      await refreshHoldingsData({ intelligence: true });
      resetHoldingAlertPolling();
    } catch (err) {
      toast(err.message || "删除持仓失败", "error", 4200);
    }
  }

  function readHoldingFileAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("无法读取截图文件"));
      reader.readAsDataURL(file);
    });
  }

  function loadHoldingScreenshotImage(src) {
    return new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error("无法解码截图，请确认图片格式"));
      image.src = src;
    });
  }

  async function prepareHoldingScreenshot(file) {
    const name = String(file.name || "");
    const type = String(file.type || "");
    if (!type.startsWith("image/") && !/\.(png|jpe?g|bmp|webp)$/i.test(name)) {
      throw new Error("请选择图片格式的持仓截图");
    }
    if (file.size > 30_000_000) throw new Error("截图文件过大，请压缩到 30MB 以内");
    const source = await readHoldingFileAsDataUrl(file);
    const image = await loadHoldingScreenshotImage(source);
    const width = image.naturalWidth || image.width;
    const height = image.naturalHeight || image.height;
    if (!width || !height) throw new Error("截图尺寸无效");
    const longEdge = Math.max(width, height);
    let scale = 1;
    if (longEdge > 2800) scale = 2800 / longEdge;
    else if (longEdge < 1200) scale = Math.min(2, 2800 / longEdge);
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    const context = canvas.getContext("2d");
    if (!context) throw new Error("浏览器无法处理这张截图");
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.imageSmoothingEnabled = true;
    context.imageSmoothingQuality = "high";
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/jpeg", 0.94);
  }

  function openHoldingImport() {
    if (state.holdingImport) return;
    state.holdingImport = {
      stage: "select",
      image: "",
      fileName: "",
      result: null,
      candidates: [],
      replace: false,
      error: "",
    };
    state.holdingImportToken += 1;
    state.holdingImportSaving = false;
    document.body.classList.add("no-scroll");
    renderHoldingImportModal();
  }

  function closeHoldingImport() {
    if (state.holdingImportSaving) return;
    state.holdingImport = null;
    state.holdingImportToken += 1;
    const root = byId("modal-root");
    if (root && !state.phoneInfo) root.innerHTML = "";
    if (!state.drawer && !state.authRequired && !state.phoneInfo) {
      document.body.classList.remove("no-scroll");
    }
  }

  function readHoldingImportRows() {
    return Array.from(document.querySelectorAll("[data-holding-import-row]")).map((row) => ({
      code: String(row.querySelector("[data-import-code]")?.value || "").trim(),
      name: String(row.dataset.importName || ""),
    }));
  }

  function renderHoldingImportRow(item, index) {
    return `
      <div class="holding-import-row" data-holding-import-row data-import-name="${attr(item.name || "")}">
        <input class="holding-import-code" type="text" inputmode="numeric" maxlength="6" data-import-code value="${attr(item.code || "")}" aria-label="股票代码" />
        <span class="holding-import-name">${esc(item.name || "—")}</span>
        <button class="holding-icon-btn holding-import-remove" type="button" data-action="remove-holding-import-row" data-index="${index}" aria-label="移除第 ${index + 1} 行" title="移除这一行">${icon("trash", 14)}</button>
      </div>`;
  }

  function renderHoldingImportModal() {
    const current = state.holdingImport;
    if (!current) return;
    const root = byId("modal-root");
    if (!root) return;
    const stage = current.stage;
    const imagePreview = current.image
      ? `<div class="holding-import-preview"><img src="${attr(current.image)}" alt="持仓截图预览" /></div>`
      : "";
    const fileInput = `<input type="file" accept="image/*" data-holding-import-file hidden />`;
    let title = "截图同步持仓";
    let body = "";
    if (stage === "select") {
      body = `
        <div class="holding-import-upload">
          <div class="holding-import-icon">${icon("image", 26)}</div>
          <h3>选择券商持仓截图</h3>
          <p>支持手机或电脑上的持仓列表截图。图片只在本机通过 Windows 自带 OCR 识别，不会上传到云端。</p>
          <label class="btn btn-primary holding-import-pick">${icon("upload", 14)}选择截图${fileInput}</label>
          <p class="holding-import-note">识别后会填入可编辑的核对表，确认后再同步到持仓；也可以先手动补充识别遗漏的行。</p>
        </div>`;
    } else if (stage === "processing") {
      title = "正在识别持仓截图";
      body = `
        <div class="holding-import-processing">
          ${imagePreview}
          <div class="holding-import-spinner"><span class="spinner"></span>正在识别截图，请稍候…</div>
          <p class="holding-import-note">本机 OCR 需要几秒钟；识别完成后可逐项修改，不会自动覆盖持仓。</p>
        </div>`;
    } else if (stage === "error") {
      title = "截图识别失败";
      body = `
        <div class="holding-import-error">
          ${imagePreview}
          <div class="holding-import-error-box">
            ${icon("alert", 18)}
            <div>
              <b>无法识别这张截图</b>
              <p>${esc(current.error || "OCR 暂时不可用，请重试。")}</p>
            </div>
          </div>
          <div class="holding-import-actions">
            <label class="btn holding-import-pick">${icon("upload", 14)}重新选择截图${fileInput}</label>
            <button class="btn" type="button" data-action="close-holding-import">取消</button>
          </div>
        </div>`;
    } else {
      title = "核对识别结果";
      const candidates = Array.isArray(current.candidates) ? current.candidates : [];
      const result = current.result || {};
      const warnings = Array.isArray(result.warnings) ? [...result.warnings] : [];
      if (!result.header_fields || !result.header_fields.length) {
        warnings.push("没有识别到表头，股票代码可能按位置推断，请重点核对。");
      }
      if (!candidates.length) {
        warnings.push("没有识别到完整持仓行，可在下方手动添加行后再同步。");
      }
      const rows = candidates.map((item, index) => renderHoldingImportRow(item, index)).join("");
      const templateWarning = warnings.length
        ? `<div class="holding-import-warnings">${warnings.map((text) => `<p>${icon("info", 13)}<span>${esc(text)}</span></p>`).join("")}</div>`
        : "";
      const rawLines = Array.isArray(result.lines) ? result.lines : [];
      const existingCount = state.holdings && state.holdings.summary ? num(state.holdings.summary.count) : 0;
      body = `
        <div class="holding-import-review">
          <div class="holding-import-review-head">
            <div>
              <b>识别到 ${candidates.length} 条候选持仓</b>
              <span>OCR 仅作预填，请核对股票代码后再同步；只需要股票，不需要成本和数量。</span>
            </div>
            <label class="btn btn-sm holding-import-reselect">${icon("upload", 13)}重新选择${fileInput}</label>
          </div>
          ${imagePreview}
          ${templateWarning}
          <div class="holding-import-table">
            <div class="holding-import-row-head">
              <span>股票代码</span><span>参考名称</span><span>操作</span>
            </div>
            ${rows || `<div class="holding-import-empty">没有可用的识别行，点击下方“添加一行”手动补充。</div>`}
          </div>
          <div class="holding-import-toolbar">
            <button class="btn btn-sm" type="button" data-action="add-holding-import-row">${icon("plus", 13)}添加一行</button>
            <label class="holding-import-replace">
              <input type="checkbox" data-holding-import-replace ${current.replace ? "checked" : ""} />
              <span>覆盖现有持仓${existingCount ? `（当前 ${existingCount} 只，未出现在截图中的将被删除）` : ""}</span>
            </label>
          </div>
          <p class="holding-form-error" id="holding-import-error" role="alert" hidden></p>
          <details class="holding-import-raw">
            <summary>查看 OCR 原始文本</summary>
            <pre>${esc(rawLines.join("\n"))}</pre>
          </details>
          <div class="holding-import-actions">
            <button class="btn" type="button" data-action="close-holding-import">取消</button>
            <button class="btn btn-primary" type="button" data-action="sync-holding-import" ${state.holdingImportSaving ? "disabled" : ""}>${state.holdingImportSaving ? "同步中…" : "同步到持仓"}</button>
          </div>
        </div>`;
    }
    root.innerHTML = `
      <div class="modal-overlay" data-action="close-holding-import" role="presentation"></div>
      <section class="modal-card holding-import-modal" role="dialog" aria-modal="true" aria-labelledby="holding-import-title">
        <div class="modal-head">
          <div>
            <div class="drawer-kicker">SCREENSHOT SYNC</div>
            <h2 class="modal-title" id="holding-import-title">${title}</h2>
          </div>
          <button class="icon-btn" type="button" data-action="close-holding-import" aria-label="关闭截图同步" ${state.holdingImportSaving ? "disabled" : ""}>${icon("close", 16)}</button>
        </div>
        <div class="modal-body">${body}</div>
      </section>`;
  }

  async function startHoldingImport(file) {
    if (!state.holdingImport || !file) return;
    const token = ++state.holdingImportToken;
    state.holdingImport.stage = "processing";
    state.holdingImport.fileName = file.name || "screenshot";
    state.holdingImport.image = "";
    state.holdingImport.result = null;
    state.holdingImport.candidates = [];
    state.holdingImport.replace = false;
    state.holdingImport.error = "";
    renderHoldingImportModal();
    try {
      const image = await prepareHoldingScreenshot(file);
      if (token !== state.holdingImportToken || !state.holdingImport) return;
      state.holdingImport.image = image;
      renderHoldingImportModal();
      const data = await api("/api/holdings/ocr", { method: "POST", body: { image } });
      if (token !== state.holdingImportToken || !state.holdingImport) return;
      state.holdingImport.result = data;
      state.holdingImport.candidates = (data.candidates || []).map((item) => ({
        code: String(item.code || ""),
        name: String(item.name || ""),
        current_price: item.current_price,
      }));
      state.holdingImport.stage = "review";
      renderHoldingImportModal();
    } catch (err) {
      if (token !== state.holdingImportToken || !state.holdingImport) return;
      state.holdingImport.stage = "error";
      state.holdingImport.error = err && err.message ? err.message : "截图识别失败，请重试";
      renderHoldingImportModal();
    }
  }

  function addHoldingImportRow() {
    if (!state.holdingImport) return;
    const rows = readHoldingImportRows();
    rows.push({ code: "", name: "" });
    state.holdingImport.candidates = rows;
    renderHoldingImportModal();
    const inputs = document.querySelectorAll("[data-holding-import-row] [data-import-code]");
    const last = inputs[inputs.length - 1];
    if (last) {
      try {
        last.focus({ preventScroll: true });
      } catch (_err) {
        /* ignore */
      }
    }
  }

  function removeHoldingImportRow(index) {
    if (!state.holdingImport) return;
    const rows = readHoldingImportRows();
    if (!Number.isInteger(index) || index < 0 || index >= rows.length) return;
    rows.splice(index, 1);
    state.holdingImport.candidates = rows;
    renderHoldingImportModal();
  }

  async function syncHoldingImport() {
    if (!state.holdingImport || state.holdingImportSaving) return;
    const errorEl = byId("holding-import-error");
    const showError = (message) => {
      if (!errorEl) {
        toast(message, "error", 4600);
        return;
      }
      errorEl.hidden = false;
      errorEl.textContent = message;
      try {
        errorEl.scrollIntoView({ block: "nearest" });
      } catch (_err) {
        /* ignore */
      }
    };
    if (errorEl) errorEl.hidden = true;
    const rows = readHoldingImportRows();
    const items = [];
    const seen = new Set();
    for (let index = 0; index < rows.length; index += 1) {
      const row = rows[index];
      if (!row.code) continue;
      const code = String(row.code || "").trim();
      if (!/^\d{6}$/.test(code)) {
        showError(`第 ${index + 1} 行：股票代码应为 6 位数字。`);
        return;
      }
      if (seen.has(code)) {
        showError(`第 ${index + 1} 行：股票 ${code} 重复。`);
        return;
      }
      seen.add(code);
      items.push({ code, name: row.name || undefined });
    }
    if (!items.length) {
      showError("没有可同步的持仓行，请先添加或修正数据。");
      return;
    }
    const replace = !!state.holdingImport.replace;
    if (
      replace &&
      !window.confirm("将覆盖现有持仓，未出现在本次识别结果中的持仓会被删除。继续吗？")
    ) {
      return;
    }
    state.holdingImportSaving = true;
    const button = document.querySelector('[data-action="sync-holding-import"]');
    if (button) {
      button.disabled = true;
      button.textContent = "同步中…";
    }
    try {
      const result = await api("/api/holdings/import", {
        method: "POST",
        body: { items, replace },
      });
      state.holdingImportSaving = false;
      closeHoldingImport();
      const message = replace
        ? `已覆盖同步：新增 ${num(result.created)} 只、更新 ${num(result.updated)} 只、删除 ${num(result.deleted)} 只。`
        : `持仓已同步：新增 ${num(result.created)} 只、更新 ${num(result.updated)} 只。`;
      toast(message, "success", 5200);
      const refreshed = await refreshHoldingsData();
      if (!refreshed) toast("持仓已同步，但行情暂时无法刷新，稍后自动重试。", "info", 4600);
      resetHoldingAlertPolling();
    } catch (err) {
      state.holdingImportSaving = false;
      if (button) {
        button.disabled = false;
        button.textContent = "同步到持仓";
      }
      showError(err.message || "同步持仓失败，请重试");
    }
  }

  /* ------------------------------------------------------------------------
     抽屉基础
     ------------------------------------------------------------------------ */

  function closeDrawerDom(restoreFocus = true) {
    stopStockQuotePolling();
    stopStockExtraPolling();
    stopLiveProbabilityPolling();
    resetStockDetailIntelligence();
    state.drawer = null;
    state.drawerToken += 1;
    const root = byId("drawer-root");
    if (root) root.innerHTML = "";
    document.body.classList.remove("no-scroll");
    if (restoreFocus && state.lastFocus && document.contains(state.lastFocus)) {
      try {
        state.lastFocus.focus({ preventScroll: true });
      } catch (_err) {
        /* ignore */
      }
    }
  }

  function renderDrawer() {
    const root = byId("drawer-root");
    if (!root) return;
    if (!state.drawer) {
      root.innerHTML = "";
      document.body.classList.remove("no-scroll");
      return;
    }
    let content = "";
    if (state.drawer.type === "stock") content = renderStockDrawerHtml(state.drawer);
    else content = renderSeatDrawerHtml(state.drawer);
    // 个股详情与游资席位详情均使用全屏页面，不再显示右侧抽屉遮罩。
    root.innerHTML = content;
    const drawerEl = root.querySelector(".drawer");
    if (drawerEl) {
      drawerEl.classList.add(state.drawer.type === "stock" ? "drawer-stock" : "drawer-seat");
    }
    if (!root.contains(document.activeElement)) {
      const closeButton = root.querySelector(".drawer-close");
      if (closeButton) {
        try {
          closeButton.focus({ preventScroll: true });
        } catch (_err) {
          /* ignore */
        }
      }
    }
  }

  async function openDrawerByRoute(drawer) {
    stopStockQuotePolling();
    stopStockExtraPolling();
    stopLiveProbabilityPolling();
    resetStockDetailIntelligence();
    state.lastFocus = document.activeElement;
    state.seatShowAll = false;
    state.seatSort = "default";
    state.drawer =
      drawer.type === "stock"
        ? {
            type: "stock",
            id: drawer.id,
            data: null,
            loading: true,
            error: null,
            costMode: "fifo",
            activeSeat: null,
          }
        : { type: "seat", id: drawer.id, data: null, loading: true, error: null };
    document.body.classList.add("no-scroll");
    renderDrawer();
    await loadDrawerData();
  }

  async function loadDrawerData() {
    const drawer = state.drawer;
    if (!drawer) return;
    const token = ++state.drawerToken;
    const type = drawer.type;
    const id = drawer.id;
    if (type === "stock") resetStockDetailIntelligence();
    try {
      const url =
        type === "stock"
          ? `/api/stocks/${encodeURIComponent(id)}?window=${state.windowDays}`
          : `/api/seats/${encodeURIComponent(id)}?window=${state.windowDays}`;
      const data = await api(url);
      if (!state.drawer || state.drawer.type !== type || state.drawer.id !== id) return;
      if (token !== state.drawerToken) return;
      state.drawer.loading = false;
      state.drawer.error = null;
      state.drawer.data = data;
      if (type === "stock") {
        const exists = (data.positions || []).some((p) => p.seat_key === state.drawer.activeSeat);
        if (!exists) state.drawer.activeSeat = (data.positions && data.positions[0] && data.positions[0].seat_key) || null;
      }
      renderDrawer();
      if (type === "stock") {
        const code = data.stock && data.stock.code;
        if (code) startStockDetailIntelligence(code);
        startStockQuotePolling();
        startStockExtraPolling();
        startLiveProbabilityPolling();
      } else {
        stopStockQuotePolling();
        stopStockExtraPolling();
        stopLiveProbabilityPolling();
      }
    } catch (err) {
      if (!state.drawer || state.drawer.type !== type || state.drawer.id !== id) return;
      if (token !== state.drawerToken) return;
      state.drawer.loading = false;
      state.drawer.error = err.message || "加载失败";
      renderDrawer();
      stopStockQuotePolling();
      stopStockExtraPolling();
      stopLiveProbabilityPolling();
    }
  }

  function renderDrawerError(drawer, message) {
    return `
      <aside class="drawer" role="dialog" aria-modal="true" aria-label="详情">
        <div class="drawer-bar">
          <div class="drawer-bar-main">
            <div class="drawer-kicker">DETAIL VIEW</div>
            <h2 class="drawer-title">查看详情</h2>
          </div>
          <button class="drawer-close" type="button" data-action="close-drawer" aria-label="关闭">${icon("close", 17)}</button>
        </div>
        <div class="drawer-body">
          <div class="panel empty-state drawer-error">
            <div class="empty-icon">${icon("alert", 24)}</div>
            <h2 class="empty-title">暂时无法打开</h2>
            <p class="empty-text">${esc(message || "数据加载失败。")}</p>
            <div class="empty-actions">
              <button class="btn btn-primary" type="button" data-action="retry-drawer">${icon("refresh", 14)}重新加载</button>
            </div>
          </div>
        </div>
      </aside>`;
  }

  function drawerShell(titleHtml, kicker, bodyHtml) {
    return `
      <aside class="drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title" tabindex="-1">
        <div class="drawer-bar">
          <div class="drawer-bar-main">
            <div class="drawer-kicker">${kicker}</div>
            <h2 class="drawer-title" id="drawer-title">${titleHtml}</h2>
          </div>
          <button class="drawer-close" type="button" data-action="close-drawer" aria-label="关闭详情">${icon("close", 17)}</button>
        </div>
        <div class="drawer-body">${bodyHtml}</div>
      </aside>`;
  }

  /* ------------------------------------------------------------------------
     图表
     ------------------------------------------------------------------------ */

  function klineForDrawer(points) {
    const holder = state.stockKline;
    const drawer = state.drawer;
    if (!holder || !holder.chart || !drawer || drawer.type !== "stock" || !drawer.data) return null;
    const stockCode = drawer.data.stock && drawer.data.stock.code;
    if (!stockCode || holder.code !== stockCode) return null;
    const bars = Array.isArray(holder.chart.bars) ? holder.chart.bars : [];
    if (bars.length < 5) return null;
    return { chart: holder.chart, bars };
  }

  function buildKlineChartSvg(points, klineData, position, costMode, extra = {}) {
    const bars = klineData.bars;
    const maSource = (klineData.chart && klineData.chart.ma) || {};
    const periods = Object.keys(maSource)
      .map((key) => Number(key))
      .filter((period) => Array.isArray(maSource[String(period)]));
    const maByDate = new Map();
    for (const period of periods) {
      const series = maSource[String(period)] || [];
      const dateMap = new Map();
      (klineData.chart.bars || []).forEach((bar, index) => {
        const value = series[index];
        if (value === null || value === undefined || !Number.isFinite(Number(value))) return;
        dateMap.set(String(bar.date).slice(0, 10), Number(value));
      });
      maByDate.set(period, dateMap);
    }

    const W = 760;
    const H = 280;
    const padL = 12;
    const padR = 54;
    const padT = 20;
    const padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const plotBottom = padT + plotH;
    const n = bars.length;
    const slot = plotW / n;
    const candleW = Math.max(1.5, slot * 0.62);
    const xOf = (index) => padL + slot * (index + 0.5);

    let costKey = null;
    if (costMode === "fifo") costKey = "fifo_cost";
    else if (costMode === "net") costKey = "net_weighted_cost";
    const costByDate = new Map();
    if (costKey) {
      for (const point of points) {
        const value = Number(point[costKey]);
        if (Number.isFinite(value) && value > 0) costByDate.set(String(point.date).slice(0, 10), value);
      }
    }

    let lo = Math.min(...bars.map((bar) => num(bar.low)));
    let hi = Math.max(...bars.map((bar) => num(bar.high)));
    for (const period of periods) {
      for (const value of maByDate.get(period).values()) {
        if (value < lo) lo = value;
        if (value > hi) hi = value;
      }
    }
    const costValues = [];
    let carriedCost = null;
    for (const bar of bars) {
      const date = String(bar.date).slice(0, 10);
      if (costByDate.has(date)) carriedCost = costByDate.get(date);
      if (carriedCost !== null) costValues.push(carriedCost);
    }
    for (const value of costValues) {
      if (value < lo) lo = value;
      if (value > hi) hi = value;
    }
    const baseSpan = hi - lo || Math.max(hi * 0.02, 0.5);
    lo -= baseSpan * 0.07;
    hi += baseSpan * 0.07;
    if (lo <= 0) lo = Math.max(0.01, hi * 0.01);
    const span = hi - lo || 1;
    const yOf = (value) => padT + ((hi - value) / span) * plotH;

    const gridTicks = [];
    for (let i = 0; i < 4; i += 1) {
      const ratio = i / 3;
      const value = hi - span * ratio;
      const y = yOf(value);
      const text = Math.abs(value) >= 100 ? value.toFixed(0) : Math.abs(value) >= 10 ? value.toFixed(1) : value.toFixed(2);
      gridTicks.push(
        `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${padL + plotW}" y2="${y.toFixed(1)}" stroke="#e9e0d2" stroke-width="1" stroke-dasharray="3 5" />` +
          `<text x="${W - 6}" y="${(y + 3.5).toFixed(1)}" text-anchor="end" fill="#989082" font-size="10" font-family="Bahnschrift, Microsoft YaHei, sans-serif">${text}</text>`
      );
    }

    const labelIndexes = Array.from(new Set([0, Math.round((n - 1) / 3), Math.round(((n - 1) * 2) / 3), n - 1]));
    const xLabels = labelIndexes
      .map((index) => {
        const anchor = index === 0 ? "start" : index === n - 1 ? "end" : "middle";
        return `<text x="${xOf(index).toFixed(1)}" y="${H - 9}" text-anchor="${anchor}" fill="#989082" font-size="10" font-family="Bahnschrift, Microsoft YaHei, sans-serif">${esc(shortDate(String(bars[index].date).slice(0, 10)))}</text>`;
      })
      .join("");

    const candles = bars
      .map((bar, index) => {
        const open = num(bar.open);
        const close = num(bar.close);
        const high = num(bar.high);
        const low = num(bar.low);
        const up = close >= open;
        const color = up ? "#d63e2f" : "#1c7f5c";
        const x = xOf(index);
        const bodyTop = yOf(Math.max(open, close));
        const bodyH = Math.max(1, yOf(Math.min(open, close)) - bodyTop);
        return `
          <g>
            <title>${esc(`${String(bar.date).slice(0, 10)} 开${fmtPrice(open)} 高${fmtPrice(high)} 低${fmtPrice(low)} 收${fmtPrice(close)}`)}</title>
            <line x1="${x.toFixed(1)}" y1="${yOf(high).toFixed(1)}" x2="${x.toFixed(1)}" y2="${yOf(low).toFixed(1)}" stroke="${color}" stroke-width="1" />
            <rect x="${(x - candleW / 2).toFixed(1)}" y="${bodyTop.toFixed(1)}" width="${candleW.toFixed(1)}" height="${bodyH.toFixed(1)}" fill="${color}" fill-opacity="0.92" />
          </g>`;
      })
      .join("");

    const maLines = periods
      .map((period) => {
        const dateMap = maByDate.get(period);
        const segments = [];
        let started = false;
        bars.forEach((bar, index) => {
          const date = String(bar.date).slice(0, 10);
          if (!dateMap.has(date)) {
            started = false;
            return;
          }
          segments.push(`${started ? "L" : "M"}${xOf(index).toFixed(1)},${yOf(dateMap.get(date)).toFixed(1)}`);
          started = true;
        });
        if (segments.length < 2) return "";
        return `<path d="${segments.join(" ")}" fill="none" stroke="${KLINE_MA_COLORS[period] || "#888"}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" opacity="0.92" />`;
      })
      .join("");

    let costPath = "";
    if (costKey && costByDate.size) {
      let carried = null;
      let started = false;
      const segments = [];
      bars.forEach((bar, index) => {
        const date = String(bar.date).slice(0, 10);
        if (costByDate.has(date)) carried = costByDate.get(date);
        if (carried === null) return;
        segments.push(`${started ? "L" : "M"}${xOf(index).toFixed(1)},${yOf(carried).toFixed(1)}`);
        started = true;
      });
      if (segments.length > 1) {
        const stroke = costMode === "net" ? "#aa7830" : "#d63e2f";
        const dash = costMode === "net" ? ' stroke-dasharray="6 4"' : "";
        costPath = `<path d="${segments.join(" ")}" fill="none" stroke="${stroke}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"${dash} />`;
      }
    }

    let markers = "";
    if (position && position.events && position.events.length) {
      const indexByDate = new Map(bars.map((bar, index) => [String(bar.date).slice(0, 10), index]));
      for (const event of position.events) {
        const index = indexByDate.get(String(event.trade_date).slice(0, 10));
        if (index === undefined) continue;
        const bar = bars[index];
        const px = xOf(index);
        if (num(event.buy_amt) > 0) {
          const py = yOf(num(bar.high)) - 7;
          markers += `<polygon points="${px.toFixed(1)},${(py - 5).toFixed(1)} ${(px - 4.5).toFixed(1)},${(py + 2).toFixed(1)} ${(px + 4.5).toFixed(1)},${(py + 2).toFixed(1)}" fill="#d63e2f" stroke="#fffdf8" stroke-width="1.1"><title>${esc(shortDate(event.trade_date))} 买入 ${esc(fmtMoney(event.buy_amt, { precise: true }))}</title></polygon>`;
        }
        if (num(event.sell_amt) > 0) {
          const py = yOf(num(bar.low)) + 7;
          markers += `<polygon points="${px.toFixed(1)},${(py + 5).toFixed(1)} ${(px - 4.5).toFixed(1)},${(py - 2).toFixed(1)} ${(px + 4.5).toFixed(1)},${(py - 2).toFixed(1)}" fill="#1c7f5c" stroke="#fffdf8" stroke-width="1.1"><title>${esc(shortDate(event.trade_date))} 卖出 ${esc(fmtMoney(event.sell_amt, { precise: true }))}</title></polygon>`;
        }
      }
    }

    const lhbDates = new Set(
      (Array.isArray(extra.lhbDaily) ? extra.lhbDaily : []).map((item) => String(item.date).slice(0, 10))
    );
    const hitRects = bars
      .map((bar, index) => {
        const date = String(bar.date).slice(0, 10);
        if (!lhbDates.has(date)) return "";
        return `<rect class="chart-hit kline-lhb-hit" x="${(padL + slot * index).toFixed(1)}" y="${padT}" width="${slot.toFixed(2)}" height="${plotH}" data-lhb-date="${attr(date)}" aria-label="${attr(`${date} 龙虎榜席位详情`)}"></rect>`;
      })
      .join("");

    return `
      <svg class="chart-svg kline-drawer-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="日K线与席位成本轨迹" preserveAspectRatio="xMidYMid meet">
        ${gridTicks.join("")}
        ${xLabels}
        ${candles}
        ${maLines}
        ${costPath}
        ${markers}
        ${hitRects}
      </svg>`;
  }

  function buildChartSvg(data, position, costMode, kline) {
    const priceHistory = data.price_history || [];
    let points = [];
    if (position && position.curve && position.curve.length) {
      points = position.curve.map((p) => ({
        date: p.date,
        close: p.close === null || p.close === undefined ? null : Number(p.close),
        fifo_cost: p.fifo_cost,
        net_weighted_cost: p.net_weighted_cost,
      }));
    } else {
      points = priceHistory.slice(-45).map((p) => ({
        date: p.date,
        close: p.close === null || p.close === undefined ? null : Number(p.close),
        fifo_cost: null,
        net_weighted_cost: null,
      }));
    }
    points = points.filter((p) => Number.isFinite(p.close) && p.close > 0);
    if (points.length < 2) {
      return `<div class="chart-empty">暂无足够的价格数据来绘制图表</div>`;
    }
    const klineData = klineForDrawer(points);
    if (klineData) {
      return buildKlineChartSvg(points, klineData, position, costMode, kline);
    }
    const W = 760;
    const H = 280;
    const padL = 12;
    const padR = 54;
    const padT = 20;
    const padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const plotBottom = padT + plotH;
    const closes = points.map((p) => p.close);
    const minClose = Math.min(...closes);
    const maxClose = Math.max(...closes);
    let costKey = null;
    if (costMode === "fifo") costKey = "fifo_cost";
    else if (costMode === "net") costKey = "net_weighted_cost";
    const costValid = (value) => {
      const v = Number(value);
      return Number.isFinite(v) && v > 0 && v >= minClose * 0.1 && v <= maxClose * 4;
    };
    const costVals =
      costKey === null
        ? []
        : points
            .map((p) => p[costKey])
            .filter(costValid)
            .map((v) => Number(v));
    let lo = minClose;
    let hi = maxClose;
    for (const value of costVals) {
      if (value < lo) lo = value;
      if (value > hi) hi = value;
    }
    const baseSpan = hi - lo || Math.max(hi * 0.02, 0.5);
    lo -= baseSpan * 0.07;
    hi += baseSpan * 0.07;
    if (lo <= 0) lo = Math.max(0.01, hi * 0.01);
    const span = hi - lo || 1;
    const n = points.length;
    const xOf = (index) => (n === 1 ? padL + plotW / 2 : padL + (index * plotW) / (n - 1));
    const yOf = (value) => padT + ((hi - value) / span) * plotH;
    const pathFor = (getter, validator) => {
      let started = false;
      let d = "";
      points.forEach((point, index) => {
        const value = getter(point);
        if (!validator(value)) {
          started = false;
          return;
        }
        d += `${started ? "L" : "M"}${xOf(index).toFixed(1)},${yOf(Number(value)).toFixed(1)} `;
        started = true;
      });
      return d.trim();
    };
    const pricePath = pathFor(
      (p) => p.close,
      (v) => Number.isFinite(Number(v)) && Number(v) > 0
    );
    const priceArea = `${pricePath} L${xOf(n - 1).toFixed(1)},${plotBottom.toFixed(1)} L${xOf(0).toFixed(1)},${plotBottom.toFixed(1)} Z`;
    const costPath =
      costKey === null
        ? ""
        : pathFor(
            (p) => p[costKey],
            (v) => costValid(v)
          );
    const gridTicks = [];
    const tickCount = 4;
    for (let i = 0; i < tickCount; i += 1) {
      const ratio = i / (tickCount - 1);
      const value = hi - span * ratio;
      const y = yOf(value);
      const text = Math.abs(value) >= 100 ? value.toFixed(0) : Math.abs(value) >= 10 ? value.toFixed(1) : value.toFixed(2);
      gridTicks.push(
        `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${padL + plotW}" y2="${y.toFixed(1)}" stroke="#e9e0d2" stroke-width="1" stroke-dasharray="3 5" />` +
          `<text x="${W - 6}" y="${(y + 3.5).toFixed(1)}" text-anchor="end" fill="#989082" font-size="10" font-family="Bahnschrift, Microsoft YaHei, sans-serif">${text}</text>`
      );
    }
    const xLabels = [];
    const labelIndexes = Array.from(
      new Set([0, Math.round((n - 1) / 3), Math.round(((n - 1) * 2) / 3), n - 1])
    );
    for (const index of labelIndexes) {
      const anchor = index === 0 ? "start" : index === n - 1 ? "end" : "middle";
      xLabels.push(
        `<text x="${xOf(index).toFixed(1)}" y="${H - 9}" text-anchor="${anchor}" fill="#989082" font-size="10" font-family="Bahnschrift, Microsoft YaHei, sans-serif">${esc(shortDate(points[index].date))}</text>`
      );
    }
    let markers = "";
    if (position && position.events && position.events.length) {
      const indexByDate = new Map(points.map((p, i) => [p.date, i]));
      for (const event of position.events) {
        const index = indexByDate.get(event.trade_date);
        if (index === undefined) continue;
        const px = xOf(index);
        const py = yOf(points[index].close);
        if (num(event.buy_amt) > 0) {
          const pointsStr = `${px.toFixed(1)},${(py - 11).toFixed(1)} ${(px - 4.5).toFixed(1)},${(py - 3).toFixed(1)} ${(px + 4.5).toFixed(1)},${(py - 3).toFixed(1)}`;
          markers += `<polygon points="${pointsStr}" fill="#d63e2f" stroke="#fffdf8" stroke-width="1.1"><title>${esc(shortDate(event.trade_date))} 买入 ${esc(fmtMoney(event.buy_amt, { precise: true }))}</title></polygon>`;
        }
        if (num(event.sell_amt) > 0) {
          const pointsStr = `${px.toFixed(1)},${(py + 11).toFixed(1)} ${(px - 4.5).toFixed(1)},${(py + 3).toFixed(1)} ${(px + 4.5).toFixed(1)},${(py + 3).toFixed(1)}`;
          markers += `<polygon points="${pointsStr}" fill="#1c7f5c" stroke="#fffdf8" stroke-width="1.1"><title>${esc(shortDate(event.trade_date))} 卖出 ${esc(fmtMoney(event.sell_amt, { precise: true }))}</title></polygon>`;
        }
      }
    }
    const costStroke = costMode === "net" ? "#aa7830" : "#d63e2f";
    const costDash = costMode === "net" ? ' stroke-dasharray="6 4"' : "";
    return `
      <svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="收盘价与席位成本轨迹" preserveAspectRatio="xMidYMid meet">
        <defs>
          <linearGradient id="lhbPriceFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#29303a" stop-opacity="0.13" />
            <stop offset="100%" stop-color="#29303a" stop-opacity="0" />
          </linearGradient>
        </defs>
        ${gridTicks.join("")}
        ${xLabels.join("")}
        <path d="${priceArea}" fill="url(#lhbPriceFill)" />
        <path d="${pricePath}" fill="none" stroke="#29303a" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" />
        ${costPath ? `<path d="${costPath}" fill="none" stroke="${costStroke}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"${costDash} />` : ""}
        ${markers}
        <circle cx="${xOf(n - 1).toFixed(1)}" cy="${yOf(points[n - 1].close).toFixed(1)}" r="3.1" fill="#29303a" stroke="#fffdf8" stroke-width="1.4" />
      </svg>`;
  }

  function chartLegendHtml(position, costMode) {
    const drawer = state.drawer;
    const klineActive =
      !!state.stockKline &&
      !!drawer &&
      drawer.type === "stock" &&
      !!drawer.data &&
      !!drawer.data.stock &&
      state.stockKline.code === drawer.data.stock.code;
    let html = klineActive
      ? `<span class="legend-item"><i class="legend-swatch is-up"></i>阳线</span><span class="legend-item"><i class="legend-swatch is-down"></i>阴线</span>`
      : `<span class="legend-item"><i class="legend-swatch"></i>收盘价</span>`;
    if (klineActive) {
      for (const period of [5, 10, 20, 30, 60]) {
        html += `<span class="legend-item"><i class="legend-swatch" style="background:${KLINE_MA_COLORS[period]}"></i>MA${period}</span>`;
      }
    }
    if (position && costMode === "fifo") {
      html += `<span class="legend-item"><i class="legend-swatch is-red"></i>FIFO 剩余成本</span>`;
    }
    if (position && costMode === "net") {
      html += `<span class="legend-item"><i class="legend-swatch is-gold"></i>净额加权 · 对话口径</span>`;
    }
    if (position) {
      html += `<span class="legend-item"><i class="legend-tri is-buy"></i>上榜买入</span>`;
      html += `<span class="legend-item"><i class="legend-tri is-sell"></i>上榜卖出</span>`;
    }
    return html;
  }

  function activeStockPosition() {
    const drawer = state.drawer;
    if (!drawer || drawer.type !== "stock" || !drawer.data) return null;
    return (drawer.data.positions || []).find((p) => p.seat_key === drawer.activeSeat) || null;
  }

  function chartCaptionText(position) {
    const drawer = state.drawer;
    if (!drawer || !drawer.data) return "";
    const data = drawer.data;
    if (position) {
      return `${data.window_start} 至 ${data.as_of} · ${position.alias} · ${position.dept_name}`;
    }
    return `${data.window_start} 至 ${data.as_of} · 仅展示收盘价`;
  }

  function activateStockPosition(seatKey, { scrollChart = false } = {}) {
    const drawer = state.drawer;
    if (!drawer || drawer.type !== "stock" || !drawer.data) return;
    const positions = drawer.data.positions || [];
    if (!seatKey || !positions.some((p) => p.seat_key === seatKey)) return;
    drawer.activeSeat = seatKey;
    drawer.costMode = "fifo";
    updateStockChart();
    if (scrollChart) {
      const chartPanel = $(".kline-block");
      if (chartPanel) chartPanel.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function cycleStockPosition(delta) {
    const drawer = state.drawer;
    if (!drawer || drawer.type !== "stock" || !drawer.data) return;
    const positions = drawer.data.positions || [];
    if (positions.length < 2) return;
    let index = positions.findIndex((p) => p.seat_key === drawer.activeSeat);
    if (index < 0) index = 0;
    const nextIndex = (index + delta + positions.length) % positions.length;
    activateStockPosition(positions[nextIndex].seat_key);
  }

  function updateStockChart() {
    const drawer = state.drawer;
    if (!drawer || drawer.type !== "stock" || !drawer.data) return;
    const position = activeStockPosition();
    if (!position) drawer.costMode = "price";
    const mode = drawer.costMode || (position ? "fifo" : "price");
    const technicalRoot = byId("stock-technical-root");
    if (technicalRoot && state.stockExtra && state.stockExtra.technical) {
      technicalRoot.innerHTML = renderTechnicalSection(state.stockExtra.technical, stockExtraPayload());
    }
    renderKlineSlots();
    $$('[data-action="kline-cost-mode"]').forEach((button) => {
      button.classList.toggle("is-active", button.dataset.mode === mode);
    });
    $$('[data-action="select-position"]').forEach((button) => {
      const selected = !!position && button.dataset.seatKey === position.seat_key;
      button.innerHTML = selected
        ? `${icon("target", 13)}已在图中`
        : `${icon("chart", 13)}图中查看`;
    });
    $$("[data-seat-card]").forEach((card) => {
      card.classList.toggle("is-active", !!position && card.dataset.seatCard === position.seat_key);
    });
    const positions = drawer.data.positions || [];
    const activeIndex = positions.findIndex((p) => p.seat_key === drawer.activeSeat);
    const counter = byId("position-counter");
    if (counter) counter.textContent = activeIndex >= 0 ? `${activeIndex + 1} / ${positions.length}` : "";
    $$(".position-dot").forEach((dot) => {
      const active = !!position && dot.dataset.seatKey === position.seat_key;
      dot.classList.toggle("is-active", active);
      dot.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  /* ------------------------------------------------------------------------
     个股抽屉
     ------------------------------------------------------------------------ */

  function stopStockQuotePolling() {
    if (state.quoteTimer) clearTimeout(state.quoteTimer);
    state.quoteTimer = null;
    state.quoteCode = null;
    state.quoteToken += 1;
  }

  function renderDuiziWarning(warning) {
    const el = byId("duizi-warning");
    if (!el) return;
    if (!warning || !warning.detected) {
      el.hidden = true;
      el.className = "duizi-warning";
      el.innerHTML = "";
      return;
    }
    const severity = warning.severity === "warning" ? "warning" : "notice";
    el.className = `duizi-warning is-${severity}`;
    el.hidden = false;
    el.innerHTML = `
      <span class="duizi-icon">${icon(severity === "warning" ? "alert" : "info", 15)}</span>
      <div class="duizi-body">
        <b>${esc(warning.label || "对子数提示")}</b>
        <span>${esc(warning.detail || "")}</span>
        <small>${esc(warning.disclaimer || "该提示为民间盘口说法，不构成投资建议。")}</small>
      </div>`;
  }

  function applyStockQuote(quote) {
    const priceEl = byId("live-price");
    if (!priceEl) return;
    const changeEl = byId("live-change");
    const metaEl = byId("live-quote-meta");
    const tagEl = byId("live-quote-tag");
    const pct = Number(quote.change_pct);
    priceEl.textContent = fmtPrice(quote.price);
    priceEl.className = `stock-price ${trendClass(pct)}`;
    if (changeEl) {
      changeEl.textContent = Number.isFinite(pct) ? fmtPct(pct) : "";
      changeEl.className = `stock-change ${trendClass(pct)}`;
    }
    if (tagEl) tagEl.textContent = quote.is_stale ? "最新价" : "实时价";
    if (metaEl) {
      const stamp = quote.timestamp ? String(quote.timestamp).slice(5, 19) : "";
      const source = quote.source === "tencent" ? "腾讯行情" : quote.source === "eastmoney" ? "东方财富" : "实时行情";
      metaEl.textContent = `${quote.is_stale ? "最新" : "实时"} ${stamp} · ${source}`;
    }
    renderDuiziWarning(quote.duizi);
  }

  function markStockQuoteUnavailable() {
    const metaEl = byId("live-quote-meta");
    if (metaEl) metaEl.textContent = "实时行情暂不可用，稍后自动重试";
  }

  async function fetchStockQuote(code, token) {
    try {
      const quote = await api(`/api/quote/${encodeURIComponent(code)}`);
      if (token !== state.quoteToken) return;
      if (!state.drawer || state.drawer.type !== "stock" || !state.drawer.data) return;
      if (state.drawer.data.stock.code !== code) return;
      state.drawer.liveQuote = quote;
      applyStockQuote(quote);
      renderStockFlowSignal(state.stockExtra && state.stockExtra.current_fund_flow);
    } catch (_err) {
      if (token !== state.quoteToken) return;
      markStockQuoteUnavailable();
    }
    if (token !== state.quoteToken) return;
    if (state.drawer && state.drawer.type === "stock" && state.drawer.data && state.drawer.data.stock.code === code) {
      state.quoteTimer = setTimeout(() => fetchStockQuote(code, token), 8000);
    }
  }

  function startStockQuotePolling() {
    stopStockQuotePolling();
    if (!state.drawer || state.drawer.type !== "stock" || !state.drawer.data) return;
    const code = state.drawer.data.stock.code;
    if (!code) return;
    state.quoteCode = code;
    const token = state.quoteToken;
    fetchStockQuote(code, token);
  }

  const FLOW_CATEGORY_ORDER = [
    ["super_large", "超大单"],
    ["large", "大单"],
    ["medium", "中单"],
    ["small", "小单"],
  ];

  function renderStockTechnicalLoadingHtml() {
    return `
      <div class="panel insight-loading">
        <div class="panel-kicker">TREND · MOVING AVERAGE · MACD</div>
        <div class="skeleton skeleton-card" style="height:170px;margin-top:12px"></div>
      </div>`;
  }

  function renderFundFlowLoadingHtml() {
    return `
      <div class="panel insight-loading">
        <div class="panel-kicker">FUND FLOW</div>
        <div class="skeleton skeleton-card" style="height:210px;margin-top:12px"></div>
      </div>`;
  }

  function renderIntradayLoadingHtml() {
    return `
      <div class="panel insight-loading">
        <div class="panel-kicker">INTRADAY PRICE ACTION</div>
        <div class="skeleton skeleton-card" style="height:170px;margin-top:12px"></div>
      </div>`;
  }

  function intradaySlot(time) {
    const match = /^(\d{2}):(\d{2})$/.exec(String(time || ""));
    if (!match) return null;
    const minutes = Number(match[1]) * 60 + Number(match[2]);
    if (minutes <= 11 * 60 + 30) {
      return Math.max(0, Math.min(120, minutes - (9 * 60 + 30)));
    }
    if (minutes >= 13 * 60) {
      return Math.max(121, Math.min(241, 121 + minutes - 13 * 60));
    }
    return null;
  }

  function buildIntradayChartHtml(series, prevClose, events) {
    const points = (Array.isArray(series) ? series : [])
      .map((item) => {
        const slot = intradaySlot(item && item.time);
        const price = Number(item && item.price);
        if (slot === null || !Number.isFinite(price) || price <= 0) return null;
        const avg = Number(item.avg);
        const volume = Number(item.volume);
        return {
          slot,
          price,
          avg: Number.isFinite(avg) ? avg : null,
          volume: Number.isFinite(volume) ? volume : null,
          time: String((item && item.time) || ""),
        };
      })
      .filter(Boolean)
      .sort((a, b) => a.slot - b.slot);
    if (points.length < 2) {
      return `<div class="intraday-chart intraday-chart-empty"><div class="intraday-chart-head"><span class="intraday-chart-title">分时走势</span></div><div class="mini-empty">分时数据不足，暂时无法绘制分时图。</div></div>`;
    }
    const prev = Number(prevClose) > 0 ? Number(prevClose) : points[0].price;
    const W = 960;
    const H = 310;
    const left = 58;
    const right = 60;
    const top = 18;
    const bottom = 28;
    const gap = 10;
    const volumeH = 58;
    const plotW = W - left - right;
    const priceH = H - top - bottom - volumeH - gap;
    const priceBottom = top + priceH;
    const volumeTop = priceBottom + gap;
    const volumeBottom = H - bottom;
    const maxSlot = 241;
    const avgValues = points
      .map((point) => point.avg)
      .filter((value) => value !== null && Number.isFinite(value) && value > 0);
    const prices = points.map((point) => point.price);
    const highValue = Math.max(prev, ...prices, ...avgValues);
    const lowValue = Math.min(prev, ...prices, ...avgValues);
    const deviation = Math.max(Math.abs(highValue - prev), Math.abs(lowValue - prev), prev * 0.008);
    const bound = deviation * 1.08;
    const yMax = prev + bound;
    const yMin = prev - bound;
    const yRange = yMax - yMin;
    const xFor = (slot) => left + (slot / maxSlot) * plotW;
    const yFor = (value) => top + ((yMax - value) / yRange) * priceH;
    const last = points[points.length - 1];
    const priceClass = last.price >= prev ? "is-up" : "is-down";
    const grid = [0, 0.25, 0.5, 0.75, 1]
      .map((fraction) => {
        const value = yMax - fraction * yRange;
        const y = top + fraction * priceH;
        const pct = (value / prev - 1) * 100;
        const pctText = `${pct > 0 ? "+" : ""}${pct.toFixed(2)}%`;
        return `
          <line class="intraday-grid-line ${fraction === 0.5 ? "is-prev" : ""}" x1="${left}" y1="${y.toFixed(1)}" x2="${left + plotW}" y2="${y.toFixed(1)}"></line>
          <text class="intraday-axis-label" x="${left - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end">${value.toFixed(2)}</text>
          <text class="intraday-axis-label" x="${left + plotW + 8}" y="${(y + 4).toFixed(1)}" text-anchor="start">${pctText}</text>`;
      })
      .join("");
    const line = points
      .map((point, index) => `${index ? "L" : "M"}${xFor(point.slot).toFixed(1)},${yFor(point.price).toFixed(1)}`)
      .join(" ");
    const area = `${line} L${xFor(last.slot).toFixed(1)},${priceBottom.toFixed(1)} L${xFor(points[0].slot).toFixed(1)},${priceBottom.toFixed(1)} Z`;
    const avgPoints = points.filter((point) => point.avg !== null);
    const avgLine = avgPoints
      .map((point, index) => `${index ? "L" : "M"}${xFor(point.slot).toFixed(1)},${yFor(point.avg).toFixed(1)}`)
      .join(" ");
    const maxVolume = Math.max(1, ...points.map((point) => Math.max(0, point.volume || 0)));
    const barWidth = Math.max(1.4, (plotW / maxSlot) * 0.72);
    const volumeBars = points
      .map((point, index) => {
        if (!point.volume || point.volume <= 0) return "";
        const previousPrice = index > 0 ? points[index - 1].price : point.price;
        const tone = point.price > previousPrice ? "is-up" : point.price < previousPrice ? "is-down" : "is-flat";
        const height = Math.max(1, (point.volume / maxVolume) * volumeH);
        const x = xFor(point.slot) - barWidth / 2;
        const y = volumeBottom - height;
        return `<rect class="intraday-volume-bar ${tone}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barWidth.toFixed(1)}" height="${height.toFixed(1)}"></rect>`;
      })
      .join("");
    const eventMarkers = (Array.isArray(events) ? events : [])
      .map((event) => {
        const slot = intradaySlot(event && event.time);
        if (slot === null) return "";
        let nearest = points[0];
        let best = Math.abs(points[0].slot - slot);
        for (const point of points) {
          const distance = Math.abs(point.slot - slot);
          if (distance < best) {
            nearest = point;
            best = distance;
          }
        }
        const tone = event.tone === "up" ? "is-up" : event.tone === "down" ? "is-down" : "is-warn";
        const title = `${event.time || ""} ${event.label || ""} ${event.detail || ""}`.trim();
        return `<circle class="intraday-event-marker ${tone}" cx="${xFor(nearest.slot).toFixed(1)}" cy="${yFor(nearest.price).toFixed(1)}" r="3.4"><title>${esc(title)}</title></circle>`;
      })
      .join("");
    const timeMarks = [
      [0, "09:30"],
      [60, "10:30"],
      [121, "11:30/13:00"],
      [181, "14:00"],
      [241, "15:00"],
    ]
      .map(
        ([slot, label]) =>
          `<text class="intraday-axis-label" x="${xFor(slot).toFixed(1)}" y="${H - 7}" text-anchor="${slot === 0 ? "start" : slot === 241 ? "end" : "middle"}">${label}</text>`
      )
      .join("");
    const legend = `
      <div class="intraday-chart-legend">
        <span class="intraday-legend-item"><i class="intraday-legend-line ${priceClass}"></i>价格</span>
        <span class="intraday-legend-item"><i class="intraday-legend-line is-avg"></i>均价</span>
        <span class="intraday-legend-item"><i class="intraday-legend-line is-prev"></i>昨收 ${fmtPrice(prev)}</span>
        <span class="intraday-legend-item"><i class="intraday-legend-bar"></i>分钟量</span>
      </div>`;
    return `
      <div class="intraday-chart">
        <div class="intraday-chart-head">
          <span class="intraday-chart-title">分时走势</span>
          ${legend}
        </div>
        <div class="intraday-chart-canvas">
          <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="分时价格、均价与成交量走势">
            ${grid}
            <path class="intraday-price-area ${priceClass}" d="${area}"></path>
            ${avgLine ? `<path class="intraday-avg-line" d="${avgLine}"></path>` : ""}
            <path class="intraday-price-line ${priceClass}" d="${line}"></path>
            ${volumeBars}
            ${eventMarkers}
            <circle class="intraday-last-dot ${priceClass}" cx="${xFor(last.slot).toFixed(1)}" cy="${yFor(last.price).toFixed(1)}" r="3.6"></circle>
            ${timeMarks}
          </svg>
        </div>
      </div>`;
  }

  function renderIntradaySection(intraday) {
    if (!intraday || intraday.error) {
      return insightErrorPanel(
        "盘中异动暂时不可用",
        "INTRADAY PRICE ACTION",
        (intraday && intraday.error) || "盘中分时数据为空"
      );
    }
    const current = intraday.current || {};
    const detail = intraday.intraday || {};
    const events = Array.isArray(intraday.events) ? intraday.events : [];
    const thresholdValue = detail.thresholds && detail.thresholds.rapid_5m_pct !== undefined
      ? Number(detail.thresholds.rapid_5m_pct)
      : 3;
    const limitState = detail.limit_state;
    const limitLabel = detail.limit_state_label;
    const limitClass =
      limitState === "limit_up"
        ? "is-up"
        : limitState === "limit_down"
        ? "is-down"
        : limitLabel && limitLabel !== "正常" && limitLabel !== "—"
        ? "is-warn"
        : "";
    const limitChip =
      limitLabel && limitLabel !== "正常" && limitLabel !== "—"
        ? `<span class="intraday-limit ${limitClass}">${esc(limitLabel)}</span>`
        : "";
    const metrics = [
      ["5分钟涨速", detail.ret_5min_pct, "pct"],
      ["15分钟涨速", detail.ret_15min_pct, "pct"],
      ["振幅", current.amplitude_pct, "win"],
      ["换手率", current.turnover_pct, "win"],
      ["量比", current.volume_ratio, "ratio"],
      ["成交额", current.amount, "money"],
    ];
    const metricHtml = metrics
      .map(([label, value, type]) => {
        let rendered;
        if (type === "pct") rendered = `<b class="${trendClass(value)}">${fmtPct(value)}</b>`;
        else if (type === "win") rendered = `<b>${fmtWin(value)}</b>`;
        else if (type === "ratio") rendered = `<b>${value === null || value === undefined ? "—" : Number(value).toFixed(2)}</b>`;
        else rendered = `<b>${fmtMoney(value)}</b>`;
        return `<div class="intraday-metric"><span>${label}</span>${rendered}</div>`;
      })
      .join("");
    const extremes = [
      ["日内最高", fmtPrice(current.high)],
      ["日内最低", fmtPrice(current.low)],
      ["今开", fmtPrice(current.open)],
      ["昨收", fmtPrice(current.prev_close)],
    ]
      .map(([label, value]) => `<span>${label} <b>${value}</b></span>`)
      .join("");
    const eventList = events.length
      ? `<div class="intraday-events-head">最近异动（${events.length}）</div>
         <div class="intraday-event-list">
           ${events
             .map(
               (event) => `
                 <div class="intraday-event is-${esc(event.tone || "neutral")}">
                   <span class="intraday-event-time">${esc(event.time || "—")}</span>
                   <span class="intraday-event-label">${esc(event.label || "异动")}</span>
                   <span class="intraday-event-detail">${esc(event.detail || "")}</span>
                 </div>`
             )
             .join("")}
         </div>`
      : "";
    const fallback = !intraday.available
      ? `<div class="intraday-empty">分时数据暂不可用，当前仅显示实时行情汇总，稍后自动重试。</div>`
      : !events.length
      ? `<div class="intraday-empty">今日暂未触发 5 分钟快速拉升/跳水，或涨跌停异动。</div>`
      : "";
    const chartHtml = intraday.available
      ? buildIntradayChartHtml(detail.series, current.prev_close, events)
      : "";
    return `
      <section class="panel insight-panel intraday-panel">
        <div class="insight-head">
          <div>
            <div class="panel-kicker">INTRADAY PRICE ACTION</div>
            <h3 class="section-title">盘中股价异动</h3>
            <div class="section-sub">数据截至 ${esc(intraday.as_of || "—")} · ${esc(intraday.source || "腾讯分时")} · 5分钟涨跌 ≥ ${thresholdValue.toFixed(1)}% 识别快速异动</div>
          </div>
          ${limitChip}
        </div>
        ${chartHtml}
        <div class="intraday-stats">${metricHtml}</div>
        <div class="intraday-extremes">${extremes}</div>
        ${fallback}
        ${eventList}
        <p class="insight-note">${esc(intraday.disclaimer || "盘中异动仅描述价格变化，不构成投资建议。")} 涨跌停触及/打开按实时行情涨跌停价识别。</p>
      </section>`;
  }

  function stopStockExtraPolling() {
    if (state.extraTimer) clearTimeout(state.extraTimer);
    state.extraTimer = null;
    state.extraCode = null;
    state.extraToken += 1;
  }

  function startStockExtraPolling() {
    stopStockExtraPolling();
    if (!state.drawer || state.drawer.type !== "stock" || !state.drawer.data) return;
    const code = state.drawer.data.stock.code;
    if (!code) return;
    state.extraCode = code;
    const token = state.extraToken;
    fetchStockExtra(code, token);
  }

  async function fetchStockExtra(code, token) {
    try {
      const data = await api(`/api/stocks/${encodeURIComponent(code)}/extra`);
      if (token !== state.extraToken) return;
      if (!state.drawer || state.drawer.type !== "stock" || !state.drawer.data || state.drawer.data.stock.code !== code) return;
      renderStockExtraHtml(data);
    } catch (err) {
      if (token !== state.extraToken) return;
      const technicalRoot = byId("stock-technical-root");
      if (technicalRoot) {
        technicalRoot.innerHTML = insightErrorPanel(
          "技术指标暂时不可用",
          "MA · MACD",
          err && err.message ? err.message : "数据源暂时不可用，将自动重试。"
        );
      }
      const fundFlowRoot = byId("stock-extra-root");
      if (fundFlowRoot) {
        fundFlowRoot.innerHTML = insightErrorPanel(
          "资金流向暂时不可用",
          "FUND FLOW",
          err && err.message ? err.message : "数据源暂时不可用，将自动重试。"
        );
      }
      const stockUnusualRoot = byId("stock-unusual-slot");
      if (stockUnusualRoot) {
        stockUnusualRoot.className = "stock-unusual is-muted";
        stockUnusualRoot.textContent = "交易所异常波动记录暂不可用，将随详情数据重试。";
      }
      const intradayRoot = byId("stock-intraday-root");
      if (intradayRoot) {
        intradayRoot.innerHTML = insightErrorPanel(
          "盘中异动暂时不可用",
          "INTRADAY PRICE ACTION",
          err && err.message ? err.message : "数据源暂时不可用，将自动重试。"
        );
      }
    }
    if (token !== state.extraToken) return;
    if (state.drawer && state.drawer.type === "stock" && state.drawer.data && state.drawer.data.stock.code === code) {
      state.extraTimer = setTimeout(() => fetchStockExtra(code, token), 30000);
    }
  }

  function stockExtraPayload() {
    const data = state.stockExtra || {};
    const drawer = state.drawer;
    const position =
      drawer && drawer.type === "stock" && drawer.data ? activeStockPosition() : null;
    const mode = drawer && drawer.costMode ? drawer.costMode : position ? "fifo" : "price";
    const costSeries = [];
    const seatEvents = [];
    if (position && mode !== "price") {
      for (const point of position.curve || []) {
        const value = mode === "net" ? point.net_weighted_cost : point.fifo_cost;
        const numeric = Number(value);
        if (Number.isFinite(numeric) && numeric > 0) {
          costSeries.push({ date: String(point.date).slice(0, 10), value: numeric });
        }
      }
    }
    if (position) {
      for (const event of position.events || []) {
        seatEvents.push({
          date: String(event.trade_date).slice(0, 10),
          buy: num(event.buy_amt),
          sell: num(event.sell_amt),
        });
      }
    }
    return {
      lhbDaily: data.lhb_daily || [],
      fundDaily: data.fund_flow_daily || [],
      costMode: position ? mode : "price",
      costSeries,
      seatEvents,
      hasPositions: !!(drawer && drawer.type === "stock" && drawer.data && (drawer.data.positions || []).length),
    };
  }

  function renderKlineSlots() {
    const technical = state.stockExtra && state.stockExtra.technical;
    if (!technical) return;
    const extras = stockExtraPayload();
    const klineHtml = technical.chart
      ? buildKlineChartHtml(technical.chart, technical.current_price, technical.as_of, extras)
      : "";
    const slot = byId("stock-kline-slot");
    if (slot) slot.innerHTML = klineHtml;
  }

  function renderStockFlowSignal(day) {
    const root = byId("stock-flow-signal");
    if (!root) return;
    if (!day || day.error) {
      root.className = "stock-flow-signal is-muted";
      root.innerHTML = `<span>${day && day.error ? `资金流向暂不可用 · ${esc(day.error)}` : "暂未取得资金流向数据"}</span>`;
      return;
    }
    const quote = state.drawer && state.drawer.liveQuote ? state.drawer.liveQuote : (state.drawer && state.drawer.data ? state.drawer.data.stock : {});
    const change = num(quote.change_pct ?? quote.live_change_pct ?? quote.change_rate ?? day.change_pct);
    const net = Number(day.main_net ?? day.total_net ?? 0);
    if (!Number.isFinite(change) || !Number.isFinite(net)) {
      root.className = "stock-flow-signal is-muted";
      root.innerHTML = `<span>资金或涨跌数据不足，暂不作方向判断</span>`;
      return;
    }
    const flowText = net > 0 ? "资金流入" : net < 0 ? "资金流出" : "资金流平衡";
    let verdict = day.signal && day.signal.label ? day.signal.label : "资金流或股价方向不明显 · 暂不作判断";
    let tone = day.signal && day.signal.tone ? day.signal.tone : "flat";
    if (!(day.signal && day.signal.label)) {
      if (net > 0 && change > 0) { verdict = "资金流入且股价上涨 · 看多"; tone = "up"; }
      else if (net > 0 && change < 0) { verdict = "资金流入但股价下跌 · 观察"; tone = "watch"; }
      else if (net < 0 && change > 0) { verdict = "资金流出但股价上涨 · 风险"; tone = "risk"; }
      else if (net < 0 && change < 0) { verdict = "资金流出且股价下跌 · 看空"; tone = "down"; }
    }
    const dayText = day.is_previous_day ? `前一交易日 ${day.date ? shortDate(day.date) : ""} ` : (day.date ? shortDate(day.date) : "当日");
    const source = day.is_previous_day ? "前一交易日资金流向" : (day.source === "sina_intraday" ? "实时资金流向" : "资金流向数据");
    const flowBasis = day.main_net != null ? "主力净额" : "总净额";
    root.className = `stock-flow-signal is-${tone}`;
    root.innerHTML = `<span class="stock-flow-signal-label">${esc(dayText)}${esc(flowBasis)}${esc(flowText)} <b>${fmtMoney(net, { signed: true })}</b> · 股价 <b class="${trendClass(change)}">${fmtPct(change)}</b></span><strong>${esc(verdict)}</strong><small>${esc(source)} · 规则化盘面提示，不构成投资建议</small>`;
  }

  function renderStockUnusual(data) {
    const root = byId("stock-unusual-slot");
    if (!root) return;
    if (!data || data.error) {
      root.className = "stock-unusual is-muted";
      root.innerHTML = `<span>交易所异常波动记录暂不可用${data && data.error ? ` · ${esc(data.error)}` : ""}</span>`;
      return;
    }
    const items = Array.isArray(data.items) ? data.items : [];
    if (!items.length) {
      root.className = "stock-unusual is-muted";
      root.innerHTML = `<div class="stock-unusual-head"><strong>交易所异动追踪</strong><span>暂无公开异常波动记录</span></div><small>${esc(data.disclaimer || "")}</small>`;
      return;
    }
    const cards = items.slice(0, 5).map((item) => {
      const deviation = Number(item.deviation_pct);
      const target = Number(item.trigger_change_pct);
      const dayMove = Number(item.change_pct);
      const triggered = !!item.triggered;
      const tone = deviation < 0 ? "down" : "up";
      const details = [
        Number.isFinite(deviation) ? `区间偏离 ${fmtPct(deviation)}` : "",
        Number.isFinite(target) ? `收盘涨幅${deviation < 0 ? "小于" : "达到"}${fmtPct(target)}将触发严重异动` : "",
        Number.isFinite(dayMove) ? `当日涨跌 ${fmtPct(dayMove)}` : "",
      ].filter(Boolean).join(" · ");
      return `<article class="stock-unusual-item is-${tone}"><div><b>${esc(item.date || "日期未知")}</b><span class="stock-unusual-badge ${triggered ? "is-triggered" : ""}">${triggered ? "已触发" : "风险测算"}</span></div><p>${esc(details || "交易所异常波动记录")}</p>${item.rule ? `<small>规则：${esc(item.rule)}</small>` : ""}</article>`;
    }).join("");
    root.className = "stock-unusual";
    root.innerHTML = `<div class="stock-unusual-head"><strong>交易所异动追踪</strong><span>${items.length} 条公开记录</span></div><div class="stock-unusual-list">${cards}</div><small>${esc(data.source || "东方财富公开数据")} · ${esc(data.disclaimer || "")}</small>`;
  }

  function renderStockExtraHtml(data) {
    if (data && data.code) {
      state.stockExtra = data;
      renderStockFlowSignal(data.current_fund_flow);
      renderStockUnusual(data.stock_unusual);
      const technical = data.technical || {};
      state.stockKline = technical.chart ? { code: String(data.code), chart: technical.chart } : null;
      const drawer = state.drawer;
      if (drawer && drawer.type === "stock" && drawer.data && drawer.data.stock && drawer.data.stock.code === String(data.code)) {
        updateStockChart();
      }
    }
    const technicalRoot = byId("stock-technical-root");
    if (technicalRoot) {
      technicalRoot.innerHTML = renderTechnicalSection(
        data.technical || { error: "技术指标数据为空" },
        stockExtraPayload()
      );
    }
    renderKlineSlots();
    const fundFlowRoot = byId("stock-extra-root");
    if (fundFlowRoot) {
      fundFlowRoot.innerHTML = renderFundFlowSection(data.fund_flow || { error: "资金流向数据为空" });
    }
    const intradayRoot = byId("stock-intraday-root");
    if (intradayRoot) {
      intradayRoot.innerHTML = renderIntradaySection(data.intraday || { error: "盘中异动数据为空" });
    }
  }

  function renderLiveProbabilityLoadingHtml() {
    return `
      <div class="panel insight-loading">
        <div class="panel-kicker">NEXT-DAY PROBABILITY · LIVE MODEL</div>
        <div class="skeleton skeleton-card" style="height:150px;margin-top:12px"></div>
      </div>`;
  }

  function stopLiveProbabilityPolling() {
    if (state.liveProbTimer) clearTimeout(state.liveProbTimer);
    state.liveProbTimer = null;
    state.liveProbCode = null;
    state.liveProbToken += 1;
  }

  function startLiveProbabilityPolling() {
    stopLiveProbabilityPolling();
    if (!state.drawer || state.drawer.type !== "stock" || !state.drawer.data) return;
    const code = state.drawer.data.stock.code;
    if (!code) return;
    state.liveProbCode = code;
    const token = state.liveProbToken;
    fetchLiveProbability(code, token);
  }

  async function fetchLiveProbability(code, token) {
    try {
      const data = await api(`/api/stocks/${encodeURIComponent(code)}/probability`);
      if (token !== state.liveProbToken) return;
      if (!state.drawer || state.drawer.type !== "stock" || !state.drawer.data || state.drawer.data.stock.code !== code) return;
      renderLiveProbability(data);
    } catch (err) {
      if (token !== state.liveProbToken) return;
      renderLiveProbability({
        available: false,
        reason: "request_failed",
        message: err && err.message ? err.message : "实时概率服务请求失败。",
      });
    }
    if (token !== state.liveProbToken) return;
    if (state.drawer && state.drawer.type === "stock" && state.drawer.data && state.drawer.data.stock.code === code) {
      state.liveProbTimer = setTimeout(() => fetchLiveProbability(code, token), 15000);
    }
  }

  function renderLiveProbability(data) {
    const root = byId("stock-probability-root");
    if (!root) return;
    if (!data || !data.available || !data.stock) {
      const reason = data && data.reason;
      let title = "实时概率服务未连接";
      let message = (data && data.message) || "请在带 Python 3.14 研究环境的电脑上启动概率 worker。";
      if (reason === "not_covered") {
        title = "该股暂不在实时覆盖范围";
      } else if (reason === "no_latest_market_data") {
        title = "暂无最新交易日行情";
      } else if (reason === "worker_not_running") {
        title = "实时概率服务未启动";
      }
      const market = data && data.market;
      const marketLine =
        market && market.up_prob !== undefined && market.up_prob !== null
          ? `<div class="prob-market-line">上证指数参考：上涨 ${(Number(market.up_prob) * 100).toFixed(1)}% · 下跌/平盘 ${(Number(market.down_prob) * 100).toFixed(1)}%</div>`
          : "";
      root.innerHTML = `
        <section class="panel insight-panel probability-panel is-unavailable">
          <div class="insight-head">
            <div>
              <div class="panel-kicker">NEXT-DAY PROBABILITY · LIVE MODEL</div>
              <h3 class="section-title">明日涨跌概率</h3>
            </div>
            <span class="prob-live prob-live-off"><i></i>未连接</span>
          </div>
          <div class="prob-unavailable">
            <b>${esc(title)}</b>
            <p>${esc(message)}</p>
            ${reason === "worker_not_running" ? '<p>启动命令：<code>py -3.14 research\\probability\\live_worker.py</code>；或双击“启动概率实时服务.bat”。</p>' : ""}
            ${marketLine}
          </div>
          <p class="insight-note">实时模型基于公开数据和研究环境，不构成投资建议。</p>
        </section>`;
      return;
    }
    const stock = data.stock;
    const validation = data.validation || {};
    const chosen = validation.stock_chosen || {};
    const market = data.market || {};
    const up = num(stock.up_prob);
    const down = num(stock.down_prob);
    const pct = (value) => `${(num(value) * 100).toFixed(1)}%`;
    const ci = Array.isArray(stock.ci_95_reference) && stock.ci_95_reference.length === 2
      ? `${pct(stock.ci_95_reference[0])}–${pct(stock.ci_95_reference[1])}`
      : null;
    const spread = Array.isArray(stock.model_spread) && stock.model_spread.length === 2
      ? `${pct(stock.model_spread[0])}–${pct(stock.model_spread[1])}`
      : null;
    const stale = !!data.stale;
    const missingCount = Number(data.missing_count || 0);
    const statusText = stale
      ? `服务已暂停${data.age_seconds !== null && data.age_seconds !== undefined ? `（${Math.round(num(data.age_seconds))} 秒未更新）` : ""}`
      : data.is_intraday_provisional ? "实时 · 盘中暂定" : "实时";
    const marketLine =
      market.up_prob !== undefined && market.up_prob !== null
        ? `<span>上证指数参考：上涨 <b>${pct(market.up_prob)}</b> · 下跌/平盘 <b>${pct(market.down_prob)}</b></span>`
        : "";
    const accuracy = chosen.accuracy !== undefined ? `准确率 ${(num(chosen.accuracy) * 100).toFixed(1)}%` : "";
    const auc = chosen.auc !== undefined ? `AUC ${num(chosen.auc).toFixed(3)}` : "";
    const notes = Array.isArray(data.notes) && data.notes.length
      ? data.notes.join(" ")
      : "样本外没有可靠方向优势；概率只作研究性参考，不构成投资建议。";
    root.innerHTML = `
      <section class="panel insight-panel probability-panel">
        <div class="insight-head">
          <div>
            <div class="panel-kicker">NEXT-DAY PROBABILITY · LIVE MODEL</div>
            <h3 class="section-title">明日涨跌概率</h3>
            <div class="section-sub">目标 ${esc(stock.target_date || data.target_date || "—")} 收盘相对 ${esc(stock.feature_date || data.feature_date || "—")} 收盘；平盘计入非上涨。</div>
          </div>
          <div class="prob-head-status">
            <div class="prob-head-tags">
              <span class="prob-live ${stale ? "prob-live-off" : ""}"><i></i>${esc(statusText)}</span>
              ${stock.research_member === false ? '<span class="prob-extrapolated">扩展覆盖 · 模型外推</span>' : ""}
            </div>
            <span class="prob-model">${esc(data.model_version || "—")}</span>
          </div>
        </div>
        <div class="prob-main">
          <div class="prob-side prob-up">
            <span class="prob-label">上涨概率</span>
            <b id="prob-up">${pct(up)}</b>
          </div>
          <div class="prob-side prob-down">
            <span class="prob-label">下跌 / 平盘</span>
            <b id="prob-down">${pct(down)}</b>
          </div>
          <div class="prob-balance" aria-hidden="true">
            <span class="prob-balance-up" style="width:${(Math.max(0, Math.min(1, up)) * 100).toFixed(1)}%"></span>
          </div>
        </div>
        <div class="prob-meta">
          ${ci ? `<div><span>95% 参考区间（研究快照）</span><b>${ci}</b></div>` : ""}
          <div><span>模型组件范围</span><b>${spread || "—"}</b></div>
          <div><span>样本外</span><b>${esc([accuracy, auc].filter(Boolean).join(" · ") || "—")}</b></div>
          <div><span>更新时间</span><b>${esc(fmtTimestamp(data.generated_at))}</b></div>
        </div>
        <div class="prob-foot">
          ${marketLine}
          <span>实时覆盖 ${num(data.coverage_count)}/${num(data.universe_size)} 只股票${missingCount ? `（停牌/无最新行情 ${missingCount} 只）` : ""}</span>
        </div>
        <p class="insight-note">${esc(notes)}${stock.research_member === false ? " 该股不在原100只研究股票池内，概率为模型外推，未经单独验证。" : ""} 95% 区间与样本外指标来自研究模型快照；实时点估计按最新行情重算。${esc(data.is_intraday_provisional ? "当前为盘中暂定值，收盘后以最终行情重算。" : "基于最新交易日行情。")}</p>
      </section>`;
  }

  function insightErrorPanel(title, kicker, message) {
    return `
      <section class="panel insight-panel">
        <div class="panel-kicker">${esc(kicker || "INSIGHT")}</div>
        <h3 class="section-title">${esc(title || "数据暂时不可用")}</h3>
        <p class="insight-error">${esc(message || "请稍后重试。")}</p>
      </section>`;
  }

  function renderFundFlowSection(fundFlow) {
    if (fundFlow.error) {
      return insightErrorPanel("资金流向暂时不可用", "FUND FLOW", fundFlow.error);
    }
    const days = Array.isArray(fundFlow.days) ? fundFlow.days : [];
    if (!days.length) {
      return insightErrorPanel("暂无资金流向数据", "FUND FLOW", "该股票暂时没有可用的按日资金流向数据。");
    }
    const latest = days[days.length - 1];
    const summary = fundFlow.summary || {};
    const window5 = Math.min(5, days.length);
    const window10 = Math.min(10, days.length);
    const categoryCards = FLOW_CATEGORY_ORDER.map(([key, fallbackLabel]) => {
      const item = (latest.categories || {})[key];
      if (!item) return "";
      const total = num(item.inflow) + num(item.outflow);
      const inPct = total > 0 ? (num(item.inflow) / total) * 100 : 50;
      return `
        <div class="flow-cat-card">
          <div class="flow-cat-top">
            <span class="flow-cat-name">${esc(item.label || fallbackLabel)}</span>
            <span class="flow-cat-net ${trendClass(item.net)}">${fmtMoney(item.net, { signed: true })}</span>
          </div>
          <div class="flow-cat-meter" aria-hidden="true">
            <span class="in" style="width:${inPct.toFixed(1)}%"></span>
            <span class="out" style="width:${(100 - inPct).toFixed(1)}%"></span>
          </div>
          <div class="flow-cat-io">
            <span>流入 <b>${fmtMoney(item.inflow)}</b></span>
            <span>流出 <b>${fmtMoney(item.outflow)}</b></span>
          </div>
        </div>`;
    }).join("");

    const tableRows = days
      .slice()
      .reverse()
      .map((day) => {
        const cats = day.categories || {};
        const catCells = FLOW_CATEGORY_ORDER.map(([key, fallbackLabel]) => {
          const item = cats[key] || {};
          return `<td class="num ${trendClass(item.net)}">${fmtMoney(item.net, { signed: true })}</td>`;
        }).join("");
        const sessionChip = day.intraday
          ? ` <span class="chip chip-red">${esc(day.session || "盘中")}</span>`
          : "";
        return `
          <tr>
            <td class="flow-date-cell">${esc(shortDate(day.date))}${sessionChip}</td>
            ${catCells}
            <td class="num ${trendClass(day.main_net)}">${fmtMoney(day.main_net, { signed: true })}</td>
            <td class="num">${fmtMoney(day.total_inflow)}</td>
            <td class="num">${fmtMoney(day.total_outflow)}</td>
            <td class="num ${trendClass(day.total_net)}">${fmtMoney(day.total_net, { signed: true })}</td>
          </tr>`;
      })
      .join("");

    return `
      <section class="panel insight-panel">
        <div class="insight-head">
          <div>
            <div class="panel-kicker">FUND FLOW · DAILY</div>
            <h3 class="section-title">资金流入流出明细</h3>
            <div class="section-sub">超大单 / 大单 / 中单 / 小单，按日对比；金额为主动买卖口径。来源：${esc(fundFlow.source || "新浪财经资金流向")}。</div>
          </div>
          <span class="section-count">${days.length} 个交易日</span>
        </div>
        <div class="flow-summary-row">
          <div class="flow-summary-card">
            <span class="flow-summary-label">最新交易日${latest.intraday ? ` · ${esc(latest.session || "盘中")}` : ""}</span>
            <b class="flow-summary-value ${trendClass(latest.total_net)}">${fmtMoney(latest.total_net, { signed: true })}</b>
            <span class="flow-summary-sub">${esc(shortDate(latest.date))} · 总流入 ${fmtMoney(latest.total_inflow)} / 总流出 ${fmtMoney(latest.total_outflow)}</span>
          </div>
          <div class="flow-summary-card">
            <span class="flow-summary-label">近 ${window5} 日主力净额</span>
            <b class="flow-summary-value ${trendClass(summary.main_net_5d)}">${fmtMoney(summary.main_net_5d, { signed: true })}</b>
            <span class="flow-summary-sub">主力 = 超大单 + 大单；总流入 ${fmtMoney(summary.total_inflow_5d)} / 总流出 ${fmtMoney(summary.total_outflow_5d)}</span>
          </div>
          <div class="flow-summary-card">
            <span class="flow-summary-label">近 ${window10} 日主力净额</span>
            <b class="flow-summary-value ${trendClass(summary.main_net_10d)}">${fmtMoney(summary.main_net_10d, { signed: true })}</b>
            <span class="flow-summary-sub">按日累计；正值为净流入，负值为净流出</span>
          </div>
        </div>
        <div class="flow-latest-head">
          <div>
            <div class="panel-kicker">LATEST SESSION</div>
            <div class="flow-latest-title">最新交易日分档明细 <span class="chip ${latest.intraday ? "chip-red" : "chip-neutral"}">${esc(latest.session || "收盘")} ${esc(shortDate(latest.date))}</span></div>
          </div>
          <span class="flow-latest-note">净额 = 流入 − 流出</span>
        </div>
        <div class="flow-cat-grid">${categoryCards}</div>
        <div class="flow-chart-head">
          <div>
            <div class="panel-kicker">DAILY TOTAL</div>
            <div class="flow-chart-title">每日总流入 / 总流出</div>
          </div>
          <div class="flow-chart-legend">
            <span><i class="dot dot-in"></i>总流入</span>
            <span><i class="dot dot-out"></i>总流出</span>
          </div>
        </div>
        <div class="flow-chart">${buildFundFlowChart(days)}</div>
        <div class="table-scroll">
          <table class="mini-table flow-table">
            <thead>
              <tr>
                <th>日期</th>
                <th>超大单净额</th>
                <th>大单净额</th>
                <th>中单净额</th>
                <th>小单净额</th>
                <th>主力净额</th>
                <th>总流入</th>
                <th>总流出</th>
                <th>总净额</th>
              </tr>
            </thead>
            <tbody>${tableRows}</tbody>
          </table>
        </div>
        <p class="insight-note">历史交易日的分档流入/流出按新浪财经的分档成交额与净额拆分；最新交易日使用实时分档数据。不同数据商的订单分档口径可能不同，净额 = 流入 − 流出。</p>
      </section>`;
  }

  function buildFundFlowChart(days) {
    const items = days.slice(-10);
    if (!items.length) return "";
    const width = 1000;
    const height = 236;
    const pad = { left: 62, right: 16, top: 14, bottom: 28 };
    const plotW = width - pad.left - pad.right;
    const plotH = height - pad.top - pad.bottom;
    const values = items.flatMap((day) => [num(day.total_inflow), num(day.total_outflow)]);
    const maxValue = Math.max(1, ...values);
    const niceMax = maxValue * 1.12;
    const y = (value) => pad.top + plotH - (num(value) / niceMax) * plotH;
    const ticks = [0, 0.25, 0.5, 0.75, 1];
    const grid = ticks
      .map((ratio) => {
        const yy = pad.top + plotH - ratio * plotH;
        return `<line class="grid-line" x1="${pad.left}" y1="${yy.toFixed(1)}" x2="${width - pad.right}" y2="${yy.toFixed(1)}"></line>
          <text class="axis-label" x="${pad.left - 8}" y="${(yy + 3.5).toFixed(1)}" text-anchor="end">${esc(fmtMoney(niceMax * ratio))}</text>`;
      })
      .join("");
    const groupW = plotW / items.length;
    const barW = Math.min(15, Math.max(5, groupW * 0.26));
    const gap = Math.max(2, groupW * 0.06);
    const bars = items
      .map((day, index) => {
        const center = pad.left + groupW * (index + 0.5);
        const inHeight = Math.max(1, (num(day.total_inflow) / niceMax) * plotH);
        const outHeight = Math.max(1, (num(day.total_outflow) / niceMax) * plotH);
        const inX = center - gap / 2 - barW;
        const outX = center + gap / 2;
        return `
          <g>
            <rect class="flow-chart-bar-in" x="${inX.toFixed(1)}" y="${y(day.total_inflow).toFixed(1)}" width="${barW.toFixed(1)}" height="${inHeight.toFixed(1)}" rx="2"><title>${esc(shortDate(day.date))} 流入 ${esc(fmtMoney(day.total_inflow))}</title></rect>
            <rect class="flow-chart-bar-out" x="${outX.toFixed(1)}" y="${y(day.total_outflow).toFixed(1)}" width="${barW.toFixed(1)}" height="${outHeight.toFixed(1)}" rx="2"><title>${esc(shortDate(day.date))} 流出 ${esc(fmtMoney(day.total_outflow))}</title></rect>
            <text class="flow-chart-x" x="${center.toFixed(1)}" y="${height - 9}" text-anchor="middle">${esc(shortDate(day.date))}</text>
          </g>`;
      })
      .join("");
    return `<svg class="flow-chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="每日资金总流入与总流出对比">${grid}${bars}</svg>`;
  }

  const KLINE_MA_COLORS = {
    5: "#e0862b",
    10: "#c9a227",
    20: "#3d7fc1",
    30: "#8b5cf6",
    60: "#2a8f7f",
  };

  const klineLhbSeats = new Map();

  function buildKlineChartHtml(chart, currentPrice, asOf, extras = {}) {
    const bars = chart && Array.isArray(chart.bars) ? chart.bars : [];
    const maSeries = (chart && chart.ma) || {};
    const costMode = extras.costMode || "price";
    const hasPositions = !!extras.hasPositions;
    const costByDate = new Map();
    for (const point of Array.isArray(extras.costSeries) ? extras.costSeries : []) {
      const value = Number(point.value);
      if (Number.isFinite(value) && value > 0) costByDate.set(String(point.date).slice(0, 10), value);
    }
    const seatEventsByDate = new Map();
    for (const event of Array.isArray(extras.seatEvents) ? extras.seatEvents : []) {
      seatEventsByDate.set(String(event.date).slice(0, 10), event);
    }
    const lhbByDate = new Map(
      (Array.isArray(extras.lhbDaily) ? extras.lhbDaily : []).map((item) => [String(item.date), item])
    );
    klineLhbSeats.clear();
    for (const [date, item] of lhbByDate) {
      const seats = Array.isArray(item.seats) ? item.seats : [];
      if (seats.length) klineLhbSeats.set(date, { summary: item, seats });
    }
    const fundByDate = new Map(
      (Array.isArray(extras.fundDaily) ? extras.fundDaily : []).map((item) => [String(item.date), item])
    );
    const periods = (chart && Array.isArray(chart.periods) ? chart.periods : [5, 10, 20, 30, 60]).filter(
      (period) => Array.isArray(maSeries[String(period)])
    );
    if (bars.length < 5) {
      return `
        <div class="kline-block">
          <div class="kline-head">
            <span class="kline-title">日K线 · 均线</span>
          </div>
          <div class="mini-empty">日K样本不足，暂时无法绘制 K 线图。</div>
        </div>`;
    }

    const W = 960;
    const fundH = 54;
    const H = 356 + fundH + 10;
    const left = 52;
    const right = 14;
    const top = 14;
    const bottom = 26;
    const gap = 9;
    const volumeH = 54;
    const plotW = W - left - right;
    const priceH = H - top - bottom - volumeH - gap - fundH - 10;
    const priceBottom = top + priceH;
    const volumeTop = priceBottom + gap;
    const volumeBottom = volumeTop + volumeH;
    const fundTop = volumeBottom + 10;
    const fundBottom = fundTop + fundH;

    const values = [];
    for (const bar of bars) {
      values.push(num(bar.high), num(bar.low), num(bar.close));
    }
    if (costMode !== "price") {
      for (const value of costByDate.values()) values.push(value);
    }
    for (const period of periods) {
      for (const value of maSeries[String(period)] || []) {
        if (value !== null && value !== undefined && Number.isFinite(Number(value))) values.push(Number(value));
      }
    }
    const rawMax = Math.max(...values);
    const rawMin = Math.min(...values);
    const pad = Math.max((rawMax - rawMin) * 0.08, rawMax * 0.004);
    const yMax = rawMax + pad;
    const yMin = Math.max(0, rawMin - pad);
    const yRange = yMax - yMin || 1;
    const slot = plotW / bars.length;
    const candleW = Math.max(1.2, slot * 0.62);
    const xFor = (index) => left + slot * (index + 0.5);
    const yFor = (value) => top + ((yMax - value) / yRange) * priceH;

    const grid = [0, 0.25, 0.5, 0.75, 1]
      .map((fraction) => {
        const value = yMax - fraction * yRange;
        const y = top + fraction * priceH;
        return `
          <line class="kline-grid-line" x1="${left}" y1="${y.toFixed(1)}" x2="${left + plotW}" y2="${y.toFixed(1)}"></line>
          <text class="kline-axis-label" x="${left - 7}" y="${(y + 3.5).toFixed(1)}" text-anchor="end">${value.toFixed(2)}</text>`;
      })
      .join("");

    const maxVolume = Math.max(1, ...bars.map((bar) => Math.max(0, num(bar.volume))));
    const fundValues = [];
    for (const bar of bars) {
      const entry = fundByDate.get(String(bar.date));
      if (!entry) continue;
      fundValues.push(num(entry.inflow), num(entry.outflow));
    }
    const maxFund = Math.max(1, ...fundValues);
    const fundBarW = Math.max(1, Math.min(slot * 0.3, 6));
    const fundBars = bars
      .map((bar, index) => {
        const entry = fundByDate.get(String(bar.date));
        if (!entry) return "";
        const x = xFor(index);
        const inflow = Math.max(0, num(entry.inflow));
        const outflow = Math.max(0, num(entry.outflow));
        const inH = (inflow / maxFund) * fundH;
        const outH = (outflow / maxFund) * fundH;
        return `
          <rect class="kline-fund-in" x="${(x - fundBarW - 0.6).toFixed(1)}" y="${(fundBottom - inH).toFixed(1)}" width="${fundBarW.toFixed(1)}" height="${inH.toFixed(1)}"></rect>
          <rect class="kline-fund-out" x="${(x + 0.6).toFixed(1)}" y="${(fundBottom - outH).toFixed(1)}" width="${fundBarW.toFixed(1)}" height="${outH.toFixed(1)}"></rect>`;
      })
      .join("");
    const fundLabel = fundValues.length
      ? `<text class="kline-strip-label" x="${left - 7}" y="${(fundTop + 8).toFixed(1)}" text-anchor="end">资金</text>
         <text class="kline-axis-label" x="${left + 2}" y="${(fundTop + 8).toFixed(1)}" text-anchor="start">峰值 ${(maxFund / 1e8).toFixed(2)}亿</text>`
      : "";
    const candles = bars
      .map((bar, index) => {
        const open = num(bar.open);
        const close = num(bar.close);
        const high = num(bar.high);
        const low = num(bar.low);
        const previousBar = index > 0 ? bars[index - 1] : null;
        const previousClose = previousBar ? num(previousBar.close) : null;
        const lhb = lhbByDate.get(String(bar.date));
        const fund = fundByDate.get(String(bar.date));
        const up = close >= open;
        const tone = up ? "is-up" : "is-down";
        const x = xFor(index);
        const bodyTop = yFor(Math.max(open, close));
        const bodyBottom = yFor(Math.min(open, close));
        const bodyH = Math.max(1, bodyBottom - bodyTop);
        const volume = Math.max(0, num(bar.volume));
        const volumeBar = volume
          ? `<rect class="kline-volume-bar ${tone}" x="${(x - candleW / 2).toFixed(1)}" y="${(volumeBottom - (volume / maxVolume) * volumeH).toFixed(1)}" width="${candleW.toFixed(1)}" height="${((volume / maxVolume) * volumeH).toFixed(1)}"></rect>`
          : "";
        const maText = periods
          .map((period) => {
            const value = (maSeries[String(period)] || [])[index];
            if (value === null || value === undefined || !Number.isFinite(Number(value))) return "";
            return `MA${period} ${Number(value).toFixed(2)}`;
          })
          .filter(Boolean)
          .join("|");
        const hitLabel = `${bar.date || ""} 收${fmtPrice(close)} 开${fmtPrice(open)} 高${fmtPrice(high)} 低${fmtPrice(low)}`;
        const markerY = lhb && num(lhb.net_amt) < 0 ? yFor(high) - 9 : yFor(low) + 9;
        const marker = lhb
          ? num(lhb.net_amt) >= 0
            ? `<path class="kline-lhb-marker is-buy" d="M${(x - 3.6).toFixed(1)},${(markerY + 4.5).toFixed(1)} L${(x + 3.6).toFixed(1)},${(markerY + 4.5).toFixed(1)} L${x.toFixed(1)},${(markerY - 2.5).toFixed(1)} Z"></path>`
            : `<path class="kline-lhb-marker is-sell" d="M${(x - 3.6).toFixed(1)},${(markerY - 4.5).toFixed(1)} L${(x + 3.6).toFixed(1)},${(markerY - 4.5).toFixed(1)} L${x.toFixed(1)},${(markerY + 2.5).toFixed(1)} Z"></path>`
          : "";
        const lhbAttrs = lhb
          ? ` data-lhb-buy="${num(lhb.buy_amt)}" data-lhb-sell="${num(lhb.sell_amt)}" data-lhb-net="${num(lhb.net_amt)}"`
          : "";
        const lhbClickable = klineLhbSeats.has(String(bar.date)) ? ` data-lhb-date="${attr(bar.date || "")}"` : "";
        const fundAttrs = fund
          ? ` data-fund-in="${num(fund.inflow)}" data-fund-out="${num(fund.outflow)}" data-fund-main="${num(fund.main_net)}"`
          : "";
        return `
          <g class="kline-candle ${tone}" data-candle-index="${index}">
            <line class="kline-wick" x1="${x.toFixed(1)}" y1="${yFor(high).toFixed(1)}" x2="${x.toFixed(1)}" y2="${yFor(low).toFixed(1)}"></line>
            <rect class="kline-body" x="${(x - candleW / 2).toFixed(1)}" y="${bodyTop.toFixed(1)}" width="${candleW.toFixed(1)}" height="${bodyH.toFixed(1)}"></rect>
            ${marker}
            ${volumeBar}
          </g>
          <rect class="kline-hit${lhbClickable ? " is-lhb" : ""}" x="${(left + slot * index).toFixed(1)}" y="${top}" width="${slot.toFixed(2)}" height="${(H - top - 4).toFixed(1)}" data-kline-index="${index}" data-date="${attr(bar.date || "")}" data-open="${open}" data-high="${high}" data-low="${low}" data-close="${close}" data-prev="${previousClose === null ? "" : previousClose}" data-volume="${volume}" data-ma="${attr(maText)}"${lhbAttrs}${fundAttrs}${lhbClickable} aria-label="${attr(hitLabel)}"></rect>`;
      })
      .join("");

    const maLines = periods
      .map((period) => {
        const series = maSeries[String(period)] || [];
        const points = [];
        series.forEach((value, index) => {
          if (index >= bars.length) return;
          if (value === null || value === undefined || !Number.isFinite(Number(value))) return;
          points.push(`${points.length ? "L" : "M"}${xFor(index).toFixed(1)},${yFor(Number(value)).toFixed(1)}`);
        });
        if (points.length < 2) return "";
        return `<path class="kline-ma-line" d="${points.join(" ")}" stroke="${KLINE_MA_COLORS[period] || "#888"}"></path>`;
      })
      .join("");

    const lastIndex = bars.length - 1;
    const lastBar = bars[lastIndex];
    const lastClose = num(lastBar.close);
    const lastTone = lastClose >= num(lastBar.open) ? "is-up" : "is-down";
    const priceLine = `
      <line class="kline-last-line" x1="${left}" y1="${yFor(lastClose).toFixed(1)}" x2="${left + plotW}" y2="${yFor(lastClose).toFixed(1)}"></line>
      <rect class="kline-last-tag ${lastTone}" x="${left + plotW + 1}" y="${(yFor(lastClose) - 8).toFixed(1)}" width="0" height="0"></rect>`;

    const labelCount = Math.min(6, bars.length);
    const step = Math.max(1, Math.floor((bars.length - 1) / Math.max(1, labelCount - 1)));
    const dateLabels = bars
      .map((bar, index) => ({ bar, index }))
      .filter(({ index }) => index % step === 0 || index === bars.length - 1)
      .map(
        ({ bar, index }) =>
          `<text class="kline-axis-label" x="${xFor(index).toFixed(1)}" y="${H - 6}" text-anchor="middle">${esc(String(bar.date || "").slice(5))}</text>`
      )
      .join("");

    const lastMaValues = periods
      .map((period) => {
        const series = maSeries[String(period)] || [];
        const value = series[lastIndex];
        if (value === null || value === undefined || !Number.isFinite(Number(value))) return "";
        return `<span class="kline-legend-item"><i style="background:${KLINE_MA_COLORS[period] || "#888"}"></i>MA${period}<b>${Number(value).toFixed(2)}</b></span>`;
      })
      .join("");

    let costPath = "";
    let seatMarkers = "";
    if (costMode !== "price" && costByDate.size) {
      let carried = null;
      let started = false;
      const segments = [];
      bars.forEach((bar, index) => {
        const date = String(bar.date).slice(0, 10);
        if (costByDate.has(date)) carried = costByDate.get(date);
        if (carried === null) return;
        segments.push(`${started ? "L" : "M"}${xFor(index).toFixed(1)},${yFor(carried).toFixed(1)}`);
        started = true;
      });
      if (segments.length > 1) {
        const stroke = costMode === "net" ? "#aa7830" : "#d63e2f";
        const dash = costMode === "net" ? ' stroke-dasharray="6 4"' : "";
        costPath = `<path class="kline-cost-line" d="${segments.join(" ")}" stroke="${stroke}"${dash}></path>`;
      }
    }
    for (const bar of bars) {
      const event = seatEventsByDate.get(String(bar.date).slice(0, 10));
      if (!event) continue;
      const index = bars.indexOf(bar);
      const x = xFor(index);
      if (num(event.buy) > 0) {
        const py = yFor(num(bar.high)) - 8;
        seatMarkers += `<path class="kline-seat-marker is-buy" d="M${x.toFixed(1)},${(py - 5).toFixed(1)} L${(x + 4.6).toFixed(1)},${(py + 2).toFixed(1)} L${(x - 4.6).toFixed(1)},${(py + 2).toFixed(1)} Z"></path>`;
      }
      if (num(event.sell) > 0) {
        const py = yFor(num(bar.low)) + 8;
        seatMarkers += `<path class="kline-seat-marker is-sell" d="M${x.toFixed(1)},${(py + 5).toFixed(1)} L${(x + 4.6).toFixed(1)},${(py - 2).toFixed(1)} L${(x - 4.6).toFixed(1)},${(py - 2).toFixed(1)} Z"></path>`;
      }
    }
    const costLegend =
      costMode === "price"
        ? ""
        : `<span class="kline-legend-item"><i style="background:${costMode === "net" ? "#aa7830" : "#d63e2f"}"></i>${costMode === "net" ? "对话口径成本" : "FIFO 剩余成本"}</span>`;

    const rangeText = chart.start && chart.end ? `${esc(chart.start)} 至 ${esc(chart.end)}` : "";
    return `
      <div class="kline-block">
        <div class="kline-head">
          <span class="kline-title">日K线 · 均线</span>
          ${
            hasPositions
              ? `<div class="kline-modes" role="group" aria-label="K线叠加口径">
                   <button class="kline-mode ${costMode === "price" ? "is-active" : ""}" type="button" data-action="kline-cost-mode" data-mode="price">仅K线</button>
                   <button class="kline-mode ${costMode === "fifo" ? "is-active" : ""}" type="button" data-action="kline-cost-mode" data-mode="fifo">FIFO 成本</button>
                   <button class="kline-mode ${costMode === "net" ? "is-active" : ""}" type="button" data-action="kline-cost-mode" data-mode="net">对话口径</button>
                 </div>`
              : ""
          }
          <div class="kline-legend">${lastMaValues}${costLegend}</div>
        </div>
        <div class="kline-canvas">
          <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="日K线蜡烛图与 MA5、MA10、MA20、MA30、MA60 均线">
            ${grid}
            ${candles}
            ${maLines}
            ${costPath}
            ${seatMarkers}
            ${priceLine}
            <line class="kline-strip-line" x1="${left}" y1="${volumeTop - 3}" x2="${left + plotW}" y2="${volumeTop - 3}"></line>
            <text class="kline-strip-label" x="${left - 7}" y="${(volumeTop + 8).toFixed(1)}" text-anchor="end">量</text>
            <line class="kline-strip-line" x1="${left}" y1="${fundTop - 4}" x2="${left + plotW}" y2="${fundTop - 4}"></line>
            ${fundBars}
            ${fundLabel}
            <line class="kline-fund-base" x1="${left}" y1="${fundBottom}" x2="${left + plotW}" y2="${fundBottom}"></line>
            <line class="kline-cross" x1="0" y1="${top}" x2="0" y2="${H - bottom}" hidden></line>
            ${dateLabels}
          </svg>
          <div class="kline-tip" data-kline-tip hidden></div>
        </div>
        <div class="kline-foot">
          <span class="kline-foot-legend">
            <i class="kline-swatch is-buy"></i>龙虎榜净买入
            <i class="kline-swatch is-sell"></i>龙虎榜净卖出
            ${seatMarkers ? '<i class="kline-swatch is-seat-buy"></i>所选席位买入 <i class="kline-swatch is-seat-sell"></i>所选席位卖出' : ""}
            <i class="kline-swatch is-in"></i>资金流入
            <i class="kline-swatch is-out"></i>资金流出
          </span>
          <span>共 ${bars.length} 根日K${rangeText ? ` · ${rangeText}` : ""}</span>
          <span>现价 ${fmtPrice(currentPrice ?? lastClose)}${asOf ? ` · 最新 ${esc(asOf)}` : ""} · 前复权</span>
        </div>
      </div>`;
  }

  function hideKlineHover(exceptTip) {
    document.querySelectorAll("[data-kline-tip]").forEach((node) => {
      if (node !== exceptTip) node.hidden = true;
    });
    document.querySelectorAll(".kline-cross").forEach((node) => {
      if (exceptTip && exceptTip.closest(".kline-canvas")?.contains(node)) return;
      node.hidden = true;
    });
    document.querySelectorAll(".kline-candle.is-hover").forEach((node) => {
      if (exceptTip && exceptTip.closest(".kline-canvas") && exceptTip.closest(".kline-canvas").contains(node)) return;
      node.classList.remove("is-hover");
    });
  }

  function renderKlineTipHtml(hit) {
    const open = num(hit.dataset.open);
    const high = num(hit.dataset.high);
    const low = num(hit.dataset.low);
    const close = num(hit.dataset.close);
    const prevRaw = hit.dataset.prev;
    const prev = prevRaw === "" || prevRaw === undefined ? null : num(prevRaw);
    const volume = num(hit.dataset.volume);
    const change = prev ? close - prev : null;
    const pct = prev ? ((close - prev) / prev) * 100 : null;
    const tone = change === null ? "" : change > 0 ? "is-up" : change < 0 ? "is-down" : "";
    const pctText = pct === null ? "—" : `${pct > 0 ? "+" : ""}${pct.toFixed(2)}%`;
    const changeText = change === null ? "—" : `${change > 0 ? "+" : ""}${change.toFixed(2)}`;
    const amplitude = prev ? ((high - low) / prev) * 100 : null;
    const maItems = String(hit.dataset.ma || "")
      .split("|")
      .filter(Boolean)
      .map((item) => `<span>${esc(item)}</span>`)
      .join("");
    const volumeText = volume
      ? volume >= 10000
        ? `${(volume / 10000).toFixed(2)} 万手`
        : `${Math.round(volume)} 手`
      : "—";
    const lhbNet = hit.dataset.lhbNet;
    const fundIn = hit.dataset.fundIn;
    const lhbHtml =
      lhbNet === undefined || lhbNet === ""
        ? ""
        : `<div class="kline-tip-sec">
            <span class="kline-tip-sec-label">龙虎榜席位</span>
            <span>买入 <b>${fmtMoney(num(hit.dataset.lhbBuy))}</b></span>
            <span>卖出 <b>${fmtMoney(num(hit.dataset.lhbSell))}</b></span>
            <span>净额 <b class="${trendClass(num(lhbNet))}">${fmtMoney(num(lhbNet), { signed: true })}</b></span>
            ${hit.dataset.lhbDate ? '<span class="kline-tip-click-hint">点击查看席位明细</span>' : ""}
          </div>`;
    const fundHtml =
      fundIn === undefined || fundIn === ""
        ? ""
        : `<div class="kline-tip-sec">
            <span class="kline-tip-sec-label">当日资金</span>
            <span>流入 <b class="is-up">${fmtMoney(num(hit.dataset.fundIn))}</b></span>
            <span>流出 <b class="is-down">${fmtMoney(num(hit.dataset.fundOut))}</b></span>
            <span>主力净额 <b class="${trendClass(num(hit.dataset.fundMain))}">${fmtMoney(num(hit.dataset.fundMain), { signed: true })}</b></span>
          </div>`;
    return `
      <div class="kline-tip-head">
        <b>${esc(hit.dataset.date || "—")}</b>
        <span class="kline-tip-pct ${tone}">${pctText}</span>
      </div>
      <div class="kline-tip-grid">
        <span>开盘 <b>${fmtPrice(open)}</b></span>
        <span>最高 <b>${fmtPrice(high)}</b></span>
        <span>最低 <b>${fmtPrice(low)}</b></span>
        <span>收盘 <b class="${tone}">${fmtPrice(close)}</b></span>
        <span>涨跌额 <b class="${tone}">${changeText}</b></span>
        <span>振幅 <b>${amplitude === null ? "—" : `${amplitude.toFixed(2)}%`}</b></span>
      </div>
      <div class="kline-tip-footer">
        <span>成交量 <b>${volumeText}</b></span>
        ${prev ? `<span>昨收 <b>${fmtPrice(prev)}</b></span>` : ""}
      </div>
      ${lhbHtml}
      ${fundHtml}
      ${maItems ? `<div class="kline-tip-ma">${maItems}</div>` : ""}`;
  }

  function hideKlineSeatPop() {
    document.querySelectorAll(".kline-seat-pop").forEach((node) => node.remove());
  }

  function showKlineSeatPop(hit) {
    const date = String(hit.dataset.lhbDate || "").slice(0, 10);
    const entry = klineLhbSeats.get(date);
    if (!entry) return;
    hideKlineSeatPop();
    const summary = entry.summary || {};
    const seats = Array.isArray(entry.seats) ? entry.seats : [];
    const pop = document.createElement("div");
    pop.className = "kline-seat-pop";
    const rows = seats
      .slice()
      .sort((a, b) => Math.abs(num(b.buy_amt)) + Math.abs(num(b.sell_amt)) - Math.abs(num(a.buy_amt)) - Math.abs(num(a.sell_amt)))
      .map((seat) => `
        <div class="kline-seat-row">
          <span class="kline-seat-name">${seat.alias ? `<b>${esc(seat.alias)}</b>` : ""}<span>${esc(seat.dept_name || "—")}</span></span>
          <span class="kline-seat-buy">${fmtMoney(seat.buy_amt)}</span>
          <span class="kline-seat-sell">${fmtMoney(seat.sell_amt)}</span>
          <span class="kline-seat-net ${trendClass(seat.net_amt)}">${fmtMoney(seat.net_amt, { signed: true })}</span>
        </div>`)
      .join("");
    pop.innerHTML = `
      <div class="kline-seat-pop-head">
        <div><b>${esc(date)}</b><span>龙虎榜席位明细 · ${seats.length} 个席位</span></div>
        <button type="button" class="kline-seat-pop-close" aria-label="关闭席位明细">×</button>
      </div>
      <div class="kline-seat-totals">
        <span>买入 <b>${fmtMoney(summary.buy_amt)}</b></span>
        <span>卖出 <b>${fmtMoney(summary.sell_amt)}</b></span>
        <span>净额 <b class="${trendClass(summary.net_amt)}">${fmtMoney(summary.net_amt, { signed: true })}</b></span>
      </div>
      <div class="kline-seat-table-head"><span>席位</span><span>买入</span><span>卖出</span><span>净额</span></div>
      <div class="kline-seat-list">${rows || '<div class="quick-search-empty">该交易日暂无席位明细</div>'}</div>`;
    document.body.appendChild(pop);
    const close = pop.querySelector(".kline-seat-pop-close");
    if (close) close.addEventListener("click", (event) => {
      event.stopPropagation();
      hideKlineSeatPop();
    });
    const rect = hit.getBoundingClientRect();
    const margin = 12;
    const width = pop.offsetWidth;
    const height = pop.offsetHeight;
    let left = rect.left + rect.width / 2 - width / 2;
    let top = rect.bottom + 8;
    if (top + height > window.innerHeight - margin) top = rect.top - height - 8;
    left = Math.max(margin, Math.min(left, window.innerWidth - width - margin));
    top = Math.max(margin, Math.min(top, window.innerHeight - height - margin));
    pop.style.left = `${left}px`;
    pop.style.top = `${top}px`;
  }

  function handleKlineLhbClick(event) {
    const hit = event.target && event.target.closest
      ? event.target.closest(".kline-hit[data-lhb-date], .kline-lhb-hit")
      : null;
    if (!hit) {
      if (event.target && event.target.closest && event.target.closest(".kline-seat-pop")) return;
      hideKlineSeatPop();
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    event.stopImmediatePropagation();
    showKlineSeatPop(hit);
  }

  function handleKlineHover(event) {
    const hit = event.target && event.target.closest ? event.target.closest(".kline-hit") : null;
    const canvas = hit ? hit.closest(".kline-canvas") : null;
    const tip = canvas ? canvas.querySelector("[data-kline-tip]") : null;
    if (!hit || !tip) {
      hideKlineHover(null);
      return;
    }
    hideKlineHover(tip);
    if (tip.dataset.index !== hit.dataset.klineIndex) {
      tip.innerHTML = renderKlineTipHtml(hit);
      tip.dataset.index = hit.dataset.klineIndex;
    }
    tip.hidden = false;
    const svg = canvas.querySelector("svg");
    const cross = svg ? svg.querySelector(".kline-cross") : null;
    if (svg && cross) {
      const x = num(hit.getAttribute("x")) + num(hit.getAttribute("width")) / 2;
      cross.setAttribute("x1", x.toFixed(1));
      cross.setAttribute("x2", x.toFixed(1));
      cross.hidden = false;
    }
    canvas.querySelectorAll(".kline-candle").forEach((node) => {
      node.classList.toggle("is-hover", node.dataset.candleIndex === hit.dataset.klineIndex);
    });
    const rect = canvas.getBoundingClientRect();
    const tipWidth = tip.offsetWidth || 190;
    const tipHeight = tip.offsetHeight || 150;
    let left = event.clientX - rect.left + 14;
    let topPos = event.clientY - rect.top + 12;
    if (left + tipWidth > canvas.clientWidth - 4) left = event.clientX - rect.left - tipWidth - 14;
    if (left < 4) left = 4;
    if (topPos + tipHeight > canvas.clientHeight - 4) topPos = Math.max(4, canvas.clientHeight - tipHeight - 4);
    tip.style.left = `${left}px`;
    tip.style.top = `${topPos}px`;
  }

  function renderTechnicalSection(technical, extras = {}) {
    if (technical.error) {
      return insightErrorPanel("技术指标暂时不可用", "MA · MACD", technical.error);
    }
    const ma = Array.isArray(technical.moving_averages) ? technical.moving_averages : [];
    const nearest = technical.nearest || null;
    const macd = technical.macd || {};
    const signalKey = ["buy", "hold", "watch", "sell"].includes(macd.signal_key) ? macd.signal_key : "watch";
    const maCards = ma
      .map((item) => {
        const relation = item.position === "above" ? "现价高于均线" : "现价低于均线";
        return `
          <div class="ma-card ${item.is_nearest ? "is-nearest" : ""}">
            <div class="ma-top">
              <span class="ma-period">MA${esc(item.period)}</span>
              ${item.is_nearest ? '<span class="ma-near-tag">最接近</span>' : item.near ? '<span class="ma-near-tag">附近</span>' : ""}
            </div>
            <div class="ma-value">${fmtPrice(item.value)}</div>
            <div class="ma-distance ${trendClass(item.distance_pct)}">${relation} ${Math.abs(num(item.distance_pct)).toFixed(2)}%</div>
          </div>`;
      })
      .join("");
    const abovePeriods = (technical.above_periods || []).map((period) => `MA${period}`).join("、");
    const belowPeriods = (technical.below_periods || []).map((period) => `MA${period}`).join("、");
    const crossText = macd.cross_label && macd.cross_label !== "暂无"
      ? `${esc(macd.cross_label)}${macd.cross_date ? ` ${esc(shortDate(macd.cross_date))}` : ""}`
      : "暂无";
    return `
      <section class="panel insight-panel technical-panel">
        <div class="insight-head">
          <div>
            <div class="panel-kicker">TREND · MOVING AVERAGE · MACD</div>
            <h3 class="section-title">均线与 MACD 参考</h3>
            <div class="section-sub">现价 ${fmtPrice(technical.current_price)} · K线截至 ${esc(technical.as_of || "—")} · ${esc(technical.source || "日K")}</div>
          </div>
          <span class="section-count">${esc(technical.bars || 0)} 根日K</span>
        </div>
        <div class="technical-layout">
          <div class="technical-ma">
            <div class="ma-grid">${maCards}</div>
            <div class="ma-summary">
              <span>均线形态：<b>${esc(technical.ma_alignment || "—")}</b></span>
              ${abovePeriods ? `<span>站上 <b>${esc(abovePeriods)}</b></span>` : ""}
              ${belowPeriods ? `<span>低于 <b>${esc(belowPeriods)}</b></span>` : ""}
              ${nearest ? `<span>最接近 <b>MA${esc(nearest.period)}</b>（偏离 ${fmtPct(nearest.distance_pct)}）</span>` : ""}
            </div>
          </div>
          <div class="macd-box">
            <div class="macd-head">
              <div>
                <div class="panel-kicker">MACD (12, 26, 9)</div>
                <div class="macd-title">MACD 参考建议</div>
              </div>
              <span class="macd-signal signal-${esc(signalKey)}">${esc(macd.signal || "观望")}</span>
            </div>
            <div class="macd-metrics">
              <div><span>DIF</span><b>${num(macd.dif).toFixed(3)}</b></div>
              <div><span>DEA</span><b>${num(macd.dea).toFixed(3)}</b></div>
              <div><span>MACD 柱</span><b class="${trendClass(macd.hist)}">${num(macd.hist).toFixed(3)}</b></div>
              <div><span>零轴</span><b>${esc(macd.zero_axis || "—")}</b></div>
              <div><span>最近交叉</span><b>${crossText}</b></div>
            </div>
            <div class="macd-advice">
              <span class="macd-bias">${esc(macd.bias || "中性")}</span>
              <p>${esc(macd.advice || "暂无明确信号。")}</p>
            </div>
            <p class="insight-note">${esc(technical.disclaimer || "技术指标存在滞后性，不构成投资建议。")}</p>
          </div>
        </div>
      </section>`;
  }

  function positionCardHtml(position, isActive) {
    const events = (position.events || [])
      .slice()
      .sort((a, b) => String(b.trade_date || "").localeCompare(String(a.trade_date || "")));
    const totalNet = events.reduce((sum, event) => sum + num(event.net_amt), 0);
    const totalBuy = events.reduce((sum, event) => sum + num(event.buy_amt), 0);
    const totalSell = events.reduce((sum, event) => sum + num(event.sell_amt), 0);
    const directionText = totalNet > 0 ? "净买入" : totalNet < 0 ? "净卖出" : "净额持平";
    const directionClass = totalNet > 0 ? "is-buy" : totalNet < 0 ? "is-sell" : "is-flat";
    const latest = events[0] || null;
    const latestNet = latest ? num(latest.net_amt) : 0;
    const latestDirection = latestNet > 0 ? "净买入" : latestNet < 0 ? "净卖出" : "净额持平";
    const latestClass = latestNet > 0 ? "is-buy" : latestNet < 0 ? "is-sell" : "is-flat";
    const flags = (position.flags || [])
      .map((flag) => `<span class="flag" title="${attr(flag.code || "")}">${icon("info", 11)}${esc(flag.text)}</span>`)
      .join("");
    const eventRows = events
      .map(
        (event) => `
          <tr>
            <td class="num">${esc(event.trade_date || "—")}</td>
            <td class="num">${fmtPrice(event.close)}</td>
            <td class="num">${fmtMoney(event.buy_amt, { precise: true })}</td>
            <td class="num">${fmtMoney(event.sell_amt, { precise: true })}</td>
            <td class="num ${trendClass(event.net_amt)}">${fmtMoney(event.net_amt, { signed: true, precise: true })}</td>
            <td class="reason-cell">${esc(event.reason || "—")}</td>
          </tr>`
      )
      .join("");
    const pnlHtml =
      position.fifo_pnl_pct !== null && position.fifo_pnl_pct !== undefined
        ? `<span class="${trendClass(position.fifo_pnl_pct)}">${fmtPct(position.fifo_pnl_pct)}</span>`
        : "无剩余批次";
    const netState = netCostState(position);
    const netHint =
      netState === "invalid"
        ? "净额合计≤0，已失效"
        : netState === "anomaly"
        ? "远离FIFO，仅作机械参考"
        : "净额合计≤0时失效";
    return `
      <article class="position-card ${isActive ? "is-active" : ""}" data-seat-card="${attr(position.seat_key)}">
        <div class="position-head">
          <div class="position-head-main">
            <div class="position-alias-line">
              ${aliasTag(position.alias)}
              ${(position.aka || []).map((aka) => `<span class="chip chip-gold">兼称 ${esc(aka)}</span>`).join("")}
              <span class="position-style">${esc(position.style || "知名游资")}</span>
              ${position.seat_confidence ? confidenceChip(position.seat_confidence) : ""}
            </div>
            <div class="position-dept">${esc(position.dept_name || "—")}${position.seat_note ? ` · ${esc(position.seat_note)}` : ""}</div>
          </div>
          <button class="btn btn-sm btn-ghost" type="button" data-action="select-position" data-seat-key="${attr(position.seat_key)}">
            ${isActive ? `${icon("target", 13)}已在图中` : `${icon("chart", 13)}图中查看`}
          </button>
        </div>
        <div class="position-grid">
          <div class="metric">
            <span class="metric-label">FIFO 剩余持仓成本</span>
            <span class="metric-value is-primary num">${fmtPrice(position.fifo_cost)}</span>
            <span class="metric-sub">${pnlHtml}</span>
          </div>
          <div class="metric">
            <span class="metric-label">净额加权 · 对话口径</span>
            <span class="metric-value num">${fmtPrice(position.net_weighted_cost)}</span>
            <span class="metric-sub">${netHint}</span>
          </div>
          <div class="metric">
            <span class="metric-label">买入加权成本</span>
            <span class="metric-value num">${fmtPrice(position.buy_weighted_cost)}</span>
            <span class="metric-sub">只计买入，忽略卖出</span>
          </div>
          <div class="metric">
            <span class="metric-label">数据日收盘价</span>
            <span class="metric-value num">${fmtPrice(position.latest_close)}</span>
            <span class="metric-sub">${position.price_date ? `行情日 ${esc(shortDate(position.price_date))}` : "—"}</span>
          </div>
        </div>
        <div class="position-strip">
          ${statusChip(position.status, position.status_label)}
          <span class="position-strip-fact is-market"><span class="strip-label">估算剩余市值</span><b>${fmtMoney(position.fifo_market_value)}</b></span>
          <span class="position-strip-fact"><span class="strip-label">买入日</span><b>${num(position.buy_days)}</b><span class="strip-sep">/</span><span class="strip-label">卖出日</span><b>${num(position.sell_days)}</b></span>
          <span class="position-strip-fact is-latest ${latestClass}"><span class="strip-label">最新事件</span><b>${esc(position.last_event_date || "—")}</b></span>
        </div>
        <div class="position-flow">
          <span class="position-direction ${directionClass}">游资方向：${directionText} <b>${fmtMoney(totalNet, { signed: true, precise: true })}</b><small>买 ${fmtMoney(totalBuy)} / 卖 ${fmtMoney(totalSell)}</small></span>
          ${latest ? `<span class="position-latest-move ${latestClass}">最新动向：${esc(latest.trade_date || "—")} ${latestDirection} <b>${fmtMoney(latest.net_amt, { signed: true, precise: true })}</b><small>买 ${fmtMoney(latest.buy_amt)} / 卖 ${fmtMoney(latest.sell_amt)}</small></span>` : ""}
        </div>
        ${flags ? `<div class="flag-row">${flags}</div>` : ""}
        <div class="position-events">
          <div class="position-events-head">席位明细（${events.length} 条）</div>
          <div class="table-scroll">
            <table class="mini-table">
              <thead>
                <tr><th>日期</th><th>收盘价</th><th>买入额</th><th>卖出额</th><th>净额</th><th>上榜原因</th></tr>
              </thead>
              <tbody>${eventRows || '<tr><td colspan="6" style="text-align:center;color:#9f9789">无上榜记录</td></tr>'}</tbody>
            </table>
          </div>
        </div>
      </article>`;
  }

  function renderStockDrawerHtml(drawer) {
    if (drawer.loading) {
      return drawerShell(
        `加载中…`,
        `STOCK VIEW`,
        `<div class="drawer-loading"><div class="skeleton skeleton-card" style="height:150px"></div><div class="skeleton skeleton-card" style="height:260px;margin-top:14px"></div><div class="skeleton skeleton-card" style="height:180px;margin-top:14px"></div></div>`
      );
    }
    if (drawer.error) return renderDrawerError(drawer, drawer.error);
    const data = drawer.data;
    if (!data || !data.stock) return renderDrawerError(drawer, "未找到股票数据");
    const stock = data.stock;
    const positions = data.positions || [];
    const position = activeStockPosition();
    const mode = position ? drawer.costMode || "fifo" : "price";
    const aliases = (stock.famous_aliases || []).map((item) => aliasTag(item.alias)).join("");
    const lhbRows = (data.lhb_records || [])
      .map(
        (row) => `
          <tr>
            <td class="num">${esc(row.trade_date || "—")}</td>
            <td class="num">${fmtPrice(row.close)}</td>
            <td class="num ${trendClass(row.change_rate)}">${fmtPct(row.change_rate)}</td>
            <td class="num">${fmtPct(row.turnover_rate)}</td>
            <td class="num">${fmtMoney(row.buy_amt, { precise: true })}</td>
            <td class="num">${fmtMoney(row.sell_amt, { precise: true })}</td>
            <td class="num ${trendClass(row.net_amt)}">${fmtMoney(row.net_amt, { signed: true, precise: true })}</td>
            <td class="reason-cell">${esc(row.reason || "—")}</td>
          </tr>`
      )
      .join("");
    const seatRows = (data.all_seats || [])
      .map(
        (seat) => `
          <tr>
            <td class="reason-cell">
              ${seat.alias ? aliasTag(seat.alias) : ""}
              <span style="margin-left:${seat.alias ? "4px" : "0"}">${esc(seat.dept_name || "—")}</span>
            </td>
            <td class="num">${fmtMoney(seat.buy_amt, { precise: true })}</td>
            <td class="num">${fmtMoney(seat.sell_amt, { precise: true })}</td>
            <td class="num ${trendClass(seat.net_amt)}">${fmtMoney(seat.net_amt, { signed: true, precise: true })}</td>
            <td class="num">${esc(shortDate(seat.last_date))}</td>
          </tr>`
      )
      .join("");
    const activeIndex = position
      ? Math.max(0, positions.findIndex((p) => p.seat_key === position.seat_key))
      : 0;
    const cards = positions.map((p) => positionCardHtml(p, !!position && p.seat_key === position.seat_key)).join("");
    const positionDots = positions
      .map((p, index) => {
        const active = !!position && p.seat_key === position.seat_key;
        const label = `${p.alias || `席位 ${index + 1}`}${p.dept_name ? ` · ${p.dept_name}` : ""}`;
        return `<button class="position-dot ${active ? "is-active" : ""}" type="button" data-action="switch-position" data-seat-key="${attr(p.seat_key)}" aria-label="${attr(`切换到 ${label}`)}" aria-pressed="${active ? "true" : "false"}" title="${attr(label)}"></button>`;
      })
      .join("");
    const positionNav =
      positions.length > 1
        ? `<div class="position-nav" role="group" aria-label="席位切换">
             <button class="position-nav-btn is-prev" type="button" data-action="prev-position" aria-label="上一个席位" title="上一个席位">${icon("chevron", 14)}</button>
             <div class="position-dots" role="group" aria-label="选择席位">${positionDots}</div>
             <span class="position-counter" id="position-counter" aria-live="polite">${activeIndex + 1} / ${positions.length}</span>
             <button class="position-nav-btn" type="button" data-action="next-position" aria-label="下一个席位" title="下一个席位">${icon("chevron", 14)}</button>
           </div>`
        : "";
    const positionBlock =
      positions.length > 1
        ? `<div class="position-carousel" data-position-carousel>${positionNav}<div class="position-list is-carousel"><div class="position-stack is-carousel" data-position-stack data-count="${positions.length}">${cards}</div></div></div>`
        : `<div class="position-list">${cards}</div>`;
    const costSection = `
      <div class="section-block stock-costs">
        <div class="section-head">
          <div>
            <div class="panel-kicker">POSITION COSTS</div>
            <h3 class="section-title">知名游资席位成本</h3>
            <div class="section-sub">FIFO 为主口径，净额加权保留对话口径。多个席位可左右切换；成本线与上榜买卖点会叠加到下方日K线。</div>
          </div>
          <span class="section-count">${positions.length} 个组合</span>
        </div>
        ${
          positions.length
            ? positionBlock
            : `<div class="panel empty-state"><div class="empty-icon">${icon("users", 24)}</div><h3 class="empty-title">当前窗口暂无知名游资席位</h3><p class="empty-text">这只股票出现在龙虎榜中，但没有匹配到已知的游资标签。可以到方法说明里查看标签口径。</p></div>`
        }
        <div class="stock-kline-slot" id="stock-kline-slot"></div>
      </div>`;
    const body = `
      <section class="stock-summary">
        <div class="stock-summary-top">
          <div>
            <div class="stock-summary-name">
              <h3>${esc(stock.name)}</h3>
              ${aliases || '<span class="chip chip-neutral">当前窗口无知名游资标签</span>'}
            </div>
            <div class="stock-summary-code">${esc(stock.code)} · ${esc(marketName(stock.market))} · 数据日 ${esc(data.as_of)}</div>
            <div class="stock-price-wrap">
              <span class="live-quote-tag" id="live-quote-tag">实时价</span>
              <span class="stock-price" id="live-price">—</span>
              <span class="stock-change" id="live-change"></span>
            </div>
            <div class="stock-quote-meta">
              <span id="live-quote-meta">正在获取实时行情…</span>
              <span class="stock-close-note">数据日收盘 <b>${fmtPrice(stock.price)}</b> <span class="${trendClass(stock.change_rate)}">${fmtPct(stock.change_rate)}</span></span>
            </div>
            <div class="stock-flow-signal" id="stock-flow-signal"><span>正在读取当日资金流向与实时涨跌…</span></div>
            <div class="stock-unusual" id="stock-unusual-slot"><span>正在读取交易所异常波动记录…</span></div>
          </div>
          <div class="stock-summary-hot">
            <span>游资热度</span>
            <b>${Number(num(stock.hot_score)).toFixed(1)}</b>
          </div>
        </div>
        <div class="stock-detail-intel" id="stock-detail-intel-slot">${renderStockDetailIntelligenceSlot()}</div>
        <div class="duizi-warning" id="duizi-warning" role="note" hidden></div>
        <div class="summary-facts">
          <div class="summary-fact"><span>龙虎榜净买入</span><b class="${trendClass(stock.lhb_net_amt)}">${fmtMoney(stock.lhb_net_amt, { signed: true })}</b></div>
          <div class="summary-fact"><span>知名游资净买入</span><b class="${trendClass(stock.famous_net_amt)}">${fmtMoney(stock.famous_net_amt, { signed: true })}</b></div>
          <div class="summary-fact"><span>窗口内上榜</span><b>${num(stock.lhb_days)} 天</b></div>
          <div class="summary-fact"><span>最近上榜</span><b>${esc(stock.last_lhb_date || "—")}</b></div>
        </div>
      </section>
      ${costSection}
      <div class="stock-technical-root" id="stock-technical-root">${renderStockTechnicalLoadingHtml()}</div>
      <div class="stock-intraday-root" id="stock-intraday-root">${renderIntradayLoadingHtml()}</div>
      <div class="stock-probability-root" id="stock-probability-root">${renderLiveProbabilityLoadingHtml()}</div>
      <div class="stock-extra-root" id="stock-extra-root">${renderFundFlowLoadingHtml()}</div>
      <details class="panel fold">
        <summary>
          <span class="fold-heading"><span class="section-title">龙虎榜记录</span><span class="section-count">${(data.lhb_records || []).length} 条</span></span>
        </summary>
        <div class="fold-body">
          <p class="fold-note">同一股票同一天有多个上榜原因时，只保留买卖金额最大的主披露记录。</p>
          <div class="table-scroll">
            <table class="mini-table">
              <thead><tr><th>日期</th><th>收盘</th><th>涨跌</th><th>换手</th><th>买入</th><th>卖出</th><th>净额</th><th>主上榜原因</th></tr></thead>
              <tbody>${lhbRows || '<tr><td colspan="8" style="text-align:center;color:#9f9789">无记录</td></tr>'}</tbody>
            </table>
          </div>
        </div>
      </details>
      <details class="panel fold">
        <summary>
          <span class="fold-heading"><span class="section-title">全部上榜席位</span><span class="section-count">前 ${(data.all_seats || []).length} 个</span></span>
        </summary>
        <div class="fold-body">
          <p class="fold-note">按窗口内买卖金额排序。机构专用、深股通等通道不参与游资标签归并。</p>
          <div class="table-scroll">
            <table class="mini-table">
              <thead><tr><th>营业部席位</th><th>买入</th><th>卖出</th><th>净额</th><th>最近</th></tr></thead>
              <tbody>${seatRows || '<tr><td colspan="5" style="text-align:center;color:#9f9789">无席位记录</td></tr>'}</tbody>
            </table>
          </div>
        </div>
      </details>
      <p class="disclaimer-small">成本为基于公开龙虎榜的估算：用当日收盘价替代成交均价，按FIFO或净额加权推演。它不包含未上榜交易，也不代表真实持仓。若区间内出现“卖出超过可见买入”，说明存在回溯起点之前的老仓，估算会更不可靠。</p>`;
    return drawerShell(
      `${esc(stock.name)} <small>${esc(stock.code)} · ${esc(marketName(stock.market))}</small>`,
      `STOCK VIEW · ${esc(data.as_of)}`,
      body
    );
  }

  /* ------------------------------------------------------------------------
     游资席位抽屉
     ------------------------------------------------------------------------ */

  function seatSortOptions() {
    const options = [
      ["default", "默认（持仓优先）"],
      ["cost_asc", "成本从低到高"],
      ["cost_desc", "成本从高到低"],
      ["move", "最新动向（最近上榜）"],
    ];
    return options
      .map(
        ([value, label]) =>
          `<option value="${value}" ${state.seatSort === value ? "selected" : ""}>${label}</option>`
      )
      .join("");
  }

  function sortSeatPositions(positions, sort) {
    const list = [...(positions || [])];
    if (sort === "cost_asc" || sort === "cost_desc") {
      const dir = sort === "cost_asc" ? 1 : -1;
      list.sort((a, b) => {
        const ac = a.fifo_cost;
        const bc = b.fifo_cost;
        const aOk = ac !== null && ac !== undefined && Number.isFinite(Number(ac));
        const bOk = bc !== null && bc !== undefined && Number.isFinite(Number(bc));
        if (aOk !== bOk) return aOk ? -1 : 1;
        if (aOk && bOk) {
          const diff = (Number(ac) - Number(bc)) * dir;
          if (Math.abs(diff) > 1e-9) return diff;
        }
        return num(b.activity) - num(a.activity);
      });
    } else if (sort === "move") {
      list.sort((a, b) => {
        const ad = (a.latest_event && a.latest_event.trade_date) || "";
        const bd = (b.latest_event && b.latest_event.trade_date) || "";
        if (ad !== bd) return bd.localeCompare(ad);
        const an = a.latest_event ? Math.abs(num(a.latest_event.net_amt)) : -1;
        const bn = b.latest_event ? Math.abs(num(b.latest_event.net_amt)) : -1;
        if (an !== bn) return bn - an;
        return num(b.activity) - num(a.activity);
      });
    }
    return list;
  }

  function renderSeatDrawerHtml(drawer) {
    if (drawer.loading) {
      return drawerShell(
        "加载中…",
        "SEAT VIEW",
        `<div class="drawer-loading"><div class="skeleton skeleton-card" style="height:170px"></div><div class="skeleton skeleton-card" style="height:190px;margin-top:14px"></div><div class="skeleton skeleton-card" style="height:220px;margin-top:14px"></div></div>`
      );
    }
    if (drawer.error) return renderDrawerError(drawer, drawer.error);
    const data = drawer.data;
    if (!data) return renderDrawerError(drawer, "未找到席位数据");
    const summary = data.summary;
    const info = data.info || {};
    if (data.empty || !summary) {
      return drawerShell(
        `${esc(data.alias || drawer.id)} <small>${esc(info.style || "知名游资")}</small>`,
        `SEAT VIEW · ${esc(data.as_of || "")}`,
        `<div class="panel empty-state"><div class="empty-icon">${icon("users", 24)}</div><h2 class="empty-title">窗口内暂无上榜记录</h2><p class="empty-text">${esc(data.message || "该游资在当前回看窗口内没有出现在龙虎榜上。")}</p></div>`
      );
    }
    const t1 = (summary.forward && summary.forward.t1) || { n: 0, win_rate: null, avg_return: null };
    const t5 = (summary.forward && summary.forward.t5) || { n: 0, win_rate: null, avg_return: null };
    const infoSeats = info.seats || [];
    const activeSeats = summary.seats || [];
    const seatMapping = [];
    const seen = new Set();
    for (const seat of infoSeats) {
      seen.add(seat.name);
      seatMapping.push({
        name: seat.name,
        confidence: seat.confidence,
        basis: seat.basis,
        note: seat.note,
        active: activeSeats.find((item) => item.dept_name === seat.name),
      });
    }
    for (const seat of activeSeats) {
      if (!seen.has(seat.dept_name)) {
        seatMapping.push({
          name: seat.dept_name,
          confidence: seat.confidence,
          basis: "",
          note: seat.note,
          active: seat,
        });
      }
    }
    const mappingHtml = seatMapping
      .map((seat) => {
        const active = seat.active;
        return `
          <div class="seat-mapping-item">
            <div class="seat-mapping-name">${esc(seat.name || "—")}</div>
            <div class="seat-mapping-meta">
              ${seat.confidence ? confidenceChip(seat.confidence) : ""}
              ${seat.note ? `<span>${esc(seat.note)}</span>` : ""}
              ${active ? `<span>窗口内 ${num(active.events_count)} 次 · 净买 <b class="${trendClass(active.net_amt)}">${fmtMoney(active.net_amt, { signed: true })}</b></span>` : `<span>窗口内暂无记录</span>`}
            </div>
            ${seat.basis ? `<div class="roster-seat-meta" style="margin-top:3px">${esc(seat.basis)}</div>` : ""}
          </div>`;
      })
      .join("");
    const positions = data.positions || [];
    const sortedPositions = sortSeatPositions(positions, state.seatSort);
    const shown = state.seatShowAll ? sortedPositions : sortedPositions.slice(0, 24);
    const positionHtml = shown
      .map((position) => {
        const latestEvent =
          position.latest_event ||
          ((position.events || []).length ? position.events[position.events.length - 1] : null);
        const latestNet = latestEvent ? num(latestEvent.net_amt) : 0;
        const latestClass = latestNet > 0 ? "is-buy" : latestNet < 0 ? "is-sell" : "is-flat";
        const latestDirection = latestNet > 0 ? "净买入" : latestNet < 0 ? "净卖出" : "净额持平";
        const moveHtml = latestEvent
          ? `<div class="seat-position-move ${latestClass}" title="${attr(latestEvent.reason || "")}">
              <span class="seat-position-move-label">最新动向</span>
              <span class="seat-position-move-date">${esc(shortDate(latestEvent.trade_date))}</span>
              <b class="seat-position-move-dir">${latestDirection}</b>
              <span class="seat-position-move-net">${fmtMoney(latestEvent.net_amt, { signed: true })}</span>
              <span class="seat-position-move-sub">买 ${fmtMoney(latestEvent.buy_amt)} / 卖 ${fmtMoney(latestEvent.sell_amt)}</span>
            </div>`
          : `<div class="seat-position-move is-flat">
              <span class="seat-position-move-label">最新动向</span>
              <span class="seat-position-move-sub">窗口内暂无上榜记录</span>
            </div>`;
        const livePrice = Number(position.live_price);
        const hasLive = Number.isFinite(livePrice) && livePrice > 0;
        const displayPrice = hasLive ? livePrice : position.latest_close;
        const pctRaw =
          position.live_change_pct !== null && position.live_change_pct !== undefined
            ? position.live_change_pct
            : position.change_pct;
        const hasPct =
          pctRaw !== null && pctRaw !== undefined && Number.isFinite(Number(pctRaw));
        const pctHtml = hasPct
          ? `<em class="seat-price-change ${trendClass(pctRaw)}">${fmtPct(pctRaw)}</em>`
          : "";
        const fifoCostNum = Number(position.fifo_cost);
        const pnlPct =
          hasLive && Number.isFinite(fifoCostNum) && fifoCostNum > 0
            ? (livePrice / fifoCostNum - 1) * 100
            : position.fifo_pnl_pct;
        return `
          <button class="seat-position" type="button" data-action="open-stock" data-code="${attr(position.code)}">
            <div class="seat-position-head">
              <div>
                <div class="seat-position-name">${esc(position.name || position.code)} <span class="seat-position-code">${esc(position.code)}</span></div>
                <div class="seat-position-dept">${esc(position.dept_name || "")}</div>
              </div>
              ${statusChip(position.status, position.status_label)}
            </div>
            ${moveHtml}
            <div class="seat-position-grid">
              <div class="metric"><span class="metric-label">FIFO 剩余成本</span><span class="metric-value num is-primary">${fmtPrice(position.fifo_cost)}</span></div>
              <div class="metric"><span class="metric-label">对话口径</span><span class="metric-value num">${fmtPrice(position.net_weighted_cost)}</span></div>
              <div class="metric"><span class="metric-label">最新价${hasLive ? "（实时）" : ""}</span><span class="metric-value num seat-price-value">${fmtPrice(displayPrice)}${pctHtml}</span></div>
              <div class="metric"><span class="metric-label">FIFO 浮动盈亏</span><span class="metric-value num ${trendClass(pnlPct)}">${pnlPct === null || pnlPct === undefined ? "—" : fmtPct(pnlPct)}</span></div>
            </div>
          </button>`;
      })
      .join("");
    const events = data.events || [];
    const eventHtml = events
      .slice(0, 30)
      .map(
        (event) => `
          <button class="event-item" type="button" data-action="open-stock" data-code="${attr(event.code)}">
            <span class="event-date">${esc(shortDate(event.trade_date))}</span>
            <span class="event-main">
              <span class="event-stock">${esc(event.name || event.code)} <span class="event-date">${esc(event.code)}</span></span>
              <span class="event-reason">${esc(event.reason || "—")}</span>
            </span>
            <span class="event-amounts">
              <b class="${trendClass(event.net_amt)}">${fmtMoney(event.net_amt, { signed: true })}</b>
              <span>买 ${fmtMoney(event.buy_amt)} / 卖 ${fmtMoney(event.sell_amt)}</span>
            </span>
          </button>`
      )
      .join("");
    const body = `
      <section class="seat-summary">
        <div class="seat-summary-head">
          <div>
            <h3 class="seat-summary-alias">${esc(data.alias)}</h3>
            <div class="seat-summary-style">${esc(summary.style || info.style || "知名游资")}${(summary.aka || []).length ? ` · 兼称 ${esc(summary.aka.join("、"))}` : ""} · 窗口内 ${num(summary.events_count)} 次上榜 / ${num(summary.stock_count)} 只股票</div>
          </div>
          ${aliasTag(data.alias, "is-gold")}
        </div>
        <div class="seat-summary-grid">
          <div class="summary-fact"><span>区间成交额</span><b>${fmtMoney(summary.activity)}</b></div>
          <div class="summary-fact"><span>区间净买入</span><b class="${trendClass(summary.net_amt)}">${fmtMoney(summary.net_amt, { signed: true })}</b></div>
          <div class="summary-fact"><span>次日胜率</span><b>${t1.n > 0 ? fmtWin(t1.win_rate) : "—"}</b><span class="metric-sub">${t1.n > 0 ? `n=${t1.n} · 均收益 ${fmtPct(t1.avg_return)}` : "暂无完整样本"}</span></div>
          <div class="summary-fact"><span>5日胜率</span><b>${t5.n > 0 ? fmtWin(t5.win_rate) : "—"}</b><span class="metric-sub">${t5.n > 0 ? `n=${t5.n} · 均收益 ${fmtPct(t5.avg_return)}` : "暂无完整样本"}</span></div>
        </div>
        ${
          summary.flags && summary.flags.length
            ? `<div class="flag-row">${summary.flags.map((flag) => `<span class="flag">${icon("info", 11)}${esc(flag)}</span>`).join("")}</div>`
            : ""
        }
      </section>
      <section class="panel seat-mapping">
        <div class="panel-kicker">SEAT MAPPING</div>
        <div class="seat-mapping-list">${mappingHtml || '<div class="mini-empty">暂无席位映射</div>'}</div>
      </section>
      <div class="section-block">
        <div class="section-head">
          <div>
            <div class="panel-kicker">POSITIONS</div>
            <h3 class="section-title">成本观察</h3>
            <div class="section-sub">只展示窗口内出现过的知名游资席位组合；点击可打开个股详情。</div>
          </div>
          <div class="seat-sort-tools">
            <span class="section-count">${positions.length} 个组合</span>
            <select class="select-control seat-sort-select" data-sort="seat-sort" aria-label="成本观察排序">
              ${seatSortOptions()}
            </select>
          </div>
        </div>
        ${
          positionHtml
            ? `<div class="seat-position-list">${positionHtml}</div>`
            : `<div class="panel empty-state"><div class="empty-icon">${icon("layers", 24)}</div><h3 class="empty-title">暂无成本组合</h3><p class="empty-text">该游资在窗口内没有匹配到可估算的持仓组合。</p></div>`
        }
        ${
          positions.length > 24
            ? `<div style="margin-top:12px;text-align:center"><button class="btn btn-sm btn-ghost" type="button" data-action="toggle-seat-positions">${state.seatShowAll ? "收起" : `展开全部 ${positions.length} 个组合`}</button></div>`
            : ""
        }
      </div>
      <details class="panel fold">
        <summary>
          <span class="fold-heading"><span class="section-title">最近操作</span><span class="section-count">最近 ${Math.min(events.length, 30)} 条</span></span>
        </summary>
        <div class="fold-body">
          <p class="fold-note">按发生日期从近到远排列。只记录当前窗口内上过榜的席位操作。</p>
          ${eventHtml ? `<div class="event-list">${eventHtml}</div>` : '<div class="mini-empty">暂无记录</div>'}
        </div>
      </details>
      <p class="disclaimer-small">同一游资可能使用多个营业部席位，标签归并来自公开报道，不代表官方账户归属。席位上的成交额还可能是多个账户的合并结果。</p>`;
    return drawerShell(
      `${esc(data.alias)} <small>${esc(summary.style || info.style || "知名游资")}${(summary.aka || []).length ? ` · 兼称 ${esc(summary.aka.join("、"))}` : ""}</small>`,
      `SEAT VIEW · ${esc(data.as_of || "")}`,
      body
    );
  }

  /* ------------------------------------------------------------------------
     同步与轮询
     ------------------------------------------------------------------------ */

  async function requestSync(mode = "incremental") {
    if (state.sync && state.sync.running) {
      toast("正在同步中，请稍候", "info", 2400);
      return;
    }
    if (mode === "backfill") {
      const ok = window.confirm("将重新拉取近一个月底稿并重建快照，可能需要几十秒。继续吗？");
      if (!ok) return;
    }
    try {
      const payload = await api("/api/sync", { method: "POST", body: { mode } });
      state.sync = (payload && payload.sync) || { running: true, step: "准备同步" };
      state.topbarStamp = null;
      renderTopbar(true);
      if (state.view === "records" && state.loaded.records) renderRecordsView();
      toast("同步任务已启动", "info", 2200);
      schedulePoll(700);
    } catch (err) {
      if (err.status === 409 && err.payload && err.payload.sync) {
        state.sync = err.payload.sync;
        state.topbarStamp = null;
        renderTopbar(true);
        schedulePoll(700);
        toast("已有同步任务正在进行", "info", 2400);
      } else {
        toast(err.message || "启动同步失败", "error", 5000);
      }
    }
  }

  async function refreshAfterExternalUpdate() {
    if (!state.meta) await loadMeta();
    if (state.view === "method") {
      renderTopbar(true);
      renderMethodView();
      loadMethodSample(true);
    } else {
      await loadCurrentView();
    }
    if (state.drawer) await loadDrawerData();
  }

  async function handleSyncFinished() {
    const sync = state.sync || {};
    if (sync.error) {
      toast(`同步失败：${sync.error}`, "error", 6500);
    } else if (sync.last_result) {
      const status = sync.last_result.status;
      toast(sync.last_result.message || "数据同步完成", status === "empty" ? "info" : "success", 5200);
    }
    await refreshAfterExternalUpdate();
  }

  function schedulePoll(delay) {
    if (state.pollTimer) clearTimeout(state.pollTimer);
    state.pollTimer = setTimeout(async () => {
      if (state.authRequired) {
        state.pollTimer = null;
        return;
      }
      await pollOnce();
      if (state.authRequired) return;
      schedulePoll(state.sync && state.sync.running ? 1400 : 18000);
    }, delay);
  }

  async function pollOnce() {
    if (state.pollBusy || state.authRequired) return;
    state.pollBusy = true;
    try {
      const prevSync = state.sync || { running: false };
      const prevMeta = state.meta;
      const results = await Promise.all([
        api("/api/status").catch(() => null),
        api("/api/meta").catch(() => null),
      ]);
      const statusPayload = results[0];
      const metaPayload = results[1];
      if (statusPayload && statusPayload.sync) state.sync = statusPayload.sync;
      if (metaPayload) state.meta = metaPayload;
      const wasRunning = !!prevSync.running;
      const running = !!(state.sync && state.sync.running);
      if (wasRunning && !running) {
        await handleSyncFinished();
      } else if (!running) {
        const changed =
          prevMeta &&
          metaPayload &&
          (metaPayload.last_success_at !== prevMeta.last_success_at ||
            metaPayload.latest_data_date !== prevMeta.latest_data_date);
        if (changed) {
          toast(`发现新数据：${shortDate(metaPayload.latest_data_date)}，正在刷新`, "success", 4000);
          await refreshAfterExternalUpdate();
        } else {
          renderTopbar();
        }
      } else {
        state.topbarStamp = null;
        renderTopbar(true);
        if (state.view === "records" && state.loaded.records) renderRecordsView();
      }
    } catch (_err) {
      /* 轮询失败时静默，网络恢复后自动继续 */
    } finally {
      state.pollBusy = false;
    }
  }

  /* ------------------------------------------------------------------------
     事件绑定
     ------------------------------------------------------------------------ */

  function setWindowDays(days) {
    if (!WINDOW_OPTIONS.includes(days) || days === state.windowDays) return;
    state.windowDays = days;
    state.anomalyData = null;
    state.anomalyWindowDays = null;
    state.signalData = null;
    state.signalWindowDays = null;
    saveWindow(days);
    state.topbarStamp = null;
    renderTopbar(true);
    if (state.view === "stocks" || state.view === "seats") {
      loadCurrentView();
    }
  }

  async function handleClick(event) {
    const target = event.target.closest("[data-action]");
    if (!target) return;
    if (target.closest("[data-market-alert-card]") && target.dataset.action !== "close-market-alert") {
      event.stopPropagation();
      return;
    }
    const action = target.dataset.action;
    if (!action) return;
    state.lastFocus = target;
    if (action === "close-market-alert") {
      if (event.target.closest("[data-market-alert-card]") && !event.target.closest(".market-alert-close, .market-alert-confirm")) return;
      dismissMarketAlert();
      return;
    }
    if (target.closest("[data-market-alert-card]")) return;
    if (action === "sync") {
      event.preventDefault();
      requestSync("incremental");
      return;
    }
    if (action === "enable-notifications") {
      requestNotificationPermission();
      return;
    }
    if (action === "backfill") {
      event.preventDefault();
      requestSync("backfill");
      return;
    }
    if (action === "open-stock") {
      hideStockSearchPop();
      const code = target.dataset.code;
      if (code) navigateDrawer("stock", code);
      return;
    }
    if (action === "open-holding-editor") {
      openHoldingEditor();
      return;
    }
    if (action === "edit-holding") {
      const code = target.dataset.code;
      if (code) openHoldingEditor(code);
      return;
    }
    if (action === "refresh-limit-up") {
      loadCurrentView();
      return;
    }
    if (action === "limit-up-tab") {
      const tab = target.dataset.tab;
      if (["auction", "zt", "sprint", "lianban", "zb", "qs"].includes(tab)) {
        state.limitUpTab = tab;
        renderLimitUpView();
      }
      return;
    }
    if (action === "pick-holding-stock") {
      const editor = state.holdingEditor;
      if (!editor) return;
      const code = String(target.dataset.code || "");
      const name = String(target.dataset.name || "");
      if (!/^\d{6}$/.test(code)) return;
      editor.code = code;
      editor.name = name;
      editor.query = `${name} (${code})`;
      editor.selectedQuery = editor.query;
      editor.results = [];
      editor.dropdownOpen = false;
      editor.searchError = "";
      state.holdingSearchToken += 1;
      renderHoldingEditor();
      return;
    }
    if (action === "delete-holding") {
      deleteHolding(target.dataset.code);
      return;
    }
    if (action === "close-holding-editor") {
      closeHoldingEditor();
      return;
    }
    if (action === "refresh-holdings") {
      refreshHoldingsData({ manual: true });
      return;
    }
    if (action === "open-stock-intelligence") {
      const code = target.dataset.code;
      if (code) openStockIntelligence(code);
      return;
    }
    if (action === "close-stock-intelligence") {
      closeStockIntelligenceModal();
      return;
    }
    if (action === "open-holding-import") {
      openHoldingImport();
      return;
    }
    if (action === "close-holding-import") {
      closeHoldingImport();
      return;
    }
    if (action === "add-holding-import-row") {
      addHoldingImportRow();
      return;
    }
    if (action === "remove-holding-import-row") {
      removeHoldingImportRow(Number(target.dataset.index));
      return;
    }
    if (action === "sync-holding-import") {
      syncHoldingImport();
      return;
    }
    if (action === "open-holding-alert") {
      const code = target.dataset.code;
      const card = target.closest(".holding-alert");
      if (card) card.remove();
      if (code) navigateDrawer("stock", code);
      return;
    }
    if (action === "dismiss-holding-alert") {
      const card = target.closest(".holding-alert");
      if (card) card.remove();
      return;
    }
    if (action === "open-anomaly") {
      const code = target.dataset.code;
      const card = target.closest(".intraday-alert");
      if (card) card.remove();
      if (code) navigateDrawer("stock", code);
      return;
    }
    if (action === "dismiss-intraday-alert") {
      const card = target.closest(".intraday-alert");
      if (card) card.remove();
      return;
    }
    if (action === "open-seat") {
      const alias = target.dataset.alias;
      if (alias) navigateDrawer("seat", alias);
      return;
    }
    if (action === "close-drawer") {
      closeDrawerUI();
      return;
    }
    if (action === "open-phone") {
      openPhoneModal();
      return;
    }
    if (action === "close-phone") {
      closePhoneModal();
      return;
    }
    if (action === "retry-phone") {
      loadPhoneInfo();
      return;
    }
    if (action === "select-phone-url") {
      const index = Number(target.dataset.index);
      if (Number.isInteger(index) && index >= 0) {
        state.phoneUrlIndex = index;
        renderPhoneModal();
      }
      return;
    }
    if (action === "copy-token") {
      copyText((state.phoneInfo && state.phoneInfo.data && state.phoneInfo.data.token) || "", "配对码已复制");
      return;
    }
    if (action === "copy-phone-url") {
      const selected = selectedPhoneUrl(state.phoneInfo);
      copyText(selected ? selected.pair_url : "", "手机访问链接已复制");
      return;
    }
    if (action === "rotate-token") {
      rotatePhoneToken();
      return;
    }
    if (action === "retry-view") {
      if (state.view === "method") {
        renderMethodView();
        loadMethodSample(true);
      } else {
        loadCurrentView();
      }
      return;
    }
    if (action === "retry-drawer") {
      if (!state.drawer) return;
      state.drawer.loading = true;
      state.drawer.error = null;
      renderDrawer();
      await loadDrawerData();
      return;
    }
    if (action === "chart-mode" || action === "kline-cost-mode") {
      const drawer = state.drawer;
      if (!drawer || drawer.type !== "stock") return;
      const mode = target.dataset.mode;
      if (!["price", "fifo", "net"].includes(mode)) return;
      const position = activeStockPosition();
      if (!position && mode !== "price") return;
      drawer.costMode = mode;
      updateStockChart();
      return;
    }
    if (action === "select-position") {
      activateStockPosition(target.dataset.seatKey, { scrollChart: true });
      return;
    }
    if (action === "switch-position") {
      activateStockPosition(target.dataset.seatKey);
      return;
    }
    if (action === "prev-position") {
      cycleStockPosition(-1);
      return;
    }
    if (action === "next-position") {
      cycleStockPosition(1);
      return;
    }
    if (action === "toggle-seat-positions") {
      const previousScroll = $(".drawer-body") ? $(".drawer-body").scrollTop : 0;
      state.seatShowAll = !state.seatShowAll;
      renderDrawer();
      const body = $(".drawer-body");
      if (body) body.scrollTop = previousScroll;
      return;
    }
    if (action === "clear-stocks-filter") {
      state.filters.stocksQ = "";
      if (state.view === "stocks") {
        renderView();
      }
      return;
    }
    if (action === "clear-seats-filter") {
      state.filters.seatsQ = "";
      if (state.view === "seats") {
        renderView();
      }
      return;
    }
  }

  function handleChange(event) {
    const importFile = event.target.closest("[data-holding-import-file]");
    if (importFile) {
      const file = importFile.files && importFile.files[0];
      importFile.value = "";
      if (file) startHoldingImport(file);
      return;
    }
    const replaceToggle = event.target.closest("[data-holding-import-replace]");
    if (replaceToggle) {
      if (state.holdingImport) state.holdingImport.replace = replaceToggle.checked;
      return;
    }
    const windowSelect = event.target.closest("[data-window-select]");
    if (windowSelect) {
      setWindowDays(Number(windowSelect.value));
      return;
    }
    const sortSelect = event.target.closest("[data-sort]");
    if (sortSelect) {
      if (sortSelect.dataset.sort === "stocks") {
        state.filters.stocksSort = sortSelect.value;
        renderStockListBody();
      } else if (sortSelect.dataset.sort === "seats") {
        state.filters.seatsSort = sortSelect.value;
        renderSeatListBody();
      } else if (sortSelect.dataset.sort === "seat-sort") {
        const previousScroll = $(".drawer-body") ? $(".drawer-body").scrollTop : 0;
        state.seatSort = sortSelect.value;
        renderDrawer();
        const body = $(".drawer-body");
        if (body) body.scrollTop = previousScroll;
      }
    }
  }

  const handleFilterInput = debounce((field) => {
    if (field.dataset.filter === "stocks") {
      state.filters.stocksQ = field.value;
      syncStockSearchInputs();
      renderStockListBody();
    } else if (field.dataset.filter === "seats") {
      state.filters.seatsQ = field.value;
      renderSeatListBody();
    }
  }, 60);

  function syncStockSearchInputs() {
    document.querySelectorAll('[data-filter="stocks"]').forEach((input) => {
      if (input.value !== state.filters.stocksQ) input.value = state.filters.stocksQ;
    });
  }

  function handleInput(event) {
    const searchField = event.target.closest("[data-holding-search]");
    if (searchField) {
      const editor = state.holdingEditor;
      if (!editor) return;
      const value = searchField.value;
      editor.query = value;
      editor.dropdownOpen = true;
      editor.searchError = "";
      if (editor.selectedQuery && value.trim() !== editor.selectedQuery) {
        editor.code = "";
        editor.name = "";
        editor.selectedQuery = "";
      }
      if (state.holdingSearchTimer) clearTimeout(state.holdingSearchTimer);
      state.holdingSearchTimer = setTimeout(() => {
        state.holdingSearchTimer = null;
        runHoldingSearch(editor.query).catch(() => {});
      }, 180);
      renderHoldingSearchBox();
      return;
    }
    const field = event.target.closest("[data-filter]");
    if (!field) return;
    handleFilterInput(field);
    if (field.dataset.filter === "stocks") {
      renderStockSearchPop(getVisibleStocks());
    }
  }

  function handleKeydown(event) {
    if (event.key === "Enter" && event.target.closest && event.target.closest("[data-quick-search]")) {
      const code = firstQuickSearchCode();
      if (code) {
        event.preventDefault();
        hideStockSearchPop();
        navigateDrawer("stock", code);
      }
      return;
    }
    if (event.key === "Escape") {
      hideStockSearchPop();
    }
    if (event.key !== "Escape") return;
    if (state.holdingIntelligenceDetail) {
      closeStockIntelligenceModal();
      return;
    }
    if (state.holdingImport) {
      closeHoldingImport();
      return;
    }
    if (state.holdingEditor) {
      closeHoldingEditor();
      return;
    }
    if (state.phoneInfo) {
      closePhoneModal();
      return;
    }
    if (state.drawer) {
      closeDrawerUI();
    }
  }

  function attachEventHandlers() {
    document.addEventListener("click", (event) => {
      handleClick(event).catch((err) => {
        console.error(err);
        toast("操作失败，请重试", "error");
      });
    });
    document.addEventListener("change", handleChange);
    document.addEventListener("input", handleInput);
    document.addEventListener("keydown", handleKeydown);
    document.addEventListener("pointermove", handleKlineHover, { passive: true });
    document.addEventListener("click", handleKlineLhbClick, true);
    document.addEventListener("mousedown", (event) => {
      if (!event.target.closest || !event.target.closest(".quick-search")) hideStockSearchPop();
    });
    document.addEventListener("focusin", (event) => {
      if (!event.target.closest || !event.target.closest("[data-quick-search]")) return;
      if (state.filters.stocksQ.trim()) renderStockSearchPop(getVisibleStocks());
    });
    window.addEventListener("focus", syncNotificationPermission);
    document.addEventListener("visibilitychange", syncNotificationPermission);
    let positionSwipeStart = null;
    document.addEventListener(
      "touchstart",
      (event) => {
        if (event.touches.length !== 1) {
          positionSwipeStart = null;
          return;
        }
        if (!event.target.closest("[data-position-carousel]")) return;
        if (event.target.closest("button, a, summary, details, input, select, textarea")) return;
        positionSwipeStart = {
          x: event.touches[0].clientX,
          y: event.touches[0].clientY,
        };
      },
      { passive: true }
    );
    document.addEventListener(
      "touchend",
      (event) => {
        if (!positionSwipeStart || !event.changedTouches.length) return;
        const touch = event.changedTouches[0];
        const dx = touch.clientX - positionSwipeStart.x;
        const dy = touch.clientY - positionSwipeStart.y;
        positionSwipeStart = null;
        if (Math.abs(dx) >= 45 && Math.abs(dx) > Math.abs(dy) * 1.4) {
          cycleStockPosition(dx < 0 ? 1 : -1);
        }
      },
      { passive: true }
    );
    document.addEventListener("submit", (event) => {
      const holdingForm = event.target.closest("[data-holding-form]");
      if (holdingForm) {
        event.preventDefault();
        submitHoldingForm(holdingForm).catch((err) => {
          console.error(err);
          toast("保存持仓失败，请重试", "error");
        });
        return;
      }
      const form = event.target.closest("[data-auth-form]");
      if (!form) return;
      event.preventDefault();
      submitAuthForm(form).catch((err) => {
        console.error(err);
        showAuthError("配对失败，请重试。");
      });
    });
    window.addEventListener("hashchange", () => {
      handleRouteChange().catch((err) => {
        console.error(err);
        toast("页面切换失败，请重试", "error");
      });
    });
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) schedulePoll(250);
    });
    window.addEventListener("focus", () => {
      schedulePoll(250);
    });
  }

  /* ------------------------------------------------------------------------
     启动
     ------------------------------------------------------------------------ */

  async function boot() {
    extractAccessTokenFromUrl();
    renderFooter();
    try {
      const health = await api("/api/health");
      state.health = health;
      state.isLocalClient = !!health.client_local;
      state.lanInfoAvailable = !!health.lan_info_available;
      if (health.needs_pairing) {
        enterAuthScreen(
          state.accessToken
            ? "配对码不正确或已经更换，请输入电脑端显示的最新配对码。"
            : ""
        );
        return;
      }
    } catch (_err) {
      /* 连接错误交给下面的正常视图加载流程显示 */
    }
    await startAuthorizedApp();
  }

  async function startAuthorizedApp() {
    await Promise.all([loadMeta(), loadStatus()]);
    try {
      await handleRouteChange();
    } catch (err) {
      console.error(err);
      state.viewLoading = false;
      state.viewError = err.message || "页面加载失败";
      renderView();
    }
    renderTopbar(true);
    if (!state.anomalyStarted) startIntradayMarketPolling();
    startMarketStatusPolling();
    schedulePoll(2600);
  }

  attachEventHandlers();
  boot();
})();
