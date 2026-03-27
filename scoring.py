# scoring.py
"""
Все формулы и шкалы из промпта аналитика хедж-фонда.

Структура:
    calc_fair_value()      → FairValueData
    run_sanity_checks()    → SanityCheckFlags (модифицирует FairValueData)
    score_bhs()            → BHSScore
    score_fes()            → FESScore
    score_tes()            → TESScore
    determine_verdict()    → InvestmentVerdict
    run_all()              → StockAnalysis (заполняет все поля)

ПРАВИЛО: никакие данные не загружаются здесь.
Только sa.* → читать → считать по шкалам → записать обратно в sa.*.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from models import (
    BHSScore, FESScore, FairValueData, InvestmentVerdict,
    SanityCheckFlags, StockAnalysis, TESScore,
)


# ══════════════════════════════════════════════════════════════════════════════
# SECTOR MEDIAN MULTIPLES (для расчёта target multiples)
# ══════════════════════════════════════════════════════════════════════════════

# Медианные исторические мультипликаторы по секторам
# PE: trailing P/E, EV_EBITDA: EV/EBITDA
_SECTOR_MEDIANS: dict[str, dict[str, float]] = {
    "Technology":              {"pe": 28.0, "ev_ebitda": 20.0},
    "Communication Services":  {"pe": 20.0, "ev_ebitda": 13.0},
    "Healthcare":              {"pe": 22.0, "ev_ebitda": 16.0},
    "Consumer Cyclical":       {"pe": 18.0, "ev_ebitda": 11.0},
    "Consumer Defensive":      {"pe": 20.0, "ev_ebitda": 14.0},
    "Industrials":             {"pe": 20.0, "ev_ebitda": 13.0},
    "Energy":                  {"pe": 13.0, "ev_ebitda": 7.0},
    "Utilities":               {"pe": 17.0, "ev_ebitda": 11.0},
    "Basic Materials":         {"pe": 15.0, "ev_ebitda": 9.0},
    "Real Estate":             {"pe": 32.0, "ev_ebitda": 19.0},
    "Financial Services":      {"pe": 13.0, "ev_ebitda": 11.0},
    "default":                 {"pe": 18.0, "ev_ebitda": 12.0},
}

# Разумные границы мультипликаторов (защита от аномальных расчётов)
_PE_FLOOR, _PE_CAP         = 5.0, 80.0
_EV_EBITDA_FLOOR, _EV_CAP  = 3.0, 50.0


# ══════════════════════════════════════════════════════════════════════════════
# ТОЧКА ВХОДА
# ══════════════════════════════════════════════════════════════════════════════

def run_all(sa: StockAnalysis) -> StockAnalysis:
    """
    Запускает полный цикл оценки:
        Fair Value → Sanity Checks → BHS → FES → TES → Verdict

    Модифицирует sa на месте и возвращает его же.
    """
    sa.fair_value    = calc_fair_value(sa)
    sa.sanity_checks = run_sanity_checks(sa)   # может изменить sa.fair_value
    sa.bhs           = score_bhs(sa)
    sa.fes           = score_fes(sa)
    sa.tes           = score_tes(sa)
    sa.verdict       = determine_verdict(sa)
    return sa


# ══════════════════════════════════════════════════════════════════════════════
# 1. FAIR VALUE
# ══════════════════════════════════════════════════════════════════════════════

def calc_fair_value(sa: StockAnalysis) -> FairValueData:
    """
    Рассчитывает Fair Value двумя методами и итоговый взвешенный FV.

    Method 1 — P/E:
        target_pe  = growth-adjusted sector median
        FV1        = target_pe × EPS TTM

    Method 2 — EV/EBITDA:
        target_ev  = growth-adjusted sector median × EBITDA TTM
        FV2        = (target_ev − Net Debt) / shares

    SANITY_FV: те же формулы, но с текущими рыночными мультипликаторами.
    """
    fv = FairValueData()
    pc = sa.pre_calculated
    vm = sa.valuation_multiples
    fp = sa.financial_performance
    mcs = sa.market_cap_and_shares
    pv = sa.price_and_volume
    ci = sa.company_info

    price  = pv.current_price
    sector = ci.sector or "default"
    medians = _SECTOR_MEDIANS.get(sector, _SECTOR_MEDIANS["default"])

    # ── Веса по типу бизнеса ─────────────────────────────────────────────────
    hint = pc.asset_weight_hint or "balanced"
    if hint == "asset-light":
        fv.weight_pe, fv.weight_ev_ebitda = 0.60, 0.40
    elif hint == "capital-heavy":
        fv.weight_pe, fv.weight_ev_ebitda = 0.35, 0.65
    else:
        fv.weight_pe, fv.weight_ev_ebitda = 0.50, 0.50

    # ── Факторы роста (для корректировки мультипликаторов) ───────────────────
    rev_growth = fp.revenue_growth or 0.0        # decimal (0.167 = 16.7%)
    earn_growth = fp.earnings_growth or 0.0

    # growth_adj: +10% на мультипликатор за каждые 10% роста прибыли,
    # но не более 30% вверх и не более 20% вниз
    growth_adj = max(-0.20, min(0.30, earn_growth * 0.50))

    # ── METHOD 1: P/E ─────────────────────────────────────────────────────────
    eps_ttm = pc.eps_ttm
    fv.eps_used = eps_ttm

    if eps_ttm is not None and eps_ttm > 0:
        base_pe = medians["pe"]
        target_pe = base_pe * (1 + growth_adj)

        # Если есть forward PE — он задаёт верхнюю разумную границу
        if vm.forward_pe and 3 < vm.forward_pe < 120:
            # не превышаем forward_pe × 1.15 (рынок уже заложил рост)
            target_pe = min(target_pe, float(vm.forward_pe) * 1.15)
            fv.fv1_note = (
                f"sector_median({base_pe:.1f}) × (1+growth_adj {growth_adj:.2f})"
                f" capped by fwdPE×1.15 ({float(vm.forward_pe)*1.15:.1f})"
            )
        else:
            fv.fv1_note = (
                f"sector_median({base_pe:.1f}) × (1+growth_adj {growth_adj:.2f})"
            )

        target_pe = max(_PE_FLOOR, min(_PE_CAP, target_pe))
        fv.target_pe = round(target_pe, 2)
        fv.fv1 = round(target_pe * eps_ttm, 2)

        # Sanity FV M1: текущий trailing PE × EPS TTM ≈ current price
        if vm.trailing_pe and vm.trailing_pe > 0:
            fv.sanity_fv1 = round(float(vm.trailing_pe) * eps_ttm, 2)

    # ── METHOD 2: EV/EBITDA ───────────────────────────────────────────────────
    ebitda_ttm    = pc.ebitda_ttm
    net_debt      = pc.net_debt
    shares        = mcs.shares_outstanding
    fv.ebitda_used    = ebitda_ttm
    fv.net_debt_used  = net_debt
    fv.shares_used    = float(shares) if shares else None

    if (
        ebitda_ttm is not None and ebitda_ttm > 0
        and net_debt is not None
        and shares and shares > 0
    ):
        base_ev = medians["ev_ebitda"]
        target_ev = base_ev * (1 + growth_adj * 0.7)   # EV/EBITDA меньше реагирует на рост

        # Если текущий EV/EBITDA разумный — используем как cap
        curr_ev_ebitda = vm.enterprise_to_ebitda
        if curr_ev_ebitda and 1 < curr_ev_ebitda < 200:
            target_ev = min(target_ev, float(curr_ev_ebitda) * 1.10)
            fv.fv2_note = (
                f"sector_median({base_ev:.1f}) × adj, "
                f"capped by curr_ev×1.10 ({float(curr_ev_ebitda)*1.10:.1f})"
            )
        else:
            fv.fv2_note = f"sector_median({base_ev:.1f}) × adj, no cap"
            fv.is_fallback = True

        target_ev = max(_EV_EBITDA_FLOOR, min(_EV_CAP, target_ev))
        fv.target_ev_ebitda = round(target_ev, 2)

        fair_ev = target_ev * ebitda_ttm
        fv.fv2 = round((fair_ev - net_debt) / float(shares), 2)

        # Sanity FV M2: текущий EV/EBITDA × EBITDA − net_debt / shares
        if curr_ev_ebitda and curr_ev_ebitda > 0:
            curr_ev = float(curr_ev_ebitda) * ebitda_ttm
            fv.sanity_fv2 = round((curr_ev - net_debt) / float(shares), 2)

    # ── Подсчёт доступных методов ─────────────────────────────────────────────
    methods = sum([fv.fv1 is not None, fv.fv2 is not None])
    fv.methods_available = methods

    if methods == 0:
        return fv

    # ── Взвешенный FV Base ────────────────────────────────────────────────────
    if methods == 2:
        fv.fv_base = round(
            fv.fv1 * fv.weight_pe + fv.fv2 * fv.weight_ev_ebitda, 2
        )
    elif fv.fv1 is not None:
        fv.fv_base = fv.fv1
        fv.is_fallback = True
    else:
        fv.fv_base = fv.fv2
        fv.is_fallback = True

    fv.fv_conservative = round(fv.fv_base * 0.85, 2)
    fv.fv_optimistic   = round(fv.fv_base * 1.15, 2)

    # ── Discount ──────────────────────────────────────────────────────────────
    if price and fv.fv_base and fv.fv_base > 0:
        fv.discount_pct = round(
            (fv.fv_base - float(price)) / fv.fv_base * 100, 2
        )

    # ── Зоны ─────────────────────────────────────────────────────────────────
    fv.buy_zone_low  = fv.fv_conservative
    fv.buy_zone_high = fv.fv_base
    fv.exit_zone_low  = fv.fv_base
    fv.exit_zone_high = fv.fv_optimistic

    if price and fv.fv_conservative and fv.fv_base:
        fv.buy_zone_active = fv.fv_conservative <= float(price) <= fv.fv_base

    # ── SANITY FV взвешенный ─────────────────────────────────────────────────
    s1_ok = fv.sanity_fv1 is not None and fv.sanity_fv1 > 0
    s2_ok = fv.sanity_fv2 is not None and fv.sanity_fv2 > 0

    if s1_ok and s2_ok:
        fv.sanity_fv = round(
            fv.sanity_fv1 * fv.weight_pe
            + fv.sanity_fv2 * fv.weight_ev_ebitda, 2
        )
    elif s1_ok:
        fv.sanity_fv = fv.sanity_fv1
    elif s2_ok:
        fv.sanity_fv = fv.sanity_fv2

    # ── Divergence M1 vs M2 ───────────────────────────────────────────────────
    if fv.fv1 and fv.fv2 and fv.fv2 > 0:
        fv.divergence_ratio = round(fv.fv1 / fv.fv2, 3)
        r = fv.divergence_ratio
        if r > 1.5 or r < 0.67:
            fv.divergence_level = "HIGH"
        elif r > 1.25 or r < 0.80:
            fv.divergence_level = "MODERATE"
        else:
            fv.divergence_level = "LOW"

    return fv


# ══════════════════════════════════════════════════════════════════════════════
# 2. SANITY CHECKS (§3.1)
# ══════════════════════════════════════════════════════════════════════════════

def run_sanity_checks(sa: StockAnalysis) -> SanityCheckFlags:
    """
    Запускает 4 обязательные проверки из §3.1 промпта.
    Если флаг FV_ADJUSTED срабатывает — модифицирует sa.fair_value на месте.
    """
    sc = SanityCheckFlags()
    fv = sa.fair_value
    pc = sa.pre_calculated
    mcs = sa.market_cap_and_shares
    pv = sa.price_and_volume
    vm = sa.valuation_multiples

    price    = pv.current_price
    mcap     = mcs.market_cap
    discount = fv.discount_pct

    # ── FLAG 1: VALUATION_RESET ───────────────────────────────────────────────
    # Current P/E < Historical Median P/E × 0.7
    current_pe = vm.trailing_pe
    hist_pe    = sa.historical_median_pe      # заполняется в fetcher.py

    sc.current_pe           = float(current_pe) if current_pe else None
    sc.historical_median_pe = hist_pe

    if current_pe and hist_pe and hist_pe > 0:
        sc.valuation_reset_ratio = round(float(current_pe) / hist_pe, 3)
        if float(current_pe) < hist_pe * 0.70:
            sc.valuation_reset = True
            sc.valuation_reset_note = (
                f"Current P/E ({current_pe:.1f}) < "
                f"HistMedian P/E ({hist_pe:.1f}) × 0.7 "
                f"({hist_pe*0.7:.1f})"
            )
    elif current_pe and not hist_pe:
        sc.valuation_reset_note = "Historical median PE: н/д (недостаточно истории)"

    # ── FLAG 2: EXCESSIVE_DISCOUNT ────────────────────────────────────────────
    if mcap is not None:
        mcap_b = float(mcap) / 1e9
        if mcap_b > 500:
            sc.mcap_category = "mega-cap"
            threshold = 35.0
        elif mcap_b >= 50:
            sc.mcap_category = "large-cap"
            threshold = 45.0
        else:
            sc.mcap_category = "mid-cap"
            threshold = None

        sc.discount_threshold_used = threshold

        if threshold and discount is not None and discount > threshold:
            # «без явных проблем» = нет FV=N/A, нет TYPE D,
            # нет отрицательного FCF TTM, нет отрицательного EBITDA
            has_obvious_problems = (
                fv.methods_available == 0
                or pc.type_hint == "D"
                or (pc.fcf_ttm is not None and pc.fcf_ttm <= 0)
                or (pc.ebitda_ttm is not None and pc.ebitda_ttm <= 0)
            )
            if not has_obvious_problems:
                sc.excessive_discount = True

    # ── FLAG 3: MULTIPLE_DIVERGENCE ───────────────────────────────────────────
    # FV(target multiples) / FV(current multiples) > 1.25
    if fv.fv_base and fv.sanity_fv and fv.sanity_fv > 0:
        ratio = fv.fv_base / fv.sanity_fv
        sc.divergence_fv_ratio = round(ratio, 3)
        if ratio > 1.25:
            sc.multiple_divergence = True

    # ── FLAG 4: FV_ADJUSTED ───────────────────────────────────────────────────
    # Если FV_Base > SANITY_FV × 1.20 → применяем SANITY_FV как base
    if fv.fv_base and fv.sanity_fv and fv.sanity_fv > 0:
        if fv.fv_base > fv.sanity_fv * 1.20:
            sc.fv_adjusted     = True
            sc.fv_original     = fv.fv_base
            sc.fv_after_sanity = fv.sanity_fv

            # Применяем корректировку в объект fair_value
            fv.fv_adjusted                 = True
            fv.fv_original_before_adjust   = fv.fv_base
            fv.fv_base                     = fv.sanity_fv
            fv.fv_conservative             = round(fv.sanity_fv * 0.85, 2)
            fv.fv_optimistic               = round(fv.sanity_fv * 1.15, 2)

            # Пересчёт discount по новому base
            if price and fv.fv_base > 0:
                fv.discount_pct = round(
                    (fv.fv_base - float(price)) / fv.fv_base * 100, 2
                )
            # Пересчёт зон
            fv.buy_zone_low  = fv.fv_conservative
            fv.buy_zone_high = fv.fv_base
            fv.exit_zone_low  = fv.fv_base
            fv.exit_zone_high = fv.fv_optimistic
            if price and fv.fv_conservative and fv.fv_base:
                fv.buy_zone_active = fv.fv_conservative <= float(price) <= fv.fv_base

    return sc


# ══════════════════════════════════════════════════════════════════════════════
# 3. BHS SCORING (§4)
# ══════════════════════════════════════════════════════════════════════════════

def score_bhs(sa: StockAnalysis) -> BHSScore:
    bhs = BHSScore()
    pc  = sa.pre_calculated
    fp  = sa.financial_performance
    bs  = sa.balance_sheet
    t   = pc.type_hint or "A"

    # ── 1. ROE — 15б ──────────────────────────────────────────────────────────
    roe_raw = fp.return_on_equity
    if roe_raw is not None:
        roe_pct = float(roe_raw) * 100
        bhs.roe_value_pct = round(roe_pct, 2)

        if t == "D":
            bhs.roe_score = 0
        elif t == "B":
            bhs.roe_score = _scale(roe_pct, [(15,15),(12,12),(10,8),(7,4),(None,0)])
        else:
            bhs.roe_score = _scale(roe_pct, [(25,15),(20,12),(15,8),(10,4),(None,0)])

    # ── 2. GM Trend — 15б ─────────────────────────────────────────────────────
    # TYPE B: GM → Op Margin Trend (та же шкала)
    if t == "B":
        # Используем Δ Op Margin вместо Δ GM
        delta = _calc_op_margin_delta(sa)
        bhs.gm_trend_delta_pp = delta
    else:
        delta = pc.gm_delta_pp
        bhs.gm_trend_delta_pp = delta

    if delta is not None:
        bhs.gm_trend_score = _scale(
            delta, [(1.0, 15), (0.5, 10), (-0.5, 6), (None, 0)]
        )

    # ── 3. Operating Margin — 10б ─────────────────────────────────────────────
    op_margin_raw = fp.operating_margins
    if op_margin_raw is not None:
        om_pct = float(op_margin_raw) * 100
        bhs.op_margin_pct = round(om_pct, 2)
        if t == "B":
            bhs.op_margin_score = _scale(om_pct, [(35,10),(25,8),(15,6),(10,3),(None,0)])
        else:
            bhs.op_margin_score = _scale(om_pct, [(25,10),(20,8),(15,6),(10,3),(None,0)])

    # ── 4. Net Debt/EBITDA — 15б ──────────────────────────────────────────────
    if t == "B":
        # TYPE B: используем Debt/Equity вместо Net Debt/EBITDA, cap 12б
        de = bs.debt_to_equity
        if de is not None:
            de_f = float(de)
            bhs.net_debt_ebitda_value = round(de_f, 2)
            # Для банков D/E = 50-300% — норма; >1000% = проблема
            bhs.net_debt_ebitda_score = min(12, _scale(
                de_f, [(100, 12), (300, 8), (600, 4), (None, 0)]
            ))
    else:
        nd = pc.net_debt_to_ebitda
        if nd is not None:
            bhs.net_debt_ebitda_value = round(nd, 2)
            if nd < 0:
                bhs.net_debt_ebitda_score = 15   # нетто-кэш
            else:
                bhs.net_debt_ebitda_score = _scale(
                    nd,
                    [(0, 15), (1, 12), (2, 8), (3, 3), (None, 0)],
                    ascending=False   # меньше = лучше
                )

    # ── 5. FCF Strength — 15б ─────────────────────────────────────────────────
    bhs.fcf_score, bhs.fcf_waterfall_step = _score_fcf(pc)

    # ── 6. Liquidity — 5б ─────────────────────────────────────────────────────
    if t == "B":
        bhs.liquidity_score = 0     # TYPE B: ликвидность не считается
    else:
        ratio = pc.liquidity_ratio_to_use
        bhs.liquidity_value = ratio
        if ratio is not None:
            bhs.liquidity_score = _scale(
                ratio, [(2.0, 5), (1.5, 4), (1.0, 2), (None, 0)]
            )

    # ── 7. Revenue Growth — 8б ────────────────────────────────────────────────
    rev_g = pc.rev_growth_yoy_manual_pct
    bhs.rev_growth_pct = rev_g

    if rev_g is not None:
        if t == "D":
            # TYPE D: ×2, max 15б
            bhs.rev_growth_score = _scale(
                rev_g, [(40,15),(20,12),(10,6),(0,2),(None,0)]
            )
        else:
            bhs.rev_growth_score = _scale(
                rev_g, [(20,8),(10,6),(5,3),(0,1),(None,0)]
            )

    # ── 8. Rev+EPS Trend — 7б ─────────────────────────────────────────────────
    pos   = pc.rev_eps_positive_pairs
    total = pc.rev_eps_total_pairs
    bhs.rev_eps_pairs_str = f"{pos}/{total}" if total > 0 else "N/A"

    if total > 0:
        if total < 4:
            # N < 8Q: cap = 5
            bhs.rev_eps_capped = True
            raw_score = _score_rev_eps(pos, total)
            bhs.rev_eps_score = min(5, raw_score)
        else:
            bhs.rev_eps_score = _score_rev_eps(pos, total)

    # ── 9. OCF/NI — 10б ───────────────────────────────────────────────────────
    ocf_ni = pc.ocf_ni_ratio
    bhs.ocf_ni_value = ocf_ni

    if t == "D":
        bhs.ocf_ni_score = 0
    elif ocf_ni is not None:
        ni_ttm = pc.ni_ttm
        if ni_ttm is not None and ni_ttm <= 0:
            bhs.ocf_ni_score = 0
        else:
            bhs.ocf_ni_score = _scale(
                ocf_ni, [(1.2, 10), (1.0, 7), (0.7, 4), (None, 1)]
            )

    bhs.compute_total()
    return bhs


def _score_fcf(pc) -> Tuple[int, str]:
    """FCF Waterfall из §4 п.5."""
    fcf_ttm = pc.fcf_ttm
    if fcf_ttm is None:
        return 0, "step0_no_data"
    if fcf_ttm <= 0:
        return 0, "step1_ttm_le_0"
    if pc.fcf_all_positive_ttm and pc.fcf_yoy_pct is not None and pc.fcf_yoy_pct > 0:
        return 15, "step2_all_pos_yoy_pos"
    neg = pc.fcf_negative_quarters_ttm
    yoy = pc.fcf_yoy_pct
    if neg >= 2 or (yoy is not None and yoy < -30):
        return 4, "step3_weak"
    return 9, "step4_moderate"


def _score_rev_eps(pos: int, total: int) -> int:
    """Rev+EPS Trend шкала из §4 п.8."""
    # Нормализуем до шкалы из 4
    if total == 0:
        return 0
    ratio = pos / total
    if ratio >= 1.0:
        return 7
    if ratio >= 0.75:
        return 4
    if ratio >= 0.50:
        return 2
    return 0


def _calc_op_margin_delta(sa: StockAnalysis) -> Optional[float]:
    """
    Δ операционной маржи: Q0 vs Q-4 (для TYPE B вместо GM Trend).
    Использует квартальные данные из QuarterlyFinancials.
    """
    qf = sa.quarterly_financials
    if qf.n_income_quarters < 5:
        return None

    def _get_om(q_idx: int) -> Optional[float]:
        oi  = qf.get_value("income", ["Operating Income", "OperatingIncome"], q_idx)
        rev = qf.get_value("income", ["Total Revenue", "TotalRevenue"], q_idx)
        if oi is None or rev is None or rev == 0:
            return None
        return (oi / rev) * 100

    om0 = _get_om(0)
    om4 = _get_om(4)
    if om0 is not None and om4 is not None:
        return round(om0 - om4, 2)
    return None


# ══════════════════════════════════════════════════════════════════════════════
# 4. FES SCORING (§6)
# ══════════════════════════════════════════════════════════════════════════════

def score_fes(sa: StockAnalysis) -> FESScore:
    fes = FESScore()
    fv  = sa.fair_value
    pc  = sa.pre_calculated
    vm  = sa.valuation_multiples
    ac  = sa.analyst_consensus
    mcs = sa.market_cap_and_shares

    # ── B1. Discount — 60б ───────────────────────────────────────────────────
    discount = fv.discount_pct
    fes.discount_pct = discount

    if fv.methods_available == 0:
        fes.discount_score = 0
    elif discount is not None:
        fes.discount_score = _scale(
            discount,
            [(30,60),(20,52),(15,44),(10,34),(4,20),(-3,8),(-15,3),(None,0)]
        )

    # ── B2. Analyst Upside — 20б ─────────────────────────────────────────────
    upside   = ac.upside_to_mean_pct
    n_analyt = ac.number_of_analyst_opinions
    fes.analyst_upside_pct = upside
    fes.analyst_count      = n_analyt

    if n_analyt is None or n_analyt < 3:
        fes.analyst_score = 0
    elif upside is not None:
        fes.analyst_score = _scale(
            upside, [(30,20),(20,15),(10,8),(0,3),(None,0)]
        )

    # ── B3. PEG — 20б ────────────────────────────────────────────────────────
    peg = vm.trailing_peg_ratio
    fes.peg_value = peg

    mcap = mcs.market_cap
    is_mega = mcap is not None and float(mcap) / 1e9 > 100

    if peg is None or float(peg) < 0:
        fes.peg_score = 0
        fes.peg_scale_used = "N/A"
    elif is_mega:
        fes.peg_scale_used = "mega-cap"
        fes.peg_score = _scale(
            float(peg),
            [(1.0,20),(1.5,15),(2.0,10),(3.0,5),(None,0)],
            ascending=False
        )
    else:
        fes.peg_scale_used = "standard"
        fes.peg_score = _scale(
            float(peg),
            [(0.8,20),(1.2,15),(1.7,8),(2.5,3),(None,0)],
            ascending=False
        )

    fes.compute_total()
    return fes


# ══════════════════════════════════════════════════════════════════════════════
# 5. TES SCORING (§7)
# ══════════════════════════════════════════════════════════════════════════════

def score_tes(sa: StockAnalysis) -> TESScore:
    tes = TESScore()
    pc  = sa.pre_calculated
    osc = sa.technical_oscillators
    ma  = sa.technical_moving_averages

    if osc is None and ma is None:
        # нет технических данных → все 0
        tes.compute_total()
        return tes

    # ── C1. EMA Trend — 40б ──────────────────────────────────────────────────
    ema_count = pc.ema_above_count
    tes.ema_above_count = ema_count
    tes.ema_score = {3: 40, 2: 25, 1: 10, 0: 3}.get(ema_count, 3)

    if osc is not None:
        # ── C2a. RSI — 15б ───────────────────────────────────────────────────
        rsi = osc.rsi
        tes.rsi_value = rsi
        if rsi is not None:
            r = float(rsi)
            if r < 30:
                tes.rsi_score = 10
            elif r < 40:
                tes.rsi_score = 12
            elif r < 60:
                tes.rsi_score = 15
            elif r < 70:
                tes.rsi_score = 7
            else:
                tes.rsi_score = 2

        # ── C2b. MACD — 10б ──────────────────────────────────────────────────
        macd_diff = pc.macd_diff
        tes.macd_diff = macd_diff
        if macd_diff is not None:
            if macd_diff > 0:
                tes.macd_score = 10
            elif macd_diff < 0:
                tes.macd_score = 0
            else:
                tes.macd_score = 5  # точно 0 = нейтральный
        else:
            tes.macd_score = 5  # нет данных → нейтральный

        # ── C2c. Oscillators TV — 10б ────────────────────────────────────────
        buy  = osc.buy_count  or 0
        sell = osc.sell_count or 0
        tes.osc_buy_count  = buy
        tes.osc_sell_count = sell

        if sell >= 5:
            tes.osc_score = 0
        elif buy >= 8:
            tes.osc_score = 10
        elif buy >= 5:
            tes.osc_score = 7
        else:
            tes.osc_score = 4   # buy<5 и sell<5

    # ── C3a. Pivot — 15б (уже рассчитан в calculator.py) ────────────────────
    pivot_score = pc.pivot_score
    tes.pivot_score = pivot_score if pivot_score is not None else 0

    # ── C3b. BB — 10б (уже рассчитан в calculator.py) ───────────────────────
    bb_score = pc.bb_score
    tes.bb_score = bb_score if bb_score is not None else 0

    tes.compute_total()
    return tes


# ══════════════════════════════════════════════════════════════════════════════
# 6. VERDICT & SIZING (§8)
# ══════════════════════════════════════════════════════════════════════════════

def determine_verdict(sa: StockAnalysis) -> InvestmentVerdict:
    v   = InvestmentVerdict()
    bhs = sa.bhs
    fes = sa.fes
    tes = sa.tes
    fv  = sa.fair_value
    sc  = sa.sanity_checks
    pc  = sa.pre_calculated
    pv  = sa.price_and_volume

    B = bhs.total
    F = fes.total
    T = tes.total

    v.bhs_total = B   # для удобства в reporter
    v.fes_total = F
    v.tes_total = T

    # ── Базовый вердикт из матрицы ────────────────────────────────────────────
    base_verdict = _verdict_matrix(B, F)

    # ── Overrides ────────────────────────────────────────────────────────────
    overrides: List[str] = []

    if pc.type_hint == "D":
        base_verdict = _cap_verdict(base_verdict, "ЖДАТЬ")
        overrides.append("TYPE D → cap ЖДАТЬ")

    if fv.methods_available == 0:
        base_verdict = _cap_verdict(base_verdict, "ЖДАТЬ")
        overrides.append("FV=N/A → cap ЖДАТЬ")

    disc_adj = fv.discount_pct
    if sc.valuation_reset and disc_adj is not None and disc_adj < 15:
        base_verdict = _cap_verdict(base_verdict, "ЖДАТЬ")
        overrides.append("VALUATION_RESET + Discount<15% → cap ЖДАТЬ")

    v.verdict = base_verdict

    # ── AUTO FLAGS ───────────────────────────────────────────────────────────
    if B < 40 and disc_adj is not None and disc_adj < 20:
        v.is_auto_avoid = True
        v.verdict = "ИЗБЕГАТЬ"
        overrides.append("AUTO: BHS<40 И Discount<20%")

    if B >= 70 and disc_adj is not None and disc_adj > 20:
        v.is_priority = True

    # ── Confidence ───────────────────────────────────────────────────────────
    confidence_level = 3    # High = 3
    penalties: List[str] = []

    def _penalize(reason: str) -> None:
        nonlocal confidence_level
        confidence_level -= 1
        penalties.append(reason)

    if fv.methods_available == 1:
        _penalize("FV: 1 из 2 методов")
    if fv.methods_available == 0:
        _penalize("FV: оба метода недоступны")
    if _min_quarters(sa) < 5:
        _penalize(f"Мало кварталов (<5): {_min_quarters(sa)}")
    if sa.technical_oscillators is None:
        _penalize("Нет технических данных")
    neg_fcf_q = pc.fcf_negative_quarters_ttm
    if neg_fcf_q >= 2:
        _penalize(f"FCF: {neg_fcf_q} отриц. квартала")
    if pc.type_hint == "D":
        _penalize("TYPE D (pre-profit)")
    if fv.is_fallback:
        _penalize("FV Fallback multiple использован")
    if fv.divergence_level == "HIGH":
        _penalize("FV Divergence HIGH")
    if sc.valuation_reset:
        _penalize("VALUATION_RESET")
    if sc.excessive_discount:
        _penalize("EXCESSIVE_DISCOUNT")
    if sc.fv_adjusted:
        _penalize("FV_ADJUSTED (sanity check)")

    # Sanity checks penalties
    for reason in sc.confidence_penalties():
        if reason not in penalties:   # дедупликация
            _penalize(reason)

    confidence_level = max(1, confidence_level)
    v.confidence_level    = confidence_level
    v.confidence_penalties = penalties
    v.confidence = {3: "High", 2: "Medium", 1: "Low"}[confidence_level]

    # ── Sizing ────────────────────────────────────────────────────────────────
    low, high = _sizing_matrix(B, F)

    # Модификаторы
    beta = sa.market_metrics.beta
    if v.confidence == "Low":
        high = max(0.0, high - 1.0)
        low  = max(0.0, low  - 1.0)
    if T < 20:
        high = max(0.0, high - 1.0)
        low  = max(0.0, low  - 1.0)
    if beta is not None and float(beta) > 1.5:
        high = min(high, 5.0)
        low  = min(low,  5.0)
    if pc.type_hint == "D":
        high = min(high, 3.0)
        low  = min(low,  3.0)
    if sc.valuation_reset:
        high = min(high, 3.0)
        low  = min(low,  3.0)

    v.position_size_min = round(low, 1)
    v.position_size_max = round(high, 1)
    v.position_size_str = (
        f"{low:.0f}–{high:.0f}%"
        if low > 0 else "0%"
    )

    # ── Action text ──────────────────────────────────────────────────────────
    v.action = _action_text(v.verdict)

    # ── Invalidation conditions ───────────────────────────────────────────────
    price = pv.current_price
    v.invalidation_conditions = _build_invalidation(pc, fv, price)

    return v


# ══════════════════════════════════════════════════════════════════════════════
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ══════════════════════════════════════════════════════════════════════════════

def _scale(
    value: float,
    thresholds: List[Tuple[Optional[float], int]],
    ascending: bool = True,
) -> int:
    """
    Универсальная шкала баллов.

    thresholds: список (порог, балл), упорядоченных по убыванию порога.
    ascending=True:  value ≥ порог → балл (больше = лучше, напр. ROE).
    ascending=False: value ≤ порог → балл (меньше = лучше, напр. Net Debt).

    Последний элемент должен иметь порог=None (дефолтный балл).

    Пример (ascending=True):
        [(25,15),(20,12),(15,8),(10,4),(None,0)]
        value=22 → 12 (≥20 но <25)
    """
    for threshold, score in thresholds:
        if threshold is None:
            return score
        if ascending:
            if value >= threshold:
                return score
        else:
            if value <= threshold:
                return score
    return thresholds[-1][1]


def _cap_verdict(current: str, cap: str) -> str:
    """Ограничивает вердикт до cap (если current «лучше» cap — заменяем)."""
    order = ["ПОКУПАТЬ", "НАКАПЛИВАТЬ", "ЖДАТЬ", "ИЗБЕГАТЬ"]
    try:
        if order.index(current) < order.index(cap):
            return cap
    except ValueError:
        pass
    return current


def _verdict_matrix(bhs: int, fes: int) -> str:
    """Матрица вердикта §8."""
    if bhs >= 85:
        if fes >= 80:   return "ПОКУПАТЬ"
        if fes >= 60:   return "НАКАПЛИВАТЬ"
        if fes >= 40:   return "НАКАПЛИВАТЬ"
        return "ЖДАТЬ"
    elif bhs >= 70:
        if fes >= 80:   return "ПОКУПАТЬ"
        if fes >= 60:   return "НАКАПЛИВАТЬ"
        if fes >= 40:   return "ЖДАТЬ"
        return "ЖДАТЬ"
    elif bhs >= 55:
        if fes >= 80:   return "НАКАПЛИВАТЬ"
        if fes >= 60:   return "ЖДАТЬ"
        if fes >= 40:   return "ЖДАТЬ"
        return "ИЗБЕГАТЬ"
    elif bhs >= 40:
        if fes >= 80:   return "ЖДАТЬ"
        if fes >= 60:   return "ЖДАТЬ"
        if fes >= 40:   return "ИЗБЕГАТЬ"
        return "ИЗБЕГАТЬ"
    else:
        return "ИЗБЕГАТЬ"


def _sizing_matrix(bhs: int, fes: int) -> Tuple[float, float]:
    """Возвращает (min%, max%) из таблицы sizing §8."""
    if bhs >= 85:
        if fes >= 80: return 7.0, 10.0
        if fes >= 60: return 5.0, 7.0
        if fes >= 40: return 2.0, 3.0
        return 0.0, 0.0
    elif bhs >= 70:
        if fes >= 80: return 5.0, 7.0
        if fes >= 60: return 3.0, 5.0
        if fes >= 40: return 1.0, 2.0
        return 0.0, 0.0
    elif bhs >= 55:
        if fes >= 80: return 3.0, 5.0
        if fes >= 60: return 2.0, 3.0
        if fes >= 40: return 1.0, 1.0
        return 0.0, 0.0
    elif bhs >= 40:
        if fes >= 80: return 1.0, 2.0
        if fes >= 60: return 1.0, 1.0
        return 0.0, 0.0
    return 0.0, 0.0


def _action_text(verdict: str) -> str:
    return {
        "ПОКУПАТЬ":    "Исполнять в Strong Buy / Accumulation зонах.",
        "НАКАПЛИВАТЬ": "Strong Buy — малые порции; Accumulation — основная.",
        "ЖДАТЬ":       "Не входить. Мониторить ключевые уровни.",
        "ИЗБЕГАТЬ":    "Не рассматривать позицию.",
    }.get(verdict, "")


def _min_quarters(sa: StockAnalysis) -> int:
    qf = sa.quarterly_financials
    return min(
        qf.n_income_quarters,
        qf.n_cashflow_quarters,
        qf.n_balance_quarters,
    )


def _build_invalidation(pc, fv, price) -> List[str]:
    """Формирует список условий инвалидации из §8."""
    conditions = []

    if pc.fcf_negative_quarters_ttm >= 2:
        conditions.append("FCF: 2+ квартала отрицательных")

    nd = pc.net_debt_to_ebitda
    if nd is not None and nd > 3:
        conditions.append(f"Net Debt/EBITDA > 3x (текущее: {nd:.2f}x)")

    gm_d = pc.gm_delta_pp
    if gm_d is not None and gm_d < -3:
        conditions.append(f"GM сжатие > 3пп (Δ={gm_d:.2f}пп)")

    if fv.buy_zone_low and price:
        conditions.append(
            f"Слом уровня Buy Zone Low @ ${fv.buy_zone_low:.2f}"
        )

    return conditions