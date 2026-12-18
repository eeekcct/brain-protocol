# 創作物と帰属

次の[役割](../linked-graph.md)にはBrain間参照を含め、参照元で `brain:creative-works-v1`、`brain:relation-types-v1`、`brain:entity-graph-v1` を宣言する。同じ端点の規則を適用する。

「タイトル」は work または kind が media-title、book の実体。実体の種類はプロフィール、それ以外の型は Core の型を指す。

| 役割 | 発信元 → 対象 | 意味 |
|---|---|---|
| `brain:based-on` | work → タイトル | 創作の原作。単なる言及は含まない |
| `brain:lead` | work → character または person | 主役・中心人物 |
| `brain:character-of` | character → タイトル | 他作品への登場とは独立した所属元 |
| `brain:lists` | organization または collection → タイトル | 一覧への掲載。著作・制作・視聴を意味しない |

共起・名前・表示タグ・間接経路から役割を推定しない。複数の主役と原作の組み合わせも推定しない。不明な関係には通常の参照を使う。一覧への所属や使用回数は自動変更しない。
