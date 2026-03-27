"""
Точка входа приложения.
Оркестрирует: fetcher → calculator → reporter → вывод.
"""

import sys

# ── Проверка зависимостей ─────────────────────────────────────────────────────
_required = ["yfinance", "tradingview_ta", "pandas"]
_missing = []
for lib in _required:
    try:
        __import__(lib)
    except ImportError:
        _missing.append(lib)

if _missing:
    print(f"\n❌ Не установлены: {', '.join(_missing)}")
    print(f"   pip install {' '.join(_missing)}")
    sys.exit(1)

try:
    import pyperclip
    _CLIPBOARD = True
except ImportError:
    _CLIPBOARD = False

# ── Импорт модулей приложения ─────────────────────────────────────────────────
from fetcher    import fetch_stock
from calculator import calculate
from reporter   import build_report

# ── CLI ───────────────────────────────────────────────────────────────────────
def main() -> None:
    print("\n=== ПОЛНЫЙ АНАЛИЗ АКЦИИ ===")
    ticker   = input("Тикер (например AAPL, MSFT, NVDA): ").strip().upper()
    exchange = (
        input("Биржа (NASDAQ / NYSE, по умолчанию NASDAQ): ").strip().upper()
        or "NASDAQ"
    )

    print(f"\n⏳ Загружаю данные по {ticker}...")

    # 1. Загрузка
    try:
        sa = fetch_stock(ticker, exchange)
    except (ConnectionError, ValueError) as e:
        print(f"\n❌ {e}")
        sys.exit(1)

    print("  ✅ yfinance: данные загружены")

    # 2. Расчёты
    calculate(sa)
    print("  ✅ Pre-calculated metrics: рассчитаны")

    # 3. Отчёт
    report = build_report(sa)
    print("\n" + report)

    # 4. Буфер обмена
    if _CLIPBOARD:
        try:
            pyperclip.copy(report)
            print("\n✅ Скопировано в буфер обмена (Ctrl+V)")
        except Exception:
            print("\n⚠️  Не удалось скопировать автоматически")
    else:
        print("\n💡 pip install pyperclip — для автокопирования")

    # 5. Экспорт в CSV (опционально)
    _export_csv(sa, ticker)


def _export_csv(sa, ticker: str) -> None:
    """Сохраняет плоский DataFrame и pivot-уровни в CSV."""
    try:
        flat_df   = sa.to_flat_dataframe()
        pivot_df  = sa.to_pivot_dataframe()

        flat_df.to_csv(f"{ticker}_analysis.csv", index=False)
        pivot_df.to_csv(f"{ticker}_pivots.csv",  index=False)

        # Квартальные данные — каждый отчёт отдельным листом Excel
        qf = sa.quarterly_financials
        if any(df is not None for df in
               [qf.income_stmt, qf.balance_sheet, qf.cash_flow]):
            with __import__("pandas").ExcelWriter(
                f"{ticker}_quarterly.xlsx"
            ) as writer:
                if qf.income_stmt is not None:
                    qf.income_stmt.to_excel(writer, sheet_name="Income")
                if qf.balance_sheet is not None:
                    qf.balance_sheet.to_excel(writer, sheet_name="Balance")
                if qf.cash_flow is not None:
                    qf.cash_flow.to_excel(writer, sheet_name="CashFlow")

        print(f"\n💾 Сохранено: {ticker}_analysis.csv, "
              f"{ticker}_pivots.csv, {ticker}_quarterly.xlsx")
    except Exception as e:
        print(f"\n⚠️  CSV/Excel экспорт не удался: {e}")


if __name__ == "__main__":
    main()