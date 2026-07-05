# 労働力調査ダッシュボード（Streamlit 再現デモ）

e-Stat（政府統計の総合窓口）の労働力調査データを、産業 × 雇用形態 × 性別 × 月次で探索できるダッシュボードです。

Power BI で構築したダッシュボードを実際に触って体験できるよう、メイン画面を Streamlit で再現したデモです。Power BI は公開デモを共有しにくいため、体験用として作成しました。設計の考え方は Power BI 版の記事を参照してください。

- Power BI 版の記事: https://zenn.dev/cool_crocus678/articles/powerbi-labor-force-survey
- データ基盤（dbt × BigQuery）の記事: https://zenn.dev/cool_crocus678/articles/dbt-labor-force-survey

## Power BI 版との違い

- **ドリルスルーは再現していません。** Power BI 版では折れ線のデータ点から詳細ページへ飛べますが、本デモでは雇用形態別の内訳を常時表示する形に簡略化しています。この種のインタラクションを設定だけで実装できるのは Power BI の利点です。
- **データはローカルの CSV です。** Power BI 版は dbt で構築した BigQuery 上のスター・スキーマに接続していますが、本デモは同じ元データの CSV をリポジトリに同梱し、DuckDB で直接 JOIN しています。集計行（産業の合計・非正規計など）を「内訳コードのみを登録したマスタとの INNER JOIN」で除外するロジックは dbt 版と同じです。

## 構成

```
labor-force-streamlit/
├── .streamlit/
│   └── config.toml   # テーマ設定
├── data/
│   └── raw/          # e-StatのCSVとマスタ（変更しない）
├── src/
│   ├── query.py      # DuckDBによるデータ取得・集計
│   └── chart.py      # matplotlibによるグラフ描画
├── app.py            # エントリーポイント
├── requirements.txt
└── packages.txt      # デプロイ環境用の日本語フォント
```

役割ごとにファイルを分け、変更の影響範囲を局所化しています。集計方法を変える場合は `src/query.py`、グラフの見た目を変える場合は `src/chart.py` のみを修正すれば済みます。

## 設計メモ

- **コード列は文字列で読み込む**: 産業・性別などのコードは `01` のように先頭ゼロを持つため、`all_varchar` で読み込みゼロ落ちを防いでいます。
- **集計行の除外**: ファクトには産業の大・中分類の合計や「非正規計」が内訳と混在しています。除外リストを手書きせず、内訳（leaf）のみを登録したマスタとの INNER JOIN で自然に脱落させています。
- **移動平均は SQL のウィンドウ関数**: 月次の人数はストックのため、期間をまたぐ集計は合計ではなく平均を使います。12ヶ月移動平均はウィンドウ関数で計算し、12ヶ月分が揃わない先頭11ヶ月は表示しません。
- **配色**: Power BI 版と同じく、正規＝青系・非正規＝オレンジ系の対応を折れ線・横棒で一貫させています。
- **軸の起点**: 推移を読む折れ線は0起点にせず、量を表す横棒は0起点にしています。

## ローカルでの実行

```bash
pip install -r requirements.txt
streamlit run app.py
```

## データソース

本リポジトリで使用したデータは、e-Stat（政府統計の総合窓口）が公開している労働力調査データです。

- 出典：政府統計の総合窓口（e-Stat） https://www.e-stat.go.jp/
- 利用規約：https://www.e-stat.go.jp/terms-of-use
- 統計名：労働力調査
- 表番号：2-1-2 
- 表題：産業，雇用形態別雇用者数（2013年1月～）-第12～14回改定産業分類による 
- データセットURL：https://www.e-stat.go.jp/dbview?sid=0003074713

## ライセンス

本リポジトリのコードは MIT License です。データの利用については上記 e-Stat の利用規約に従ってください。