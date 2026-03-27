"""
Загрузка данных из yfinance и TradingView.
Возвращает заполненный объект StockAnalysis.
"""

from __future__ import annotations

from typing import Optional

import pandas as pd
import yfinance as yf
from tradingview_ta import TA_Handler, Interval

from models import StockAnalysis


# ── Константы ────────────────────────────────────────────────────────────────

_QUARTERLY_ATTRS = (
    ("income_stmt",  "quarterly_income_stmt",  "get_income_stmt"),
    ("balance_sheet","quarterly_balance_sheet", "get_balance_sheet"),
    ("cash_flow",    "quarterly_cashflow",      "get_cash_flow"),
)


# # ── Публичный интерфейс ───────────────────────────────────────────────────────
#
# def fetch_stock(
#     ticker: str,
#     exchange: str = "NASDAQ",
# ) -> StockAnalysis:
#     """
#     Загружает все данные по тикеру и возвращает StockAnalysis.
#
#     Args:
#         ticker:   биржевой тикер, например "AAPL"
#         exchange: биржа для TradingView, "NASDAQ" или "NYSE"
#
#     Returns:
#         StockAnalysis — полностью заполненный объект
#
#     Raises:
#         ConnectionError: если yfinance недоступен
#         ValueError:      если info пуст (неверный тикер)
#     """
#     info = _fetch_yfinance_info(ticker)
#     quarterly = _fetch_quarterly(ticker)
#     sa = StockAnalysis.from_yfinance(
#         ticker=ticker,
#         info=info,
#         quarterly_income=quarterly.get("income_stmt"),
#         quarterly_balance=quarterly.get("balance_sheet"),
#         quarterly_cashflow=quarterly.get("cash_flow"),
#     )
#     _try_add_tradingview(sa, ticker, exchange)
#     return sa


# ── Внутренние функции ────────────────────────────────────────────────────────

def _fetch_yfinance_info(ticker: str) -> dict:
    """Получает info-словарь из yfinance с проверкой."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
    except Exception as e:
        raise ConnectionError(
            f"Не удалось подключиться к Yahoo Finance: {e}\n"
            "Проверь интернет или включи VPN."
        ) from e

    if not info or len(info) < 5:
        raise ValueError(
            f"Пустой ответ от Yahoo Finance для тикера '{ticker}'.\n"
            "Проверь правильность тикера."
        )
    # сохраняем ссылку на объект Ticker для квартальных данных
    _fetch_yfinance_info._stock = stock
    return info


# Храним объект Ticker между вызовами чтобы не делать два запроса
_fetch_yfinance_info._stock = None


def _fetch_quarterly(ticker: str) -> dict:
    """Загружает три квартальных DataFrame."""
    stock = getattr(_fetch_yfinance_info, "_stock", None)
    if stock is None:
        stock = yf.Ticker(ticker)

    result = {}
    freq_map = {
        "get_income_stmt":   dict(freq="quarterly"),
        "get_balance_sheet": dict(freq="quarterly"),
        "get_cash_flow":     dict(freq="quarterly"),
    }

    for model_key, attr_name, method_name in _QUARTERLY_ATTRS:
        df = None
        # Пробуем атрибут
        try:
            df = getattr(stock, attr_name, None)
        except Exception:
            pass
        # Fallback на метод
        if df is None or (hasattr(df, "empty") and df.empty):
            try:
                method = getattr(stock, method_name, None)
                if method is not None:
                    df = method(**freq_map.get(method_name, {}))
            except Exception:
                pass

        result[model_key] = df

    return result


def _try_add_tradingview(
    sa: StockAnalysis,
    ticker: str,
    exchange: str,
) -> None:
    """
    Пытается добавить TradingView-данные.
    При ошибке — молча пропускает (технические данные опциональны).
    """
    try:
        handler = TA_Handler(
            symbol=ticker,
            screener="america",
            exchange=exchange,
            interval=Interval.INTERVAL_1_DAY,
        )
        analysis = handler.get_analysis()
        sa.add_tradingview(analysis)
        print("  ✅ TradingView: данные загружены")
    except Exception as e:
        print(f"  ⚠️  TradingView недоступен: {e}")

# fetcher.py — добавить функцию расчёта исторического PE

def _calc_historical_median_pe(
    stock,
    inc_df: Optional[pd.DataFrame],
) -> Optional[float]:
    """
    Рассчитывает медианный trailing P/E за последние ~3 года.

    Алгоритм:
        1. Берём квартальные данные о ценах (конец квартала).
        2. Для каждого квартала считаем TTM EPS = сумма 4 кварталов EPS.
        3. PE = price / TTM_EPS.
        4. Возвращаем медиану всех рассчитанных PE.
    """
    import statistics

    if inc_df is None or inc_df.empty or len(inc_df.columns) < 4:
        return None

    # Ищем строку EPS
    eps_row = None
    for name in ("Diluted EPS", "DilutedEPS", "Basic EPS", "BasicEPS"):
        if name in inc_df.index:
            eps_row = inc_df.loc[name]
            break
    if eps_row is None:
        return None

    # Получаем историю цен
    try:
        hist = stock.history(period="4y", interval="3mo")
        if hist.empty:
            return None
    except Exception:
        return None

    pe_values = []
    n_q = len(inc_df.columns)

    # Для каждого квартала (начиная с i=3 чтобы был TTM)
    for i in range(n_q - 3):
        # TTM EPS = кварталы i, i+1, i+2, i+3
        eps_slice = eps_row.iloc[i: i + 4]
        if eps_slice.isna().any():
            continue
        ttm_eps = float(eps_slice.sum())
        if ttm_eps <= 0:
            continue

        # Дата этого квартала
        quarter_date = inc_df.columns[i]
        price_at_q = _price_nearest_date(hist, quarter_date)
        if price_at_q is None or price_at_q <= 0:
            continue

        pe = price_at_q / ttm_eps
        # Отсекаем аномалии
        if 3 < pe < 300:
            pe_values.append(pe)

    if len(pe_values) >= 3:
        return round(statistics.median(pe_values), 2)
    return None


def _price_nearest_date(hist: pd.DataFrame, target_date) -> Optional[float]:
    """Возвращает цену закрытия ближайшую к target_date."""
    try:
        import pandas as pd
        ts = pd.Timestamp(target_date)
        # Ищем ближайшую дату в истории
        idx = hist.index.get_indexer([ts], method="nearest")
        if idx[0] >= 0:
            return float(hist["Close"].iloc[idx[0]])
    except Exception:
        pass
    return None


# fetcher.py — в конце fetch_stock()

def fetch_stock(ticker: str, exchange: str = "NASDAQ") -> StockAnalysis:
    info     = _fetch_yfinance_info(ticker)
    quarterly = _fetch_quarterly(ticker)

    sa = StockAnalysis.from_yfinance(
        ticker=ticker,
        info=info,
        quarterly_income=quarterly.get("income_stmt"),
        quarterly_balance=quarterly.get("balance_sheet"),
        quarterly_cashflow=quarterly.get("cash_flow"),
    )

    # ── Исторический медианный PE (для VALUATION_RESET) ───────────────────────
    stock = _fetch_yfinance_info._stock
    sa.historical_median_pe = _calc_historical_median_pe(
        stock,
        quarterly.get("income_stmt"),
    )
    if sa.historical_median_pe:
        print(f"  ✅ Historical Median PE: {sa.historical_median_pe:.1f}")
    else:
        print("  ⚠️  Historical Median PE: недостаточно данных")

    _try_add_tradingview(sa, ticker, exchange)
    return sa