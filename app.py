from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


HERE = Path(__file__).parent
DATA_PATH = HERE / "data" / "kosis_overseas_sales_clean.csv"
SOURCE_URL = "https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1KE10081"
REGIONS = ["중국", "미국", "일본"]
OTHER_REGIONS = "그 외 지역"
TOTAL = "total_sales_million_krw"
DUTY_FREE = "duty_free_sales_million_krw"
NON_DUTY_FREE = "non_duty_free_sales_million_krw"
DUTY_FREE_COSMETICS = "duty_free_cosmetics"
OTHER_DUTY_FREE = "other_duty_free"
WITHOUT_COSMETICS = "without_duty_free_cosmetics"

SALES_BASES = [
    (TOTAL, "면세점 포함", "#77756C"),
    (NON_DUTY_FREE, "면세점 제외", "#E6BD45"),
]
SALES_COMPONENTS = [
    (DUTY_FREE_COSMETICS, "면세점 화장품", "#E6BD45", "#22231F"),
    (OTHER_DUTY_FREE, "그 외 면세점 상품", "#BEB9AC", "#22231F"),
    (NON_DUTY_FREE, "면세점 제외 판매", "#4F524C", "#FFFFFF"),
]


@st.cache_data
def load_data():
    return pd.read_csv(DATA_PATH, encoding="utf-8-sig")


def quarter_label(quarter):
    year, number = quarter.split("Q")
    return f"{year}년 {number}분기"


def short_quarter_label(quarter):
    year, number = quarter.split("Q")
    return f"{year[-2:]} {number}/4"


def product_menu(data, number_of_quarters):
    """전체 지역의 판매액으로 상품군을 정렬하고 하위 항목을 소계 바로 아래에 둔다."""
    totals = data.loc[data["region_scope"].eq("total")]
    market_size = totals.groupby("product")[TOTAL].sum(min_count=number_of_quarters)
    products = totals[["product", "product_level_1", "product_level_2"]].drop_duplicates()
    products = products.assign(market_size=products["product"].map(market_size)).sort_values(
        ["market_size", "product"], ascending=[False, True], na_position="last"
    )
    roots = products.loc[
        products["product_level_2"].eq("소계")
        & ~products["product"].isin(["전체 상품", "기타"])
    ]

    labels = {"전체 상품": "전체 상품"}
    for name, family in roots[["product", "product_level_1"]].itertuples(index=False, name=None):
        children = products.loc[
            products["product_level_1"].eq(family)
            & products["product_level_2"].ne("소계"),
            "product",
        ].tolist()
        labels[name] = f"{name} (소계)" if children else name
        labels.update({child: f"└ {child}" for child in children})

    if "기타" in market_size.index:
        labels["기타"] = "기타"
    return labels


def sales_view(period, product):
    view = period.loc[period["product"].eq(product)].copy()
    if product == "전체 상품":
        keys = ["quarter", "region", "region_scope"]
        cosmetics = period.loc[period["product"].eq("화장품"), [*keys, DUTY_FREE]]
        view = view.merge(
            cosmetics.rename(columns={DUTY_FREE: DUTY_FREE_COSMETICS}),
            on=keys,
            how="left",
            validate="one_to_one",
        )
    elif product == "화장품":
        view[DUTY_FREE_COSMETICS] = view[DUTY_FREE]
    else:
        view[DUTY_FREE_COSMETICS] = 0

    view[OTHER_DUTY_FREE] = view[DUTY_FREE] - view[DUTY_FREE_COSMETICS]
    view[WITHOUT_COSMETICS] = view[TOTAL] - view[DUTY_FREE_COSMETICS]
    return view


def leaders(amounts):
    highest = amounts.max()
    if pd.isna(highest) or highest <= 0:
        return ()
    return tuple(sorted(amounts.index[amounts.eq(highest)]))


def leader_label(names):
    if not names:
        return "미집계"
    suffix = " 1위" if len(names) == 1 else " 공동 1위"
    return " · ".join(names) + suffix


def cosmetic_rank_changes(markets):
    comparable, changed = 0, 0
    winners = {}
    observed = markets.loc[markets[TOTAL].notna()].set_index("region")
    for _, quarter in observed.groupby("quarter"):
        if quarter[WITHOUT_COSMETICS].isna().any():
            continue
        before = leaders(quarter[TOTAL])
        after = leaders(quarter[WITHOUT_COSMETICS])
        if not before or not after:
            continue
        comparable += 1
        if before != after:
            changed += 1
            winners[after] = winners.get(after, 0) + 1
    return comparable, changed, winners


