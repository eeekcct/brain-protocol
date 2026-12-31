# Brain Protocol 仕様一覧

0.1.0-draft。[英語版](../../SPEC.md)を正本とし、利用するコミットを固定する。

## 規範となる仕様

[適合性](spec/conformance.md)と[互換性](spec/compatibility.md)から確認する。Reader、Writer、Maintainer は独立した役割。扱うデータと操作に対応する規則を適用する。記録を読むためにグラフ探索や本棚の描画まで実装する必要はない。

| 領域 | 仕様 |
|---|---|
| Core | [識別・内容・出典](spec/core.md)・[プロファイル](spec/profiles.md)・[ライフサイクル](spec/lifecycle.md)・[分類](spec/taxonomy.md) |
| グラフデータ | [実体と出来事](spec/entity-graph.md)・[文脈](spec/entity-context.md)・[根拠とリンク](spec/reference-details.md)・[型付き関係とBrain間参照](spec/linked-graph.md) |
| Storage | [保存形式](spec/storage.md)・[索引とスナップショット](spec/index.md)・[ページ分割](spec/paging.md)・[隣接索引](spec/adjacency.md) |
| Maintenance | [操作と方針](spec/maintenance.md)・[取り込み](spec/ingestion.md)・[圧縮](spec/compaction.md)・[移行](spec/migration.md) |
| Query | [検索・コレクション・データセット](spec/presentation.md)・[入口と射影](spec/projections.md)・[派生](spec/derivation.md)・[集計](spec/query/aggregates.md)・[グラフクエリ](spec/query/graph.md) |
| Extensions | [宣言規則と分野別拡張](spec/extensions/README.md)・[任意のビュー](spec/extensions/views.md) |
| Profiles | [設計図](spec/extensions/blueprint.md)・[製作図と独立した再製作の記録](spec/extensions/fabrication.md)・[再現計画と実行記録](spec/extensions/recipes.md)・[3Dモデルとシーン](spec/extensions/scene-3d.md) |

意味は本文、形式は[JSON Schema](../../schema)で定める。食い違いは仕様の欠陥として扱う。必須機能を理解できない場合は意味を変更する書き込みを禁止する。対応を宣言した任意機能には該当する契約が適用される。未対応を空データと解釈しない。

## 参考資料

[記述と保守](guides/authoring.md)、[閲覧実装](guides/readers.md)、[ドラフトの移行](guides/migration.md)、[提案](proposals)、[参照実装](../../tools)、[架空データ](../../examples)は適合条件を追加しない。仕様内の実装メモと例は選択肢を示す。テスト結果は検証したケースに対する証拠となる。
