# 関係とグラフ探索 — 0.1.0-draft

## 意味を持つ関係

次の有向関係を使う場合は `brain:entity-graph-v1` と `brain:relation-types-v1` を宣言する。未宣言の同名の関係は意味を解釈せず保持する。有効化前に既存の同名関係を点検する。保守的な比較器は暗黙の再解釈と機能削除を拒否する。Core の関係形式、逆引き、転送解決、絞り込みを使う。各役割は異なる対象に繰り返し指定できる。転送を解決してから両端を検証し、自己参照を拒否する。

「タイトル」は work または kind が media-title、book の実体。実体の種類はプロフィール、それ以外の型は Core の型を指す。

| 役割 | 発信元 → 対象 | 意味 |
|---|---|---|
| `brain:based-on` | work → タイトル | 創作の原作。単なる言及は含まない |
| `brain:lead` | work → character または person | 主役・中心人物 |
| `brain:character-of` | character → タイトル | 他作品への登場とは独立した所属元 |
| `brain:about` | work、concept、record、claim、experience、project → 現存する対象 | 実質的な解説・主題 |
| `brain:uses` | project → technology、service、tool、project、asset | プロジェクトで実際に使用。候補・個別の使用履歴は除く |
| `brain:lists` | organization または collection → タイトル | 一覧への掲載。著作・制作・視聴を意味しない |

共起・名前・表示タグ・間接経路から役割を推定しない。複数の主役と原作の組み合わせも推定しない。不明な関係には通常の参照を使う。一覧への所属や使用回数は自動変更しない。

## 関係ごとの根拠

`brain:entity-graph-v1` と `brain:edge-evidence-v1` を宣言する。各関係に `evidence` を付けられる。Core と同じ出典・版・保持規則に従う `provenance` は必須。以下は任意。

- `confidence` は low、medium、high。記録者による確度。確認状態・主張の種類とは独立し、未指定は不明。
- `valid_from` を含み `valid_until` を含まない。オフセット付き RFC 3339 の時点を厳密に比較する。開始は終了より前。片側のみの指定も可能。未指定の側は絞り込まず、期間を推定しない。
- `condition` は空白だけでないテキスト。データとして保持し、実行や自動判定をしない。

根拠付きの役割と転送解決後の対象の組は同じ発信元で一意とする。異なる期間や独立した異論は別の主張・出来事に分ける。根拠は当該関係にだけ属する。変更時は発信元の版を進め、履歴・出典を保持する。異論がある関係も確認できるようにする。

構造の探索では全関係を保持し、該当行に整列した `qualified_roles` を付ける（空なら省略）。方向に従って発信元の正本を検証し、詳細を取得する。索引では根拠全体を `"qualified":true` に置換し、正本ではこの印を禁止する。経路や根拠欄の欠如から事実を推定しない。循環禁止など構造上の制約は維持する。使用集計では根拠付きの機器の役割も確認済みの観察または申告で、条件がなく、期間指定時には出来事の正確な時刻が期間内であることを要求する。満たさないものは未確認として数える。

`python tools/neighborhood.py examples/linked-graph editor --edge brain:uses language --at 2025-06-01T00:00:00Z` は根拠と期間内かどうかを返す。判定対象は時点だけである。`--at` がRFC 3339の時点として不正な場合はエラーとする。

## 経路探索

時系列順の一段探索とは独立した任意操作。アクセス権を確認した不変の単一スナップショットを使用する。始点と任意の終点は有効かつ最新の正規 ID に解決し、解決できなければエラーとする。外部リンクは辿らない。

幅優先で探索し、正規 ID の初回発見時に訪問済みにする。方向は out、in、both（既定。out が先）。方向ごとに正規の隣接 ID でまとめ、ASCII 昇順で辿る。両端とも有効で最新の対象だけを使う。役割指定時は一つ以上が一致すること。役割は全件を整列し、根拠付きの印、直前の ID（`via`）、そこから見た方向、深さを返す。経路を直接の関係に変換しない。

深さは 0〜32（既定 2）、始点を含む訪問数は 1〜100000（既定 1000）、除外・重複を含む調査グループ数は 1〜1000000（既定 10000）。上限を超える前に止める。`start`、`scanned`、`coverage` と次の結果を返す。

