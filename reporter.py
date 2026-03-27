"""
Генерирует текстовый отчёт из StockAnalysis.
Полностью отделён от логики загрузки и расчётов.
"""

from __future__ import annotations

from typing import List, Optional

import pandas as pd

from models import StockAnalysis


# ── Публичный интерфейс ───────────────────────────────────────────────────────

def build_report(sa: StockAnalysis) -> str:
    """
    Генерирует полный текстовый отчёт.

    Args:
        sa: полностью заполненный StockAnalysis

    Returns:
        str — готовый текст для вывода / копирования в LLM
    """
    lines: List[str] = []
    _section_header(lines, sa)
    _section_market_data(lines, sa)
    _section_quarterly(lines, sa)
    _section_pre_calculated(lines, sa)
    _section_technical(lines, sa)
    _section_llm_prompt(lines, sa)
    return "\n".join(lines)


# ── Хелперы форматирования ────────────────────────────────────────────────────

def _big(val: Optional[float]) -> str:
    """Форматирует число в млрд/млн/тыс $."""
    if val is None:
        return "н/д"
    sign = "-" if val < 0 else ""
    v = abs(val)
    if v >= 1e9:
        return f"{sign}{v/1e9:.3f} млрд $"
    if v >= 1e6:
        return f"{sign}{v/1e6:.3f} млн $"
    if v >= 1e3:
        return f"{sign}{v/1e3:.3f} тыс $"
    return f"{sign}{v:.2f} $"


def _pct(val: Optional[float], decimals: int = 2) -> str:
    if val is None:
        return "н/д"
    return f"{val:.{decimals}f}%"


def _f(val: Optional[float], decimals: int = 4) -> str:
    if val is None:
        return "н/д"
    return f"{val:.{decimals}f}"


def _sep(title: str, lines: List[str], width: int = 70) -> None:
    lines.append(f"\n{'='*width}")
    lines.append(f"## {title}")
    lines.append("=" * width)


def _subsep(title: str, lines: List[str], width: int = 70) -> None:
    lines.append(f"\n{'─'*width}")
    lines.append(f"### {title}")
    lines.append("─" * width)


def _df_table(
    df: Optional[pd.DataFrame],
    lines: List[str],
    label: str,
    max_cols: int = 5,
) -> None:
    """Выводит квартальный DataFrame в виде выровненной таблицы."""
    _subsep(label, lines)
    if df is None or df.empty:
        lines.append("  нет данных")
        return

    cols = df.columns[:max_cols]
    col_labels = [str(c)[:10] for c in cols]
    header = (
        "Показатель".ljust(48)
        + " | "
        + " | ".join(c.rjust(16) for c in col_labels)
    )
    lines.append(header)
    lines.append("─" * len(header))

    for row in df.index:
        vals = []
        for c in cols:
            try:
                v = df.loc[row, c]
                cell = "н/д" if pd.isna(v) else _big(float(v))
            except Exception:
                cell = "н/д"
            vals.append(cell.rjust(16))
        lines.append(
            str(row)[:47].ljust(48) + " | " + " | ".join(vals)
        )


# ── Секции отчёта ─────────────────────────────────────────────────────────────

def _section_header(lines: List[str], sa: StockAnalysis) -> None:
    ci = sa.company_info
    lines.append(
        f"### ПОЛНЫЙ АНАЛИЗ: {ci.long_name} ({ci.ticker})"
    )
    lines.append(
        f"Сектор: {ci.sector} | Отрасль: {ci.industry}"
    )
    lines.append(
        f"Страна: {ci.country} | Биржа: {ci.exchange} | "
        f"Валюта: {ci.currency} | Сотрудников: {ci.full_time_employees or 'н/д'}"
    )
    lines.append(f"Сайт: {ci.website}")
    lines.append(f"\nОписание: {ci.description[:600]}...")


