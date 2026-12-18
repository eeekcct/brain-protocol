# 閲覧アプリとアダプターの例

参考資料。作成者、閲覧アプリ、アダプターが各自で選ぶ実装例。

## 読書位置と章のまとめ方

読書位置は閲覧側で管理する。Brain・作品・版・章のIDに、必要に応じて段落ハッシュ・出現順・見出しを組み合わせる。外部参照は対象IDとrevision、作品内の章は宣言済みパスと検証した本文の同一性を確認する。タグだけの変更で位置を失う必要はない。復元できない場合や本文を取得できない場合は理由を示す。

一括取込では上限を設けて複数の章をまとめることを推奨する。参照実装の `pack_chapters` は128 KiBを目安とし、次の章を足すと超える場合は新しいファイルを始める。単独で超える章は512 KiBまで1ファイルにする。これを超える入力は切り捨てずに拒否する。登録前に明示的に分割するか、独立した記録として扱う。新版では変更のない範囲を共有し、新規部分だけをまとめる。登録済みの版の詰め直しは移行レビューの対象。

## ローカル検索と作品のラベル

`tools/recipes/local_search.py` の例は取得済みの行だけを対象にする。正規化・検索・ラベルの解釈はコレクションのクエリや網羅性を変更しない。

## 索引とキャッシュの実装例

更新確認は起動・明示refresh・制限付き周期などReaderの責務。タブ切替やローカル検索で毎回通信する必要はない。並行要求を集約し、再試行・並列度を制限してrate limitを尊重し、古い/不完全な結果を明示する。認可はキャッシュ再利用に優先し、hash一致はアクセス許可でない。

参照生成器はASCII IDのSHA-256を使い、既定は初期単一shard、任意で1/2桁の16進prefix。上限超過時は次のhash桁で再帰分割し、過去の生成分割境界を維持して通常削除で無関係なshardを結合しない。既定512KiB、単一entryが超過したら打切りせず拒否。分割アルゴリズム自体は規定しない。Writerがサイズ・件数を選べる。Readerは資源上限を明示し、黙って打ち切らず分割または索引省略を選ぶ。スキーマ上限は4096 shard、各10万entry。実装は小さい上限を明示できる。

参照実装は既定で対象となる全ての名前付きオブジェクト射影を処理する。`--no-catalogs` で全体索引だけを生成できる。`resolve_projection` はあればカタログを直接利用する。`read_catalog` は追加のメタデータも返し、`read_object` は現行の項目を取得する。`filter_catalog` はローカル検索と型による絞り込みの例。分かち書き・正規化・順位付け・ページ分割・描画は実装側で決める。クエリで指定した完全一致の意味は維持する。

参照生成器の `--split-inactive` はactiveとredirectを先に、archivedとsupersededを後に置く。上限超過時はSHA-256のビット単位で分け、同じ方式の既存境界を残す。prefix長は0とする。方式変更時は再分割される場合がある。通常のv1 descriptorを使う。参照実装の `read_preview` は全件が偶然含まれていても部分結果を返す。通信の時間測定や画面の描画は含まない。

`tools/build_index.py ROOT [--prefix-length 0|1|2] [--max-shard-bytes N]` はローカルのステージング領域用。検証器は正本と照合し、shard plannerは同一repositoryの明示確認とBrain ID/version一致を条件に再利用/取得候補を計算する。呼出側が認可・キャッシュバイトを検査し、ネットワーク同期は実装しない。通信、API制限、条件付き要求、batch、archive取得、Git差分APIはadapterの選択。

## Adapter設計の参考（非規範）

