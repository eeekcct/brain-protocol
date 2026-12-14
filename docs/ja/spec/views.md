# Extended views — 0.1.0-draft

既存Collection/Pageを使う任意Reader能力。入力の意味を規定し、レイアウト・スクリプト・外部取得は規定しない。未対応は理由付き一覧・メタデータ・安全なリンクへ。認可、ライフサイクル、縮約状態を適用。不明・部分・空・古いを区別。イベント日時欠損を保存更新日で代用しない。

| kind | 入力契約 |
|---|---|
| document | 選択Objectのprimary本文を宣言順 |
| summary | 題と要約。欠損を無断生成しない |
| tree | 選択済みpart_of（子→親）。複数親可、リンクを繰り返しても実体を複製しない |
| calendar | date_fieldと任意history_ofはtimelineと同じ日時・縮約規則。表示タイムゾーンを明示、欠損を省略し範囲表示 |
| route | datasetのWGS84度の緯度経度、datetimeのorder_by。order_by欠損行を除外し件数明示、時刻昇順、同値CSV順。無効・欠損座標で経路を切断、補間なし |
| metric | dataset・field・operation、単一値と単位・範囲 |
| comparison | 型付き表、単位・null・ヘッダー保持 |
| procedure | brain:procedureの工程順 |
| diagram | 許可済み関係の有向グラフ、実行しない |
| kanban | workflow.state優先、なければquestion.state。宣言状態順、その他/不明を別枠 |
| model | assetの宣言モデル媒体、未対応ならメタデータ |
| media | 音声・動画添付。リモート自動取得なし |
| annotation | brain:annotationをProfilesに従って解決 |
| diff | 選択内のleft/right ID・revision。利用可能な許可済みprimaryを比較。現行版で代用しない |
| rollup-chart | datasetのaggregate指定による暦バケット集計（count以外は数値列） |

## 決定的な集計

metricのcountは非null数、他は数値列のsum/min/max/mean。非nullなしはcount=0、他null。countの単位1、他は列単位を継承。平均の平均や異なる単位の混合をしない。meanはsum/count。結果はcountとrows（全入力行）を含む。演算はCSV順の有限binary64、非有限中間/結果を拒否、負のゼロを正規化。絶対値9007199254740991超の整数は数値集計未対応、原本保持。参照Resolverは10万行超を明示拒否し、他Readerは上限を明示できる。

rollup-chart.aggregateはdatetime列time_field、interval(day/month/year)、timezone、field、operation。timezoneは `UTC` または `Asia/Tokyo` のような対応済みの地域形式のIANA識別子とする。ビューまたは射影がUTC以外を指定する場合はmanifestのrequired_featuresに `brain:zoned-rollups-v1` が必要。各時刻を指定地域の現地時刻に変換してから暦で区切り、結果に地域名を含める。未対応の地域はエラーとし、端末の時刻やUTCで代用しない。タイムゾーンデータの規則が結果に影響する場合はその版もキャッシュの識別に含める。YYYY-MM-DD、YYYY-MM、YYYYの昇順、日時欠損は除外数を記録。空期間を作らず日付から完全性を推定しない。各区間はmetric規則。明示的に派生データとして保存しない限り一時結果。参照Resolverはデータを計算する。描画は対象外。GeoJSON、UCUM、glTF、Web Annotation、Vega-Liteの完全互換性は未規定。

## 地図と経路の区切り

map・route・brain:geo-spatialの緯度と経度は、単位degreeの異なる数値列を指定する。0は有効。WGS84で緯度は−90〜90、経度は−180〜180の両端を含む。欠損または範囲外なら点を除外し、経路を切る。CSVの型違反は検証エラーとする。

routeで文字列列を `segment_by` に指定する場合はmanifestに `brain:route-segments-v1` を宣言する。時刻欠損行を除き、時刻順（同時刻はCSV順）に並べてから、隣接する有効な点の区間名が同じで空でない場合だけつなぐ。区間名が欠けた点は単独で表示する。途中で切れた区間は同名でも再接続しない。連続した1回の記録では指定を省略できる。

参照Resolverは `rows`、`missing_time`、時刻による除外後の `missing_coordinates`、`segments` を返す。点はCSVデータ行の0始まりの番号 `row`、`lat`、`lon` を持つ。地図は時刻で絞らずCSV順で各点を単独の区間にする。参照実装の行数上限も適用する。
