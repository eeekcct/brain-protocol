# 拡張一覧

該当機能を使う場合、manifest の `required_features` に表のIDと依存機能をすべて宣言する。未知の必須機能があれば意味を変更する書き込みを拒否し、読み取りでは未対応を明示する。[互換性](../compatibility.md)を参照。

| ID | 対象 | 依存 |
|---|---|---|
| [`brain:publishing-v1`](publishing.md) | 作品 | 章のパス指定には `brain:local-chapters-v1` |
| [`brain:products-v1`](products.md) | 故障、製品型・製造者・構成の役割 | グラフ。構成には文脈も必要 |
| [`brain:transactions-v1`](transactions.md) | 購入、売却、移転、所有権・販売者の役割 | グラフ。販売者と数量には文脈も必要 |
| [`brain:creative-works-v1`](creative-works.md) | 外部参照を含む創作物の役割 | グラフと `brain:relation-types-v1` |
| [`brain:running-v1`](running.md) | 走行の出来事 | グラフ |

グラフは `brain:entity-graph-v1`、文脈は `brain:entity-context-v1`。グラフ・文脈・型付き関係の各機能が従来どおり役割名の解釈を決める。親機能の宣言がないローカルの役割名は不透明なまま保持する。親機能が有効な場合、該当する役割を分野の宣言なしで使うと不正。導入時に既存の同名関係を確認し、通常保守で分野の宣言を取り消さない。

実体の自由な種別名だけでは分野宣言は不要。[ビュー](views.md)はReaderの任意能力であり、新しいmanifestの宣言は不要。基本一覧へのフォールバックは必須。ページから復元した論理オブジェクトにも同じ規則を適用する。索引で検証できるのは収録された項目に限る。
