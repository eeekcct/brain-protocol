# 製品と構成

`failure` または次の役割には `brain:products-v1` と `brain:entity-graph-v1` を宣言する。故障には1件以上の `brain:item` が必要。自由語彙の種別名だけでは拡張を有効化しない。

| 役割 | 発信元 → 対象 |
|---|---|
| `brain:instance-of` | 個体 `item` → 製品型 `product-model` 最大1件 |
| `brain:manufacturer` | 製品型 → 組織 `organization` |

構成の役割にはさらに[対象の文脈](../entity-context.md)が必要。同仕様の正規IDの一意性と数量規則を適用する。

| 役割 | 発信元 → 参照先 | 意味 |
|---|---|---|
| `brain:configuration-of` | 構成記録 → 対象・個体 | 構成を記述するシステム |
| `brain:component` | 構成記録 → 対象・個体 | 観測時の構成要素 |

構成には出典付きのCore `record` を使う。`brain:configuration-of` は1件、`brain:component` はシステム自身を除いて1件以上を必須とする。実体・出来事プロフィールは付けない。どちらかの役割があれば全条件が適用される。観測時刻が判明していれば `temporal.observed_at` に置く。過去の異なる構成は別の記録として残す。複数の構成から同時使用、全在庫、継続所有を推定しない。構成案は意思決定と候補に記録する。
