from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# 11·12주차: 앱 파일이 있는 폴더를 기준으로 데이터를 읽는다.
HERE = Path(__file__).parent
DATA_PATH = HERE / "data" / "kosis_overseas_sales_clean.csv"
REGIONS = ["중국", "미국", "일본"]
INCLUDED, EXCLUDED = "면세점 포함", "면세점 제외"
TOTAL = "total_sales_million_krw"
DUTY_FREE = "duty_free_sales_million_krw"
NON_DUTY_FREE = "non_duty_free_sales_million_krw"

SALES_COLUMNS = {INCLUDED: TOTAL, EXCLUDED: NON_DUTY_FREE}
BASIS_COLORS = {INCLUDED: "#AAA8A1", EXCLUDED: "#232323"}
REGION_COLORS = {"중국": "#232323", "미국": "#526A7B", "일본": "#897467"}

SHARE_NOTE = (
    "판매 비중의 분모는 선택 기간·상품군·판매 기준의 전체 지역 누적 판매액입니다. "
    "그 외 지역은 전체에서 중국·미국·일본을 뺀 값입니다. "
    "세 지역 중 하나라도 해당 판매액이 미집계면 그 외 지역도 미집계로 처리합니다."
)

st.set_page_config(page_title="한국의 온라인 해외 판매", layout="wide")

st.html("""
<style>
.stApp {
    background: #f6f5ef;
    color: #171713;
}
[data-testid="stHeader"] {
    background: #f6f5ef;
}
.block-container {
    max-width: 1230px;
    padding-top: clamp(3.3rem, 5vw, 4.25rem);
    padding-bottom: 3rem;
}
.sales-hero {
    position: relative;
    isolation: isolate;
    overflow: hidden;
    display: flex;
    align-items: center;
    min-height: 13.75rem;
    padding: clamp(1.45rem, 3vw, 2.5rem);
    border: 1px solid #171713;
    border-radius: 1rem;
    background: #171717;
    color: #faf9f5;
}
.sales-hero-copy {
    width: 72%;
    position: relative;
    z-index: 1;
}
.sales-hero h1 {
    margin: 0;
    padding: 0;
    color: #faf9f5;
    font-size: clamp(2rem, 4.4vw, 3.7rem);
    font-weight: 850;
    line-height: 1.12;
    letter-spacing: -0.065em;
    word-break: keep-all;
}
.sales-hero p {
    max-width: 36rem;
    margin: 0.9rem 0 0;
    font-size: 0.98rem;
    line-height: 1.6;
    word-break: keep-all;
    color: #deddd7;
}
.sales-hero-shape {
    position: absolute;
    width: clamp(10rem, 24vw, 19rem);
    aspect-ratio: 1;
    right: clamp(3.25rem, 7vw, 5.5rem);
    bottom: -33%;
    border: clamp(1.35rem, 3.6vw, 3rem) solid #494947;
    border-radius: 50%;
    transform: rotate(-12deg);
}
.sales-hero-shape::after {
    content: "";
    position: absolute;
    width: 15%;
    aspect-ratio: 1;
    right: -41%;
    top: -8%;
    border-radius: 50%;
    background: #f7eda3;
}

.block-container :is(h2, h3, label p, [data-testid="stMarkdownContainer"] p) {
    color: #171713;
}
.block-container :is(h2, h3) {
    font-weight: 780;
    letter-spacing: -0.045em;
    word-break: keep-all;
}
.block-container [data-testid="stCaptionContainer"] p {
    color: #555247;
    font-size: 0.84rem;
    line-height: 1.55;
    word-break: keep-all;
}
.block-container a {
    color: #47443c;
    text-underline-offset: 0.17em;
}
.st-key-sales_filters,
.st-key-sales_share_card,
.st-key-sales_channel_card,
.st-key-sales_trend_card,
.st-key-sales_conclusion {
    border: 1px solid #d5d0c0;
    border-radius: 1rem;
    padding: clamp(0.9rem, 2vw, 1.45rem);
}
.st-key-sales_filters { background: #efede3; }
.st-key-sales_share_card,
.st-key-sales_channel_card,
.st-key-sales_trend_card { background: #fffef9; }

.st-key-sales_share_card [data-testid="stMarkdownContainer"] strong {
    padding-inline: 0.22em;
    background: #f7eda3;
}
.block-container [data-baseweb="select"] > div {
    background: #fffef9;
    color: #171713;
    border-color: #b8b2a1;
}
.block-container [data-testid="stTickBar"] > div {
    color: #555247;
}
.block-container [data-testid="stSlider"] {
    filter: grayscale(1);
}
.st-key-sales_conclusion {
    background: #efede3;
    border-left: 4px solid #b6a654;
}
.block-container [data-testid="stExpander"] details {
    background: #fffef9;
    border-color: #d5d0c0;
}
@media (max-width: 760px) {
    .block-container { padding: 3.35rem 1rem 2rem; }
    .sales-hero { min-height: 12.5rem; }
    .sales-hero-copy { width: 100%; }
    .sales-hero-shape { right: -4.2rem; bottom: -4.8rem; opacity: 0.4; }
    .block-container [data-testid="stHorizontalBlock"]:has(.st-key-sales_share_card) {
        flex-direction: column;
    }
    .block-container [data-testid="stHorizontalBlock"]:has(.st-key-sales_share_card)
        > [data-testid="stColumn"] {
        width: 100%;
        min-width: 0;
        flex: 1 1 auto;
    }
}
</style>

<header class="sales-hero">
  <div class="sales-hero-copy">
    <h1>한국의 온라인 해외 판매,<br>중국이 정말 1위일까?</h1>
    <p>온라인 면세점 판매를 포함할 때와 제외할 때, 상품군별 주요 시장의 비중과 순위를 비교합니다.</p>
  </div>
  <div class="sales-hero-shape" aria-hidden="true"></div>
</header>
""")