def _section_market_data(lines: List[str], sa: StockAnalysis) -> None:
    _sep("ТЕКУЩИЕ РЫНОЧНЫЕ ДАННЫЕ", lines)
    pv  = sa.price_and_volume
    mcs = sa.market_cap_and_shares
    vm  = sa.valuation_multiples
    fp  = sa.financial_performance
    bs  = sa.balance_sheet
    cf  = sa.cash_flow
    div = sa.dividends
    ac  = sa.analyst_consensus
    mm  = sa.market_metrics

    lines += [
        f"\n  [ЦЕНА]",
        f"   Текущая цена:     {_f(pv.current_price, 2)} $",
        f"   52W Low / High:   {_f(pv.fifty_two_week_low, 2)} $ / {_f(pv.fifty_two_week_high, 2)} $",
        f"   MA50 / MA200:     {_f(pv.fifty_day_average, 2)} $ / {_f(pv.two_hundred_day_average, 2)} $",
        f"\n  [КАПИТАЛИЗАЦИЯ]",
        f"   Market Cap:       {_big(mcs.market_cap)}",
        f"   Enterprise Value: {_big(mcs.enterprise_value)}",
        f"   Shares Out:       {mcs.shares_outstanding:,}" if mcs.shares_outstanding else "   Shares Out: н/д",
        f"\n  [МУЛЬТИПЛИКАТОРЫ]",
        f"   Trailing P/E:     {_f(vm.trailing_pe)}",
        f"   Forward P/E:      {_f(vm.forward_pe)}",
        f"   EV/EBITDA:        {_f(vm.enterprise_to_ebitda)}",
        f"   P/B:              {_f(vm.price_to_book)}",
        f"   PEG (trailing):   {_f(vm.trailing_peg_ratio)}",
        f"   Trailing EPS:     {_f(vm.trailing_eps)}",
        f"   Forward EPS:      {_f(vm.forward_eps)}",
        f"\n  [МАРЖИ И РОСТ]",
        f"   Gross Margin:     {_pct(fp.gross_margins * 100 if fp.gross_margins else None)}",
        f"   Operating Margin: {_pct(fp.operating_margins * 100 if fp.operating_margins else None)}",
        f"   Profit Margin:    {_pct(fp.profit_margins * 100 if fp.profit_margins else None)}",
        f"   Revenue Growth:   {_pct(fp.revenue_growth * 100 if fp.revenue_growth else None)}",
        f"   ROE:              {_pct(fp.return_on_equity * 100 if fp.return_on_equity else None)}",
        f"\n  [БАЛАНС]",
        f"   Total Cash:       {_big(bs.total_cash)}",
        f"   Total Debt:       {_big(bs.total_debt)}",
        f"   Current Ratio:    {_f(bs.current_ratio)}",
        f"   Quick Ratio:      {_f(bs.quick_ratio)}",
        f"\n  [ДЕНЕЖНЫЕ ПОТОКИ]",
        f"   FCF (info):       {_big(cf.free_cashflow)}",
        f"   OCF (info):       {_big(cf.operating_cashflow)}",
        f"\n  [ДИВИДЕНДЫ]",
        f"   Dividend Rate:    {_f(div.dividend_rate)} $",
        f"   Dividend Yield:   {_pct(div.trailing_annual_dividend_yield * 100 if div.trailing_annual_dividend_yield else None)}",
        f"   Payout Ratio:     {_f(div.payout_ratio)}",
        f"\n  [АНАЛИТИКИ]",
        f"   Рекомендация:     {ac.recommendation_key}",
        f"   Target Mean:      {_f(ac.target_mean_price, 2)} $",
        f"   Апсайд:           {_pct(ac.upside_to_mean_pct)}",
        f"   Кол-во аналит.:   {ac.number_of_analyst_opinions}",
        f"\n  [ПРОЧЕЕ]",
        f"   Beta:             {_f(mm.beta)}",
        f"   52W Change:       {_pct(mm.week52_change * 100 if mm.week52_change else None)}",
    ]


