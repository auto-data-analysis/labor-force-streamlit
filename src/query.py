"""DuckDBによるデータ取得・集計。

設計方針:
- コード列はすべて文字列（all_varchar）で読み込み、先頭ゼロの欠落（ゼロ落ち）を防ぐ
- 内訳（leaf）コードのみを登録したマスタと INNER JOIN し、集計行（産業の合計・非正規計など）を除外する
- JOIN・集計はSQLに寄せ、UIの選択値はパラメータバインディングで渡す
"""

from pathlib import Path

import duckdb
import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data" / "raw"

FACT_FEMALE_PATH = str(DATA_DIR / "employment_monthly_female.csv")
FACT_MEN_PATH = str(DATA_DIR / "employment_monthly_men.csv")
MASTER_INDUSTRY_PATH = str(DATA_DIR / "master_industry.csv")
MASTER_EMPLOYMENT_PATH = str(DATA_DIR / "master_employment.csv")
MASTER_GENDER_PATH = str(DATA_DIR / "master_gender.csv")
MASTER_MONTH_PATH = str(DATA_DIR / "master_month.csv")

# ファクト（男女2ファイル）をUNIONし、マスタとの INNER JOIN で
# 集計行を落として内訳（leaf）だけを残す共通CTE
_LEAF_CTE = f"""
with fact as (
    select * from read_csv_auto('{FACT_FEMALE_PATH}', all_varchar = true)
    union all
    select * from read_csv_auto('{FACT_MEN_PATH}', all_varchar = true)
),
leaf as (
    select
        g.gender,
        i.industry_large,
        i.industry_mid,
        i.industry_small,
        e.employment_type,
        e.employment_class,
        m.date,
        m.year_month_label,
        try_cast(f.value as double) as value
    from fact as f
    inner join read_csv_auto('{MASTER_INDUSTRY_PATH}',   all_varchar = true) as i
        on f.cat01_code = i.cat01_code
    inner join read_csv_auto('{MASTER_GENDER_PATH}',     all_varchar = true) as g
        on f.cat02_code = g.cat02_code
    inner join read_csv_auto('{MASTER_EMPLOYMENT_PATH}', all_varchar = true) as e
        on f.cat03_code = e.cat03_code
    inner join read_csv_auto('{MASTER_MONTH_PATH}',      all_varchar = true) as m
        on f.time_code = m.time_code
)
"""


# UIの選択値からWHERE句とパラメータを組み立てる
# （「男女計」「全産業」などの未選択は条件を付けない）
def _build_filters(
    gender: str,
    industry_large: str,
    industry_mid: str,
    industry_small: str,
) -> tuple[str, list[str]]:
    conditions = ["value is not null"]
    params: list[str] = []
    if gender != "男女計":
        conditions.append("gender = ?")
        params.append(gender)
    if industry_large != "全産業":
        conditions.append("industry_large = ?")
        params.append(industry_large)
    if industry_mid != "すべて":
        conditions.append("industry_mid = ?")
        params.append(industry_mid)
    if industry_small != "すべて":
        conditions.append("industry_small = ?")
        params.append(industry_small)
    return " and ".join(conditions), params


def get_industry_master() -> pd.DataFrame:
    """産業マスタ（大・中・小の階層）を返す。連動フィルタの選択肢に使う。"""
    query = f"""
    select industry_large, industry_mid, industry_small
    from read_csv_auto('{MASTER_INDUSTRY_PATH}', all_varchar = true)
    """
    return duckdb.sql(query).df()


def fetch_ma_trend(
    gender: str,
    industry_large: str,
    industry_mid: str,
    industry_small: str,
) -> pd.DataFrame:
    """正規・非正規別の雇用者数12ヶ月移動平均を返す。

    月次のストック（人数）は期間をまたぐと合計できないため、
    ならすときは平均（移動平均）を使う。
    直近12ヶ月が揃わない先頭11ヶ月分は除外する。
    """
    where, params = _build_filters(gender, industry_large, industry_mid, industry_small)
    query = f"""
    {_LEAF_CTE},
    monthly as (
        select
            cast(date as date) as date,
            employment_class,
            sum(value) as value
        from leaf
        where {where}
        group by 1, 2
    )
    select date, employment_class, ma12
    from (
        select
            date,
            employment_class,
            avg(value) over w as ma12,
            count(*)   over w as months_in_window
        from monthly
        window w as (
            partition by employment_class
            order by date
            rows between 11 preceding and current row
        )
    )
    where months_in_window = 12
    order by date, employment_class
    """
    return duckdb.execute(query, params).df()


def fetch_latest_breakdown(
    gender: str,
    industry_large: str,
    industry_mid: str,
    industry_small: str,
) -> pd.DataFrame:
    """直近月の雇用形態（小分類）別の内訳を返す。単月なので合計でよい。"""
    where, params = _build_filters(gender, industry_large, industry_mid, industry_small)
    query = f"""
    {_LEAF_CTE}
    select
        year_month_label,
        employment_type,
        employment_class,
        sum(value) as value
    from leaf
    where {where}
      and date = (select max(date) from leaf)
    group by 1, 2, 3
    order by value desc
    """
    return duckdb.execute(query, params).df()
