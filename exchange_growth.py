from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


RATE_PATH = Path(__file__).with_name("data") / "bis_quarterly_exchange_rates.csv"
SOURCE_URL = "https://data.bis.org/topics/XRU"
RATE_DATE = "2026년 12월 6일"
REGION_CURRENCY = {"중국": ("CNY", "위안"), "미국": ("USD", "달러"), "일본": ("JPY", "엔")}
KRW, LOCAL = "원화 기준", "현지 통화 환산"


@st.cache_data
def load_exchange_rates():
    return pd.read_csv(RATE_PATH)


def growth_comparison(sales, rates, previous, recent):
    per_usd = rates.pivot(index="quarter", columns="currency", values="units_per_usd")
    per_usd["USD"] = 1
    currency_per_krw = pd.DataFrame({
        region: per_usd[code] / per_usd["KRW"] for region, (code, _) in REGION_CURRENCY.items()
    })
    fx = (
        currency_per_krw.rename_axis(index="quarter", columns="region")
        .stack()
        .rename("units_per_krw")
        .reset_index()
    )
    sales = sales.merge(fx, on=["quarter", "region"], how="left", validate="many_to_one")
    sales[LOCAL] = sales[KRW] * sales["units_per_krw"]

    # 각 분기를 먼저 환산한 뒤 네 분기 합계를 비교한다.
    old = sales.loc[sales["quarter"].isin(previous)].groupby("region")[[KRW, LOCAL]].sum(min_count=4)
    new = sales.loc[sales["quarter"].isin(recent)].groupby("region")[[KRW, LOCAL]].sum(min_count=4)
    return new.div(old.where(old.gt(0))).sub(1).mul(100).reindex(REGION_CURRENCY)


def growth_note(table):
    gains = table.round(1)
    flipped = gains.index[gains[KRW].mul(gains[LOCAL]).lt(0)]
    if len(flipped):
        comparisons = []
        for region in flipped:
            currency = REGION_CURRENCY[region][1]
            krw = gains.at[region, KRW]
            local = gains.at[region, LOCAL]
            comparisons.append(
                f"**{region}**은 원화 기준 **{krw:+.1f}%**, {currency}화 환산 기준 **{local:+.1f}%**"
            )
        return " · ".join(comparisons) + ". 환산 기준에 따라 증감 방향이 달라집니다."

    top = gains.eq(gains.max())
    krw_regions = "·".join(top.index[top[KRW]])
    local_regions = "·".join(top.index[top[LOCAL]])
    if krw_regions == local_regions:
        return f"두 기준 모두 **{local_regions}**의 증감률이 가장 높습니다."
    return f"증감률이 가장 높은 시장은 원화 기준 **{krw_regions}**, 현지 통화 환산 기준 **{local_regions}**입니다."


def growth_insight(table):
    gains = table.round(1)
    leader = gains.index[gains.eq(gains.max()).all(axis=1) & gains.gt(0).all(axis=1)]
    if len(gains) > 1 and len(leader) == 1:
        return f"두 기준 모두에서 증가율이 가장 높은 **{leader[0]}**은 성장세를 기준으로 우선 조사할 만한 시장입니다."
    return "판매 성장세를 기준으로 진출 후보를 좁힐 때는 두 기준에서 모두 판매액이 늘었는지 함께 확인할 수 있습니다."


def growth_chart(table):
    ranked = table.sort_values(KRW, ascending=False)
    long = ranked.rename_axis("지역").reset_index().melt(
        id_vars="지역", var_name="환산 기준", value_name="증감률"
    )
    long["표시"] = long["증감률"].map(lambda value: f"{value:+.1f}%")
    figure = px.bar(
        long, x="증감률", y="지역", color="환산 기준", orientation="h", barmode="group",
        text="표시", category_orders={"지역": ranked.index.tolist(), "환산 기준": [KRW, LOCAL]},
        color_discrete_map={KRW: "#77756C", LOCAL: "#F0CE58"},
    )
    figure.update_traces(
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y} · %{x:+.1f}%<extra>%{fullData.name}</extra>",
    )
    low, high = min(0, table.min().min()), max(0, table.max().max())
    padding = max(2, (high - low) * 0.19)
    figure.update_xaxes(title="직전 4분기 대비 판매액 증감률", ticksuffix="%", range=[low - padding, high + padding], fixedrange=True)
    figure.update_yaxes(title=None, autorange="reversed", fixedrange=True)
    figure.update_layout(dragmode=False, legend=dict(itemclick=False, itemdoubleclick=False))
    figure.add_vline(x=0, line=dict(color="#8E8770", width=1.4))
    return figure


def render_exchange_growth(sales, product, end_quarter, quarter_label, show_chart):
    with st.container(border=True, key="sales_exchange_card"):
        st.subheader("환율을 반영해도 판매 추세는 같을까?")
        if not RATE_PATH.is_file():
            st.caption("BIS 환율 데이터 파일을 확인해 주세요.")
            return

        quarters = pd.period_range(end=end_quarter, periods=8, freq="Q").astype(str).tolist()
        previous, recent = quarters[:4], quarters[4:]
        rates = load_exchange_rates()
        if not set(quarters).issubset(rates["quarter"]):
            st.caption("이 비교에는 종료 분기까지 8개 분기가 필요합니다. 위 분기 범위의 종료를 2025년 3분기 이후로 선택해 주세요.")
            return

        recent_label = f"{quarter_label(recent[0])} ~ {quarter_label(recent[-1])}"
        if sales.loc[sales["quarter"].isin(recent), "is_provisional"].any():
            recent_label += " (잠정치 포함)"
        st.caption(
            f"{product} · 최근 {recent_label} · 직전 {quarter_label(previous[0])} ~ "
            f"{quarter_label(previous[-1])}. 위에서 선택한 종료 분기를 기준으로 비교합니다."
        )
        growth = growth_comparison(sales, rates, previous, recent)
        comparable = growth.dropna()
        if comparable.empty:
            st.caption("두 기간의 판매액이 모두 집계되고 비교 기간 판매액이 0보다 큰 시장에서 증감률을 계산합니다.")
            return

        st.markdown(growth_note(comparable))
        show_chart(
            growth_chart(comparable), "sales_exchange_growth",
            "중국·미국·일본의 온라인 면세점 제외 판매액 증감률을 원화 기준과 현지 통화 환산 기준으로 비교합니다.",
        )
        st.markdown(growth_insight(comparable))
        unavailable = growth.index.difference(comparable.index)
        if len(unavailable):
            st.caption(f"자료 또는 비교 기준 금액 부족 · {' · '.join(unavailable)}")
        st.caption(
            "면세점 제외 판매액을 각 분기의 평균 환율로 위안·달러·엔에 환산한 뒤 합산했습니다. "
            "현지 통화 환산은 판매액을 보는 기준입니다. 실제 결제액이나 판매 수량은 이 자료로 확인하기 어렵습니다."
        )
        st.caption(f"환율 출처 [BIS 분기 평균 환율]({SOURCE_URL}) · {RATE_DATE} 확인")
