from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


RATE_PATH = Path(__file__).with_name("data") / "ems_non_document_rates.csv"
RATE_URL = "https://ems.epost.go.kr/front.EmsDeliveryDelivery02.postal?paper=N"
RATE_DATE = "2026년 12월 6일"
TARIFF_URL = "https://www.customs.go.kr/ftaportalkor/cm/cntnts/cntntsView.do?cntntsId=1026&mi=3349"


@dataclass(frozen=True)
class Order:
    quantity: int
    price: int
    packaging: int
    weight_g: float

    @property
    def label(self):
        return "단품 1개" if self.quantity == 1 else f"{self.quantity:,}개 묶음"


@st.cache_data
def load_ems_rates():
    return pd.read_csv(RATE_PATH, index_col="weight_g").sort_index()


def estimate_order(order, rates, unit_cost, fee_pct, customs):
    eligible_rates = rates.loc[rates.index >= order.weight_g]
    if eligible_rates.empty:
        return pd.DataFrame()

    tier = int(eligible_rates.index[0])
    proceeds_share = 1 - Decimal(str(fee_pct)) / 100
    rows = []
    for region, customs_cost in customs.items():
        shipping = int(eligible_rates.loc[tier, region])
        total_cost = order.quantity * unit_cost + order.packaging + shipping + (customs_cost or 0)
        break_even = (Decimal(total_cost) / proceeds_share).to_integral_value(
            rounding=ROUND_CEILING
        )
        rows.append(
            {
                "지역": region,
                "EMS 요금": shipping,
                "통관비": customs_cost,
                "주문당 남는 금액": Decimal(order.price) * proceeds_share - total_cost,
                "손익분기 판매가": int(break_even),
                "총비용": total_cost,
                "요금 구간(g)": tier,
            }
        )
    return pd.DataFrame(rows).set_index("지역")


def order_details(key, quantity, default_price, default_grams):
    price_col, packaging_col, grams_col = st.columns(3)
    price = price_col.number_input(
        "주문 전체 판매가 (원)", min_value=0, value=default_price, step=1000,
        key=f"ems_price_{key}"
    )
    packaging = packaging_col.number_input(
        "주문당 포장비 (원)", min_value=0, value=1000, step=100,
        key=f"ems_pack_{key}"
    )
    grams = grams_col.number_input(
        "포장 후 실중량 (g)", min_value=1, value=default_grams, step=50,
        key=f"ems_grams_{key}"
    )
    dimensions = [
        col.number_input(label, min_value=1, value=default, key=f"ems_{side}_{key}")
        for col, (side, label, default) in zip(
            st.columns(3),
            [("length", "가로 (cm)", 20), ("width", "세로 (cm)", 15), ("height", "높이 (cm)", 8)],
        )
    ]
    length, width, height = dimensions
    volume_grams = length * width * height / 6
    weight = max(grams, volume_grams)
    st.caption(f"부피중량 {volume_grams:,.1f} g · 요금 적용 중량 {weight:,.1f} g")
    return Order(quantity, price, packaging, weight)


def order_inputs(compare_bundle):
    with st.expander("판매가·수량·포장 조건 수정", expanded=compare_bundle):
        unit_col, fee_col = st.columns(2)
        unit_cost = unit_col.number_input(
            "상품 원가 1개 (원)", min_value=0, value=10000, step=1000, key="ems_unit_cost"
        )
        fee_pct = fee_col.number_input(
            "판매 수수료 (%)", min_value=0.0, max_value=99.9, value=5.0, step=0.1,
            help="판매가에 곱하는 결제·플랫폼 수수료율입니다.", key="ems_fee_pct"
        )
        st.markdown("**단품 1개 주문**")
        orders = [order_details("single", 1, 42000, 300)]
        if compare_bundle:
            st.markdown("**묶음 주문**")
            quantity = st.number_input(
                "묶음에 담는 상품 수 (개)", min_value=2, value=2, key="ems_bundle_quantity"
            )
            orders.append(order_details("bundle", quantity, 69000, 450))

    return orders, unit_cost, fee_pct


def market_amount(sales):
    if pd.isna(sales):
        return "미집계"
    trillions, hundreds = divmod(round(sales / 100, 1), 10000)
    if trillions:
        return f"{trillions:,.0f}조 {hundreds:,.1f}억 원"
    return f"{hundreds:,.1f}억 원"


def price_chart(order, results, fee_pct, colors):
    low = min(order.price, results["손익분기 판매가"].min())
    high = max(order.price, results["손익분기 판매가"].max())
    padding = max((high - low) * 0.15, 1000)
    limits = [max(0, low - padding), high + padding]
    proceeds_share = 1 - fee_pct / 100
    figure = go.Figure()
    for region, row in results.iterrows():
        costs = row["총비용"]
        break_even = row["손익분기 판매가"]
        prices = [limits[0], break_even, limits[1]]
        figure.add_trace(
            go.Scatter(
                x=prices,
                y=[price * proceeds_share - costs for price in prices],
                name=region,
                mode="lines+markers",
                line=dict(color=colors[region], width=3),
                marker=dict(size=[0, 9, 0]),
                meta="통관비 차감 전" if pd.isna(row["통관비"]) else "입력한 통관비 반영",
                hovertemplate=(
                    "%{x:,.0f}원 판매 → %{y:+,.0f}원<br>%{meta}<extra>%{fullData.name}</extra>"
                ),
            )
        )

    figure.add_hline(y=0, line=dict(color="#9A8050", dash="dash", width=1.5))
    figure.add_vline(x=order.price, line=dict(color="#A39A81", dash="dot"))
    figure.update_layout(dragmode=False, legend=dict(itemclick=False, itemdoubleclick=False))
    figure.update_xaxes(title="주문 판매가 (원)", tickformat=",d", range=limits, fixedrange=True)
    figure.update_yaxes(title="주문당 남는 금액 (원)", tickformat=",d", fixedrange=True)
    return figure


