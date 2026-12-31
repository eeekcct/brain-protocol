# Semantic profiles — 0.1.0-draft

Object型は情報の主な意味、Semantic Profileは追加の構造的意味、Media Typeはバイト形式、Viewは表示方法を表す。これらを混同しない。旅行記録と地理データは別のObject型でもよい。Profileは収集・削除・アクセスの許可ではない。

任意の `profiles` は名前空間付きIDから {version, data} への写像。文法はスキーマに従い、brain名前空間を予約する。既知のプロファイルは `brain:model-3d` が版2、その他は版1。既知Profileの未対応版は仕様改訂を要する。未知の外部ProfileはWriterが保持し、Readerは基本型へフォールバックできる。複数Profileは共存できる。実行コードではない。

| Profile（brain名前空間） | 許容型 | 意味 |
|---|---|---|
| question | record, concept | open/investigating/resolved。解決時はresolution参照。質問は理解の証明でない |
| procedure | concept, work | 一意の安定ID・題・説明を持つ順序付き工程、任意の前提条件 |
| blueprint | concept, project | [設計図](extensions/blueprint.md)。目的、構成、接続、仕様、版を指定した資料 |
| fabrication | concept, project | [製作図](extensions/fabrication.md)。同じオブジェクトに blueprint が必要 |
| fabrication-run | record | [独立した再製作の記録](extensions/fabrication.md)。同じオブジェクトに recipe-run が必要 |
| recipe | concept, work | [再現計画](extensions/recipes.md)。同じオブジェクトに procedure が必要 |
| recipe-run | record | [一回の実行と検査結果](extensions/recipes.md) |
| model-3d (v2) | asset | [GLB、部位、材質と外観](extensions/scene-3d.md) |
| scene-3d | asset | [モデルとシーンの配置](extensions/scene-3d.md) |
| entity | record, concept | kind（場所・組織など）。本人性の確認ではない |
| event | record | [出来事](entity-graph.md)。kind と任意の on または at。出典必須 |
| properties | record, concept、[任意機能](entity-context.md)で project, work, asset | 実体・出来事・対応するCore型が保持する型付きの値 |
| web-links | 全通常オブジェクト | [用途別のWebリンクと確認日時](reference-details.md) |
| property-evidence | record, concept、[任意機能](entity-context.md)で project, work, asset | [属性ごとの根拠・条件・確認日時](reference-details.md) |
| external-links | 任意の実体 | [版とハッシュを固定したBrain間参照](linked-graph.md) |
| mentions | 全通常オブジェクト | 自身の本文の語句と外向き関係を結ぶ |
| annotation | record | 対象ID・revision・宣言済みテキストpath・引用、任意の前後文脈 |
| workflow | project, record, concept | 作業状態。保存状態statusとは独立 |
| time-series | dataset | datetime列 |
| measurement | dataset | 単位付き数値列 |
| geo-spatial | dataset | WGS84、degree単位の数値緯度経度列 |
| activity | record | 活動kind |
| taxonomy | concept, collection | タグ・別名・part_of。曖昧な用語を統合しない |

注釈は指定revisionとpathに固定し、引用および指定された前後文脈で一意に解決する。過去版がない・内容変更・曖昧・権限不足の場合は未解決として表示し、推測で強調しない。外部サービスへ本文を暗黙に送信しない。Web Annotationを参考にした小さな引用セレクタの部分仕様で、他の形式は将来課題。

conceptのbrain:taxonomy profileにdata.kind=categoryを明示すると分類ノードとなる。既存の空profileの説明用途は維持。[Taxonomy](taxonomy.md)参照。
