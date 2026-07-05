"""matplotlibによるグラフ描画。

配色はPower BI版と同じ対応を保つ:
正規＝青系、非正規＝オレンジ系（補色）。
折れ線は推移を読むため0起点にせず、横棒は量を表すため0起点にする。
"""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

# 折れ線用（濃）：細い線でもコントラストを保つ
COLOR_REGULAR_LINE = "#3A6EA5"  # 正規（青系）
COLOR_NON_REGULAR_LINE = "#D9822B"  # 非正規（オレンジ系）

# 横棒用（明）：面積が大きいため明るいトーンでも読める
COLOR_REGULAR_BAR = "#9DB7F9"  # 正規（青系）
COLOR_NON_REGULAR_BAR = "#FFA66D"  # 非正規（オレンジ系）

COLOR_GRID = "#DDDDDD"
COLOR_TEXT = "#404040"

REGULAR = "正規の職員・従業員"
NON_REGULAR = "非正規の職員・従業員"

_CLASS_COLORS_LINE = {REGULAR: COLOR_REGULAR_LINE, NON_REGULAR: COLOR_NON_REGULAR_LINE}
_CLASS_COLORS_BAR = {REGULAR: COLOR_REGULAR_BAR, NON_REGULAR: COLOR_NON_REGULAR_BAR}
_CLASS_LABELS = {REGULAR: "正規", NON_REGULAR: "非正規"}


def _set_japanese_font() -> None:
    """日本語フォントを設定する。"""
    import os

    import matplotlib.font_manager as fm

    # フォントファイルを直接指定（Linux・デプロイ環境用）
    font_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    ]
    for path in font_paths:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            prop = fm.FontProperties(fname=path)
            plt.rcParams["font.family"] = prop.get_name()
            return

    # フォールバック：フォント名で検索（Windows・Mac環境用）
    candidates = ["Noto Sans CJK JP", "Meiryo", "Hiragino Sans", "IPAexGothic"]
    available = {f.name for f in fm.fontManager.ttflist}
    for font in candidates:
        if font in available:
            plt.rcParams["font.family"] = font
            return


def _strip_axes(ax: plt.Axes) -> None:
    """データインク比を上げるため、枠線・目盛り線を落とす。"""
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, colors=COLOR_TEXT)


def ma_trend_chart(df: pd.DataFrame) -> plt.Figure:
    """正規・非正規の12ヶ月移動平均の折れ線。"""
    _set_japanese_font()
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=150)

    for cls, group in df.groupby("employment_class"):
        color = _CLASS_COLORS_LINE.get(cls, COLOR_TEXT)
        ax.plot(group["date"], group["ma12"], color=color, linewidth=2)
        # 凡例の代わりに線の右端へ直接ラベルを置き、視線の移動を減らす
        last = group.iloc[-1]
        ax.annotate(
            _CLASS_LABELS.get(cls, cls),
            xy=(last["date"], last["ma12"]),
            xytext=(8, 0),
            textcoords="offset points",
            color=color,
            fontsize=11,
            va="center",
        )

    _strip_axes(ax)
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.6)

    from matplotlib.ticker import MaxNLocator

    ax.yaxis.set_major_locator(MaxNLocator(nbins=6))

    ax.margins(x=0.02)
    # 推移（傾きと位置）を読む折れ線なので、あえて0起点にしない
    ax.set_ylim(auto=True)
    ax.text(
        0,
        1.04,
        "(万人)",
        transform=ax.transAxes,
        ha="right",
        color=COLOR_TEXT,
        fontsize=10,
    )
    fig.tight_layout()
    return fig


def breakdown_bar_chart(df: pd.DataFrame) -> plt.Figure:
    """雇用形態（小分類）別の内訳横棒。項目名が長いため横棒にする。"""
    _set_japanese_font()
    plot_df = df.sort_values("value")  # barhは下から積むので昇順にする
    fig_height = max(2.5, len(plot_df) * 0.5)
    fig, ax = plt.subplots(figsize=(9, fig_height), dpi=150)

    colors = [
        _CLASS_COLORS_BAR.get(cls, COLOR_TEXT) for cls in plot_df["employment_class"]
    ]
    bars = ax.barh(plot_df["employment_type"], plot_df["value"], color=colors)
    ax.bar_label(
        bars,
        labels=[f"{v:,.0f}" for v in plot_df["value"]],
        padding=4,
        color=COLOR_TEXT,
        fontsize=10,
    )

    _strip_axes(ax)
    ax.set_xticks([])  # 値は棒に直接ラベルするため、x軸目盛りは省く
    ax.set_xlim(0, plot_df["value"].max() * 1.12)  # 量を表す横棒は0起点
    ax.text(
        0.96,
        1.06,
        "(万人)",
        transform=ax.transAxes,
        ha="right",
        color=COLOR_TEXT,
        fontsize=10,
    )
    fig.tight_layout()
    return fig
