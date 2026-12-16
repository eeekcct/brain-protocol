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
