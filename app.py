"""労働力調査ダッシュボード（Power BI版のStreamlit再現デモ）。

Power BI で構築したダッシュボードのメイン画面を再現したもの。
Power BI 版のドリルスルー（データ点→詳細ページ）は再現せず、
雇用形態別の内訳を常時表示する形に簡略化している。
"""

import streamlit as st

from src import chart, query

st.set_page_config(page_title="労働力調査ダッシュボード", layout="wide")

st.title("雇用者数の推移（正規・非正規）")
st.caption(
    "産業 × 雇用形態 × 性別 × 月次の雇用者数。"
    "出典：政府統計の総合窓口（e-Stat）労働力調査"
)

# --- サイドバー：フィルタ ---------------------------------------------
industry_master = query.get_industry_master()

with st.sidebar:
    st.header("フィルタ")

    # 性別は選択肢が少ないため、最初から選択肢が見えるラジオボタン
    gender = st.radio("性別", ["男女計", "男", "女"], horizontal=True)

    # 産業は項目が多いため、産業→内訳の連動ドロップダウン
    industry_large = (
        "全産業"  # 大分類は実質2択のためフィルタから外し、常に全体を対象にする
    )

    mid_options = ["すべて"] + sorted(industry_master["industry_mid"].unique().tolist())
    industry_mid = st.selectbox("産業", mid_options)

    small_master = industry_master
    if industry_mid != "すべて":
        small_master = small_master[small_master["industry_mid"] == industry_mid]
    small_options = ["すべて"] + sorted(
        small_master["industry_small"].unique().tolist()
    )
    industry_small = st.selectbox("産業（内訳）", small_options)

# --- データ取得 -------------------------------------------------------
trend_df = query.fetch_ma_trend(gender, industry_large, industry_mid, industry_small)
breakdown_df = query.fetch_latest_breakdown(
    gender, industry_large, industry_mid, industry_small
)

if trend_df.empty:
    st.warning("選択した条件に該当するデータがありません。")
    st.stop()

# --- 文脈ラベルとKPI --------------------------------------------------
# いま選ばれている一番細かい産業を拾う（Power BI版のドリル文脈ラベルに相当）
if industry_small != "すべて":
    industry_label = industry_small
elif industry_mid != "すべて":
    industry_label = industry_mid
else:
    industry_label = industry_large
st.subheader(f"{gender}・{industry_label}")

latest_month = breakdown_df["year_month_label"].iloc[0]
latest_total = breakdown_df["value"].sum()
non_regular = breakdown_df.loc[
    breakdown_df["employment_class"] == chart.NON_REGULAR, "value"
].sum()

col1, col2 = st.columns(2)
col1.metric(f"雇用者数（{latest_month}）", f"{latest_total:,.0f}万人")
col2.metric(f"非正規比率（{latest_month}）", f"{non_regular / latest_total:.1%}")

# --- グラフ -----------------------------------------------------------
st.markdown("#### 雇用者数の推移")
st.caption("※グラフは12ヶ月移動平均")
st.pyplot(chart.ma_trend_chart(trend_df))

st.markdown(f"#### 雇用形態別の内訳（{latest_month}）")
st.pyplot(chart.breakdown_bar_chart(breakdown_df))

st.caption(
    "Power BI 版では、折れ線のデータ点からのドリルスルーで"
    "この内訳を詳細ページとして表示しています。"
)