def show_chart(figure, key, region_order, axis_title, alt):
    figure.update_layout(
        template="plotly_white",
        height=295 + 25 * (len(region_order) - 4),
        margin=dict(l=8, r=26, t=27, b=24),
        font=dict(size=13, color="#292922"),
        legend=dict(
            orientation="h", x=0, y=1.02, xanchor="left", yanchor="bottom",
            itemclick=False, itemdoubleclick=False, traceorder="normal"
        ),
        dragmode=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    figure.update_xaxes(
        title=axis_title, rangemode="tozero", zeroline=False, fixedrange=True,
        gridcolor="#E7E3D6", automargin=True,
    )
    figure.update_yaxes(
        title=None, categoryorder="array", categoryarray=region_order,
        autorange="reversed", fixedrange=True, automargin=True,
        showgrid=False,
    )
    st.plotly_chart(
        figure, width="stretch", theme=None, key=key, alt=alt,
        config={"displayModeBar": False, "scrollZoom": False, "doubleClick": False},
    )


def share_chart(shares):
    figure = go.Figure()
    for column, name, color in SALES_BASES:
        values = shares[column].dropna()
        figure.add_bar(
            x=values, y=values.index, name=name, orientation="h", marker_color=color,
            texttemplate="%{x:.1f}%", textposition="outside", cliponaxis=False,
            hovertemplate="%{y} · %{x:.1f}%<extra>%{fullData.name}</extra>",
        )
    highest = shares.max().max()
    if pd.notna(highest):
        figure.update_xaxes(range=[0, max(10, highest * 1.20)], ticksuffix="%")
    figure.update_layout(barmode="group", bargap=0.35, bargroupgap=0.12)
    return figure


def composition_chart(components):
    figure = go.Figure()
    # 일부만 집계된 지역은 부분 합계를 전체처럼 그리지 않는다.
    amounts = components.dropna() / 100
    min_label_size = amounts.sum(axis=1).max() * 0.11
    for column, name, color, text_color in SALES_COMPONENTS:
        values = amounts[column]
        if not values.gt(0).any():
            continue
        figure.add_bar(
            x=values, y=values.index, name=name, orientation="h", marker_color=color,
            text=[f"{value:,.0f}" if value >= min_label_size else "" for value in values],
            textposition="inside", insidetextanchor="middle",
            textfont=dict(color=text_color),
            hovertemplate="%{y} · %{x:,.1f}억 원<extra>%{fullData.name}</extra>",
        )
    figure.update_layout(barmode="stack", bargap=0.46)
    figure.update_xaxes(tickformat=",d")
    return figure


st.set_page_config(page_title="한국의 온라인 해외 판매", layout="wide")
st.html(HERE / "styles.css")

if not DATA_PATH.is_file():
    st.warning("정리 CSV를 찾을 수 없습니다. 먼저 python preprocess.py를 실행해 주세요.")
    st.stop()

data = load_data()
quarters = sorted(data["quarter"].unique())

hero = st.empty()
st.caption(
    f"[KOSIS 지역별·상품군별 온라인쇼핑 해외직접판매액]({SOURCE_URL}) · "
    "국내 온라인몰이 해외에 판매한 상품 금액을 분기별로 집계한 자료입니다."
)

with st.container(border=True, key="sales_filters"):
    product_col, period_col = st.columns([1.15, 1.35])
    start, end = period_col.select_slider(
        "분기 범위", options=quarters, value=(quarters[0], quarters[-1]),
        format_func=short_quarter_label,
    )
    selected_quarters = [quarter for quarter in quarters if start <= quarter <= end]
    period = data.loc[data["quarter"].between(start, end)]
    product_labels = product_menu(period, len(selected_quarters))
    product = product_col.selectbox(
        "상품군", list(product_labels), key="sales_product", format_func=product_labels.get,
    )

view = sales_view(period, product)
markets = view.loc[view["region_scope"].eq("market")]
component_columns = [column for column, _, _, _ in SALES_COMPONENTS]
columns = [TOTAL, *component_columns]
period_sales = view.groupby("region")[columns].sum(min_count=len(selected_quarters))
market_sales = period_sales.loc[period_sales.index.isin(markets["region"])]
included_leaders = leaders(market_sales[TOTAL])
excluded_leaders = leaders(market_sales[NON_DUTY_FREE])
totals = period_sales.loc["전체 지역"]

period_title = quarter_label(start)
if start != end:
    period_title += f" ~ {quarter_label(end)}"
if view["is_provisional"].any():
    period_title += " (잠정치 포함)" if start != end else " (잠정치)"

hero.html(f"""
<header class="sales-hero">
  <h1>한국의 온라인 해외 판매,<br>중국이 정말 1위일까?</h1>
  <p class="sales-context">{escape(product)} · {escape(period_title)} · 누적 판매액 기준</p>
  <p class="sales-answer">
    <span>면세점 포함 <strong>{escape(leader_label(included_leaders))}</strong></span>
    <span>면세점 제외 <strong>{escape(leader_label(excluded_leaders))}</strong></span>
  </p>
</header>
""")

# 기본 세 시장과 현재 1위 지역을 개별 표시하고 나머지는 잔액으로 표시한다.
displayed = list(dict.fromkeys([*REGIONS, *included_leaders, *excluded_leaders]))
individual = period_sales.reindex(displayed).sort_values(TOTAL, ascending=False)
shown = individual.copy()
shown.loc[OTHER_REGIONS] = totals - individual.sum(min_count=len(individual))
region_order = shown.index.tolist()
shares = shown[[TOTAL, NON_DUTY_FREE]].div(
    totals[[TOTAL, NON_DUTY_FREE]].where(totals[[TOTAL, NON_DUTY_FREE]].gt(0))
).mul(100)

with st.container(border=True, key="sales_share_card"):
    st.subheader("지역별 판매 비중")
    st.caption("선택한 상품군·기간에서 각 지역이 전체 지역 판매액에서 차지한 비율입니다.")
    show_chart(
        share_chart(shares), "sales_shares", region_order, "누적 판매 비중 (%)",
        "같은 기간에 온라인 면세점 판매를 포함한 비중과 제외한 비중을 지역별로 비교한 막대 차트입니다.",
    )
    unavailable = shares.index[shares.isna().any(axis=1)]
    if len(unavailable):
        st.caption(f"미집계 또는 비중을 계산할 수 없는 지역 · {' · '.join(unavailable)}")

with st.container(border=True, key="sales_composition_card"):
    st.subheader("어떤 판매액이 순위를 바꿨을까?")
    if product in {"전체 상품", "화장품"}:
        comparable, changed, winners = cosmetic_rank_changes(markets)
        if comparable:
            if changed == comparable:
                result = f"비교 가능한 **{comparable}개 분기 모두** 1위가 바뀌었습니다."
            elif changed:
                result = f"비교 가능한 **{comparable}개 분기 중 {changed}개**에서 1위가 바뀌었습니다."
            else:
                result = f"비교 가능한 **{comparable}개 분기 모두** 1위가 그대로였습니다."
            st.markdown(f"각 지역의 **온라인 면세점 화장품 판매액만 제외**하면 {result}")
            if winners:
                st.caption(
                    "1위가 바뀐 분기의 새 1위 · "
                    + " · ".join(
                        f"{'·'.join(names)} {number}회"
                        for names, number in sorted(winners.items(), key=lambda item: -item[1])
                    )
                )
        else:
            st.caption("화장품 판매액을 제외한 뒤 1위를 비교할 수 있는 분기의 집계가 부족합니다.")

        if product == "전체 상품" and "중국" in period_sales.index:
            china = period_sales.loc["중국"]
            if china[[DUTY_FREE_COSMETICS, OTHER_DUTY_FREE]].notna().all():
                china_duty_free = china[DUTY_FREE_COSMETICS] + china[OTHER_DUTY_FREE]
                if china_duty_free > 0:
                    share = china[DUTY_FREE_COSMETICS] / china_duty_free * 100
                    st.caption(f"이 기간 중국 대상 온라인 면세점 판매액의 {share:.1f}%가 화장품이었습니다.")
    else:
        st.caption("선택한 상품군을 온라인 면세점 판매와 면세점 제외 판매로 나눴습니다. 화장품 분석은 전체 상품 또는 화장품을 선택하면 볼 수 있습니다.")

    components = shown[component_columns]
    if components.dropna().gt(0).any().any():
        show_chart(
            composition_chart(components), "sales_composition", region_order, "누적 판매액 (억 원)",
            "지역별 누적 판매액을 온라인 면세점 화장품, 그 외 온라인 면세점 상품, 면세점 제외 판매로 나눈 막대 차트입니다.",
        )
        unavailable = components.index[components.isna().any(axis=1)]
        if len(unavailable):
            st.caption(f"판매 구성을 계산할 수 없는 지역 · {' · '.join(unavailable)}")
    else:
        st.caption("판매 구성을 표시할 집계값이 없습니다.")

with st.expander("계산 기준과 해석 한계"):
    st.markdown(
        "- **비중**은 같은 조건의 전체 지역 판매액을 분모로 씁니다. "
        "면세점 포함과 제외의 분모는 각각의 판매 합계입니다.\n"
        "- **순위**는 선택 기간에 집계된 개별 국가·권역 중 판매액이 양수인 곳을 대상으로 계산합니다. "
        "차트는 중국·미국·일본과 선택 조건의 1위 지역을 따로 표시합니다. "
        "그 외 지역은 이들을 전체에서 뺀 값이며, 개별 시장 순위에는 포함하지 않습니다.\n"
        "- **화장품 제외 비교**는 각 지역의 전체 판매액에서 온라인 면세점 화장품 판매액만 뺀 뒤 "
        "분기별 1위를 다시 계산합니다. 온라인 면세점의 다른 상품 판매는 합계에 포함됩니다. "
        "두 기준 모두 1위를 계산할 수 있는 분기만 비교합니다.\n"
        "- **해석 범위**는 KOSIS에 집계된 한국 온라인몰의 해외직접판매입니다. "
        "온라인 면세점 이외 채널을 쓰는 사업자는 면세점 제외 판매액으로 조사할 시장을 좁힐 수 있습니다."
    )
    other = market_sales.loc[~market_sales.index.isin(displayed), TOTAL]
    top_other = other[other.gt(0)].nlargest(5)
    if not top_other.empty:
        st.caption(f"그 외 지역 판매액 상위 {len(top_other)}곳 · {' · '.join(top_other.index)}")
