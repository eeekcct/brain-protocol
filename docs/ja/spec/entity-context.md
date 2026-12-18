# 対象・構成・本人の履歴 — 0.1.0-draft

## 分野をまたいで同じ対象を参照する

後から同じものとして参照したい対象はすべて実体になり得る。購入、活動、知識、プロジェクト、創作を通じて同じ対象には同じ安定したIDを使う。対象の項目にはそれ自体の説明を置く。誰に何が起きたか、特定のシステムが何で構成されていたかは個別の記録に残す。読み手はそれらをまとめて表示できる。対象への転記は不要。

[実体グラフ](entity-graph.md)の `brain:entity.data.kind` は自由に拡張できる。該当する場合は `person`、`organization`、`place`、`product-model`、`item`、`service`、`tool`、`software`、`technology`、`language`、`book`、`media-title`、`character` などを再利用する。`food`、`qualification`、`ocean:phenomenon` も有効。特定の施設は `place`、運営者は `organization` とする。定期開催の祭りと、ある日にその祭りを訪れた出来事は区別する。名前の一致、言及、分類だけでは同一性を確定できない。

既存のプロジェクト、作品、素材はそのIDを直接使う。その他の対象は通常、concept のIDと実体プロフィールを使う。`summary` に対象の説明を置き、根拠のある範囲で[属性・根拠・Webリンク](reference-details.md)を加える。本人の使用、購入金額、好み、特定の構成での数量や集計結果は、対象の共通の説明から分ける。既存のCore型で表せる対象に空の重複項目を作らない。

## 任意機能

以下の規則を使うには `brain:entity-context-v1` と `brain:entity-graph-v1` を宣言する。kind の語彙追加だけなら追加宣言は不要。取引総額や個体の所有権移転など、既存のグラフ規則も引き続き適用する。

- 同じオブジェクトに `brain:entity` と `brain:event` を併記してはならない。`item` は独立して追跡する一個体。修理、割り当て、交換、個別履歴など、識別が必要な場合だけ個体を分ける。モデルが判明した場合だけ `brain:instance-of` を使う。数量3を表すためだけに個体IDを3つ作らない。
- プロジェクト、作品、素材は直接 `brain:properties` を持てる。対応機能を宣言すれば属性ごとの根拠も持てる。これらの型には実体プロフィールを付けない。
- 次の役割は同じBrain内でリダイレクト解決後の正規IDに適用する。以下の役割と `brain:item` について自己参照と同一発信元内の（役割、正規参照先）の重複を拒否する。Brain間の役割は増えない。[関係の根拠](linked-graph.md)は独立した任意機能。

| 役割 | 発信元 → 参照先 | 意味 |
|---|---|---|
| `brain:provider` | service、tool、software、project → organization、person | 提供元 |
| `brain:implemented-in` | service、tool、software、project → language、technology | 実装言語・技術 |
| `brain:located-in` | place、organization → place | 所在地 |

販売者と構成の役割にも自己参照と重複の禁止を適用する。これらの役割には[製品](extensions/products.md)または[取引](extensions/transactions.md)の該当する拡張が必要。

## 数量

同じBrain内の `brain:component` と、購入・販売・譲渡の `brain:item` に限り `quantity` を指定できる。1〜9007199254740991のJSON整数とし、実体の kind が `item` の場合は指定するなら1のみ。省略は不明を意味する。省略値を1とみなす、重複した役割から個数を推定する、異なる構成間の個数を合算する、取引総額を各明細に複製することを禁止する。個数以外の計測量は単位付きの属性やデータセットを使う。

同じ製品を参照する購入記録と構成記録の例を示す。

```json
{"type":"brain:item","target":"board","quantity":2}
```
```json
{"type":"brain:component","target":"board","quantity":3}
```

購入数と組み込み数は独立している。数を変更したらその関係の発信元を改訂する。[可搬索引](index.md)は根拠を `qualified: true` に置き換えた場合も数量を保持する。メタデータは元の情報と同じ機密性で扱う。グラフ探索と任意の隣接索引は構造だけを扱う。数量は発信元か検証済みメタデータから取得する。

文脈による絞り込みは[グラフクエリ](query/graph.md)を参照。

## 導入と例

未宣言時に新しい役割と同じ名前があっても意味を推定せず、数量フィールドは無効とする。有効化前に既存名との衝突、実体と出来事の混在、リダイレクト後の重複を確認する。参照比較器は暗黙の役割変更と機能の取り外しを拒否する。元の記録、改訂、根拠、個体の同一性を保持する。製品への参照、日付、販売者、数量は根拠が得られるまで不明のままにする。機材一覧から購入を推定しない。