def _section_quarterly(lines: List[str], sa: StockAnalysis) -> None:
    _sep("КВАРТАЛЬНЫЕ ФИНАНСОВЫЕ ОТЧЁТЫ", lines)
    lines.append("Значения в млрд/млн/тыс $\n")
    qf = sa.quarterly_financials
    lines.append(str(qf.summary()))
    _df_table(qf.income_stmt,  lines, "ОТЧЁТ О ПРИБЫЛЯХ И УБЫТКАХ")
    _df_table(qf.balance_sheet, lines, "БУХГАЛТЕРСКИЙ БАЛАНС")
    _df_table(qf.cash_flow,    lines, "ДВИЖЕНИЕ ДЕНЕЖНЫХ СРЕДСТВ")


def _section_pre_calculated(lines: List[str], sa: StockAnalysis) -> None:
    _sep("PRE-CALCULATED VALUES", lines)
    pc = sa.pre_calculated
    qf = sa.quarterly_financials

    lines += [
        f"\n  Кварталы: Income={qf.n_income_quarters}, "
        f"Balance={qf.n_balance_quarters}, "
        f"CashFlow={qf.n_cashflow_quarters}",
        f"  Даты: {qf.quarter_dates[:5]}",
    ]

    _subsep("EBITDA TTM", lines)
    lines += [
        f"  OI TTM  = {_big(pc.oi_ttm)}",
        f"  D&A TTM = {_big(pc.da_ttm)}",
        f"  EBITDA TTM = {_big(pc.ebitda_ttm)}",
    ]

    _subsep("EPS TTM", lines)
    lines.append(f"  EPS TTM = {_f(pc.eps_ttm)}")

    _subsep("NET DEBT", lines)
    lines += [
        f"  Net Debt = {_big(pc.net_debt)}",
        f"  Net Debt / EBITDA = {_f(pc.net_debt_to_ebitda, 2)}x",
    ]

    _subsep("FCF ANALYSIS", lines)
    lines += [
        f"  FCF TTM  = {_big(pc.fcf_ttm)}",
        f"  FCF Prior = {_big(pc.fcf_prior)}",
        f"  FCF YoY  = {_pct(pc.fcf_yoy_pct)}",
        f"  Отриц. кварталов (TTM): {pc.fcf_negative_quarters_ttm}/4",
        f"  Все 4Q > 0: {'ДА' if pc.fcf_all_positive_ttm else 'НЕТ'}",
    ]

    _subsep("EARNINGS QUALITY", lines)
    lines += [
        f"  OCF TTM = {_big(pc.ocf_ttm)}",
        f"  NI TTM  = {_big(pc.ni_ttm)}",
        f"  OCF/NI  = {_f(pc.ocf_ni_ratio, 2)}",
        f"  OCF/OI  = {_f(pc.ocf_oi_ratio, 2)}",
        f"  One-time items: {'⚠ ДА' if pc.one_time_items_flag else '✅ НЕТ'}",
    ]

    _subsep("GROSS MARGIN TREND", lines)
    lines += [
        f"  GM Q0 = {_pct(pc.gm_q0_pct)}",
        f"  GM Q4 = {_pct(pc.gm_q4_pct)}",
        f"  Δ GM  = {_f(pc.gm_delta_pp, 2)} пп",
    ]

    _subsep("EQUITY & BUYBACK", lines)
    lines += [
        f"  Equity = {_big(pc.equity_latest)} "
        f"({'⚠ NEGATIVE' if pc.equity_is_negative else 'POSITIVE'})",
        f"  Buyback 4Q = {_big(pc.buyback_sum_4q)}",
    ]

    _subsep("ЛИКВИДНОСТЬ", lines)
    lines += [
        f"  Inventory-heavy: {pc.is_inventory_heavy}",
        f"  Ratio to use: {_f(pc.liquidity_ratio_to_use, 2)}",
    ]

    _subsep("TYPE HINTS", lines)
    lines += [
        f"  Type hint:   {pc.type_hint or 'A (standard)'}",
        f"  Asset weight: {pc.asset_weight_hint}",
    ]