@st.cache_data
def load_data():
    return pd.read_csv(DATA_PATH, encoding="utf-8-sig")


def quarter_label(quarter):
    year, number = quarter.split("Q")
    return f"{year}년 {number}분기"


def short_quarter_label(quarter):
    year, number = quarter.split("Q")
    return f"{year[-2:]} {number}/4"


def percent_label(value):
    return f"{value:.1f}%" if pd.notna(value) else "미집계"


def product_menu(data, first_quarter, last_quarter):
    """전체 지역의 기간 누적 판매액 기준으로, 계층을 유지해 상품군을 정렬한다."""
    period_total = data.loc[
        data["region_scope"].eq("total")
        & data["quarter"].between(first_quarter, last_quarter)
    ]
    market_size = period_total.groupby("product")[TOTAL].sum(min_count=1)

    products = data[
        ["product", "product_level_1", "product_level_2"]
    ].drop_duplicates()
    products = products.assign(market_size=products["product"].map(market_size))
    products = products.sort_values(
        ["market_size", "product"], ascending=[False, True], na_position="last"
    )
    roots = products.loc[
        products["product_level_2"].eq("소계")
        & ~products["product"].isin(["전체 상품", "기타"])
    ]

    options = ["전체 상품"]
    labels = {"전체 상품": "전체 상품"}

    for name, family in roots[["product", "product_level_1"]].itertuples(
        index=False, name=None
    ):
        children = products.loc[
            products["product_level_1"].eq(family)
            & products["product_level_2"].ne("소계"),
            "product",
        ].tolist()

        options.append(name)
        labels[name] = f"{name} (소계)" if children else name

        for child in children:
            options.append(child)
            labels[child] = f"└ {child}"

    if "기타" in market_size.index:
        options.append("기타")
        labels["기타"] = "기타"

    return options, labels


