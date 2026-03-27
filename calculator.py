"""
Вычисляет PreCalculatedMetrics из квартальных отчётов.
Читает QuarterlyFinancials → пишет StockAnalysis.pre_calculated.
"""

from __future__ import annotations

from typing import List, Optional

from models import PreCalculatedMetrics, StockAnalysis


# ── Словарь возможных имён строк (yfinance меняет их между версиями) ──────────

_ROW: dict[str, List[str]] = {
    "rev":     ["Total Revenue", "TotalRevenue"],
    "gp":      ["Gross Profit", "GrossProfit"],
    "oi":      ["Operating Income", "OperatingIncome"],
    "ni":      ["Net Income", "NetIncome",
                "Net Income Common Stockholders",
                "NetIncomeCommonStockholders"],
    "eps":     ["Diluted EPS", "DilutedEPS"],
    "ocf":     ["Operating Cash Flow", "OperatingCashFlow"],
    "fcf":     ["Free Cash Flow", "FreeCashFlow"],
    "capex":   ["Capital Expenditure", "CapitalExpenditure"],
    "da":      ["Depreciation And Amortization",
                "DepreciationAndAmortization",
                "Depreciation Amortization Depletion",
                "DepreciationAmortizationDepletion"],
    "buyback": ["Repurchase Of Capital Stock", "RepurchaseOfCapitalStock",
                "Common Stock Repurchased", "RepurchaseOfCommonStock"],
    "equity":  ["Stockholders Equity", "StockholdersEquity",
                "Total Stockholders Equity", "TotalStockholdersEquity",
                "Common Stock Equity", "CommonStockEquity"],
}


# ── Публичный интерфейс ───────────────────────────────────────────────────────

# def calculate(sa: StockAnalysis) -> StockAnalysis:
#     """
#     Заполняет sa.pre_calculated на основе данных из:
#       - sa.quarterly_financials
#       - sa.balance_sheet
#       - sa.valuation_multiples
#       - sa.analyst_consensus
#       - sa.price_and_volume
#       - sa.technical_moving_averages (если есть)
#       - sa.technical_oscillators (если есть)
#
#     Модифицирует sa на месте и возвращает его же.
#     """
#     pc = sa.pre_calculated
#     qf = sa.quarterly_financials
#
#     _calc_ebitda_ttm(pc, qf)
#     _calc_eps_ttm(pc, qf)
#     _calc_net_debt(pc, sa)
#     _calc_fcf(pc, qf)
#     _calc_earnings_quality(pc, qf)
#     _calc_gross_margin_trend(pc, qf)
#     _calc_revenue_growth(pc, qf)
#     _calc_rev_eps_trend(pc, qf)
#     _calc_equity_and_buyback(pc, sa, qf)
#     _calc_liquidity(pc, sa)
#     _calc_analyst_upside(pc, sa)
#     _calc_ema_trend(pc, sa)
#     _calc_macd(pc, sa)
#     _calc_pivot_scores(pc, sa)
#     _calc_type_hints(pc, sa)
#
#     return sa


# ── Вспомогательные функции ───────────────────────────────────────────────────

def _get(qf, statement: str, row_key: str, col_idx: int) -> Optional[float]:
    """Обёртка над QuarterlyFinancials.get_value с использованием _ROW."""
    return qf.get_value(statement, _ROW[row_key], col_idx)


def _ttm(values: List[Optional[float]]) -> Optional[float]:
    """Суммирует 4 квартальных значения. None если хоть одно отсутствует."""
    if len(values) == 4 and all(v is not None for v in values):
        return sum(values)  # type: ignore[arg-type]
    return None


# ── Отдельные расчёты ─────────────────────────────────────────────────────────

def _calc_ebitda_ttm(pc: PreCalculatedMetrics, qf) -> None:
    """EBITDA TTM = OI TTM + |D&A| TTM"""
    oi_q = [_get(qf, "income",   "oi", q) for q in range(4)]
    da_q = [_get(qf, "cashflow", "da", q) for q in range(4)]

    pc.oi_ttm = _ttm(oi_q)

    if all(v is not None for v in da_q):
        pc.da_ttm = sum(abs(v) for v in da_q)  # type: ignore[arg-type]

    if pc.oi_ttm is not None and pc.da_ttm is not None:
        pc.ebitda_ttm = pc.oi_ttm + pc.da_ttm