def _section_technical(lines: List[str], sa: StockAnalysis) -> None:
    _sep("ТЕХНИЧЕСКИЙ АНАЛИЗ (TradingView)", lines)

    osc = sa.technical_oscillators
    ma  = sa.technical_moving_averages
    pp  = sa.pivot_points
    pc  = sa.pre_calculated
    pv  = sa.price_and_volume

    if osc is None:
        lines.append("  Технические данные недоступны.")
        return

    lines += [
        f"\n  Осцилляторы: {osc.recommendation} "
        f"(Buy={osc.buy_count}, Neutral={osc.neutral_count}, Sell={osc.sell_count})",
        f"  MA:          {ma.recommendation if ma else 'н/д'} "
        f"(Buy={ma.buy_count if ma else '?'})",
        f"\n  RSI(14)     = {_f(osc.rsi, 2)}",
        f"  MACD Line   = {_f(osc.macd_line, 4)}",
        f"  MACD Signal = {_f(osc.macd_signal, 4)}",
        f"  MACD Diff   = {_f(pc.macd_diff, 4)}",
    ]

    if ma is not None:
        _subsep("EMA TREND", lines)
        p = pv.current_price
        lines += [
            f"  Price {_f(p, 2)} vs EMA50  {_f(ma.ema50, 2)}  → "
            f"{'ABOVE ✅' if pc.price_above_ema50 else 'BELOW ❌'}",
            f"  Price {_f(p, 2)} vs EMA100 {_f(ma.ema100, 2)}  → "
            f"{'ABOVE ✅' if pc.price_above_ema100 else 'BELOW ❌'}",
            f"  Price {_f(p, 2)} vs EMA200 {_f(ma.ema200, 2)}  → "
            f"{'ABOVE ✅' if pc.price_above_ema200 else 'BELOW ❌'}",
            f"  EMAs above: {pc.ema_above_count}/3",
        ]

    if pp is not None:
        _subsep("PIVOT POINTS (Classic)", lines)
        cl = pp.classic
        lines += [
            f"  S2={_f(cl.s2, 2)}  S1={_f(cl.s1, 2)}  "
            f"PP={_f(cl.pp, 2)}  R1={_f(cl.r1, 2)}  R2={_f(cl.r2, 2)}",
            f"  Pivot Score = {pc.pivot_score}",
            f"  BB Score    = {pc.bb_score}",
        ]


def _section_llm_prompt(lines: List[str], sa: StockAnalysis) -> None:
    _sep("ЗАДАЧА ДЛЯ LLM", lines)
    ci = sa.company_info
    lines.append(
        f"Проведи комплексный инвестиционный анализ акции "
        f"{ci.ticker} ({ci.long_name}).\n"
        f"Все ключевые мультипликаторы и значения уже рассчитаны "
        f"в секции PRE-CALCULATED VALUES.\n"
        f"Используй готовые расчёты, не пересчитывай.\n"
    )

# reporter.py — добавить секцию дашборда §9

def build_report(sa: StockAnalysis) -> str:
    lines: List[str] = []
    _section_header(lines, sa)
    _section_market_data(lines, sa)
    _section_quarterly(lines, sa)
    _section_pre_calculated(lines, sa)
    _section_fair_value(lines, sa)        # НОВОЕ
    _section_technical(lines, sa)
    _section_dashboard(lines, sa)         # НОВОЕ — главный вывод для LLM
    _section_llm_prompt(lines, sa)
    return "\n".join(lines)


