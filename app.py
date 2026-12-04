import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import finbit_core as core

HTML_PAGE = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>finbit // ISSUE 001</title>
  <style>
    :root {
      --outer-bg: #030303;
      --paper: #0d0d0e;
      --paper-dark: #161618;
      --ink: #f0f0ed;
      --muted: #8a8a86;
      --red: #e6231a;
      --line: rgba(240, 240, 237, 0.28);
    }
    * { box-sizing: border-box; font-family: 'Helvetica Neue', Arial, sans-serif; }
    body {
      margin: 0;
      background: var(--outer-bg);
      color: var(--ink);
      display: flex;
      justify-content: center;
      padding: 18px 12px;
      min-height: 100vh;
    }
    .stamp {
      width: 100%;
      max-width: 440px;
      background: var(--paper);
      border: 1.5px solid var(--line);
      border-radius: 22px;
      overflow: hidden;
      position: relative;
      box-shadow: 0 24px 70px rgba(0,0,0,0.95);
      animation: stampIn 0.35s ease both;
    }
    @keyframes stampIn {
      from { opacity: 0; transform: translateY(10px); }
      to { opacity: 1; transform: translateY(0); }
    }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }
    .cell { border-bottom: 1px solid var(--line); padding: 12px 14px; }
    .grid-top {
      display: grid; grid-template-columns: 1fr 1fr 1fr;
      border-bottom: 1px solid var(--line); font-size: 9px; text-transform: uppercase; letter-spacing: 0.06em;
    }
    .grid-top > div { padding: 8px 10px; border-right: 1px solid var(--line); }
    .grid-top > div:last-child { border-right: none; }
    .barcode {
      height: 18px; width: 100%; margin-top: 4px;
      background: repeating-linear-gradient(90deg, var(--ink) 0 2px, transparent 2px 4px, var(--ink) 4px 5px, transparent 5px 8px, var(--ink) 8px 11px, transparent 11px 13px);
      opacity: 0.85;
    }
    .hero {
      background: #060607; color: var(--ink); padding: 16px 14px 12px;
      border-bottom: 1px solid var(--line); position: relative; overflow: hidden;
    }
    .hero-brand {
      font-size: 22px; font-weight: 800; letter-spacing: 0.08em;
      color: var(--ink); margin: 2px 0 6px; text-transform: lowercase;
    }
    .hero-sub {
      display: flex; justify-content: space-between; align-items: flex-end;
      font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px; color: var(--muted);
    }
    .big-num {
      font-size: 46px; font-weight: 900; line-height: 0.95; letter-spacing: -0.03em;
      margin: 4px 0 0; color: var(--red);
      display: inline-block; transform: scaleX(1.12); transform-origin: left center;
    }
    .tag-row {
      display: grid; grid-template-columns: 44px 1fr 70px;
      border-bottom: 1px solid var(--line); font-size: 10px; text-transform: uppercase;
    }
    .tag-box {
      display: flex; align-items: center; justify-content: center;
      font-size: 22px; font-weight: 900; border-right: 1px solid var(--line); padding: 6px;
      background: var(--ink); color: var(--paper);
    }
    .tag-mid { padding: 8px 10px; border-right: 1px solid var(--line); }
    .tag-right { padding: 8px 10px; display: flex; flex-direction: column; justify-content: center; align-items: center; font-weight: 700; }
    h2 {
      font-size: 10px; margin: 0 0 10px; text-transform: uppercase;
      letter-spacing: 0.12em; color: var(--muted); display: flex; justify-content: space-between;
    }
    .row { display: flex; gap: 8px; align-items: center; }
    .col { display: flex; flex-direction: column; gap: 8px; }
    input, select, button {
      background: var(--paper-dark); color: var(--ink); border: 1px solid var(--line);
      border-radius: 12px; padding: 9px 12px; font-size: 13px; width: 100%;
    }
    input:focus, select:focus { outline: none; border-color: var(--ink); background: #1c1c1f; }
    button {
      background: var(--red); color: #fff; border-color: var(--red); font-weight: 700;
      text-transform: uppercase; letter-spacing: 0.08em; cursor: pointer;
      transition: opacity 0.15s, transform 0.1s;
    }
    button:hover { opacity: 0.9; }
    button:active { transform: scale(0.99); }
    button.secondary { background: var(--paper-dark); color: var(--ink); border-color: var(--line); }
    button.secondary:hover { background: var(--ink); color: var(--paper); }
    .chart-wrap { display: flex; align-items: center; gap: 14px; }
    .donut-box { position: relative; width: 126px; height: 126px; flex-shrink: 0; }
    .donut-center {
      position: absolute; inset: 0; display: flex; flex-direction: column;
      align-items: center; justify-content: center; text-align: center; pointer-events: none;
    }
    .legend { flex: 1; display: flex; flex-direction: column; gap: 8px; font-size: 12px; }
    .legend-item { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px dashed rgba(240,240,237,0.18); padding-bottom: 3px; }
    .dot { width: 9px; height: 9px; display: inline-block; margin-right: 6px; }
    .bar-chart { display: flex; flex-direction: column; gap: 10px; }
    .bar-track { height: 10px; background: var(--paper-dark); border: 1px solid var(--line); border-radius: 99px; overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 99px; transition: width 0.5s cubic-bezier(.22,1,.36,1); }
    .alert { padding: 8px 12px; font-size: 12px; margin-top: 8px; border: 1px solid var(--line); border-radius: 12px; background: var(--paper-dark); }
    .alert.error { background: var(--red); color: #fff; border-color: var(--red); font-weight: 600; }
    .alert.warning { border-color: var(--red); color: var(--red); font-weight: 600; }
    .list-item { display: flex; justify-content: space-between; font-size: 12px; padding: 6px 0; border-bottom: 1px dashed rgba(240,240,237,0.18); }
    .muted { color: var(--muted); font-size: 11px; }
    .stripes {
      height: 10px;
      background: repeating-linear-gradient(-45deg, var(--line) 0 3px, transparent 3px 6px);
      border-top: 1px solid var(--line);
    }
  </style>
</head>
<body>
  <div class="stamp">
    <div class="grid-top mono">
      <div>FUTURE ARCHIVE<br><strong>FINBIT // LV.002</strong></div>
      <div>ISSUE NO.<br><strong style="font-size:13px;">002 ↘</strong></div>
      <div>2026<div class="barcode"></div></div>
    </div>

    <div class="hero">
      <div class="hero-sub mono">
        <span>СВОБОДНЫХ ДЕНЕГ СЕЙЧАС</span>
        <span id="lifestyleBadge">ЭКОНОМИЯ</span>
      </div>
      <div class="hero-brand">finbit</div>
      <div id="freeMoney" class="big-num mono">0 ₽</div>
    </div>

    <div class="cell">
      <h2><span>ДОХОД И ХАРАКТЕР РАСХОДОВ</span><span>MODE</span></h2>
      <div class="col">
        <div class="row">
          <input id="income" type="number" min="0" placeholder="Доход в мес (₽)" />
          <button onclick="saveIncome()" style="max-width:110px;">ОК</button>
        </div>
        <div class="row">
          <button id="btnFun" class="secondary" onclick="setLifestyle('fun')">Гуляем</button>
          <button id="btnEco" class="secondary" onclick="setLifestyle('economy')">Экономия</button>
        </div>
        <div id="lifestyleHint" class="muted"></div>
      </div>
    </div>

    <div class="cell">
      <h2><span>ДОБАВИТЬ ТРАТУ ИЛИ ОТЛОЖИТЬ</span><span>ACTION</span></h2>
      <div class="col">
        <select id="expBlock" onchange="updateActionHint()">
          <option value="mandatory">Обязаловка</option>
          <option value="discretionary">Развлечение</option>
          <option value="savings">Отложить на будущее</option>
        </select>
        <div id="actionHint" class="muted" style="color:var(--red); font-weight:600; display:none;"></div>
        <div class="row">
          <input id="expAmount" type="number" min="1" placeholder="Сумма ₽" />
          <input id="expNote" placeholder="На что? (необязательно)" />
        </div>
        <button onclick="addExpense()">Записать</button>
        <div id="aiBox" class="alert" style="display:none; margin-top:4px;">
          <div id="aiVerdict" style="font-weight:800; letter-spacing:0.06em; margin-bottom:4px;"></div>
          <div id="aiReason" style="margin-bottom:4px;"></div>
          <div id="aiAdvice" class="muted" style="color:var(--ink); opacity:0.85;"></div>
        </div>
      </div>
    </div>

    <div class="cell">
      <h2><span>СВОДКА ПО БЛОКАМ</span><span>STATS</span></h2>
      <div id="barChart" class="bar-chart"></div>
    </div>

    <div class="cell">
      <h2><span>КРЕДИТЫ (АВТОРЕЗЕРВ)</span><span>DEBT</span></h2>
      <div class="row" style="margin-bottom:8px;">
        <input id="credName" placeholder="Название" />
        <input id="credTotal" type="number" min="1" placeholder="Долг ₽" />
        <input id="credPay" type="number" min="1" placeholder="Платёж/мес ₽" />
      </div>
      <button class="secondary" onclick="addCredit()">Добавить кредит</button>
      <div id="creditsList" style="margin-top:8px;"></div>
    </div>

    <div class="cell" style="border-bottom:none;">
      <h2><span>ПОСЛЕДНИЕ ОПЕРАЦИИ</span><span>LOG</span></h2>
      <div id="expensesList"></div>
    </div>
    <div class="stripes"></div>
  </div>

  <script>
    const fmt = n => Math.round(Number(n)).toLocaleString('ru-RU') + ' ₽';
    let currentLifestyle = 'economy';
    let displayedFreeMoney = 0;

    function animateMoney(target) {
      const el = document.getElementById('freeMoney');
      const start = displayedFreeMoney;
      const end = Number(target) || 0;
      if (start === end) {
        el.textContent = fmt(end);
        return;
      }
      const duration = 450;
      const startTime = performance.now();
      function step(now) {
        const t = Math.min(1, (now - startTime) / duration);
        const eased = 1 - Math.pow(1 - t, 3);
        const val = start + (end - start) * eased;
        el.textContent = fmt(val);
        if (t < 1) {
          requestAnimationFrame(step);
        } else {
          displayedFreeMoney = end;
          el.textContent = fmt(end);
        }
      }
      requestAnimationFrame(step);
    }

    function updateActionHint() {
      const block = document.getElementById('expBlock').value;
      const hint = document.getElementById('actionHint');
      if (block === 'savings') {
        hint.style.display = 'block';
        hint.textContent = currentLifestyle === 'economy'
          ? 'Рекомендация: отложить 50% дохода на будущее'
          : 'Рекомендация: отложить 25% дохода на будущее';
      } else {
        hint.style.display = 'none';
      }
    }

    async function setLifestyle(mode) {
      currentLifestyle = mode;
      const income = Number(document.getElementById('income').value || 0);
      await fetch('/api/profile', {
        method: 'POST',
        body: JSON.stringify({ monthly_income: income, lifestyle: mode })
      });
      load();
    }

    async function saveIncome() {
      const income = Number(document.getElementById('income').value || 0);
      await fetch('/api/profile', {
        method: 'POST',
        body: JSON.stringify({ monthly_income: income, lifestyle: currentLifestyle })
      });
      load();
    }

    async function load() {
      const res = await fetch('/api/dashboard');
      const d = await res.json();

      currentLifestyle = d.profile.lifestyle || 'economy';
      animateMoney(d.free_money);
      document.getElementById('income').value = d.profile.monthly_income;

      const isEco = currentLifestyle === 'economy';
      document.getElementById('btnEco').style.background = isEco ? 'var(--red)' : 'var(--paper-dark)';
      document.getElementById('btnEco').style.color = isEco ? '#fff' : 'var(--ink)';
      document.getElementById('btnFun').style.background = !isEco ? 'var(--red)' : 'var(--paper-dark)';
      document.getElementById('btnFun').style.color = !isEco ? '#fff' : 'var(--ink)';
      document.getElementById('lifestyleBadge').textContent = isEco ? 'ЭКОНОМИЯ // 30-20-50' : 'ГУЛЯЕМ // 25-50-25';
      document.getElementById('lifestyleHint').textContent = isEco
        ? 'Экономия: 30% обязаловка, 20% развлечение, 50% будущее.'
        : 'Гуляем: 25% обязаловка, 50% развлечение, 25% будущее.';
      updateActionHint();

      const colors = { mandatory: '#f0f0ed', discretionary: '#e6231a', savings: '#555552' };
      document.getElementById('barChart').innerHTML = Object.entries(d.blocks).map(([k, b]) => {
        const used = b.spent + b.reserved;
        const pct = b.limit > 0 ? Math.min(100, Math.round((used / b.limit) * 100)) : 0;
        const over = used > b.limit && b.limit > 0;
        return `<div>
          <div class="row" style="justify-content:space-between; font-size:12px; margin-bottom:3px;">
            <strong>${b.label} (${b.pct}%)</strong>
            <span class="mono" style="color:${over ? 'var(--red)' : 'var(--ink)'}">${fmt(used)} / ${fmt(b.limit)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%; background:${over ? 'var(--red)' : colors[k]};"></div></div>
        </div>`;
      }).join('');

      document.getElementById('creditsList').innerHTML = d.credits.map(c => {
        const forecast = c.months_left > 0
          ? `<div class="muted">Закроется за ${c.years_left} г. (${c.months_left} мес.) · ${c.close_date}</div>`
          : '';
        return `<div class="list-item" style="align-items:center;">
          <div><strong>${c.name}</strong>${forecast}</div>
          <span class="mono">${fmt(c.monthly_payment)}/мес <a href="#" onclick="delCredit(${c.id});return false;" style="color:var(--red);text-decoration:none;font-weight:700;margin-left:6px;">✕</a></span>
        </div>`;
      }).join('') || '<div class="muted">Кредитов нет</div>';

      const labels = {mandatory:'Обязаловка', discretionary:'Развлечение', savings:'Отложить на будущее'};
      document.getElementById('expensesList').innerHTML = d.expenses.map(e =>
        `<div class="list-item">
          <span>${labels[e.block]}${e.note ? ' · ' + e.note : ''} <span class="muted">${e.created_at}</span></span>
          <span class="mono">-${fmt(e.amount)}
            <a href="#" onclick="editExpense(${e.id}, '${e.block}', ${e.amount}, '${(e.note || '').replace(/'/g, "\\'")}');return false;" style="color:var(--ink);text-decoration:none;margin-left:6px;">✎</a>
            <a href="#" onclick="delExpense(${e.id});return false;" style="color:var(--red);text-decoration:none;margin-left:4px;font-weight:700;">✕</a>
          </span>
        </div>`
      ).join('') || '<div class="muted">Операций пока нет</div>';
    }

    async function saveProfile() {
      const payload = {
        goal: document.getElementById('goal').value,
        horizon_months: Number(document.getElementById('horizon').value || 12),
        monthly_income: Number(document.getElementById('income').value || 0),
        mode: document.getElementById('mode').value,
        mandatory_pct: Number(document.getElementById('mPct').value),
        discretionary_pct: Number(document.getElementById('dPct').value),
        savings_pct: Number(document.getElementById('sPct').value),
      };
      const res = await fetch('/api/profile', {method:'POST', body: JSON.stringify(payload)});
      const data = await res.json();
      if (!data.ok) alert(data.alerts.map(a => a.text).join('\\n'));
      load();
    }

    async function addExpense() {
      const amount = Number(document.getElementById('expAmount').value);
      if (!amount) return;
      const res = await fetch('/api/expenses', {
        method:'POST',
        body: JSON.stringify({
          block: document.getElementById('expBlock').value,
          amount,
          note: document.getElementById('expNote').value
        })
      });
      const data = await res.json();
      if (data.ai) {
        const box = document.getElementById('aiBox');
        box.style.display = 'block';
        box.className = 'alert ' + (data.ai.verdict.includes('НЕРАЦИОНАЛЬНО') ? 'error' : '');
        document.getElementById('aiVerdict').textContent = 'AI // ' + data.ai.verdict;
        document.getElementById('aiReason').textContent = data.ai.reason;
        document.getElementById('aiAdvice').textContent = 'Совет: ' + data.ai.advice;
      }
      document.getElementById('expAmount').value = '';
      document.getElementById('expNote').value = '';
      load();
    }

    async function addCredit() {
      const name = document.getElementById('credName').value;
      const total_amount = Number(document.getElementById('credTotal').value || 0);
      const monthly_payment = Number(document.getElementById('credPay').value);
      if (!name || !monthly_payment) return;
      await fetch('/api/credits', {method:'POST', body: JSON.stringify({name, monthly_payment, total_amount})});
      document.getElementById('credName').value = '';
      document.getElementById('credTotal').value = '';
      document.getElementById('credPay').value = '';
      load();
    }

    async function delCredit(id) {
      await fetch('/api/credits?id=' + id, {method:'DELETE'});
      load();
    }

    async function editExpense(id, block, oldAmount, oldNote) {
      const amountStr = prompt('Новая сумма (₽):', oldAmount);
      if (amountStr === null) return;
      const amount = Number(amountStr);
      if (!amount || amount <= 0) return alert('Введите корректную сумму');
      const note = prompt('Комментарий:', oldNote);
      if (note === null) return;
      await fetch('/api/expenses/update', {
        method: 'POST',
        body: JSON.stringify({ id, block, amount, note })
      });
      load();
    }

    async function delExpense(id) {
      await fetch('/api/expenses?id=' + id, {method:'DELETE'});
      load();
    }

    load();
  </script>
</body>
</html>
"""


class FinBitHandler(BaseHTTPRequestHandler):
    def _send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

    def do_GET(self) -> None:
        if self.path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/dashboard":
            self._send_json(core.get_dashboard())
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        data = self._read_json()
        if self.path == "/api/profile":
            res = core.save_profile(**data)
            self._send_json(res)
        elif self.path == "/api/expenses":
            ai = core.add_expense(data["block"], data["amount"], data.get("note", ""))
            self._send_json({"ok": True, "ai": ai})
        elif self.path == "/api/expenses/update":
            core.update_expense(data["id"], data["block"], data["amount"], data.get("note", ""))
            self._send_json({"ok": True})
        elif self.path == "/api/credits":
            core.add_credit(data["name"], data["monthly_payment"], data.get("total_amount", 0))
            self._send_json({"ok": True})
        else:
            self.send_error(404)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == "/api/credits":
            core.delete_credit(int(qs["id"][0]))
            self._send_json({"ok": True})
        elif parsed.path == "/api/expenses":
            core.delete_expense(int(qs["id"][0]))
            self._send_json({"ok": True})
        else:
            self.send_error(404)


if __name__ == "__main__":
    core.init_db()
    server = ThreadingHTTPServer(("127.0.0.1", 8080), FinBitHandler)
    print("FinBit запущен: http://127.0.0.1:8080")
    server.serve_forever()