- 終点なしの場合は、始点を除く発見順の `items`。
- 終点ありの場合は最初の最短経路を移動順の `path` で返す。始点と同じなら空配列。指定範囲を調べ終えて見つからない場合だけ null。
- 予算で打ち切る場合は `partial` とし、発見済みの items を残すか path を省略する。他は指定範囲内で `complete`。欠損や検証失敗はエラー。

## 任意の隣接索引

Brain の外部に置く再生成可能な順引き・逆引き用ディレクトリ。元のマニフェストを変更せず、他のリーダーへの対応を必須にしない。アクセス可能範囲を分離し検証した索引付きまたはページ形式の公開単位から作る。呼び出し側は信頼できる記述子の SHA-256 をリポジトリ、スナップショット、権限範囲に結び付ける。データ自身が主張する値だけを信用しない。全件検証後に公開し、元の内容や権限範囲が変わったら再生成する。範囲名だけではアクセス制御にならない。

- `graph-index.json` は[スキーマ](../../../schema/graph-index.schema.json)に従い最大 512 KiB。生バイトを指定ハッシュ、brain をマニフェスト ID、manifest_sha256 を brain.json の生バイト、scope を呼び出し元の範囲と照合する。分割索引またはメンバーページを通して各正本のハッシュも固定する。
- 派生ディレクトリ下の[ページ木](paging.md)を使う。ルートは ID を鍵にした adjacency マップ。最新の有効な ID とそこに解決する転送を各1件格納する。転送は id と target、通常は id と in、out のみ。各方向は最大16行の配列または edges 計数列の参照。各行の重みは1。経路探索と同じグループ化と順序を使い、正規の隣接 id、重複なしの昇順の roles、必要なら qualified_roles を持たせる。
- 全件検証では全行を再計算し、欠落・重複・順序・転送も比較する。部分読み出しでは触れたページをすべて検証する。正規 ID と一方向を指定し、0 始まりの offset と 1〜100 の limit で id、direction、total、items、next_offset（末尾は null）を返す。固定ハッシュ、ID、方向が変われば位置を再利用しない。破損・範囲不一致・欠損は明示的な失敗か同じ版の検証済み経路に切り替える。
- 生成と全件検証にはグラフ全体が必要。部分読み出しではマニフェストと記述子、該当範囲のページだけを読む。探索上限は論理的な作業量に適用し、通信やメモリ上の全件展開の費用は別途考慮する。

## Brain間参照

`brain:external-links-v1` と `brain:entity-graph-v1` を宣言する。実体のある任意の参照元にバージョン1のプロファイル `brain:external-links` を付与できる。`data.links` の各要素に、別のBrainのID（`brain`）、対象の正確なID（`target`）、正の `revision`、対象の object.json の生バイト列のSHA-256（小文字の `sha256`）、`type` を必須とする。固定するのはメタデータのみ。シリアライズの変更でもハッシュの更新が必要になる場合がある。(brain, target, type) の組は重複不可。異なるBrainの同名IDは別々の対象を指す。

`references`、`related_to`、または参照元が宣言し型の条件を満たす上記の役割を使う。任意の `evidence` は参照元Brainの規則に従い、出典のIDもその中で解決する。ローカル検証は別のBrainにアクセスせず宣言と形式を調べる。このプロファイルをローカル索引・探索・利用集計・所属判定に含めない。共有用の投影に非公開リンクの情報を出さない。

解決には、指定した変更不能な公開単位への個別の明示的なアクセス許可が必要。IDを場所として解釈したり、リポジトリを自動探索したり、リダイレクトの追跡や再帰的な解決をしたりしない。対象情報を表示する前に、接続先のmanifestのID、有効かつ最新の対象ID、版、ハッシュを検証する。役割付きなら接続先も実体グラフに対応し、両端の型が適合することを要する。リンクから本文・添付・他のオブジェクトへの権限は生じない。成功時は `resolved` とタイトル、型を返す。許可なし・検証失敗・アクセス不能の場合は対象の詳細を含めず `unavailable` とし、全体を `partial` とする。別の版やローカルの同名対象で代用しない。

## 参照実装の実行例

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