def _section_fair_value(lines: List[str], sa: StockAnalysis) -> None:
    _sep("FAIR VALUE SUMMARY (Tier 0)", lines)
    fv = sa.fair_value
    sc = sa.sanity_checks
    pc = sa.pre_calculated
    pv = sa.price_and_volume

    price = pv.current_price

    lines += [
        f"\n  Методов доступно: {fv.methods_available}/2"
        + (" [FALLBACK]" if fv.is_fallback else ""),
        f"\n  [Method 1 — P/E]",
        f"   Target P/E:    {_f(fv.target_pe)}  ({fv.fv1_note})",
        f"   EPS TTM:       {_f(fv.eps_used)}",
        f"   FV1:           {_f(fv.fv1, 2)} $",
        f"\n  [Method 2 — EV/EBITDA]",
        f"   Target EV/EBITDA: {_f(fv.target_ev_ebitda)}  ({fv.fv2_note})",
        f"   EBITDA TTM:    {_big(fv.ebitda_used)}",
        f"   Net Debt:      {_big(fv.net_debt_used)}",
        f"   FV2:           {_f(fv.fv2, 2)} $",
        f"\n  [Weights: P/E={fv.weight_pe:.0%}, EV/EBITDA={fv.weight_ev_ebitda:.0%}]",
    ]

    if fv.fv_adjusted:
        lines.append(
            f"\n  ⚠ FV ADJUSTED: {_f(fv.fv_original_before_adjust, 2)}$"
            f" → SANITY FV {_f(fv.fv_base, 2)}$"
        )
    lines += [
        f"\n  FV Base:         ${_f(fv.fv_base, 2)}"
        + (" [ADJUSTED]" if fv.fv_adjusted else ""),
        f"  FV Conservative: ${_f(fv.fv_conservative, 2)}",
        f"  FV Optimistic:   ${_f(fv.fv_optimistic, 2)}",
        f"  Discount:        {_pct(fv.discount_pct)}",
        f"\n  SANITY FV (текущие мульт.): ${_f(fv.sanity_fv, 2)}",
        f"   └─ M1 (trailing PE): ${_f(fv.sanity_fv1, 2)}",
        f"   └─ M2 (curr EV/EBITDA): ${_f(fv.sanity_fv2, 2)}",
        f"\n  Divergence M1/M2: {_f(fv.divergence_ratio, 3)}x → {fv.divergence_level}",
        f"\n  Buy Zone:   ${_f(fv.buy_zone_low, 2)} – ${_f(fv.buy_zone_high, 2)}"
        + (" [АКТИВНА ✅]" if fv.buy_zone_active else " [информационно]"),
        f"  Exit Zone:  ${_f(fv.exit_zone_low, 2)} – ${_f(fv.exit_zone_high, 2)}",
    ]

    # Sanity check флаги
    _sep("SANITY CHECK RESULTS", lines, width=50)
    lines += [
        f"  VALUATION_RESET:    {'⚠ YES' if sc.valuation_reset else 'NO'}"
        + (f" | {sc.valuation_reset_note}" if sc.valuation_reset else ""),
        f"  EXCESSIVE_DISCOUNT: {'⚠ YES' if sc.excessive_discount else 'NO'}"
        + (f" ({sc.mcap_category}, threshold={sc.discount_threshold_used}%)"
           if sc.excessive_discount else ""),
        f"  MULTIPLE_DIVERGENCE:{'⚠ YES' if sc.multiple_divergence else 'NO'}"
        + (f" (ratio={sc.divergence_fv_ratio:.3f})" if sc.divergence_fv_ratio else ""),
        f"  FV_ADJUSTED:        {'⚠ YES' if sc.fv_adjusted else 'NO'}",
    ]