def render_ems_calculator(product, period_title, market_sales, colors, show_chart):
    with st.container(border=True, key="ems_calculator"):
        st.subheader("국가별 무료배송 손익 계산기")
        if not RATE_PATH.is_file():
            st.warning("EMS 요금표 파일을 찾을 수 없습니다.")
            return

        rates = load_ems_rates()
        market_sales = market_sales.sort_values(ascending=False, kind="stable")
        regions = market_sales.index.tolist()
        market_summary = " · ".join(
            f"**{region}** {market_amount(sales)}"
            for region, sales in market_sales.items()
        )
        st.markdown("**한국 온라인몰의 국가별 판매액**")
        st.caption(f"{product} · {period_title}")
        st.markdown(market_summary)
        st.caption(
            "선택한 상품군과 기간에 국내 온라인몰들이 각 국가로 판매한 누적 금액입니다. "
            "온라인 면세점 판매는 제외했습니다."
        )
        st.markdown("**내 상품 한 주문에 남는 금액**")
        st.caption("아래 기본값은 계산용 예시입니다. 판매가와 포장 조건을 내 상품에 맞게 바꿔 보세요.")
        compare_bundle = st.checkbox("묶음 주문도 비교", key="ems_compare_bundle")
        if compare_bundle:
            st.caption(
                "여러 개를 한 번에 보내면 배송 한 건에 상품을 더 담을 수 있습니다. "
                "묶음 수량과 포장 크기를 바꿔 EMS 요금 구간과 주문 손익을 비교하세요."
            )
        orders, unit_cost, fee_pct = order_inputs(compare_bundle)
        customs = {order.quantity: {} for order in orders}
        st.caption(
            "EMS 요금표에는 통관비가 포함되지 않습니다. 기본 결과는 통관비 차감 전입니다. "
            "판매자가 부담할 금액을 알고 있다면 아래에 입력할 수 있습니다."
        )
        with st.expander("판매자 부담 통관비 입력 (선택)"):
            st.caption(
                "통관비는 품목, 원산지, 신고가격 등에 따라 달라집니다. 빈칸은 미반영으로 두고, "
                f"판매자 부담이 없는 경우 0원을 입력하세요. [관세청 FTA 세율 조회]({TARIFF_URL})"
            )
            for col, region in zip(st.columns(len(regions)), regions):
                with col:
                    for order in orders:
                        order_key = "single" if order.quantity == 1 else "bundle"
                        customs[order.quantity][region] = st.number_input(
                            f"{region} · {order.label} (원)",
                            min_value=0, value=None, step=100, placeholder="미입력",
                            key=f"ems_customs_{region}_{order_key}"
                        )

        scenarios = {}
        tables = []
        for order in orders:
            results = estimate_order(order, rates, unit_cost, fee_pct, customs[order.quantity])
            if results.empty:
                max_weight = rates.index.max() / 1000
                st.info(f"{order.label}의 요금 적용 중량이 요금표 상한인 {max_weight:g}kg을 넘었습니다.")
                continue

            tier = results["요금 구간(g)"].iloc[0] / 1000
            scenarios[order.label] = (order, results)
            table = results[["EMS 요금", "통관비", "주문당 남는 금액", "손익분기 판매가"]].reset_index()
            table.insert(0, "주문 구성", f"{order.label} · {tier:g}kg 이하")
            for column in ["EMS 요금", "손익분기 판매가"]:
                table[column] = table[column].map(lambda value: f"{value:,}원")
            table["통관비"] = table["통관비"].map(
                lambda value: "미반영" if pd.isna(value) else f"{int(value):,}원"
            )
            table["주문당 남는 금액"] = table["주문당 남는 금액"].map(
                lambda value: f"{value.normalize():+,f}원" if value else "0원"
            )
            tables.append(table)

        if tables:
            st.dataframe(pd.concat(tables, ignore_index=True), hide_index=True, width="stretch")
            if len(scenarios) > 1:
                picked = st.radio(
                    "그래프로 볼 주문 구성", list(scenarios), horizontal=True, key="ems_chart_scenario"
                )
            else:
                picked = next(iter(scenarios))
            order, results = scenarios[picked]
            st.caption(
                f"{order.label} · 세로 점선은 입력한 판매가 {order.price:,}원, "
                "각 점은 비용을 빼고 0원 이상 남기기 위한 최소 판매가입니다."
            )
            show_chart(
                price_chart(order, results, fee_pct, colors),
                "ems_break_even",
                "국가별 판매가와 주문당 남는 금액을 표시합니다. 점은 각 국가의 손익분기 판매가입니다.",
                height=295,
            )

        st.caption(
            "주문당 남는 금액 = 판매가 − 판매 수수료 − 상품 원가 − 포장비 − EMS 요금 − 판매자 부담 통관비. "
            "그래프와 손익분기 계산에는 입력한 통관비를 고정 금액으로 적용합니다. "
            "광고·반품·고정비는 계산 범위 밖이며, 실제 발송 가능 여부와 비용은 접수 조건에 따라 달라집니다."
        )
        st.caption(
            f"배송비 출처 [{RATE_DATE} 확인 · 우체국 EMS 비서류 요금표]({RATE_URL}) · 추가운송수수료 포함. "
            "실중량과 부피중량 중 큰 값을 요금 구간에 적용합니다."
        )