def _calc_eps_ttm(pc: PreCalculatedMetrics, qf) -> None:
    """EPS TTM = сумма 4 квартальных Diluted EPS."""
    eps_q = [_get(qf, "income", "eps", q) for q in range(4)]
    pc.eps_ttm = _ttm(eps_q)


def _calc_net_debt(pc: PreCalculatedMetrics, sa: StockAnalysis) -> None:
    """Net Debt = Total Debt − Total Cash. Net Debt / EBITDA."""
    debt = sa.balance_sheet.total_debt
    cash = sa.balance_sheet.total_cash

    if debt is not None and cash is not None:
        pc.net_debt = float(debt) - float(cash)
        if (
            pc.ebitda_ttm is not None
            and pc.ebitda_ttm > 0
        ):
            pc.net_debt_to_ebitda = pc.net_debt / pc.ebitda_ttm


def _calc_fcf(pc: PreCalculatedMetrics, qf) -> None:
    """FCF TTM, Prior (Q4-Q7), YoY%, отрицательные кварталы."""
    n_cf = qf.n_cashflow_quarters
    fcf_all = [_get(qf, "cashflow", "fcf", q) for q in range(min(8, n_cf))]

    ttm_q = fcf_all[:4]
    pc.fcf_ttm = _ttm(ttm_q)

    if pc.fcf_ttm is not None:
        neg = [v for v in ttm_q if v is not None and v < 0]
        pc.fcf_negative_quarters_ttm = len(neg)
        pc.fcf_all_positive_ttm = len(neg) == 0

    prior_q = fcf_all[4:8]
    pc.fcf_prior = _ttm(prior_q)

    if (
        pc.fcf_ttm is not None
        and pc.fcf_prior is not None
        and pc.fcf_prior != 0
    ):
        pc.fcf_yoy_pct = (
            (pc.fcf_ttm - pc.fcf_prior) / abs(pc.fcf_prior) * 100
        )


def _calc_earnings_quality(pc: PreCalculatedMetrics, qf) -> None:
    """OCF/NI и OCF/OI — качество прибыли."""
    ocf_q = [_get(qf, "cashflow", "ocf", q) for q in range(4)]
    ni_q  = [_get(qf, "income",   "ni",  q) for q in range(4)]

    pc.ocf_ttm = _ttm(ocf_q)
    pc.ni_ttm  = _ttm(ni_q)

    if ni_q:
        pc.ni_negative_quarters = sum(
            1 for v in ni_q if v is not None and v < 0
        )

    # oi_ttm уже рассчитан в _calc_ebitda_ttm
    pc.oi_ttm_for_quality = pc.oi_ttm

    if pc.ocf_ttm is not None and pc.ni_ttm not in (None, 0):
        pc.ocf_ni_ratio = pc.ocf_ttm / pc.ni_ttm  # type: ignore[operator]

    if pc.ocf_ttm is not None and pc.oi_ttm not in (None, 0):
        pc.ocf_oi_ratio = pc.ocf_ttm / pc.oi_ttm  # type: ignore[operator]

    if pc.ocf_ni_ratio is not None and pc.ocf_oi_ratio is not None:
        pc.one_time_items_flag = abs(pc.ocf_ni_ratio - pc.ocf_oi_ratio) > 0.5


def _calc_gross_margin_trend(pc: PreCalculatedMetrics, qf) -> None:
    """GM% по каждому кварталу, дельта Q0 vs Q4."""
    n = qf.n_income_quarters
    gm: List[Optional[float]] = []

    for q in range(min(8, n)):
        gp  = _get(qf, "income", "gp",  q)
        rev = _get(qf, "income", "rev", q)
        if gp is not None and rev not in (None, 0):
            gm.append(gp / rev * 100)  # type: ignore[operator]
        else:
            gm.append(None)

    pc.gm_q0_pct = gm[0] if gm else None
    pc.gm_q4_pct = gm[4] if len(gm) > 4 else None

    if pc.gm_q0_pct is not None and pc.gm_q4_pct is not None:
        pc.gm_delta_pp = pc.gm_q0_pct - pc.gm_q4_pct


def _calc_revenue_growth(pc: PreCalculatedMetrics, qf) -> None:
    """Revenue YoY (Q0 vs Q-4) — ручной расчёт."""
    rev_q0 = _get(qf, "income", "rev", 0)
    rev_q4 = _get(qf, "income", "rev", 4) if qf.n_income_quarters >= 5 else None

    if rev_q0 is not None and rev_q4 not in (None, 0):
        pc.rev_growth_yoy_manual_pct = (
            (rev_q0 - rev_q4) / abs(rev_q4) * 100  # type: ignore[operator]
        )


