/* KVADO SPb sidebar panel: balance, latest readings, consumption and submit dialog. */
const STYLE = `
:host { display: block; }
.wrap { padding: 16px; max-width: 1100px; margin: 0 auto; color: var(--primary-text-color); font-family: var(--paper-font-body1_-_font-family, inherit); }
h1 { font-size: 22px; font-weight: 500; margin: 0 0 2px; }
.sub { color: var(--secondary-text-color); font-size: 13px; margin-bottom: 16px; }
.card { background: var(--ha-card-background, var(--card-background-color, #1c1c1e)); border-radius: var(--ha-card-border-radius, 12px); box-shadow: var(--ha-card-box-shadow, none); border: 1px solid var(--divider-color, rgba(255,255,255,.08)); padding: 16px; margin-bottom: 12px; }
.bal-row { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.label { color: var(--secondary-text-color); font-size: 13px; text-transform: uppercase; letter-spacing: .04em; }
.big { font-size: 30px; font-weight: 600; }
.ok { color: var(--success-color, #34c759); }
.muted { color: var(--secondary-text-color); font-size: 12.5px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 10px; }
.meter { border: 1px solid var(--divider-color, rgba(255,255,255,.08)); border-radius: 12px; padding: 10px 12px; }
.meter .n { font-size: 12.5px; color: var(--secondary-text-color); }
.meter .v { font-size: 20px; font-weight: 600; margin-top: 2px; }
.meter .v small { font-size: 12px; font-weight: 400; color: var(--secondary-text-color); margin-left: 3px; }
a { color: var(--primary-color); text-decoration: none; }
.empty { color: var(--secondary-text-color); }
.head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 10px; }
.g-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px; }
.g-tile { border: 1px solid var(--divider-color, rgba(255,255,255,.08)); border-radius: 12px; padding: 10px 12px 8px; }
.g-n { font-size: 12px; color: var(--secondary-text-color); }
.g-v { font-size: 18px; font-weight: 600; margin-top: 2px; }
.g-v small { font-size: 11px; font-weight: 400; color: var(--secondary-text-color); margin-left: 2px; }
.g-chart { display: flex; align-items: flex-end; gap: 8px; height: 60px; margin: 8px 0 6px; }
.g-bar { flex: 1; border-radius: 5px 5px 2px 2px; background: color-mix(in srgb, var(--primary-color) 70%, transparent); min-height: 4px; }
.g-bar:last-child { background: var(--primary-color); }
.g-x { display: flex; gap: 8px; font-size: 10.5px; color: var(--secondary-text-color); }
.g-x span { flex: 1; text-align: center; }
button.btn { border: 1px solid var(--divider-color, rgba(255,255,255,.15)); border-radius: 9px; padding: 7px 14px; background: transparent; color: var(--primary-text-color); cursor: pointer; font: inherit; font-size: 13px; }
button.btn.primary { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
dialog { border: 0; border-radius: 14px; background: var(--ha-card-background, #1c1c1e); color: var(--primary-text-color); max-width: 560px; width: 92%; padding: 18px; }
dialog::backdrop { background: rgba(0,0,0,.55); }
.row { display: grid; grid-template-columns: 1fr auto 104px; align-items: center; gap: 10px; padding: 6px 0; border-bottom: 1px solid rgba(255,255,255,.06); font-size: 13px; }
.row .prev { color: var(--secondary-text-color); font-size: 12.5px; white-space: nowrap; text-align: right; min-width: 76px; }
.row .prev b { color: var(--primary-text-color); font-weight: 500; }
.row input { width: 100px; padding: 5px 8px; border: 1px solid var(--divider-color, rgba(255,255,255,.2)); border-radius: 8px; background: transparent; color: var(--primary-text-color); text-align: right; font: inherit; }
.hint { color: var(--secondary-text-color); font-size: 11.5px; margin: 8px 0 0; }
.dlg-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 14px; }
.err { color: var(--error-color, #e53935); font-size: 12.5px; margin-top: 8px; }
.topbar { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; margin-bottom: 6px; }
.topbar h1 { margin: 0; }
.btnrow { display: flex; gap: 8px; flex-wrap: wrap; }
.badge { display: inline-block; min-width: 18px; padding: 0 5px; margin-left: 6px; border-radius: 9px; background: var(--error-color, #e53935); color: #fff; font-size: 11px; text-align: center; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th { text-align: left; font-weight: 500; color: var(--secondary-text-color); font-size: 11.5px; text-transform: uppercase; letter-spacing: .04em; padding: 0 8px 8px 0; border-bottom: 1px solid rgba(255,255,255,.12); }
td { padding: 8px 8px 8px 0; border-bottom: 1px solid rgba(255,255,255,.06); }
th.r, td.r { text-align: right; padding-right: 16px; white-space: nowrap; }
td:last-child, th:last-child { padding-right: 0; }
.paid { color: var(--success-color, #34c759); }
.unpaid { color: var(--error-color, #e53935); }
.payline { color: var(--secondary-text-color); font-size: 12.5px; margin-top: 4px; }
.payline b { color: var(--primary-text-color); font-weight: 500; }
.alert { padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,.06); font-size: 13px; }
.bodytext { font-size: 13px; line-height: 1.5; margin-top: 10px; max-height: 50vh; overflow-y: auto; }
`;

