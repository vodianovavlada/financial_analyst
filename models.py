# stock_data_models.py
"""
Модели данных для хранения результатов парсинга yfinance + TradingView.

Структура файла:
    1.  CompanyInfo              — общая информация о компании
    2.  PriceAndVolume           — цена и объём торгов
    3.  MarketCapAndShares       — капитализация и акции
    4.  ValuationMultiples       — мультипликаторы оценки
    5.  FinancialPerformance     — доходы, рост, маржинальность
    6.  BalanceSheetMetrics      — баланс и ликвидность
    7.  CashFlowMetrics          — денежные потоки (из info)
    8.  DividendData             — дивиденды
    9.  AnalystConsensus         — рекомендации аналитиков
    10. MarketMetrics            — Beta, 52W change, сплиты
    11. QuarterlyFinancials      — квартальные отчёты (сырые DataFrame)
    12. TechnicalOscillators     — осцилляторы TradingView
    13. TechnicalMovingAverages  — скользящие средние + Bollinger Bands
    14. PivotLevel / PivotPoints — точки разворота (5 методов)
    15. PreCalculatedMetrics     — TTM-расчёты, FCF, GM-тренд и т.д.
    16. StockAnalysis            — главный контейнер (агрегирует всё)

Зависимости: pandas
Совместимость: Python 3.8+
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

import pandas as pd


# ═══════════════════════════════════════════════════════════════════════════════
# 1. ОБЩАЯ ИНФОРМАЦИЯ О КОМПАНИИ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class CompanyInfo:
    """Базовые сведения о компании из yf.Ticker.info."""

    ticker: str
    long_name: str = ""
    sector: str = ""
    industry: str = ""
    country: str = ""
    exchange: str = ""
    currency: str = ""
    full_time_employees: Optional[int] = None
    website: str = ""
    description: str = ""

    # ── фабричный метод ──────────────────────────────────────────────────────
    @classmethod
    def from_info(cls, ticker: str, info: Dict[str, Any]) -> "CompanyInfo":
        return cls(
            ticker=ticker,
            long_name=info.get("longName", ""),
            sector=info.get("sector", ""),
            industry=info.get("industry", ""),
            country=info.get("country", ""),
            exchange=info.get("exchange", ""),
            currency=info.get("currency", ""),
            full_time_employees=info.get("fullTimeEmployees"),
            website=info.get("website", ""),
            description=info.get("longBusinessSummary", ""),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 2. ЦЕНА И ОБЪЁМ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class PriceAndVolume:
    """Текущие рыночные котировки и объёмы."""

    current_price: Optional[float] = None
    open: Optional[float] = None
    previous_close: Optional[float] = None
    day_low: Optional[float] = None
    day_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_day_average: Optional[float] = None
    two_hundred_day_average: Optional[float] = None
    volume: Optional[int] = None
    average_volume: Optional[int] = None
    average_volume_10days: Optional[int] = None
    average_daily_volume_10day: Optional[int] = None
    regular_market_price: Optional[float] = None
    regular_market_open: Optional[float] = None
    regular_market_day_low: Optional[float] = None
    regular_market_day_high: Optional[float] = None
    regular_market_volume: Optional[int] = None
    pre_market_price: Optional[float] = None
    post_market_price: Optional[float] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "PriceAndVolume":
        g = info.get
        return cls(
            current_price=g("currentPrice"),
            open=g("open"),
            previous_close=g("previousClose"),
            day_low=g("dayLow"),
            day_high=g("dayHigh"),
            fifty_two_week_low=g("fiftyTwoWeekLow"),
            fifty_two_week_high=g("fiftyTwoWeekHigh"),
            fifty_day_average=g("fiftyDayAverage"),
            two_hundred_day_average=g("twoHundredDayAverage"),
            volume=g("volume"),
            average_volume=g("averageVolume"),
            average_volume_10days=g("averageVolume10days"),
            average_daily_volume_10day=g("averageDailyVolume10Day"),
            regular_market_price=g("regularMarketPrice"),
            regular_market_open=g("regularMarketOpen"),
            regular_market_day_low=g("regularMarketDayLow"),
            regular_market_day_high=g("regularMarketDayHigh"),
            regular_market_volume=g("regularMarketVolume"),
            pre_market_price=g("preMarketPrice"),
            post_market_price=g("postMarketPrice"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 3. КАПИТАЛИЗАЦИЯ И АКЦИИ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class MarketCapAndShares:
    """Рыночная капитализация, EV и структура акционерного капитала."""

    market_cap: Optional[float] = None
    enterprise_value: Optional[float] = None
    shares_outstanding: Optional[int] = None
    float_shares: Optional[int] = None
    implied_shares_outstanding: Optional[int] = None
    shares_short: Optional[int] = None
    shares_short_prior_month: Optional[int] = None
    short_ratio: Optional[float] = None
    short_percent_of_float: Optional[float] = None
    held_percent_insiders: Optional[float] = None
    held_percent_institutions: Optional[float] = None
    shares_percent_shares_out: Optional[float] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "MarketCapAndShares":
        g = info.get
        return cls(
            market_cap=g("marketCap"),
            enterprise_value=g("enterpriseValue"),
            shares_outstanding=g("sharesOutstanding"),
            float_shares=g("floatShares"),
            implied_shares_outstanding=g("impliedSharesOutstanding"),
            shares_short=g("sharesShort"),
            shares_short_prior_month=g("sharesShortPriorMonth"),
            short_ratio=g("shortRatio"),
            short_percent_of_float=g("shortPercentOfFloat"),
            held_percent_insiders=g("heldPercentInsiders"),
            held_percent_institutions=g("heldPercentInstitutions"),
            shares_percent_shares_out=g("sharesPercentSharesOut"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 4. МУЛЬТИПЛИКАТОРЫ ОЦЕНКИ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class ValuationMultiples:
    """P/E, P/B, P/S, EV/EBITDA, PEG и сопутствующие показатели."""

    trailing_pe: Optional[float] = None
    forward_pe: Optional[float] = None
    peg_ratio: Optional[float] = None
    trailing_peg_ratio: Optional[float] = None
    price_to_sales_ttm: Optional[float] = None
    price_to_book: Optional[float] = None
    enterprise_to_revenue: Optional[float] = None
    enterprise_to_ebitda: Optional[float] = None
    trailing_eps: Optional[float] = None
    forward_eps: Optional[float] = None
    book_value: Optional[float] = None
    price_eps_current_year: Optional[float] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "ValuationMultiples":
        g = info.get
        return cls(
            trailing_pe=g("trailingPE"),
            forward_pe=g("forwardPE"),
            peg_ratio=g("pegRatio"),
            trailing_peg_ratio=g("trailingPegRatio"),
            price_to_sales_ttm=g("priceToSalesTrailing12Months"),
            price_to_book=g("priceToBook"),
            enterprise_to_revenue=g("enterpriseToRevenue"),
            enterprise_to_ebitda=g("enterpriseToEbitda"),
            trailing_eps=g("trailingEps"),
            forward_eps=g("forwardEps"),
            book_value=g("bookValue"),
            price_eps_current_year=g("priceEpsCurrentYear"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 5. ДОХОДЫ, РОСТ И МАРЖИНАЛЬНОСТЬ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class FinancialPerformance:
    """
    Доходы, прибыль, темпы роста и операционные маржи
    из агрегированных полей yfinance (TTM / last annual).
    """

    # Доходы
    total_revenue: Optional[float] = None
    revenue_per_share: Optional[float] = None
    revenue_growth: Optional[float] = None           # YoY (decimal)
    revenue_quarterly_growth: Optional[float] = None
    # Прибыль
    gross_profits: Optional[float] = None
    ebitda: Optional[float] = None
    net_income_to_common: Optional[float] = None
    earnings_growth: Optional[float] = None
    earnings_quarterly_growth: Optional[float] = None
    # Маржи
    profit_margins: Optional[float] = None
    operating_margins: Optional[float] = None
    gross_margins: Optional[float] = None
    ebitda_margins: Optional[float] = None
    # Рентабельность
    return_on_equity: Optional[float] = None
    return_on_assets: Optional[float] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "FinancialPerformance":
        g = info.get
        return cls(
            total_revenue=g("totalRevenue"),
            revenue_per_share=g("revenuePerShare"),
            revenue_growth=g("revenueGrowth"),
            revenue_quarterly_growth=g("revenueQuarterlyGrowth"),
            gross_profits=g("grossProfits"),
            ebitda=g("ebitda"),
            net_income_to_common=g("netIncomeToCommon"),
            earnings_growth=g("earningsGrowth"),
            earnings_quarterly_growth=g("earningsQuarterlyGrowth"),
            profit_margins=g("profitMargins"),
            operating_margins=g("operatingMargins"),
            gross_margins=g("grossMargins"),
            ebitda_margins=g("ebitdaMargins"),
            return_on_equity=g("returnOnEquity"),
            return_on_assets=g("returnOnAssets"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 6. БАЛАНС И ЛИКВИДНОСТЬ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class BalanceSheetMetrics:
    """Ключевые балансовые показатели и коэффициенты ликвидности из info."""

    total_cash: Optional[float] = None
    total_cash_per_share: Optional[float] = None
    total_debt: Optional[float] = None
    debt_to_equity: Optional[float] = None
    current_ratio: Optional[float] = None
    quick_ratio: Optional[float] = None
    book_value: Optional[float] = None
    total_assets: Optional[float] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "BalanceSheetMetrics":
        g = info.get
        return cls(
            total_cash=g("totalCash"),
            total_cash_per_share=g("totalCashPerShare"),
            total_debt=g("totalDebt"),
            debt_to_equity=g("debtToEquity"),
            current_ratio=g("currentRatio"),
            quick_ratio=g("quickRatio"),
            book_value=g("bookValue"),
            total_assets=g("totalAssets"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 7. ДЕНЕЖНЫЕ ПОТОКИ (агрегированные поля из info)
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class CashFlowMetrics:
    """FCF и OCF из агрегированных полей yfinance (TTM)."""

    free_cashflow: Optional[float] = None
    operating_cashflow: Optional[float] = None
    total_cash_per_share: Optional[float] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "CashFlowMetrics":
        g = info.get
        return cls(
            free_cashflow=g("freeCashflow"),
            operating_cashflow=g("operatingCashflow"),
            total_cash_per_share=g("totalCashPerShare"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 8. ДИВИДЕНДЫ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class DividendData:
    """Дивидендные характеристики."""

    dividend_rate: Optional[float] = None
    dividend_yield: Optional[float] = None
    trailing_annual_dividend_rate: Optional[float] = None
    trailing_annual_dividend_yield: Optional[float] = None
    payout_ratio: Optional[float] = None
    ex_dividend_date: Optional[Any] = None
    last_dividend_value: Optional[float] = None
    last_dividend_date: Optional[Any] = None
    five_year_avg_dividend_yield: Optional[float] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "DividendData":
        g = info.get
        return cls(
            dividend_rate=g("dividendRate"),
            dividend_yield=g("dividendYield"),
            trailing_annual_dividend_rate=g("trailingAnnualDividendRate"),
            trailing_annual_dividend_yield=g("trailingAnnualDividendYield"),
            payout_ratio=g("payoutRatio"),
            ex_dividend_date=g("exDividendDate"),
            last_dividend_value=g("lastDividendValue"),
            last_dividend_date=g("lastDividendDate"),
            five_year_avg_dividend_yield=g("fiveYearAvgDividendYield"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 9. РЕКОМЕНДАЦИИ АНАЛИТИКОВ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class AnalystConsensus:
    """Консенсус-прогноз аналитиков и целевые цены."""

    recommendation_key: Optional[str] = None       # 'strong_buy', 'buy', …
    recommendation_mean: Optional[float] = None    # 1 = Strong Buy, 5 = Sell
    number_of_analyst_opinions: Optional[int] = None
    target_mean_price: Optional[float] = None
    target_median_price: Optional[float] = None
    target_low_price: Optional[float] = None
    target_high_price: Optional[float] = None
    # Расчётный апсайд
    upside_to_mean_pct: Optional[float] = None     # (target_mean - price) / price * 100

    @classmethod
    def from_info(
        cls,
        info: Dict[str, Any],
        current_price: Optional[float] = None,
    ) -> "AnalystConsensus":
        g = info.get
        target_mean = g("targetMeanPrice")
        upside = None
        if target_mean is not None and current_price and float(current_price) > 0:
            upside = (float(target_mean) - float(current_price)) / float(current_price) * 100
        return cls(
            recommendation_key=g("recommendationKey"),
            recommendation_mean=g("recommendationMean"),
            number_of_analyst_opinions=g("numberOfAnalystOpinions"),
            target_mean_price=target_mean,
            target_median_price=g("targetMedianPrice"),
            target_low_price=g("targetLowPrice"),
            target_high_price=g("targetHighPrice"),
            upside_to_mean_pct=upside,
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 10. РЫНОЧНЫЕ МЕТРИКИ (Beta, 52W, сплиты, даты)
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class MarketMetrics:
    """Beta, изменения за 52 недели, информация о сплитах и фискальных датах."""

    beta: Optional[float] = None
    beta_3year: Optional[float] = None
    week52_change: Optional[float] = None
    sandp_52week_change: Optional[float] = None
    last_split_factor: Optional[str] = None
    last_split_date: Optional[Any] = None
    last_fiscal_year_end: Optional[Any] = None
    next_fiscal_year_end: Optional[Any] = None
    most_recent_quarter: Optional[Any] = None

    @classmethod
    def from_info(cls, info: Dict[str, Any]) -> "MarketMetrics":
        g = info.get
        return cls(
            beta=g("beta"),
            beta_3year=g("beta3Year"),
            week52_change=g("52WeekChange"),
            sandp_52week_change=g("SandP52WeekChange"),
            last_split_factor=g("lastSplitFactor"),
            last_split_date=g("lastSplitDate"),
            last_fiscal_year_end=g("lastFiscalYearEnd"),
            next_fiscal_year_end=g("nextFiscalYearEnd"),
            most_recent_quarter=g("mostRecentQuarter"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 11. КВАРТАЛЬНЫЕ ФИНАНСОВЫЕ ДАННЫЕ
# ═══════════════════════════════════════════════════════════════════════════════

class QuarterlyFinancials:
    """
    Хранит три квартальных отчёта в виде «сырых» pandas DataFrame.
    Строки    — финансовые показатели (Total Revenue, Net Income, …).
    Колонки   — даты кварталов (самый свежий слева, индекс 0).

    Пример использования:
        qf = QuarterlyFinancials(income_stmt=df_inc, ...)
        rev_q0 = qf.get_value("income", ["Total Revenue", "TotalRevenue"], 0)
    """

    def __init__(
        self,
        income_stmt: Optional[pd.DataFrame] = None,
        balance_sheet: Optional[pd.DataFrame] = None,
        cash_flow: Optional[pd.DataFrame] = None,
    ) -> None:
        self.income_stmt: Optional[pd.DataFrame] = income_stmt
        self.balance_sheet: Optional[pd.DataFrame] = balance_sheet
        self.cash_flow: Optional[pd.DataFrame] = cash_flow

    # ── свойства-счётчики ─────────────────────────────────────────────────────
    @property
    def n_income_quarters(self) -> int:
        return _df_len(self.income_stmt)

    @property
    def n_balance_quarters(self) -> int:
        return _df_len(self.balance_sheet)

    @property
    def n_cashflow_quarters(self) -> int:
        return _df_len(self.cash_flow)

    @property
    def quarter_dates(self) -> List[str]:
        """Список дат кварталов (из income_stmt) в формате YYYY-MM-DD."""
        if self.income_stmt is not None and not self.income_stmt.empty:
            return [str(c)[:10] for c in self.income_stmt.columns]
        return []

    # ── универсальный геттер значений ────────────────────────────────────────
    def get_value(
        self,
        statement: str,
        row_names: List[str],
        col_idx: int,
    ) -> Optional[float]:
        """
        Извлекает float-значение из одного из трёх отчётов.

        Args:
            statement : 'income' | 'balance' | 'cashflow'
            row_names : список возможных имён строки (yfinance меняет их между версиями)
            col_idx   : порядковый номер квартала (0 = самый свежий)

        Returns:
            float или None, если данные недоступны.
        """
        df_map: Dict[str, Optional[pd.DataFrame]] = {
            "income": self.income_stmt,
            "balance": self.balance_sheet,
            "cashflow": self.cash_flow,
        }
        df = df_map.get(statement)
        if df is None or df.empty or col_idx >= len(df.columns):
            return None
        for name in row_names:
            if name in df.index:
                try:
                    val = df.loc[name, df.columns[col_idx]]
                    if pd.notna(val):
                        return float(val)
                except Exception:
                    pass
        return None

    def summary(self) -> pd.DataFrame:
        """Сводная таблица доступности данных."""
        return pd.DataFrame(
            {
                "statement": ["income_stmt", "balance_sheet", "cash_flow"],
                "quarters_available": [
                    self.n_income_quarters,
                    self.n_balance_quarters,
                    self.n_cashflow_quarters,
                ],
                "is_empty": [
                    self.income_stmt is None or self.income_stmt.empty,
                    self.balance_sheet is None or self.balance_sheet.empty,
                    self.cash_flow is None or self.cash_flow.empty,
                ],
            }
        )


def _df_len(df: Optional[pd.DataFrame]) -> int:
    """Вспомогательная функция: число колонок DataFrame (кварталов)."""
    if df is not None and not df.empty:
        return len(df.columns)
    return 0


# ═══════════════════════════════════════════════════════════════════════════════
# 12. ТЕХНИЧЕСКИЙ АНАЛИЗ — ОСЦИЛЛЯТОРЫ
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class TechnicalOscillators:
    """
    Осцилляторы TradingView (RSI, MACD, Stochastic, CCI, ADX, …).
    Заполняется из объекта tradingview_ta.TA_Handler.get_analysis().
    """

    # Итоговый сигнал
    recommendation: Optional[str] = None   # 'BUY', 'SELL', 'NEUTRAL', …
    buy_count: int = 0
    neutral_count: int = 0
    sell_count: int = 0
    # RSI
    rsi: Optional[float] = None
    rsi_prev: Optional[float] = None
    # Stochastic
    stoch_k: Optional[float] = None
    stoch_d: Optional[float] = None
    stoch_k_prev: Optional[float] = None
    stoch_d_prev: Optional[float] = None
    # CCI
    cci20: Optional[float] = None
    cci20_prev: Optional[float] = None
    # ADX
    adx: Optional[float] = None
    adx_plus_di: Optional[float] = None
    adx_minus_di: Optional[float] = None
    adx_plus_di_prev: Optional[float] = None
    adx_minus_di_prev: Optional[float] = None
    # Awesome Oscillator
    ao: Optional[float] = None
    ao_prev: Optional[float] = None
    # Momentum
    momentum: Optional[float] = None
    momentum_prev: Optional[float] = None
    # MACD
    macd_line: Optional[float] = None
    macd_signal: Optional[float] = None
    # Stochastic RSI
    stoch_rsi_rec: Optional[float] = None
    stoch_rsi_k: Optional[float] = None
    stoch_rsi_d: Optional[float] = None
    # Прочие
    williams_r: Optional[float] = None
    bull_bear: Optional[float] = None
    uo: Optional[float] = None            # Ultimate Oscillator

    @classmethod
    def from_analysis(cls, analysis) -> "TechnicalOscillators":
        """analysis — объект tradingview_ta.Analysis."""
        osc = analysis.oscillators
        ind = analysis.indicators
        return cls(
            recommendation=osc.get("RECOMMENDATION"),
            buy_count=osc.get("BUY", 0),
            neutral_count=osc.get("NEUTRAL", 0),
            sell_count=osc.get("SELL", 0),
            rsi=ind.get("RSI"),
            rsi_prev=ind.get("RSI[1]"),
            stoch_k=ind.get("Stoch.K"),
            stoch_d=ind.get("Stoch.D"),
            stoch_k_prev=ind.get("Stoch.K[1]"),
            stoch_d_prev=ind.get("Stoch.D[1]"),
            cci20=ind.get("CCI20"),
            cci20_prev=ind.get("CCI20[1]"),
            adx=ind.get("ADX"),
            adx_plus_di=ind.get("ADX+DI"),
            adx_minus_di=ind.get("ADX-DI"),
            adx_plus_di_prev=ind.get("ADX+DI[1]"),
            adx_minus_di_prev=ind.get("ADX-DI[1]"),
            ao=ind.get("AO"),
            ao_prev=ind.get("AO[1]"),
            momentum=ind.get("Mom"),
            momentum_prev=ind.get("Mom[1]"),
            macd_line=ind.get("MACD.macd"),
            macd_signal=ind.get("MACD.signal"),
            stoch_rsi_rec=ind.get("Rec.Stoch.RSI"),
            stoch_rsi_k=ind.get("Stoch.RSI.K"),
            stoch_rsi_d=ind.get("Stoch.RSI.D"),
            williams_r=ind.get("W%R"),
            bull_bear=ind.get("Bull.Bear"),
            uo=ind.get("UO"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 13. ТЕХНИЧЕСКИЙ АНАЛИЗ — СКОЛЬЗЯЩИЕ СРЕДНИЕ + BOLLINGER BANDS
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class TechnicalMovingAverages:
    """EMA / SMA всех стандартных периодов, Ichimoku, VWMA, Hull MA, BB."""

    recommendation: Optional[str] = None
    buy_count: int = 0
    neutral_count: int = 0
    sell_count: int = 0
    # EMA
    ema10: Optional[float] = None
    ema20: Optional[float] = None
    ema30: Optional[float] = None
    ema50: Optional[float] = None
    ema100: Optional[float] = None
    ema200: Optional[float] = None
    # SMA
    sma10: Optional[float] = None
    sma20: Optional[float] = None
    sma30: Optional[float] = None
    sma50: Optional[float] = None
    sma100: Optional[float] = None
    sma200: Optional[float] = None
    # Ichimoku
    ichimoku_base_line: Optional[float] = None
    ichimoku_conv_line: Optional[float] = None
    # Прочие
    vwma: Optional[float] = None
    hull_ma9: Optional[float] = None
    # Bollinger Bands (период 20, σ×2)
    bb_lower: Optional[float] = None
    bb_middle: Optional[float] = None    # совпадает с SMA20
    bb_upper: Optional[float] = None

    @classmethod
    def from_analysis(cls, analysis) -> "TechnicalMovingAverages":
        ma = analysis.moving_averages
        ind = analysis.indicators
        # BB middle — сначала ищем явный ключ, fallback на SMA20
        bb_mid = ind.get("BB.middle") or ind.get("SMA20")
        return cls(
            recommendation=ma.get("RECOMMENDATION"),
            buy_count=ma.get("BUY", 0),
            neutral_count=ma.get("NEUTRAL", 0),
            sell_count=ma.get("SELL", 0),
            ema10=ind.get("EMA10"),
            ema20=ind.get("EMA20"),
            ema30=ind.get("EMA30"),
            ema50=ind.get("EMA50"),
            ema100=ind.get("EMA100"),
            ema200=ind.get("EMA200"),
            sma10=ind.get("SMA10"),
            sma20=ind.get("SMA20"),
            sma30=ind.get("SMA30"),
            sma50=ind.get("SMA50"),
            sma100=ind.get("SMA100"),
            sma200=ind.get("SMA200"),
            ichimoku_base_line=ind.get("Ichimoku.BLine"),
            ichimoku_conv_line=ind.get("Ichimoku.CLine"),
            vwma=ind.get("VWMA"),
            hull_ma9=ind.get("HullMA9"),
            bb_lower=ind.get("BB.lower"),
            bb_middle=bb_mid,
            bb_upper=ind.get("BB.upper"),
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 14. ТОЧКИ РАЗВОРОТА (PIVOT POINTS)
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class PivotLevel:
    """Один набор уровней разворота (PP + поддержки/сопротивления)."""

    pp: Optional[float] = None
    r1: Optional[float] = None
    r2: Optional[float] = None
    r3: Optional[float] = None
    r4: Optional[float] = None   # только Camarilla
    s1: Optional[float] = None
    s2: Optional[float] = None
    s3: Optional[float] = None
    s4: Optional[float] = None   # только Camarilla


@dataclass
class PivotPoints:
    """
    Все пять методов расчёта точек разворота из TradingView:
    Classic, Fibonacci, Camarilla, Woodie, Demark.
    """

    classic: PivotLevel = field(default_factory=PivotLevel)
    fibonacci: PivotLevel = field(default_factory=PivotLevel)
    camarilla: PivotLevel = field(default_factory=PivotLevel)
    woodie: PivotLevel = field(default_factory=PivotLevel)
    demark: PivotLevel = field(default_factory=PivotLevel)

    @classmethod
    def from_analysis(cls, analysis) -> "PivotPoints":
        g = analysis.indicators.get
        return cls(
            classic=PivotLevel(
                pp=g("Pivot.M.Classic.Middle"),
                r1=g("Pivot.M.Classic.R1"), r2=g("Pivot.M.Classic.R2"), r3=g("Pivot.M.Classic.R3"),
                s1=g("Pivot.M.Classic.S1"), s2=g("Pivot.M.Classic.S2"), s3=g("Pivot.M.Classic.S3"),
            ),
            fibonacci=PivotLevel(
                pp=g("Pivot.M.Fibonacci.Middle"),
                r1=g("Pivot.M.Fibonacci.R1"), r2=g("Pivot.M.Fibonacci.R2"), r3=g("Pivot.M.Fibonacci.R3"),
                s1=g("Pivot.M.Fibonacci.S1"), s2=g("Pivot.M.Fibonacci.S2"), s3=g("Pivot.M.Fibonacci.S3"),
            ),
            camarilla=PivotLevel(
                pp=g("Pivot.M.Camarilla.Middle"),
                r1=g("Pivot.M.Camarilla.R1"), r2=g("Pivot.M.Camarilla.R2"),
                r3=g("Pivot.M.Camarilla.R3"), r4=g("Pivot.M.Camarilla.R4"),
                s1=g("Pivot.M.Camarilla.S1"), s2=g("Pivot.M.Camarilla.S2"),
                s3=g("Pivot.M.Camarilla.S3"), s4=g("Pivot.M.Camarilla.S4"),
            ),
            woodie=PivotLevel(
                pp=g("Pivot.M.Woodie.Middle"),
                r1=g("Pivot.M.Woodie.R1"), r2=g("Pivot.M.Woodie.R2"), r3=g("Pivot.M.Woodie.R3"),
                s1=g("Pivot.M.Woodie.S1"), s2=g("Pivot.M.Woodie.S2"), s3=g("Pivot.M.Woodie.S3"),
            ),
            demark=PivotLevel(
                pp=g("Pivot.M.Demark.Middle"),
                r1=g("Pivot.M.Demark.R1"),
                s1=g("Pivot.M.Demark.S1"),
            ),
        )

    def to_dataframe(self) -> pd.DataFrame:
        """
        Возвращает DataFrame вида:
            pivot_type | level | value
        """
        rows: List[Dict[str, Any]] = []
        for pivot_type in ("classic", "fibonacci", "camarilla", "woodie", "demark"):
            level: PivotLevel = getattr(self, pivot_type)
            for attr in ("pp", "r4", "r3", "r2", "r1", "s1", "s2", "s3", "s4"):
                val = getattr(level, attr)
                if val is not None:
                    rows.append(
                        {"pivot_type": pivot_type, "level": attr.upper(), "value": val}
                    )
        return pd.DataFrame(rows)


# ═══════════════════════════════════════════════════════════════════════════════
# 15. PRE-CALCULATED METRICS (TTM-расчёты, FCF, GM-тренд и т.д.)
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class PreCalculatedMetrics:
    """
    Все «готовые» расчёты, которые скрипт вычисляет из квартальных данных.
    Предназначены для передачи в LLM-промт без дополнительной обработки.
    """

    # ── EBITDA TTM ────────────────────────────────────────────────────────────
    oi_ttm: Optional[float] = None       # Operating Income TTM
    da_ttm: Optional[float] = None       # D&A TTM (абсолютное значение)
    ebitda_ttm: Optional[float] = None   # OI + D&A

    # ── EPS TTM ───────────────────────────────────────────────────────────────
    eps_ttm: Optional[float] = None      # сумма 4 квартальных EPS

    # ── Net Debt ──────────────────────────────────────────────────────────────
    net_debt: Optional[float] = None
    net_debt_to_ebitda: Optional[float] = None

    # ── FCF Analysis ─────────────────────────────────────────────────────────
    fcf_ttm: Optional[float] = None
    fcf_prior: Optional[float] = None    # предшествующие 4 квартала (Q4-Q7)
    fcf_yoy_pct: Optional[float] = None
    fcf_negative_quarters_ttm: int = 0   # число кварталов с FCF < 0 в TTM
    fcf_all_positive_ttm: bool = False

    # ── OCF / Earnings Quality ────────────────────────────────────────────────
    ocf_ttm: Optional[float] = None
    ni_ttm: Optional[float] = None
    oi_ttm_for_quality: Optional[float] = None  # дублирует oi_ttm, явный alias
    ocf_ni_ratio: Optional[float] = None
    ocf_oi_ratio: Optional[float] = None
    one_time_items_flag: bool = False            # |OCF/NI − OCF/OI| > 0.5
    ni_negative_quarters: int = 0               # число кварталов NI < 0

    # ── Gross Margin Trend ────────────────────────────────────────────────────
    gm_q0_pct: Optional[float] = None
    gm_q4_pct: Optional[float] = None
    gm_delta_pp: Optional[float] = None          # процентные пункты (Q0 − Q4)

    # ── Revenue Growth (ручной YoY) ───────────────────────────────────────────
    rev_growth_yoy_manual_pct: Optional[float] = None   # (Q0 − Q4) / |Q4|

    # ── Revenue + EPS Trend (YoY per quarter) ────────────────────────────────
    rev_eps_positive_pairs: int = 0              # количество кварталов, где оба > 0
    rev_eps_total_pairs: int = 0                 # всего проверено пар

    # ── Equity & Buyback ─────────────────────────────────────────────────────
    equity_latest: Optional[float] = None
    equity_is_negative: bool = False
    buyback_sum_4q: Optional[float] = None
    buyback_to_equity_ratio_pct: Optional[float] = None  # если equity < 0

    # ── Liquidity ─────────────────────────────────────────────────────────────
    is_inventory_heavy: Optional[bool] = None    # currentRatio − quickRatio > 0.5
    liquidity_ratio_to_use: Optional[float] = None

    # ── Analyst Upside ────────────────────────────────────────────────────────
    analyst_upside_pct: Optional[float] = None

    # ── EMA Trend (TES C1) ────────────────────────────────────────────────────
    price_above_ema50: Optional[bool] = None
    price_above_ema100: Optional[bool] = None
    price_above_ema200: Optional[bool] = None
    ema_above_count: int = 0                     # 0–3

    # ── MACD (TES C2) ─────────────────────────────────────────────────────────
    macd_diff: Optional[float] = None            # macd_line − signal

    # ── Pivot Score (TES C3) ──────────────────────────────────────────────────
    pivot_score: Optional[int] = None            # 0/3/6/10/15
    bb_score: Optional[int] = None               # 0/2/4/7/10

    # ── Type Classification ────────────────────────────────────────────────────
    type_hint: Optional[str] = None              # 'A', 'B', 'C', 'D'
    asset_weight_hint: Optional[str] = None      # 'asset-light', 'capital-heavy', 'balanced'

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )



# ═══════════════════════════════════════════════════════════════════════════════
# 17. FAIR VALUE DATA
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class FairValueData:
    """
    Fair Value по двум методам: P/E и EV/EBITDA.
    Веса определяются типом бизнеса (asset-light / capital-heavy / balanced).
    """

    # ── Method 1: P/E ─────────────────────────────────────────────────────────
    target_pe: Optional[float] = None
    eps_used: Optional[float] = None          # EPS TTM из pre_calculated
    fv1: Optional[float] = None
    fv1_note: str = ""                        # как получен target_pe

    # ── Method 2: EV/EBITDA ───────────────────────────────────────────────────
    target_ev_ebitda: Optional[float] = None
    ebitda_used: Optional[float] = None
    net_debt_used: Optional[float] = None
    shares_used: Optional[float] = None
    fv2: Optional[float] = None
    fv2_note: str = ""

    # ── Веса ──────────────────────────────────────────────────────────────────
    weight_pe: float = 0.50
    weight_ev_ebitda: float = 0.50

    # ── Итоговый FV ───────────────────────────────────────────────────────────
    methods_available: int = 0               # 0 / 1 / 2
    fv_base: Optional[float] = None
    fv_conservative: Optional[float] = None  # base × 0.85
    fv_optimistic: Optional[float] = None    # base × 1.15
    discount_pct: Optional[float] = None     # (fv_base − price) / fv_base × 100

    # ── SANITY FV (текущие мультипликаторы as-is) ─────────────────────────────
    sanity_fv1: Optional[float] = None       # trailing_pe × eps_ttm
    sanity_fv2: Optional[float] = None       # (ev/ebitda × ebitda - net_debt) / shares
    sanity_fv: Optional[float] = None        # взвешенная

    # ── Зоны ──────────────────────────────────────────────────────────────────
    buy_zone_low: Optional[float] = None     # = fv_conservative
    buy_zone_high: Optional[float] = None    # = fv_base
    exit_zone_low: Optional[float] = None    # = fv_base
    exit_zone_high: Optional[float] = None   # = fv_optimistic
    buy_zone_active: bool = False            # текущая цена в buy zone

    # ── Флаги качества расчёта ────────────────────────────────────────────────
    is_fallback: bool = False                # использован fallback multiple
    divergence_ratio: Optional[float] = None # fv1 / fv2
    divergence_level: str = "N/A"           # LOW / MODERATE / HIGH / N/A
    fv_adjusted: bool = False               # sanity check подменил base
    fv_original_before_adjust: Optional[float] = None

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 18. SANITY CHECK FLAGS
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class SanityCheckFlags:
    """
    Четыре обязательные проверки оценки из §3.1 промпта.
    """

    # FLAG 1: VALUATION_RESET
    # Current P/E < Historical Median P/E × 0.7 → рынок переоценил компанию
    valuation_reset: bool = False
    current_pe: Optional[float] = None
    historical_median_pe: Optional[float] = None
    valuation_reset_ratio: Optional[float] = None    # current_pe / hist_pe
    valuation_reset_note: str = ""

    # FLAG 2: EXCESSIVE_DISCOUNT
    # Mega-cap>500B: Discount>35% ; Large-cap 50-500B: Discount>45%
    excessive_discount: bool = False
    mcap_category: str = ""                          # "mega-cap","large-cap","mid-cap"
    discount_threshold_used: Optional[float] = None  # 35 или 45

    # FLAG 3: MULTIPLE_DIVERGENCE
    # FV(target multiples) / FV(current multiples) > 1.25
    multiple_divergence: bool = False
    divergence_fv_ratio: Optional[float] = None

    # FLAG 4: FV_ADJUSTED
    # FV_Base > SANITY_FV × 1.20 → заменяем base на sanity_fv
    fv_adjusted: bool = False
    fv_original: Optional[float] = None
    fv_after_sanity: Optional[float] = None

    def confidence_penalties(self) -> List[str]:
        """Возвращает список причин снижения Confidence."""
        reasons = []
        if self.valuation_reset:
            reasons.append("VALUATION_RESET detected")
        if self.excessive_discount:
            reasons.append(f"EXCESSIVE_DISCOUNT ({self.mcap_category})")
        if self.multiple_divergence:
            reasons.append(f"MULTIPLE_DIVERGENCE (ratio={self.divergence_fv_ratio:.2f})")
        if self.fv_adjusted:
            reasons.append("FV_ADJUSTED (sanity check applied)")
        return reasons

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 19. SCORING — BHS / FES / TES
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class BHSScore:
    """BHS — Business Health Score, 100 баллов, 9 компонентов."""

    # Компоненты
    roe_score: int = 0
    roe_value_pct: Optional[float] = None

    gm_trend_score: int = 0
    gm_trend_delta_pp: Optional[float] = None    # Δ процентных пунктов

    op_margin_score: int = 0
    op_margin_pct: Optional[float] = None

    net_debt_ebitda_score: int = 0
    net_debt_ebitda_value: Optional[float] = None

    fcf_score: int = 0
    fcf_waterfall_step: str = ""              # "step1","step2","step3","step4"

    liquidity_score: int = 0
    liquidity_value: Optional[float] = None

    rev_growth_score: int = 0
    rev_growth_pct: Optional[float] = None

    rev_eps_score: int = 0
    rev_eps_pairs_str: str = ""              # "3/4", "4/4", "N/A"
    rev_eps_capped: bool = False             # N<8Q → cap=5

    ocf_ni_score: int = 0
    ocf_ni_value: Optional[float] = None

    # Итог
    total: int = 0
    rating: str = ""    # EXCELLENT/STRONG/GOOD/AVERAGE/WEAK

    def compute_total(self) -> None:
        self.total = (
            self.roe_score + self.gm_trend_score + self.op_margin_score
            + self.net_debt_ebitda_score + self.fcf_score + self.liquidity_score
            + self.rev_growth_score + self.rev_eps_score + self.ocf_ni_score
        )
        if self.total >= 85:
            self.rating = "EXCELLENT"
        elif self.total >= 70:
            self.rating = "STRONG"
        elif self.total >= 55:
            self.rating = "GOOD"
        elif self.total >= 40:
            self.rating = "AVERAGE"
        else:
            self.rating = "WEAK"

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


@dataclass
class FESScore:
    """FES — Fair-value Entry Score, 100 баллов, 3 компонента."""

    discount_score: int = 0
    discount_pct: Optional[float] = None

    analyst_score: int = 0
    analyst_upside_pct: Optional[float] = None
    analyst_count: Optional[int] = None

    peg_score: int = 0
    peg_value: Optional[float] = None
    peg_scale_used: str = ""           # "standard" | "mega-cap"

    total: int = 0
    rating: str = ""   # ОТЛИЧНЫЙ/ХОРОШИЙ/ЖДАТЬ/ЗАВЫШЕНА/ПЕРЕПЛАТА

    def compute_total(self) -> None:
        self.total = self.discount_score + self.analyst_score + self.peg_score
        if self.total >= 80:
            self.rating = "ОТЛИЧНЫЙ"
        elif self.total >= 60:
            self.rating = "ХОРОШИЙ"
        elif self.total >= 40:
            self.rating = "ЖДАТЬ"
        elif self.total >= 20:
            self.rating = "ЗАВЫШЕНА"
        else:
            self.rating = "ПЕРЕПЛАТА"

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


@dataclass
class TESScore:
    """TES — Technical Entry Score, 100 баллов, 6 компонентов."""

    # C1: EMA Trend
    ema_score: int = 0
    ema_above_count: int = 0           # 0-3

    # C2: Oscillators
    rsi_score: int = 0
    rsi_value: Optional[float] = None

    macd_score: int = 0
    macd_diff: Optional[float] = None

    osc_score: int = 0
    osc_buy_count: int = 0
    osc_sell_count: int = 0

    # C3: S/R Levels
    pivot_score: int = 0
    bb_score: int = 0

    total: int = 0
    rating: str = ""  # ПОДТВЕРЖДАЕТ/УМЕРЕННО+/НЕЙТРАЛЬНО/ПРОТИВ/ИЗБЕГАТЬ

    def compute_total(self) -> None:
        self.total = (
            self.ema_score + self.rsi_score + self.macd_score
            + self.osc_score + self.pivot_score + self.bb_score
        )
        if self.total >= 80:
            self.rating = "ПОДТВЕРЖДАЕТ"
        elif self.total >= 60:
            self.rating = "УМЕРЕННО+"
        elif self.total >= 40:
            self.rating = "НЕЙТРАЛЬНО"
        elif self.total >= 20:
            self.rating = "ПРОТИВ"
        else:
            self.rating = "ИЗБЕГАТЬ"

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame.from_dict(
            asdict(self), orient="index", columns=["value"]
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 20. INVESTMENT VERDICT
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class InvestmentVerdict:
    """Итоговый вердикт, Confidence, позиция и условия инвалидации."""

    verdict: str = ""      # ПОКУПАТЬ/НАКАПЛИВАТЬ/ЖДАТЬ/ИЗБЕГАТЬ
    confidence: str = ""   # High/Medium/Low
    confidence_level: int = 3            # 3=High, 2=Medium, 1=Low (для расчётов)
    confidence_penalties: List[str] = field(default_factory=list)

    # Sizing
    position_size_str: str = ""          # "5-7%"
    position_size_max: float = 0.0       # верхняя граница %
    position_size_min: float = 0.0       # нижняя граница %

    # Флаги
    is_priority: bool = False            # ⚡ ПРИОРИТЕТНЫЙ
    is_auto_avoid: bool = False          # BHS<40 + Discount<20%

    # Action
    action: str = ""

    # Conditions for invalidation
    invalidation_conditions: List[str] = field(default_factory=list)

    def to_dataframe(self) -> pd.DataFrame:
        d = asdict(self)
        # List fields → join as string
        d["confidence_penalties"] = "; ".join(d["confidence_penalties"])
        d["invalidation_conditions"] = "; ".join(d["invalidation_conditions"])
        return pd.DataFrame.from_dict(d, orient="index", columns=["value"])


# ═══════════════════════════════════════════════════════════════════════════════
# 16. ГЛАВНЫЙ КОНТЕЙНЕР
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class StockAnalysis:
    """
    Агрегирует все группы данных по одной акции в единый объект.

    Типичный сценарий использования:
        # 1. Создать из yfinance
        sa = StockAnalysis.from_yfinance(
            ticker="NVDA",
            info=stock.info,
            quarterly_income=stock.quarterly_income_stmt,
            quarterly_balance=stock.quarterly_balance_sheet,
            quarterly_cashflow=stock.quarterly_cashflow,
        )

        # 2. Добавить TradingView данные
        sa.add_tradingview(handler.get_analysis())

        # 3. Получить плоский DataFrame для сохранения
        df = sa.to_flat_dataframe()
        df.to_csv("nvda_analysis.csv", index=False)
    """

    ticker: str
    fetched_at: datetime.datetime = field(
        default_factory=datetime.datetime.utcnow
    )

    company_info: CompanyInfo = field(
        default_factory=lambda: CompanyInfo(ticker="")
    )
    price_and_volume: PriceAndVolume = field(default_factory=PriceAndVolume)
    market_cap_and_shares: MarketCapAndShares = field(
        default_factory=MarketCapAndShares
    )
    valuation_multiples: ValuationMultiples = field(
        default_factory=ValuationMultiples
    )
    financial_performance: FinancialPerformance = field(
        default_factory=FinancialPerformance
    )
    balance_sheet: BalanceSheetMetrics = field(
        default_factory=BalanceSheetMetrics
    )
    cash_flow: CashFlowMetrics = field(default_factory=CashFlowMetrics)
    dividends: DividendData = field(default_factory=DividendData)
    analyst_consensus: AnalystConsensus = field(
        default_factory=AnalystConsensus
    )
    market_metrics: MarketMetrics = field(default_factory=MarketMetrics)
    quarterly_financials: QuarterlyFinancials = field(
        default_factory=QuarterlyFinancials
    )
    technical_oscillators: Optional[TechnicalOscillators] = None
    technical_moving_averages: Optional[TechnicalMovingAverages] = None
    pivot_points: Optional[PivotPoints] = None
    pre_calculated: PreCalculatedMetrics = field(
        default_factory=PreCalculatedMetrics
    )
    historical_median_pe: Optional[float] = None  # из fetcher, для VALUATION_RESET
    fair_value: FairValueData = field(default_factory=FairValueData)
    sanity_checks: SanityCheckFlags = field(default_factory=SanityCheckFlags)
    bhs: BHSScore = field(default_factory=BHSScore)
    fes: FESScore = field(default_factory=FESScore)
    tes: TESScore = field(default_factory=TESScore)
    verdict: InvestmentVerdict = field(default_factory=InvestmentVerdict)

    # ── Фабричный метод: только yfinance ─────────────────────────────────────
    @classmethod
    def from_yfinance(
        cls,
        ticker: str,
        info: Dict[str, Any],
        quarterly_income: Optional[pd.DataFrame] = None,
        quarterly_balance: Optional[pd.DataFrame] = None,
        quarterly_cashflow: Optional[pd.DataFrame] = None,
    ) -> "StockAnalysis":
        """
        Создаёт StockAnalysis из данных yfinance.
        TradingView-данные добавляются позже через add_tradingview().
        """
        current_price = info.get("currentPrice")
        obj = cls(ticker=ticker)
        obj.company_info = CompanyInfo.from_info(ticker, info)
        obj.price_and_volume = PriceAndVolume.from_info(info)
        obj.market_cap_and_shares = MarketCapAndShares.from_info(info)
        obj.valuation_multiples = ValuationMultiples.from_info(info)
        obj.financial_performance = FinancialPerformance.from_info(info)
        obj.balance_sheet = BalanceSheetMetrics.from_info(info)
        obj.cash_flow = CashFlowMetrics.from_info(info)
        obj.dividends = DividendData.from_info(info)
        obj.analyst_consensus = AnalystConsensus.from_info(info, current_price)
        obj.market_metrics = MarketMetrics.from_info(info)
        obj.quarterly_financials = QuarterlyFinancials(
            income_stmt=quarterly_income,
            balance_sheet=quarterly_balance,
            cash_flow=quarterly_cashflow,
        )
        return obj

    # ── Добавить TradingView ──────────────────────────────────────────────────
    def add_tradingview(self, analysis) -> None:
        """
        Заполняет технические поля из объекта tradingview_ta.Analysis.
        Вызывается после from_yfinance().
        """
        self.technical_oscillators = TechnicalOscillators.from_analysis(analysis)
        self.technical_moving_averages = TechnicalMovingAverages.from_analysis(analysis)
        self.pivot_points = PivotPoints.from_analysis(analysis)

    # ── Экспорт ───────────────────────────────────────────────────────────────
    def to_flat_dataframe(self) -> pd.DataFrame:
        """
        Возвращает плоский DataFrame со всеми скалярными полями.
        Структура колонок: ticker | fetched_at | section | field | value.
        Удобен для записи в CSV / SQLite / любое табличное хранилище.
        (QuarterlyFinancials исключаются — для них используйте
         StockAnalysis.quarterly_financials.<statement> напрямую.)
        """
        scalar_sections: Dict[str, Any] = {
            "company_info": self.company_info,
            "price_and_volume": self.price_and_volume,
            "market_cap_and_shares": self.market_cap_and_shares,
            "valuation_multiples": self.valuation_multiples,
            "financial_performance": self.financial_performance,
            "balance_sheet": self.balance_sheet,
            "cash_flow": self.cash_flow,
            "dividends": self.dividends,
            "analyst_consensus": self.analyst_consensus,
            "market_metrics": self.market_metrics,
            "pre_calculated": self.pre_calculated,
        }
        if self.technical_oscillators is not None:
            scalar_sections["technical_oscillators"] = self.technical_oscillators
        if self.technical_moving_averages is not None:
            scalar_sections["technical_moving_averages"] = self.technical_moving_averages

        rows: List[Dict[str, Any]] = []
        for section_name, obj in scalar_sections.items():
            try:
                fields = asdict(obj)
            except TypeError:
                continue
            for field_name, value in fields.items():
                rows.append(
                    {
                        "ticker": self.ticker,
                        "fetched_at": self.fetched_at,
                        "section": section_name,
                        "field": field_name,
                        "value": value,
                    }
                )
        return pd.DataFrame(rows)

    def to_pivot_dataframe(self) -> pd.DataFrame:
        """
        Возвращает DataFrame с точками разворота (все 5 методов).
        Колонки: pivot_type | level | value.
        """
        if self.pivot_points is None:
            return pd.DataFrame(columns=["pivot_type", "level", "value"])
        return self.pivot_points.to_dataframe()