def _calc_rev_eps_trend(pc: PreCalculatedMetrics, qf) -> None:
    """Подсчёт кварталов с положительным YoY и по Revenue, и по EPS."""
    n = qf.n_income_quarters
    positive = 0
    total = 0

    for q in range(min(4, n)):
        q_prior = q + 4
        if q_prior >= n:
            continue

        rev_c = _get(qf, "income", "rev", q)
        rev_p = _get(qf, "income", "rev", q_prior)
        eps_c = _get(qf, "income", "eps", q)
        eps_p = _get(qf, "income", "eps", q_prior)

        if None in (rev_c, rev_p, eps_c, eps_p):
            continue

        rev_yoy = (rev_c - rev_p) / abs(rev_p) * 100 if rev_p != 0 else None  # type: ignore
        eps_yoy = (eps_c - eps_p) / abs(eps_p) * 100 if eps_p != 0 else None  # type: ignore

        total += 1
        if rev_yoy is not None and eps_yoy is not None:
            if rev_yoy > 0 and eps_yoy > 0:
                positive += 1

    pc.rev_eps_positive_pairs = positive
    pc.rev_eps_total_pairs = total


def _calc_equity_and_buyback(
    pc: PreCalculatedMetrics,
    sa: StockAnalysis,
    qf,
) -> None:
    """Equity (последний квартал) и сумма байбэков за 4Q."""
    equity = _get(qf, "balance", "equity", 0)
    pc.equity_latest = equity
    pc.equity_is_negative = equity is not None and equity < 0

    bb_q = [_get(qf, "cashflow", "buyback", q) for q in range(4)]
    valid_bb = [v for v in bb_q if v is not None]

    if valid_bb:
        pc.buyback_sum_4q = sum(abs(v) for v in valid_bb)
        if pc.equity_latest is not None and pc.equity_latest < 0 and pc.buyback_sum_4q:
            pc.buyback_to_equity_ratio_pct = (
                pc.buyback_sum_4q / abs(pc.equity_latest) * 100
            )


def _calc_liquidity(pc: PreCalculatedMetrics, sa: StockAnalysis) -> None:
    """Определяет какой коэффициент ликвидности использовать."""
    cr = sa.balance_sheet.current_ratio
    qr = sa.balance_sheet.quick_ratio

    if cr is not None and qr is not None:
        diff = float(cr) - float(qr)
        pc.is_inventory_heavy = diff > 0.5
        pc.liquidity_ratio_to_use = float(qr) if pc.is_inventory_heavy else float(cr)
    elif cr is not None:
        pc.is_inventory_heavy = False
        pc.liquidity_ratio_to_use = float(cr)


def _calc_analyst_upside(pc: PreCalculatedMetrics, sa: StockAnalysis) -> None:
    """Апсайд до консенсус-таргета (уже есть в AnalystConsensus, копируем)."""
    pc.analyst_upside_pct = sa.analyst_consensus.upside_to_mean_pct


def _calc_ema_trend(pc: PreCalculatedMetrics, sa: StockAnalysis) -> None:
    """Сколько из EMA50/100/200 ниже текущей цены."""
    ma = sa.technical_moving_averages
    price = sa.price_and_volume.current_price
    if ma is None or price is None:
        return

    p = float(price)
    count = 0
    for attr, flag_attr in (
        ("ema50",  "price_above_ema50"),
        ("ema100", "price_above_ema100"),
        ("ema200", "price_above_ema200"),
    ):
        val = getattr(ma, attr)
        if val is not None:
            above = p > float(val)
            setattr(pc, flag_attr, above)
            if above:
                count += 1

    pc.ema_above_count = count


def _calc_macd(pc: PreCalculatedMetrics, sa: StockAnalysis) -> None:
    """MACD Line − Signal."""
    osc = sa.technical_oscillators
    if osc is None:
        return
    if osc.macd_line is not None and osc.macd_signal is not None:
        pc.macd_diff = float(osc.macd_line) - float(osc.macd_signal)