const GROUP = {
  coldWater: ["Холодная вода", "м³"],
  hotWater: ["Горячая вода", "м³"],
  electricity: ["Электричество", "кВт·ч"],
  heatExchanger: ["Тепло", "усл.ед"],
  heatMeter: ["Тепло", "Гкал"],
};

const MONTHS = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"];

class KvadoPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._stats = null;
    this._statsLoading = false;
    this._status = "";
    this._dialogOpen = false;
    this._scheduled = false;
  }

  set hass(hass) {
    this._hass = hass;
    if (this._dialogOpen) return;
    if (this._scheduled) return;
    this._scheduled = true;
    setTimeout(() => {
      this._scheduled = false;
      this._render();
    }, 250);
  }

  connectedCallback() {
    this._render();
  }

  _sensors() {
    return Object.values(this._hass.states).filter(
      (s) => s.entity_id.startsWith("sensor.") &&
        typeof s.attributes.friendly_name === "string" &&
        s.attributes.friendly_name.startsWith("КВАДО")
    );
  }

  async _loadStats(ids) {
    if (this._statsLoading || !ids.length) return;
    this._statsLoading = true;
    try {
      const end = new Date();
      const start = new Date(end.getFullYear(), end.getMonth() - 2, 1);
      const res = await this._hass.callWS({
        type: "recorder/statistics_during_period",
        start_time: start.toISOString(),
        end_time: end.toISOString(),
        statistic_ids: ids,
        period: "month",
        types: ["change"],
      });
      this._stats = res || {};
      this._render();
    } catch (err) {
      this._stats = null;
    } finally {
      this._statsLoading = false;
    }
  }

  _groupStats(meters) {
    const now = new Date();
    const keys = [];
    for (let i = 2; i >= 0; i--) keys.push(new Date(now.getFullYear(), now.getMonth() - i, 1));
    const groups = {};
    meters.forEach((s) => {
      const type = s.attributes.meter_type || "";
      if (!GROUP[type]) return;
      const name = GROUP[type][0];
      const rows = (this._stats && this._stats[s.entity_id]) || [];
      if (!groups[name]) groups[name] = { unit: GROUP[type][1], vals: [0, 0, 0], has: [false, false, false] };
      keys.forEach((d, idx) => {
        const row = rows.find((r) => {
          const rd = new Date(r.start);
          return rd.getFullYear() === d.getFullYear() && rd.getMonth() === d.getMonth();
        });
        if (row && typeof row.change === "number") {
          groups[name].vals[idx] += row.change;
          groups[name].has[idx] = true;
        }
      });
    });
    return { groups, keys };
  }

  _render() {
    if (!this._hass || this._dialogOpen) return;
    const ss = this._sensors();
    const balance = ss.find((s) => s.attributes.device_class === "monetary");
    const meters = ss.filter((s) => s.attributes.device_class !== "monetary");
    const opts = (balance && balance.attributes) || {};
    const showBalance = opts.show_balance !== false;
    const showMeters = opts.show_meters !== false;
    const showGraphs = opts.show_graphs !== false;
    const root = this.shadowRoot;
    root.innerHTML = `<style>${STYLE}</style><div class="wrap"></div>`;
    const wrap = root.querySelector(".wrap");

    const topbar = document.createElement("div");
    topbar.className = "topbar";
    const titleBox = document.createElement("div");
    const h1 = document.createElement("h1");
    h1.textContent = "КВАДО";
    titleBox.appendChild(h1);
    const sub = document.createElement("div");
    sub.className = "sub";
    if (balance) sub.textContent = [balance.attributes.organization || "", balance.attributes.address || ""].filter(Boolean).join(" · ");
    titleBox.appendChild(sub);
    topbar.appendChild(titleBox);

    const actions = document.createElement("div");
    actions.className = "btnrow";
    const alerts = (balance && balance.attributes.alerts) || [];
    const ads = (balance && balance.attributes.ads) || null;
    const unread = (ads && ads.unread) || 0;
    const receipts = (balance && balance.attributes.receipts) || [];
    const bell = document.createElement("button");
    bell.className = "btn";
    bell.textContent = "🔔 Объявления";
    if (unread || alerts.length) {
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = String(unread || alerts.length);
      bell.appendChild(badge);
    }
    bell.addEventListener("click", () => this._openAlertsDialog(ads, alerts));
    actions.appendChild(bell);
    const paysBtn = document.createElement("button");
    paysBtn.className = "btn";
    paysBtn.textContent = "Квитанции и оплаты";
    paysBtn.addEventListener("click", () => this._openReceiptsDialog(receipts, balance));
    actions.appendChild(paysBtn);
    topbar.appendChild(actions);
    wrap.appendChild(topbar);

    if (!ss.length) {
      const e = document.createElement("div");
      e.className = "card empty";
      e.textContent = "Нет данных. Добавьте интеграцию «KVADO SPb» в Настройки → Устройства и службы.";
      wrap.appendChild(e);
      return;
    }

    if (showBalance && balance) wrap.appendChild(this._balanceCard(balance));

    if (showMeters && meters.length) {
      const card = document.createElement("div");
      card.className = "card";
      const head = document.createElement("div");
      head.className = "head";
      const lbl = document.createElement("div");
      lbl.className = "label";
      lbl.textContent = "Последние поданные показания";
      head.appendChild(lbl);
      const btn = document.createElement("button");
      btn.className = "btn primary";
      btn.textContent = "Сдать показания";
      btn.addEventListener("click", () => this._openDialog(meters, balance));
      head.appendChild(btn);
      card.appendChild(head);
      const grid = document.createElement("div");
      grid.className = "grid";
      meters.forEach((s) => {
        const m = document.createElement("div");
        m.className = "meter";
        m.innerHTML = `<div class="n"></div><div class="v">${this._fmt(s.state)}<small>${s.attributes.unit_of_measurement || ""}</small></div>`;
        m.querySelector(".n").textContent = s.attributes.friendly_name.replace(/^КВАДО\s+\S+\s*/, "");
        grid.appendChild(m);
      });
      card.appendChild(grid);
      wrap.appendChild(card);
    }

    if (showGraphs && balance) wrap.appendChild(this._graphsCard(balance));
  }

  _graphsCard(balance) {
    const card = document.createElement("div");
    card.className = "card";
    const lbl = document.createElement("div");
    lbl.className = "label";
    lbl.style.marginBottom = "10px";
    lbl.textContent = "Расход по месяцам";
    card.appendChild(lbl);

    const analysis = balance.attributes.analysis;
    const series = (analysis && analysis.series) || {};
    const groups = Object.values(series);
    if (!groups.length) {
      const wait = document.createElement("div");
      wait.className = "muted";
      wait.textContent = "Нет данных с сайта КВАДО (раздел «Анализ расхода»).";
      card.appendChild(wait);
      return card;
    }

    const indices = [];
    for (let i = 0; i < 12; i++) {
      if (groups.some((g) => g.months && g.months[i] !== null && g.months[i] !== undefined)) indices.push(i);
    }
    const shown = indices.slice(-6);

    const grid = document.createElement("div");
    grid.className = "g-grid";
    groups.forEach((g) => {
      const vals = shown.map((i) => Number(g.months[i] || 0));
      const max = Math.max(...vals.map((v) => Math.abs(v)), 0) || 1;
      const last = vals.length ? vals[vals.length - 1] : 0;
      const tile = document.createElement("div");
      tile.className = "g-tile";
      tile.innerHTML = `<div class="g-n">${escapeHtml(g.title || "")}</div>
        <div class="g-v">${this._fmt(last)}<small>${escapeHtml(g.unit || "")}</small></div>
        <div class="g-chart">${vals.map((v) => `<div class="g-bar" style="height:${Math.max(4, Math.round(Math.abs(v) / max * 60))}px" title="${this._fmt(v)}"></div>`).join("")}</div>
        <div class="g-x">${shown.map((i) => `<span>${MONTHS[i]}</span>`).join("")}</div>`;
      grid.appendChild(tile);
    });
    card.appendChild(grid);
    return card;
  }

  _balanceCard(balance) {
    const card = document.createElement("div");
    card.className = "card";
    const row = document.createElement("div");
    row.className = "bal-row";
    const zero = balance.state === "0.0" || balance.state === "0";
    row.innerHTML = `<div><div class="label">К оплате</div>
      <div class="big ${zero ? "ok" : ""}">${this._fmt(balance.state)} ${balance.attributes.unit_of_measurement || "₽"}</div>
      <div class="muted"></div></div>`;
    row.querySelector(".muted").textContent = balance.attributes.balance_label || "";
    const first = row.firstElementChild;
    if (balance.attributes.last_payment != null) {
      const pay = document.createElement("div");
      pay.className = "payline";
      pay.innerHTML = `Последняя оплата: <b>${this._fmt(balance.attributes.last_payment)} ${balance.attributes.unit_of_measurement || "₽"}</b>${balance.attributes.last_payment_month ? " · " + balance.attributes.last_payment_month : ""}`;
      first.appendChild(pay);
    }
    const link = document.createElement("a");
    link.href = "https://lk.kvado.ru/accruals";
    link.target = "_blank";
    link.textContent = "Личный кабинет →";
    row.appendChild(link);
    card.appendChild(row);
    return card;
  }

  _openDialog(meters, balance) {
    const dlg = document.createElement("dialog");
    const accountId = (balance && balance.attributes.account_id) || "";
    dlg.innerHTML = `<h2 style="margin:0 0 4px;font-size:18px">Сдать показания</h2>
      <div class="muted" style="margin-bottom:10px">Предыдущие показания — слева от поля, новое значение вводите справа</div>
      <div class="rows"></div>
      <div class="err"></div>
      <div class="dlg-actions">
        <button class="btn cancel">Отмена</button>
        <button class="btn primary send">Отправить</button>
      </div>`;
    const rows = dlg.querySelector(".rows");
    meters.forEach((s) => {
      const r = document.createElement("div");
      r.className = "row";
      const label = document.createElement("span");
      label.textContent = s.attributes.friendly_name.replace(/^КВАДО\s+\S+\s*/, "");
      const prev = document.createElement("span");
      prev.className = "prev";
      prev.innerHTML = `было: <b>${this._fmt(s.state)}</b> ${s.attributes.unit_of_measurement || ""}`;
      const inp = document.createElement("input");
      inp.type = "number";
      inp.step = "any";
      inp.inputMode = "decimal";
      inp.placeholder = this._fmt(s.state);
      inp.dataset.key = `${s.attributes.meter_id}:${s.attributes.tariff_id}`;
      r.appendChild(label);
      r.appendChild(prev);
      r.appendChild(inp);
      rows.appendChild(r);
    });
    dlg.querySelector(".cancel").addEventListener("click", () => dlg.close());
    dlg.querySelector(".send").addEventListener("click", async () => {
      const values = {};
      rows.querySelectorAll("input").forEach((i) => {
        if (i.value !== "") values[i.dataset.key] = Number(i.value.replace(",", "."));
      });
      const errEl = dlg.querySelector(".err");
      if (!Object.keys(values).length) {
        errEl.textContent = "Введите хотя бы одно значение";
        return;
      }
      errEl.textContent = "";
      try {
        await this._hass.callService("kvado", "send_meter_readings", {
          account_id: accountId,
          values,
        });
        dlg.close();
        this._status = "Показания отправлены";
      } catch (err) {
        errEl.textContent = "Ошибка: " + (err.message || err);
      }
    });
    dlg.addEventListener("close", () => {
      this._dialogOpen = false;
      this._render();
    });
    this._dialogOpen = true;
    this.shadowRoot.appendChild(dlg);
    dlg.showModal();
  }

  _showDialog(build) {
    const dlg = document.createElement("dialog");
    build(dlg);
    dlg.addEventListener("close", () => {
      this._dialogOpen = false;
      this._render();
    });
    this._dialogOpen = true;
    this.shadowRoot.appendChild(dlg);
    dlg.showModal();
  }

  _openAlertsDialog(ads, alerts) {
    this._showDialog((dlg) => {
      const items = (ads && ads.items) || [];
      const unread = (ads && ads.unread) || 0;
      const renderList = () => {
        dlg.innerHTML = `<h2 style="margin:0 0 2px;font-size:18px">Объявления</h2>
          <div class="muted" style="margin-bottom:8px">${items.length ? escapeHtml(String(items.length)) + " объявлений" + (unread ? " · " + unread + " непрочитанных" : "") : ""}</div>
          <div class="list"></div>
          <div class="dlg-actions"><button class="btn cancel">Закрыть</button></div>`;
        const list = dlg.querySelector(".list");
        if (!items.length && !alerts.length) {
          const e = document.createElement("div");
          e.className = "muted";
          e.textContent = "Объявлений нет";
          list.appendChild(e);
        }
        items.forEach((it) => {
          const d = document.createElement("div");
          d.className = "alert";
          d.style.cursor = "pointer";
          d.innerHTML = `<div style="display:flex;justify-content:space-between;gap:10px"><b>${escapeHtml(it.title || "")}</b><span class="muted" style="white-space:nowrap">${escapeHtml(it.date || "")}</span></div><div class="muted">${escapeHtml(it.sender || "")}</div>`;
          d.addEventListener("click", () => openItem(it));
          list.appendChild(d);
        });
        alerts.forEach((a) => {
          const d = document.createElement("div");
          d.className = "alert";
          d.textContent = typeof a === "string" ? a : (a.title || a.text || a.message || JSON.stringify(a));
          list.appendChild(d);
        });
        dlg.querySelector(".cancel").addEventListener("click", () => dlg.close());
      };
      const openItem = async (it) => {
        dlg.innerHTML = `<div class="muted">Загрузка…</div>`;
        try {
          const res = await this._hass.callWS({
            type: "call_service", domain: "kvado", service: "get_announcement",
            service_data: { id: String(it.id) }, return_response: true,
          });
          const a = (res && res.response) || {};
          dlg.innerHTML = `<button class="btn back">← К списку</button>
            <h2 style="margin:10px 0 2px;font-size:18px">${escapeHtml(a.title || it.title || "")}</h2>
            <div class="muted">${escapeHtml(a.date || it.date || "")}${a.sender || it.sender ? " · " + escapeHtml(a.sender || it.sender) : ""}</div>
            <div class="bodytext">${escapeHtml(a.body || "").replace(/\n/g, "<br>")}</div>
            <div class="dlg-actions"><button class="btn cancel">Закрыть</button></div>`;
          dlg.querySelector(".back").addEventListener("click", renderList);
          dlg.querySelector(".cancel").addEventListener("click", () => dlg.close());
        } catch (err) {
          dlg.innerHTML = `<div class="err">Не удалось загрузить объявление: ${escapeHtml(String((err && err.message) || err))}</div>
            <div class="dlg-actions"><button class="btn back">← Назад</button><button class="btn cancel">Закрыть</button></div>`;
          dlg.querySelector(".back").addEventListener("click", renderList);
          dlg.querySelector(".cancel").addEventListener("click", () => dlg.close());
        }
      };
      renderList();
    });
  }

  _openReceiptsDialog(receipts, balance) {
    const accountId = (balance && balance.attributes.account_id) || "";
    this._showDialog((dlg) => {
      dlg.innerHTML = `<h2 style="margin:0 0 4px;font-size:18px">Квитанции и оплаты</h2>
        <div class="muted" style="margin-bottom:10px">Начисления и оплаты по месяцам</div>
        <div class="tablewrap"></div>
        <div class="dlg-actions"><button class="btn cancel">Закрыть</button></div>`;
      const wrap = dlg.querySelector(".tablewrap");
      if (!receipts.length) {
        const e = document.createElement("div");
        e.className = "muted";
        e.textContent = "Данных о квитанциях нет";
        wrap.appendChild(e);
      } else {
        const table = document.createElement("table");
        table.innerHTML = `<thead><tr><th>Месяц</th><th class="r">Начислено</th><th class="r">К оплате</th><th class="r">Оплачено</th><th>Статус</th><th class="r">Квитанция</th></tr></thead><tbody></tbody>`;
        const tb = table.querySelector("tbody");
        receipts.forEach((r) => {
          const tr = document.createElement("tr");
          const paid = r.status === "paid";
          tr.innerHTML = `<td>${escapeHtml(r.month || "")}</td>
            <td class="r">${r.accruals_text || (r.accruals != null ? this._fmt(r.accruals) + " ₽" : "—")}</td>
            <td class="r">${r.pay_amount_text || (r.pay_amount != null ? this._fmt(r.pay_amount) + " ₽" : "—")}</td>
            <td class="r ${paid ? "paid" : ""}">${r.paid_text || (r.paid != null ? this._fmt(r.paid) + " ₽" : "—")}</td>
            <td class="${paid ? "paid" : "unpaid"}">${escapeHtml(r.status_text || "")}</td>`;
          const td = document.createElement("td");
          td.className = "r";
          if (r.year && r.month_num) {
            const btn = document.createElement("button");
            btn.className = "btn";
            btn.textContent = "PDF";
            btn.title = "Скачать квитанцию";
            btn.addEventListener("click", () => this._downloadReceipt(accountId, r.year, r.month_num, btn));
            td.appendChild(btn);
          }
          tr.appendChild(td);
          tb.appendChild(tr);
        });
        wrap.appendChild(table);
      }
      dlg.querySelector(".cancel").addEventListener("click", () => dlg.close());
    });
  }

  async _downloadReceipt(accountId, year, month, btn) {
    const old = btn.textContent;
    btn.disabled = true;
    btn.textContent = "…";
    try {
      const res = await this._hass.callWS({
        type: "call_service",
        domain: "kvado",
        service: "download_receipt",
        service_data: { account_id: accountId, year: Number(year), month: Number(month) },
        return_response: true,
      });
      const url = (res && res.response && res.response.url) || (res && res.url);
      if (url) window.open(url, "_blank");
      btn.textContent = old;
    } catch (err) {
      btn.textContent = "ошибка";
      btn.title = String((err && err.message) || err);
    } finally {
      btn.disabled = false;
    }
  }

  _fmt(value) {
    const n = Number(value);
    if (!Number.isFinite(n)) return value ?? "—";
    return n.toLocaleString("ru-RU", { maximumFractionDigits: 2 });
  }
}

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

customElements.define("kvado-panel", KvadoPanel);