def _section_dashboard(lines: List[str], sa: StockAnalysis) -> None:
    """Главный дашборд в формате §9 промпта."""
    _sep("DASHBOARD — ИТОГОВЫЙ АНАЛИЗ", lines)

    ci  = sa.company_info
    pv  = sa.price_and_volume
    mcs = sa.market_cap_and_shares
    mm  = sa.market_metrics
    bhs = sa.bhs
    fes = sa.fes
    tes = sa.tes
    v   = sa.verdict
    fv  = sa.fair_value
    sc  = sa.sanity_checks
    pc  = sa.pre_calculated

    price = pv.current_price
    mcap_b = float(mcs.market_cap) / 1e9 if mcs.market_cap else 0

    # ── Header ────────────────────────────────────────────────────────────────
    flags = []
    if v.is_priority:            flags.append("⚡ ПРИОРИТЕТНЫЙ")
    if sc.valuation_reset:       flags.append("⚠ VALUATION_RESET")
    if sc.fv_adjusted:           flags.append("⚠ FV_ADJUSTED")
    if fv.divergence_level == "HIGH": flags.append("⚠ DIVERGENCE HIGH")
    if fv.is_fallback:           flags.append("Fallback")

    lines += [
        f"\n─── DASHBOARD ───",
        f"{ci.ticker} — {ci.sector} — TYPE {pc.type_hint or 'A'}",
        f"Price: ${_f(price, 2)} | MCap: ${mcap_b:.1f}B | Beta: {_f(mm.beta)}",
        f"",
        f"BHS: {bhs.total}/100 [{bhs.rating}]  "
        f"FES: {fes.total}/100 [{fes.rating}]  "
        f"TES: {tes.total}/100 [{tes.rating}]",
        f"Verdict: {v.verdict}   Confidence: {v.confidence}",
    ]
    if flags:
        lines.append("Флаги: " + " | ".join(flags))

    # ── Fair Value ────────────────────────────────────────────────────────────
    lines += [
        f"",
        f"FAIR VALUE (после sanity check):",
        f"Base: ${_f(fv.fv_base, 2)}  "
        f"Conservative: ${_f(fv.fv_conservative, 2)}  "
        f"Optimistic: ${_f(fv.fv_optimistic, 2)}",
        f"Discount: {_pct(fv.discount_pct)}",
        f"M1 (P/E, W={fv.weight_pe:.0%}): ${_f(fv.fv1, 2)}  |  "
        f"M2 (EV/EBITDA, W={fv.weight_ev_ebitda:.0%}): ${_f(fv.fv2, 2)}",
        f"SANITY_FV (текущие мульт.): ${_f(fv.sanity_fv, 2)}",
    ]
    if fv.fv_adjusted:
        lines.append(f"⚠ FV ADJUSTED: {_f(fv.fv_original_before_adjust, 2)}$ → {_f(fv.fv_base, 2)}$")

    lines += [
        f"",
        f"Buy Zone:  ${_f(fv.buy_zone_low, 2)} – ${_f(fv.buy_zone_high, 2)}"
        + (" [АКТИВНА]" if fv.buy_zone_active else " [ИНФОРМАЦИОННО]"),
        f"Exit Zone: ${_f(fv.exit_zone_low, 2)} – ${_f(fv.exit_zone_high, 2)}",
    ]
    if v.invalidation_conditions:
        lines.append(f"Invalidation: " + " / ".join(v.invalidation_conditions))

    # ── BHS Breakdown ─────────────────────────────────────────────────────────
    lines += [
        f"",
        f"BHS BREAKDOWN:",
        f"{'Компонент':<20} | {'Значение':>15} | {'Score':>8}",
        f"{'─'*50}",
        f"{'ROE':<20} | {_pct(bhs.roe_value_pct):>15} | {bhs.roe_score:>5}/15",
        f"{'GM Trend':<20} | {(_f(bhs.gm_trend_delta_pp,2)+' пп') if bhs.gm_trend_delta_pp is not None else 'н/д':>15} | {bhs.gm_trend_score:>5}/15",
        f"{'Op Margin':<20} | {_pct(bhs.op_margin_pct):>15} | {bhs.op_margin_score:>5}/10",
        f"{'Net Debt/EBITDA':<20} | {(_f(bhs.net_debt_ebitda_value,2)+'x') if bhs.net_debt_ebitda_value is not None else 'н/д':>15} | {bhs.net_debt_ebitda_score:>5}/15",
        f"{'FCF Strength':<20} | {bhs.fcf_waterfall_step:>15} | {bhs.fcf_score:>5}/15",
        f"{'Liquidity':<20} | {_f(bhs.liquidity_value):>15} | {bhs.liquidity_score:>5}/5",
        f"{'Rev Growth':<20} | {_pct(bhs.rev_growth_pct):>15} | {bhs.rev_growth_score:>5}/8",
        f"{'Rev+EPS Trend':<20} | {bhs.rev_eps_pairs_str:>15} | {bhs.rev_eps_score:>5}/7",
        f"{'OCF/NI':<20} | {_f(bhs.ocf_ni_value):>15} | {bhs.ocf_ni_score:>5}/10",
        f"{'─'*50}",
        f"{'TOTAL':<20} | {'':>15} | {bhs.total:>5}/100",
    ]

    # ── FES Breakdown ─────────────────────────────────────────────────────────
    lines += [
        f"",
        f"FES: Disc {_pct(fes.discount_pct)}→{fes.discount_score}/60 | "
        f"Analyst {_pct(fes.analyst_upside_pct)}→{fes.analyst_score}/20 | "
        f"PEG {_f(fes.peg_value)}→{fes.peg_score}/20 = {fes.total}/100",
    ]

    # ── Position ──────────────────────────────────────────────────────────────
    lines += [
        f"",
        f"POSITION: {v.position_size_str} [{v.verdict}]",
        f"ACTION: {v.action}",
    ]

    # ── TES ───────────────────────────────────────────────────────────────────
    lines += [
        f"",
        f"─── TES ───",
        f"EMA→{tes.ema_score}/40 ({tes.ema_above_count}/3) | "
        f"RSI→{tes.rsi_score}/15 ({_f(tes.rsi_value,1)}) | "
        f"MACD→{tes.macd_score}/10 | "
        f"Osc→{tes.osc_score}/10 | "
        f"Pivot→{tes.pivot_score}/15 | "
        f"BB→{tes.bb_score}/10 = {tes.total}/100 [{tes.rating}]",
    ]
    if fv.buy_zone_low and fv.buy_zone_high:
        lines.append(
            f"Entry Zone: ${_f(fv.buy_zone_low, 2)} – ${_f(fv.buy_zone_high, 2)}"
        )

    # ── Sanity Check Summary ──────────────────────────────────────────────────
    lines += [
        f"",
        f"─── SANITY CHECK РЕЗУЛЬТАТЫ ───",
        f"• VALUATION_RESET:    {'YES' if sc.valuation_reset else 'NO'}"
        + (f" [{sc.valuation_reset_note}]" if sc.valuation_reset else ""),
        f"• EXCESSIVE_DISCOUNT: {'YES' if sc.excessive_discount else 'NO'}",
        f"• FV_ADJUSTED:        {'YES' if sc.fv_adjusted else 'NO'}",
        f"• MULTIPLE_DIVERGENCE:{'YES' if sc.multiple_divergence else 'NO'}"
        + (f" (ratio={sc.divergence_fv_ratio:.2f}x)" if sc.divergence_fv_ratio else ""),
    ]

    # ── Confidence ────────────────────────────────────────────────────────────
    if v.confidence_penalties:
        lines += [
            f"",
            f"─── CONFIDENCE PENALTIES ───",
        ]
        for i, p in enumerate(v.confidence_penalties, 1):
            lines.append(f"  {i}. {p}")

    # ── Limitations ───────────────────────────────────────────────────────────
    lines += [f"", f"─── LIMITATIONS ───"]
    if fv.is_fallback:
        lines.append("• Fallback multiple: целевые мультипликаторы из секторных медиан")
    if sc.valuation_reset:
        lines.append("• Valuation reset detected: рынок мог переоценить компанию")
    if fv.divergence_level == "HIGH":
        lines.append("• FV методы сильно расходятся: результат менее надёжен")
    if pc.type_hint == "D":
        lines.append("• TYPE D: компания убыточна, оценка ограниченно применима")
    if _min_quarters_report(sa) < 8:
        lines.append(
            f"• Только {_min_quarters_report(sa)} кварталов: "
            f"trend-анализ неполный, scores capped"
        )


def _min_quarters_report(sa: StockAnalysis) -> int:
    qf = sa.quarterly_financials
    return min(qf.n_income_quarters, qf.n_cashflow_quarters)