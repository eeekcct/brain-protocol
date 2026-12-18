# 任意のビューの意味

既存Collection/Pageを使う任意Reader能力。入力の意味を規定し、レイアウト・スクリプト・外部取得は規定しない。未対応は理由付き一覧・メタデータ・安全なリンクへ。認可、ライフサイクル、縮約状態を適用。不明・部分・空・古いを区別。イベント日時欠損を保存更新日で代用しない。

| View kind | 意味と対象 |
|---|---|
| list | 汎用一覧。常にフォールバック可能 |
| graph | 対象と参照関係。許可済みノードのみ |
| timeline | 指定の日時fieldがあるObjectを並べる |
| bookshelf | workだけを棚へ表示。作品・版・章の順序を維持 |
| table | datasetの型付き列と行を表示 |
| chart | datasetの x/y列を用いて可視化。数値単位を保持 |
| map | datasetの緯度・経度列で点を表示（WGS84度）。経路はrouteを使用 |
| gallery | assetとcover/attachmentの対応画像を表示 |

viewsは順序付きの `{kind,label,...}`。任意の安定idは同一collection内で一意。table/chart/mapにはdataset ID、chartにはx/y、mapにはlatitude/longitudeを指定する。指定datasetはquery結果に含まれる必要がある。timelineには date_field と任意の history_of（対象ID）。[Compaction](../compaction.md)の保持範囲に従う。対応していないviewは一覧に戻り、理由を表示する。表示ヒントにレイアウト、UI色、画面遷移、特定アプリの識別子は含めない。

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

指標と暦集計には[集計クエリ](../query/aggregates.md)を適用する。

## 地図と経路の区切り

map・route・brain:geo-spatialの緯度と経度は、単位degreeの異なる数値列を指定する。0は有効。WGS84で緯度は−90〜90、経度は−180〜180の両端を含む。欠損または範囲外なら点を除外し、経路を切る。CSVの型違反は検証エラーとする。

routeは文字列型の列を `segment_by` に指定できる。未対応の閲覧側はその経路を線で結んではならない。理由を示して個々の点を表示してよい。時刻欠損行を除き、時刻順（同時刻はCSV順）に並べてから、隣接する有効な点の区間名が同じで空でない場合だけつなぐ。区間名が欠けた点は単独で表示する。途中で切れた区間は同名でも再接続しない。連続した1回の記録では指定を省略できる。