def show_chart(figure, key, alt, height=310):
    """비교 막대와 추이 차트에 각각 필요한 축 안내선을 표시한다."""
    horizontal_bars = key in {"sales_shares", "sales_duty_free_share"}
    grid_color = "#E7E3D6"

    figure.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=8, r=39, t=34, b=36),
        font=dict(size=13, color="#292922"),
        legend=dict(
            title_text="",
            orientation="h",
            x=0,
            y=1.02,
            xanchor="left",
            yanchor="bottom",
            font=dict(size=13),
            itemsizing="constant",
        ),
        hoverlabel=dict(
            namelength=-1,
            bgcolor="#FFFDF7",
            bordercolor="#C5BEAA",
            font=dict(color="#171713"),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    figure.update_xaxes(
        automargin=True,
        zeroline=False,
        showgrid=horizontal_bars,
        gridcolor=grid_color,
        tickfont=dict(size=12, color="#555247"),
        ticks="",
    )
    figure.update_yaxes(
        automargin=True,
        zeroline=False,
        showgrid=not horizontal_bars,
        gridcolor=grid_color,
        tickfont=dict(size=13, color="#292922"),
        ticks="",
    )

    if horizontal_bars:
        figure.update_layout(bargap=0.37, bargroupgap=0.16)

    st.plotly_chart(
        figure,
        width="stretch",
        theme=None,
        key=key,
        alt=alt,
        config={"displayModeBar": False},
    )


if not DATA_PATH.is_file():
    st.warning("정리 CSV를 찾을 수 없습니다. 먼저 python preprocess.py를 실행해 주세요.")
    st.stop()

data = load_data().sort_values(["region", "quarter"])
quarters = sorted(data["quarter"].unique())

st.caption(
    "한 행은 한 분기·한 지역·한 상품군입니다. "
    "[KOSIS 온라인쇼핑 해외직접판매액](https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1KE10081)"
)

# 11주차: 위젯에서 고른 조건으로 공통 분석 표(view)를 만든다.
with st.container(border=True, key="sales_filters"):
    product_col, period_col = st.columns([1.35, 1.15], gap="medium")

    start_quarter, end_quarter = period_col.select_slider(
        "분기 범위",
        options=quarters,
        value=(quarters[0], quarters[-1]),
        format_func=short_quarter_label,
        help="막대 차트는 선택 기간의 누적 판매액을, 순위 차트는 분기별 순위를 보여 줍니다.",
    )

    products, product_labels = product_menu(data, start_quarter, end_quarter)
    product = product_col.selectbox(
        "상품군",
        products,
        key="sales_product",
        format_func=product_labels.get,
        help="선택 기간·전체 지역의 면세점 포함 누적 판매액 순입니다.",
    )

view = data.loc[
    data["product"].eq(product)
    & data["quarter"].between(start_quarter, end_quarter)
].copy()

if view.empty:
    st.warning("선택한 상품군과 기간에 표시할 데이터가 없습니다.")
    st.stop()

# 막대 차트와 기간 1위는 선택한 모든 분기의 판매액을 합산한다.
period_sales = (
    view.groupby(["region", "region_scope"], as_index=False)[
        [TOTAL, DUTY_FREE, NON_DUTY_FREE]
    ]
    .sum(min_count=1)
    .set_index("region")
)
major_market_sales = period_sales.reindex(REGIONS)
markets = view.loc[view["region_scope"].eq("market")].copy()

# 겹치지 않는 집계 지역 가운데 양의 판매액이 있는 지역만 순위에 넣는다.
leaders = {}
for label, column in SALES_COLUMNS.items():
    sales = markets[column].where(markets[column] > 0)
    markets[label] = sales.groupby(markets["quarter"]).rank(
        ascending=False, method="min"
    )
    first_place = markets.loc[markets[label].eq(1)]
    leaders[label] = first_place.groupby("quarter")["region"].agg(" · ".join)

leader_table = pd.DataFrame(leaders)
comparable = leader_table.dropna()
changed = comparable[INCLUDED].ne(comparable[EXCLUDED]).sum()

# 기간 1위는 해당 기간의 누적 판매액으로 정한다.
period_markets = period_sales.loc[period_sales["region_scope"].eq("market")]
period_leaders = {}

for label, column in SALES_COLUMNS.items():
    amounts = period_markets[column].where(period_markets[column].gt(0))
    top_amount = amounts.max()
    top_regions = amounts.index[amounts.eq(top_amount)]
    period_leaders[label] = " · ".join(top_regions) or "미집계"

period_title = quarter_label(start_quarter)
if start_quarter != end_quarter:
    period_title += f" ~ {quarter_label(end_quarter)}"
if view["is_provisional"].any():
    period_title += " (잠정치 포함)" if start_quarter != end_quarter else " (잠정치)"

st.subheader(f"{product} · {period_title}")

# 차트 1. 4주차의 melt와 10주차의 비교 막대그래프.
amounts = major_market_sales[[TOTAL, NON_DUTY_FREE]].copy()
totals = period_sales.loc["전체 지역", [TOTAL, NON_DUTY_FREE]].astype(float)
amounts.loc["그 외 지역"] = totals - amounts.sum(min_count=len(REGIONS))
shares = amounts.div(totals.where(totals > 0)).mul(100)

# 주요 시장은 면세점 제외 비중이 큰 순서로, 묶음 지역은 마지막에 표시한다.
ranked_regions = shares.loc[REGIONS, NON_DUTY_FREE].sort_values(
    ascending=False, kind="stable"
)
share_regions = ranked_regions.index.tolist() + ["그 외 지역"]

comparison = (
    shares.rename(columns={TOTAL: INCLUDED, NON_DUTY_FREE: EXCLUDED})
    .rename_axis("지역")
    .reset_index()
    .melt(id_vars="지역", var_name="판매 기준", value_name="비중")
)
comparison["표시 비중"] = comparison["비중"].map(percent_label)

share_fig = px.bar(
    comparison,
    x="비중",
    y="지역",
    color="판매 기준",
    text="표시 비중",
    orientation="h",
    barmode="group",
    labels={"비중": "판매 비중(%)"},
    color_discrete_map=BASIS_COLORS,
    category_orders={"판매 기준": [INCLUDED, EXCLUDED]},
)
share_fig.update_traces(
    textposition="outside",
    textfont=dict(size=14, color="#292922", weight=650),
    marker_line=dict(color="#595953", width=0.7),
    cliponaxis=False,
    hovertemplate="%{y} · %{x:.1f}%<extra>%{fullData.name}</extra>",
)
share_fig.update_xaxes(
    title=None,
    ticksuffix="%",
    range=[0, max(5, min(comparison["비중"].max() * 1.25, 115))],
)
share_fig.update_yaxes(
    title=None,
    categoryorder="array",
    categoryarray=share_regions[::-1],
    autorange=True,
    tickfont=dict(weight=600),
)
share_fig.update_layout(legend_traceorder="reversed")

# 차트 2. 각 지역의 누적 판매액에서 온라인 면세점이 차지하는 비중.
dependence = (
    major_market_sales[[TOTAL, DUTY_FREE]]
    .rename_axis("지역")
    .reset_index()
)
region_totals = dependence[TOTAL].where(dependence[TOTAL].gt(0))
dependence["면세점 판매 비중"] = dependence[DUTY_FREE].div(region_totals).mul(100)
dependence["면세점 판매액(억 원)"] = dependence[DUTY_FREE] / 100
dependence["표시 비중"] = dependence["면세점 판매 비중"].map(percent_label)

dependence_fig = px.bar(
    dependence,
    x="면세점 판매 비중",
    y="지역",
    color="지역",
    text="표시 비중",
    orientation="h",
    category_orders={"지역": REGIONS},
    color_discrete_map=REGION_COLORS,
    custom_data=["면세점 판매액(억 원)"],
)
dependence_fig.update_traces(
    textposition="outside",
    textfont=dict(size=14, color="#292922", weight=650),
    cliponaxis=False,
    hovertemplate=(
        "%{y} · %{x:.1f}%<br>온라인 면세점 판매액 %{customdata[0]:,.2f}억 원"
        "<extra></extra>"
    ),
)
dependence_fig.update_layout(showlegend=False)
dependence_fig.update_xaxes(title=None, ticksuffix="%", range=[0, 110])
dependence_fig.update_yaxes(
    title=None,
    categoryorder="array",
    categoryarray=ranked_regions.index.tolist()[::-1],
    autorange=True,
    tickfont=dict(weight=600),
)

left, right = st.columns([1.15, 1], gap="medium")

with left:
    with st.container(border=True, key="sales_share_card"):
        st.subheader("지역별 판매 비중")
        st.markdown(
            f"누적 판매액 1위 · 면세점 포함 **{period_leaders[INCLUDED]}** "
            f"→ 제외 **{period_leaders[EXCLUDED]}**"
        )
        show_chart(
            share_fig,
            "sales_shares",
            "주요 3개 시장을 면세점 제외 판매 비중이 큰 순으로 표시하며, "
            "그 외 지역은 맨 아래에 표시합니다.",
        )

with right:
    with st.container(border=True, key="sales_channel_card"):
        st.subheader("온라인 면세점 비중")
        st.caption("선택 기간의 각 지역 누적 판매액 대비 온라인 면세점 비중")
        show_chart(
            dependence_fig,
            "sales_duty_free_share",
            "중국·미국·일본의 각 지역 판매액 대비 온라인 면세점 비중입니다.",
        )

# 차트 3. 기간 전체에서 1위가 달라진 횟수와 분기별 순위를 본다.
with st.container(border=True, key="sales_trend_card"):
    st.subheader("분기별 시장 순위")
    if len(comparable):
        st.caption(
            f"면세점 포함·제외에 따라 1위가 바뀐 분기 **{changed}/{len(comparable)}**"
        )

    basis = st.selectbox("순위 계산 기준", [INCLUDED, EXCLUDED], index=1)
    rank_data = markets.loc[
        markets["region"].isin(REGIONS), ["quarter", "region", basis]
    ]
    rank_data = rank_data.sort_values(["region", "quarter"]).rename(
        columns={basis: "rank"}
    )

    trend_fig = px.line(
        rank_data,
        x="quarter",
        y="rank",
        color="region",
        symbol="region",
        markers=True,
        labels={"quarter": "분기", "rank": "집계 지역 중 순위", "region": "지역"},
        color_discrete_map=REGION_COLORS,
        category_orders={
            "quarter": sorted(view["quarter"].unique()),
            "region": REGIONS,
        },
    )
    trend_fig.update_xaxes(title=None, type="category", nticks=8, tickangle=-30)
    trend_fig.update_yaxes(title="순위", autorange="reversed", dtick=1, ticksuffix="위")
    trend_fig.update_traces(
        connectgaps=False,
        line=dict(width=2.5),
        marker=dict(size=8),
        hovertemplate="%{x} · %{y:.0f}위<extra>%{fullData.name}</extra>",
    )
    show_chart(
        trend_fig,
        "sales_rank_trend",
        "선택한 판매 기준으로 주요 세 시장의 분기별 순위를 표시합니다.",
        height=335,
    )

with st.container(border=True, key="sales_conclusion"):
    st.subheader("결론과 해석 한계")
    china_shares = shares.loc["중국"]
    included_leader = period_leaders[INCLUDED]
    excluded_leader = period_leaders[EXCLUDED]

    share_summary = ""
    if china_shares.notna().all():
        share_summary = (
            f"중국의 판매 비중 · 면세점 포함 **{percent_label(china_shares[TOTAL])}** "
            f"→ 제외 **{percent_label(china_shares[NON_DUTY_FREE])}**. "
        )

    if "미집계" in (included_leader, excluded_leader):
        rank_summary = "기준별 누적 판매액 1위를 비교할 수 있는 집계값이 부족합니다."
    elif included_leader == excluded_leader:
        rank_summary = f"누적 판매액 1위는 면세점 포함·제외 기준 모두 **{included_leader}**입니다."
    else:
        rank_summary = (
            f"누적 판매액 1위는 포함 기준 **{included_leader}**에서 "
            f"제외 기준 **{excluded_leader}**로 바뀝니다."
        )

    st.markdown(share_summary + rank_summary)
    if excluded_leader != "미집계":
        st.caption(
            "온라인 면세점 채널이 없는 브랜드라면 "
            "자사 상품군의 면세점 제외 판매액이 큰 지역부터 시장 조사를 시작할 수 있습니다."
        )
    st.caption(
        "**해석 한계** · 지역·상품군별 판매액을 집계한 자료이므로 "
        "개별 브랜드의 예상 매출이나 수익성을 판단하기 어렵습니다."
    )

with st.expander("데이터와 계산 기준"):
    st.caption(SHARE_NOTE)

    other_sales = period_markets.loc[~period_markets.index.isin(REGIONS), TOTAL]
    top_other_regions = other_sales[other_sales.gt(0)].nlargest(5)

    if not top_other_regions.empty:
        names = " · ".join(top_other_regions.index)
        st.markdown(f"**그 외 지역 상위 {len(top_other_regions)}곳** · {names}")
        st.caption(
            "선택 기간·상품군의 면세점 포함 누적 판매액 기준입니다. "
            "아세안·유럽연합 등은 KOSIS 권역 단위입니다."
        )
    else:
        st.caption("그 외 지역에 0보다 큰 판매액이 집계된 곳이 없습니다.")

    st.caption(
        "순위는 서로 겹치지 않는 KOSIS 집계 지역 중 양의 판매액이 있는 지역을 기준으로 합니다. "
        "면세점 제외 판매액은 KOSIS의 ‘면세점 이외’ 공개값입니다. "
        "면세점 판매 비중은 선택 기간의 온라인 면세점 누적 판매액을 "
        "같은 지역의 전체 누적 판매액으로 나눈 값입니다."
    )
