from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data"
RAW_CSV = DATA_DIR / "kosis_overseas_sales_raw.csv"
CLEAN_CSV = DATA_DIR / "kosis_overseas_sales_clean.csv"

REGION_COLUMNS = ["region_level_1", "region_level_2", "region_level_3"]
PRODUCT_COLUMNS = ["product_level_1", "product_level_2"]
SALES_COLUMNS = {
    "계": "total_sales_million_krw",
    "면세점": "duty_free_sales_million_krw",
    "면세점 이외": "non_duty_free_sales_million_krw",
}
TOTAL, DUTY_FREE, NON_DUTY_FREE = SALES_COLUMNS.values()


def read_raw_data():
    try:
        return pd.read_csv(RAW_CSV, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(RAW_CSV, encoding="cp949")


def percentage(numerator, denominator):
    valid_denominator = denominator.where(denominator > 0)
    return (numerator / valid_denominator * 100).round(6)


def main():
    # 분기 열을 세로로 펼치고, 판매유형 세 가지를 금액 열로 옮긴다.
    raw = read_raw_data().rename(columns={
        "지역별(1)": "region_level_1",
        "지역별(2)": "region_level_2",
        "지역별(3)": "region_level_3",
        "상품군별(1)": "product_level_1",
        "상품군별(2)": "product_level_2",
        "판매유형별(1)": "sales_type",
    })
    quarter_columns = raw.filter(regex=r"^\d{4}\.[1-4]/4(?:\s+p\)?)?$").columns

    long = raw.melt(
        id_vars=[*REGION_COLUMNS, *PRODUCT_COLUMNS, "sales_type"],
        value_vars=quarter_columns,
        var_name="quarter_label",
        value_name="sales_million_krw",
    )
    long["quarter"] = long["quarter_label"].str.replace(
        r"^(\d{4})\.([1-4])/4.*", r"\1Q\2", regex=True
    )
    long["is_provisional"] = long["quarter_label"].str.contains(r"\bp\)?$")
    long["sales_million_krw"] = pd.to_numeric(long["sales_million_krw"]).astype("Int64")

    sales = long.pivot(
        index=["quarter", "is_provisional", *REGION_COLUMNS, *PRODUCT_COLUMNS],
        columns="sales_type",
        values="sales_million_krw",
    ).rename(columns=SALES_COLUMNS).reset_index()
    sales.columns.name = None

    # 전체 합계와 지역 소계를 표시해 겹치는 지역끼리 순위를 매기는 일을 막는다.
    region_paths = sales[REGION_COLUMNS].drop_duplicates()
    subtotal_paths = set()
    for first, second, third in region_paths.itertuples(index=False, name=None):
        if second != "소계":
            subtotal_paths.add((first, "소계", "소계"))
        if third != "소계":
            subtotal_paths.add((first, second, "소계"))

    def region_scope(path):
        if path[0] == "합계":
            return "total"
        if path in subtotal_paths:
            return "subtotal"
        return "market"

    sales["region_scope"] = [
        region_scope(path)
        for path in sales[REGION_COLUMNS].itertuples(index=False, name=None)
    ]
    sales["region"] = (
        sales["region_level_3"].replace("소계", pd.NA)
        .fillna(sales["region_level_2"].replace("소계", pd.NA))
        .fillna(sales["region_level_1"])
        .replace("합계", "전체 지역")
    )
    sales["product"] = sales["product_level_2"].where(
        sales["product_level_2"] != "소계", sales["product_level_1"]
    ).replace({"합계": "전체 상품", "서 적": "서적", "기 타": "기타"})

    # 판매유형별 비중의 분모는 같은 분기·상품군의 전체 지역 판매액이다.
    keys = ["quarter", *PRODUCT_COLUMNS]
    totals = sales.loc[
        sales["region_scope"] == "total", [*keys, TOTAL, NON_DUTY_FREE]
    ].rename(columns={
        TOTAL: "market_total",
        NON_DUTY_FREE: "market_non_duty_free",
    })

    sales = sales.merge(totals, on=keys, how="left", validate="many_to_one")
    sales["total_market_share_pct"] = percentage(sales[TOTAL], sales["market_total"])
    sales["non_duty_free_market_share_pct"] = percentage(
        sales[NON_DUTY_FREE], sales["market_non_duty_free"]
    )
    sales["duty_free_share_of_region_sales_pct"] = percentage(sales[DUTY_FREE], sales[TOTAL])

    output_columns = [
        "quarter", "is_provisional", "region", "region_scope", *REGION_COLUMNS,
        "product", *PRODUCT_COLUMNS, *SALES_COLUMNS.values(),
        "total_market_share_pct", "non_duty_free_market_share_pct",
        "duty_free_share_of_region_sales_pct",
    ]
    sales.to_csv(CLEAN_CSV, columns=output_columns, index=False, encoding="utf-8-sig")
    print(f"전처리 완료 · {len(sales):,}행 · {CLEAN_CSV.relative_to(DATA_DIR.parent)}")


if __name__ == "__main__":
    main()