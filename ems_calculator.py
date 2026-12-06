from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


RATE_PATH = Path(__file__).with_name("data") / "ems_non_document_rates.csv"
RATE_URL = "https://ems.epost.go.kr/front.EmsDeliveryDelivery02.postal?paper=N"
RATE_DATE = "2026년 12월 6일"


@dataclass(frozen=True)
class Order:
    quantity: int
    price: int
    packaging: int
    weight_g: float

    @property
    def label(self):
        return "단품 1개" if self.quantity == 1 else "2개 묶음"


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
        total_cost = order.quantity * unit_cost + order.packaging + shipping + customs_cost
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


def order_inputs():
    with st.expander("판매가·원가·포장 조건 수정"):
        price_cols = st.columns(3)
        single_price = price_cols[0].number_input(
            "단품 판매가 (원)", min_value=0, value=42000, step=1000, key="ems_price_single"
        )
        bundle_price = price_cols[1].number_input(
            "2개 묶음 판매가 (원)", min_value=0, value=69000, step=1000, key="ems_price_bundle"
        )
        unit_cost = price_cols[2].number_input(
            "상품 원가 1개 (원)", min_value=0, value=10000, step=1000, key="ems_unit_cost"
        )

        fee_col, single_pack_col, bundle_pack_col = st.columns(3)
        fee_pct = fee_col.number_input(
            "판매 수수료 (%)", min_value=0.0, max_value=99.9, value=5.0, step=0.1,
            help="판매가에 곱하는 결제·플랫폼 수수료율입니다.", key="ems_fee_pct"
        )
        single_pack = single_pack_col.number_input(
            "단품 포장비 (원)", min_value=0, value=1000, step=100, key="ems_pack_single"
        )
        bundle_pack = bundle_pack_col.number_input(
            "묶음 포장비 (원)", min_value=0, value=1000, step=100, key="ems_pack_bundle"
        )

        orders = []
        scenarios = [
            (1, "단품 1개", single_price, single_pack, 300),
            (2, "2개 묶음", bundle_price, bundle_pack, 450),
        ]
        for col, (quantity, label, price, packaging, default_grams) in zip(
            st.columns(2), scenarios
        ):
            with col:
                st.markdown(f"**{label} 포장**")
                grams = st.number_input(
                    "포장 후 실중량 (g)", min_value=1, value=default_grams,
                    step=50, key=f"ems_grams_{quantity}"
                )
                length_col, width_col, height_col = st.columns(3)
                length = length_col.number_input(
                    "가로 (cm)", min_value=1, value=20, key=f"ems_length_{quantity}"
                )
                width = width_col.number_input(
                    "세로 (cm)", min_value=1, value=15, key=f"ems_width_{quantity}"
                )
                height = height_col.number_input(
                    "높이 (cm)", min_value=1, value=8, key=f"ems_height_{quantity}"
                )
                volume_grams = length * width * height / 6
                weight = max(grams, volume_grams)
                st.caption(f"부피중량 {volume_grams:,.1f} g · 요금 적용 중량 {weight:,.1f} g")
                orders.append(Order(quantity, price, packaging, weight))

    return orders, unit_cost, fee_pct


def price_chart(order, results, fee_pct, colors):
    max_price = max(order.price, results["손익분기 판매가"].max()) * 1.15
    prices = [0, max_price]
    proceeds_share = 1 - fee_pct / 100
    figure = go.Figure()
    for region, row in results.iterrows():
        costs = row["총비용"]
        figure.add_trace(
            go.Scatter(
                x=prices,
                y=[price * proceeds_share - costs for price in prices],
                name=region,
                mode="lines",
                line=dict(color=colors[region], width=3),
                hovertemplate="%{x:,.0f}원 판매 → %{y:+,.0f}원<extra>%{fullData.name}</extra>",
            )
        )

    figure.add_hline(y=0, line=dict(color="#9A8050", dash="dash", width=1.5))
    figure.add_vline(
        x=order.price,
        line=dict(color="#A39A81", dash="dot"),
        annotation_text="입력한 판매가",
        annotation_position="top right",
    )
    figure.update_xaxes(title="주문 판매가 (원)", tickformat=",d")
    figure.update_yaxes(title="주문당 남는 금액 (원)", tickformat=",d")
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
            f"**{region}** {sales / 100:,.1f}억 원" if pd.notna(sales) else f"**{region}** 미집계"
            for region, sales in market_sales.items()
        )
        st.caption(f"{product} · {period_title} · 온라인 면세점 제외 누적 판매액")
        st.markdown(market_summary)
        st.caption(
            "아래 손익은 예시 가격과 포장 조건으로 계산합니다. 설정을 열어 내 상품의 조건으로 바꿔 보세요."
        )

        orders, unit_cost, fee_pct = order_inputs()
        customs = {order.quantity: {} for order in orders}
        with st.expander("국가별 판매자 부담 통관비"):
            st.caption(
                "관세·통관 수수료 중 판매자가 부담하는 금액을 주문별로 입력하세요. "
                "기본값 0원은 통관비 반영 전 시나리오입니다."
            )
            for col, region in zip(st.columns(len(regions)), regions):
                with col:
                    for order in orders:
                        customs[order.quantity][region] = st.number_input(
                            f"{region} · {order.label} (원)",
                            min_value=0, value=0, step=100,
                            key=f"ems_customs_{region}_{order.quantity}"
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
            for column in ["EMS 요금", "통관비", "손익분기 판매가"]:
                table[column] = table[column].map(lambda value: f"{value:,}원")
            table["주문당 남는 금액"] = table["주문당 남는 금액"].map(
                lambda value: f"{value.normalize():+,f}원" if value else "0원"
            )
            tables.append(table)

        if tables:
            st.dataframe(pd.concat(tables, ignore_index=True), hide_index=True, width="stretch")
            picked = st.radio(
                "그래프로 볼 주문 구성", list(scenarios), horizontal=True, key="ems_chart_scenario"
            )
            order, results = scenarios[picked]
            show_chart(
                price_chart(order, results, fee_pct, colors),
                "ems_break_even",
                "국가별 판매가와 주문당 남는 금액의 관계입니다. 0원 선을 넘는 판매가가 손익분기점입니다.",
                height=295,
            )

        st.caption(
            "주문당 남는 금액 = 판매가 − 판매 수수료 − 상품 원가 − 포장비 − EMS 요금 − 판매자 부담 통관비. "
            "광고·반품·고정비는 계산 범위 밖이며, 실제 발송 가능 여부와 비용은 접수 조건에 따라 달라집니다."
        )
        st.caption(
            f"배송비 출처 [{RATE_DATE} 확인 · 우체국 EMS 비서류 요금표]({RATE_URL}) · 추가운송수수료 포함. "
            "실중량과 부피중량 중 큰 값을 요금 구간에 적용합니다."
        )