def _calc_pivot_scores(pc: PreCalculatedMetrics, sa: StockAnalysis) -> None:
    """TES C3: скоры по Classic Pivot и Bollinger Bands."""
    price = sa.price_and_volume.current_price
    if price is None:
        return

    p = float(price)
    pivots = sa.pivot_points
    ma = sa.technical_moving_averages

    # ── Classic Pivot Score ───────────────────────────────────────────────────
    if pivots is not None:
        cl = pivots.classic
        pp = cl.pp
        s1 = cl.s1
        r1 = cl.r1

        if pp is not None:
            pp_f   = float(pp)
            pp_low = pp_f * 0.997
            pp_hi  = pp_f * 1.003

            if s1 is not None and p <= float(s1):
                pc.pivot_score = 15
            elif s1 is not None and p > float(s1) and p < pp_low:
                pc.pivot_score = 10
            elif pp_low <= p <= pp_hi:
                pc.pivot_score = 6
            elif r1 is not None and pp_hi < p < float(r1):
                pc.pivot_score = 3
            elif r1 is not None and p >= float(r1):
                pc.pivot_score = 0

    # ── Bollinger Band Score ──────────────────────────────────────────────────
    if ma is not None and ma.bb_lower is not None and ma.bb_upper is not None:
        bb_l = float(ma.bb_lower)
        bb_u = float(ma.bb_upper)
        bb_m = float(ma.bb_middle) if ma.bb_middle else (bb_l + bb_u) / 2
        bb_m_low = bb_m * 0.98
        bb_m_hi  = bb_m * 1.02

        if p <= bb_l:
            pc.bb_score = 10
        elif bb_l < p < bb_m_low:
            pc.bb_score = 7
        elif bb_m_low <= p <= bb_m_hi:
            pc.bb_score = 4
        elif bb_m_hi < p < bb_u:
            pc.bb_score = 2
        elif p >= bb_u:
            pc.bb_score = 0


def _calc_type_hints(pc: PreCalculatedMetrics, sa: StockAnalysis) -> None:
    """Эвристика типа акции и веса методов оценки."""
    sector   = sa.company_info.sector
    industry = sa.company_info.industry

    # Тип D — убыточная компания
    if (
        pc.eps_ttm is not None
        and pc.eps_ttm < 0
        and pc.ni_negative_quarters >= 3
    ):
        pc.type_hint = "D"

    # Тип B — финансовый сектор
    financial_kw = {"financial", "banking", "insurance", "bank", "broker"}
    combined = (sector + " " + industry).lower()
    if any(kw in combined for kw in financial_kw):
        pc.type_hint = "B"

    # Тип C — REIT / недвижимость
    reit_kw = {"real estate", "reit"}
    if any(kw in combined for kw in reit_kw):
        pc.type_hint = "C"

    # Вес метода оценки (asset-light vs capital-heavy)
    asset_light    = {"Technology", "Communication Services", "Healthcare"}
    capital_heavy  = {"Industrials", "Energy", "Utilities",
                      "Basic Materials", "Materials"}

    if sector in asset_light:
        pc.asset_weight_hint = "asset-light"     # P/E 60%, EV/EBITDA 40%
    elif sector in capital_heavy:
        pc.asset_weight_hint = "capital-heavy"   # P/E 35%, EV/EBITDA 65%
    else:
        pc.asset_weight_hint = "balanced"        # P/E 50%, EV/EBITDA 50%


# calculator.py — полная функция calculate()

def calculate(sa: StockAnalysis) -> StockAnalysis:
    """
    Шаг 1: базовые TTM расчёты из квартальных данных.
    Шаг 2: scoring (Fair Value, BHS, FES, TES, Verdict).

    Модифицирует sa на месте и возвращает его же.
    """
    # ── Инициализация локальных ссылок ────────────────────────────────────────
    pc = sa.pre_calculated       # PreCalculatedMetrics
    qf = sa.quarterly_financials # QuarterlyFinancials

    # ── Шаг 1: базовые расчёты ───────────────────────────────────────────────
    _calc_ebitda_ttm(pc, qf)
    _calc_eps_ttm(pc, qf)
    _calc_net_debt(pc, sa)
    _calc_fcf(pc, qf)
    _calc_earnings_quality(pc, qf)
    _calc_gross_margin_trend(pc, qf)
    _calc_revenue_growth(pc, qf)
    _calc_rev_eps_trend(pc, qf)
    _calc_equity_and_buyback(pc, sa, qf)
    _calc_liquidity(pc, sa)
    _calc_analyst_upside(pc, sa)
    _calc_ema_trend(pc, sa)
    _calc_macd(pc, sa)
    _calc_pivot_scores(pc, sa)
    _calc_type_hints(pc, sa)

    # ── Шаг 2: полный цикл оценки ─────────────────────────────────────────────
    from scoring import run_all
    run_all(sa)

    return sa