- [OCI content descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md)のサイズ・digest原則を採用するがOCI包装形式は採用しない。
- [HTTP caching (RFC 9111)](https://www.rfc-editor.org/rfc/rfc9111.html)の検証と鮮度の分離を参考にする。条件付き要求は認可範囲を超えた再利用許可ではない。
- [GitHub API best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)を参考に、要求数・条件付き検証・rate limitを管理。manifestと既知index path取得の前に全tree列挙は不要だが固定snapshot内の通常ファイル/path安全性は検証する。通常ファイル探索のtree列挙は遅延可能。Git commit IDはsnapshot固定用で宣言hashの代用でない。検証前にBOM除去、改行正規化、JSON再直列化をしない。

取得、ローカルキャッシュ、解析、view解決を分離。索引で基本検索・入口・collection所属・Object射影を解決し、全版/省略項目は正本を遅延取得する。要求を集約し、選択済み射影が必要とするまでdatasetを取得しない。任意先読みをナビゲーション必須にしない。

索引から所属と分類markerを取得し、認可済みmetadataで階層とquery所属をローカル解決する。分類別ファイルや本文の追加取得を要求しない。

公開時の検証を終えた認可済みの固定スナップショットでは、参照Resolverはオブジェクト射影に全体索引を検証して使い、派生依存の循環や古さをメタデータで確認する。データセット表示ではさらに所属条件と列を検査し、選択した正本と索引の一致を確かめ、宣言されたCSVを公開側と同じ規則で読む。ハッシュの対象はobject.jsonだけなので、CSVも必ず同じスナップショットから取得する。索引が壊れていればエラーとする。索引がない場合と公開時は全件検証を行う。

## グラフの参照ツール

[参照実装](../../../tools/neighborhood.py)は公開時検証済みで全体を読む権限がある固定データを対象とし、権限ごとの分離は呼び出し側が行う。検証した flat 索引、または flat / paged のオブジェクトヘッダから隣接表を一度作る。必要なデータの欠落はエラー。索引利用時は関係の根拠、[対象の詳細](../spec/reference-details.md)の取得時に正本を追加で読む。自動同定、認可、所有推定、UI は実装範囲外。[架空例](../../../examples/entity-graph)・[試験](../../../conformance/tests/test_entity_graph.py)を参照。

`python tools/neighborhood.py examples/linked-graph editor --edge brain:uses language --at 2025-06-01T00:00:00Z` は根拠と期間内かどうかを返す。判定対象は時点だけである。`--at` がRFC 3339の時点として不正な場合はエラーとする。

下記の解決処理は呼び出し側が全件読み取りを許可したディレクトリ全体を検証する。ネットワーク上の自動探索は行わない。一時索引の例では手元でハッシュを生成・検証する。Readerには信頼できるハッシュを別途渡す。

```sh
python tools/graph.py search examples/linked-graph studio --goal lin
python tools/neighborhood.py examples/linked-graph editor --edge brain:uses language --at 2025-06-01T00:00:00Z
python tools/external_links.py examples/linked-graph manual --mount linked-catalog examples/linked-catalog
tmp=$(mktemp -d)
cp -R examples/linked-graph "$tmp/source"
python tools/build_index.py "$tmp/source"
pin=$(python tools/graph.py build "$tmp/source" --index "$tmp/derived")
python tools/graph.py verify "$tmp/source" --index "$tmp/derived" --digest "$pin"
python tools/graph.py window "$tmp/source" tide --index "$tmp/derived" --digest "$pin"
```

[架空の時計の例](../../../examples/reference-details/objects/clock/object.json)には条件付きの重量、内部の説明書を引用した属性、個別出典のない属性がある。グラフの参照実装は主本文のファイル宣言、リンク、値とその根拠を返す。外部ページにはアクセスしない。

```sh
python tools/validate.py examples/reference-details
python tools/neighborhood.py examples/reference-details clock --details
```

## 参照実装の取得上限

表は既定100行、要求上限1万行。集計・地図・経路の参照実装は10万行を上限とする。経路の返り値は`rows`, `missing_time`, `missing_coordinates`, `segments`。座標欠損は日時が有効な行を対象に数える。各点は0始まりのデータ行番号 `row`、`lat`、`lon` を含む。地図ではCSV順に1点ずつ区切り、時刻で除外しない。
