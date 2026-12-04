import math
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "finbit.db"

MONTHS_RU = [
    "Янв", "Фев", "Мар", "Апр", "Май", "Июн",
    "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек",
]

# Простые схемы распределения: (обязаловка, развлечение, будущее)
LIFESTYLE_RULES = {
    "economy": (30, 20, 50),  # Экономия
    "fun": (25, 50, 25),      # Гуляем
}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Создаёт таблицы в базе, если их ещё нет."""
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                monthly_income REAL NOT NULL DEFAULT 0,
                lifestyle TEXT NOT NULL DEFAULT 'economy',
                mandatory_pct REAL NOT NULL DEFAULT 30,
                discretionary_pct REAL NOT NULL DEFAULT 20,
                savings_pct REAL NOT NULL DEFAULT 50
            );
            CREATE TABLE IF NOT EXISTS credits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                monthly_payment REAL NOT NULL,
                total_amount REAL NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                block TEXT NOT NULL,
                amount REAL NOT NULL,
                note TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute("INSERT OR IGNORE INTO profile (id) VALUES (1)")


def save_profile(monthly_income, lifestyle="economy", **_):
    """Сохраняет доход и режим ('fun' или 'economy')."""
    m_pct, d_pct, s_pct = LIFESTYLE_RULES.get(lifestyle, (30, 20, 50))
    with get_db() as conn:
        conn.execute(
            """
            UPDATE profile
            SET monthly_income = ?, lifestyle = ?,
                mandatory_pct = ?, discretionary_pct = ?, savings_pct = ?
            WHERE id = 1
            """,
            (float(monthly_income), lifestyle, m_pct, d_pct, s_pct),
        )
    return {"ok": True, "alerts": []}


def add_credit(name, monthly_payment, total_amount=0, **_):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO credits (name, monthly_payment, total_amount) VALUES (?, ?, ?)",
            (name.strip(), float(monthly_payment), float(total_amount)),
        )


def delete_credit(credit_id):
    with get_db() as conn:
        conn.execute("DELETE FROM credits WHERE id = ?", (int(credit_id),))


def add_expense(block, amount, note=""):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO expenses (block, amount, note, created_at) VALUES (?, ?, ?, ?)",
            (block, float(amount), note.strip(), datetime.now().strftime("%d.%m %H:%M")),
        )
    return analyze_expense_ai(block, float(amount), note.strip(), get_dashboard())


def update_expense(expense_id, block, amount, note=""):
    with get_db() as conn:
        conn.execute(
            "UPDATE expenses SET block = ?, amount = ?, note = ? WHERE id = ?",
            (block, float(amount), note.strip(), int(expense_id)),
        )


def delete_expense(expense_id):
    with get_db() as conn:
        conn.execute("DELETE FROM expenses WHERE id = ?", (int(expense_id),))


def analyze_expense_ai(block, amount, note, dashboard):
    """Простой советник: оценивает трату по остатку блока."""
    b = dashboard["blocks"][block]
    limit = b["limit"] or 1
    share = (amount / limit) * 100
    over = b["remaining"] < 0

    if block == "savings":
        return {
            "verdict": "РАЦИОНАЛЬНО",
            "reason": f"Отложено {amount:,.0f} ₽ на будущее.",
            "advice": "Отличная привычка — так держать!",
        }

    if block == "mandatory":
        if over:
            return {
                "verdict": "ВНИМАНИЕ",
                "reason": f"Обязаловка вышла за лимит на {abs(b['remaining']):,.0f} ₽.",
                "advice": "Проверьте регулярные счета или урежьте развлечения.",
            }
        return {
            "verdict": "РАЦИОНАЛЬНО",
            "reason": f"Базовая трата ({share:.0f}% от лимита обязаловки).",
            "advice": "Всё под контролем.",
        }

    # Развлечения
    if over or share > 35:
        return {
            "verdict": "НЕРАЦИОНАЛЬНО",
            "reason": f"Трата «{note or 'Развлечение'}» съела {share:.0f}% лимита на досуг.",
            "advice": f"Сделайте паузу на пару дней. Свободно сейчас: {dashboard['free_money']:,.0f} ₽.",
        }
    return {
        "verdict": "ДОПУСТИМО",
        "reason": f"В пределах нормы ({share:.0f}% от лимита на развлечения).",
        "advice": "Можно позволить, но не забывайте откладывать на будущее.",
    }


def get_dashboard():
    """Собирает все цифры для главного экрана."""
    with get_db() as conn:
        profile = dict(conn.execute("SELECT * FROM profile WHERE id = 1").fetchone())
        raw_credits = conn.execute("SELECT * FROM credits ORDER BY id DESC").fetchall()
        expenses = [
            dict(r)
            for r in conn.execute("SELECT * FROM expenses ORDER BY id DESC LIMIT 20").fetchall()
        ]
        spent_rows = conn.execute(
            "SELECT block, COALESCE(SUM(amount), 0) AS total FROM expenses GROUP BY block"
        ).fetchall()

    spent_by_block = {r["block"]: float(r["total"]) for r in spent_rows}
    now = datetime.now()

    credits = []
    for r in raw_credits:
        c = dict(r)
        debt = float(c["total_amount"])
        pay = float(c["monthly_payment"])
        if debt > 0 and pay > 0:
            months = math.ceil(debt / pay)
            close_m = (now.month - 1 + months) % 12
            close_y = now.year + (now.month - 1 + months) // 12
            c["months_left"] = months
            c["years_left"] = round(months / 12, 1)
            c["close_date"] = f"{MONTHS_RU[close_m]} {close_y}"
        else:
            c["months_left"] = 0
            c["years_left"] = 0
            c["close_date"] = ""
        credits.append(c)

    income = float(profile["monthly_income"])
    total_credits = sum(float(c["monthly_payment"]) for c in credits)

    blocks = {}
    for key, pct_key, label in [
        ("mandatory", "mandatory_pct", "Обязаловка"),
        ("discretionary", "discretionary_pct", "Развлечение"),
        ("savings", "savings_pct", "Отложить на будущее"),
    ]:
        limit = round(income * float(profile[pct_key]) / 100)
        spent = round(spent_by_block.get(key, 0))
        reserved = round(total_credits) if key == "mandatory" else 0
        blocks[key] = {
            "label": label,
            "pct": float(profile[pct_key]),
            "limit": limit,
            "spent": spent,
            "reserved": reserved,
            "remaining": limit - spent - reserved,
        }

    total_spent = sum(b["spent"] for b in blocks.values())
    free_money = round(income - total_spent - total_credits)

    return {
        "profile": profile,
        "credits": credits,
        "total_credits": round(total_credits),
        "expenses": expenses,
        "blocks": blocks,
        "free_money": free_money,
        "alerts": [],
    }
