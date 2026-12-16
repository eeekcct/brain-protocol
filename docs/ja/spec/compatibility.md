# 互換性・未分類・利用不能データ — 0.1.0-draft

知識の保持能力と、解釈・分類・変換・描画能力を分離する。Readerの未対応は正常なデータの欠陥ではない。欠損や不正入力を根拠に捏造・廃棄・無断変換しない。収集範囲、認可、秘密、同意、保持、消去方針を優先し、禁止されたデータの複製は求めない。

## 1. 根拠のある範囲で分類

主たる意味に合う既存core型を使う。認可済みだが未分類の原本・観測・文章・記録はrecord、不透明なファイル・メディア実体はassetとして保持する。原本をprimaryまたはattachmentで宣言し、判明しているmedia_type、未知ならapplication/octet-streamを使用。通常の正規Objectであり、新しいunknown型ではない。バイト保持を意味解釈済みと偽らない。

分類/変換保留時は正確なtitle、必要に応じ既知事項と保留理由のsummaryを推奨。既存tagや取込queueで再確認できるようにする。予約tag、自動削除期限、新statusは追加しない。可能ならexact retentionで原本を保護（現行原本の保持なら例としてfidelity=exact, history=snapshot）。実際の履歴範囲は独立して記述。通常保守で未知原本に有用情報がないと仮定して改変・廃棄しない。

dataset binding未対応の構造化形式（未変換JSON/Parquetなど）はrecord/assetで保持できる。適合する型付きbindingになるまでdatasetを名乗らない。安全な変換が可能なら認可済み原本を保持してsource ID/revision・provenance付きの別派生Objectを作るか、IDと内容の保持を検証した移行を行う。無断丸め・平坦化・単位再解釈・未知field置換は禁止。未知値は空データではない。

正規Objectの追加構造は名前空間付きextensionsまたは第三者profilesを用い、任意core fieldや独自typeを捏造しない。JSON値を保持するがJSON直列化バイト一致までは要求しない。予約brain profile名前空間を偽装しない。正しい解釈に必須の機能はrequired_featuresへ。任意拡張に隠さない。実行拡張や任意type registryは追加しない。

Brainへの収録可否と分類は別の判断。Maintainerは不透明資料を取り込む前に収集範囲、長期的有用性、重複、権利、保持方針を必ず確認する。既存原本・取込receiptと照合し、同じ入力を再試行して解釈できないだけで別のfallback Objectを作らない。収録・レビュー予算を制限し、超過時は回復可能な入力を取込契約に従って保留する。無制限な複製や保持していない入力のhandled扱いをしない。

収録済みで解釈保留の項目は、安定Object IDまたはsource identity、未解決理由、継続範囲を回復可能なレビュー記録として必ず保持する。既存の保守記録、tag/collection、取込会計などを適切に利用する。定期保守で保留分の一定範囲をローテーション確認し、関連分類・Reader・変換能力の変更時にも再検討する。分類確定、原本の意図的保持、重複統合、理由付き再保留を選べる。全Brain共通の必須tag、新status、queue file、自動期限切れ、削除ノルマは追加しない。未分類だけでは収録理由にも損失理由にもならない。

## 2. 互換性と失敗状態

下記は意味上の結果区分で、新しいObject statusや通信enumではない。

| 状況 | Reader | Writer/Maintainer |
|---|---|---|
| 正規Object・未対応media | 認可済みmetadata、media type、理由。対応時のみ安全な明示export | 宣言バイトとmetadata保持、強制変換なし |
| 未知の任意profile/extension | core fallback、意味を推測しない | 未知値保持、影響する破壊的変換を保留 |
| 既知view/projection・未実装 | 理由付き一覧/リンク。要求した計算結果と偽らない | 定義保持、Reader未対応を根拠に削除しない |
| 未知relation | 認可範囲でliteral typeを表示、意味推測なし | 関係と参照保持、根拠ある場合のみ照合 |
| 未知protocol version/必須機能 | 明示未対応。認可済みraw/metadataまたは独立に安全な対応部分まで | 意味上の書込拒否、互換実装または明示移行 |
| 本draftにないcore type/トップfield/core view kind | 本draftでは不正。型推測・実行なし | 適合データとして公開せず、認可済み原本を別途保持して診断・明示移行 |
| JSON破損・必須field欠落・危険path・宣言ファイル欠落・必須参照切れ | 理由付き不正/利用不能、正常な空内容としない | 公開拒否、根拠から修復、代替捏造禁止 |
| 任意field省略 | 規範的既定値がない限り未知/未指定 | 省略維持、事実を補わない |
| 型付きdataset内null | 欠測/欠損、数値0・false・空文字と別 | 欠損と分母/countの意味を保持 |
| 未取得・打切り・資源上限・未対応 | 利用不能/部分。範囲を明示、確定0件としない | 十分な根拠まで影響操作を保留 |
| 権限なし/取消 | 保護metadata・内容・件数を漏らさない | 認可・消去尊重、取込成功としない |
| 認可済み完全結果に一致なし | 空 | 項目捏造なし |

不明型/不正Objectと、内容が不透明な正常record/assetを区別する。未来versionは独自契約では有効でも本draftでは適合しない。raw閲覧もpath安全性・上限・認可を守り、実行や暗黙外部取得をしない。古い派生・縮約履歴は既存の明示規則に従う。

## 3. 既存repository・取込

未登録の通常ファイルは正規Object集合の外であり、不要/不正とは限らない。認可済みファイル探索は別枠で表示可能。正規検索件数・collection・projection・indexに混ぜず検索範囲を明示。通常索引閲覧のために未登録探索で全repository取得しない。

移行では認可された範囲のlegacy資料を棚卸しし、分類・上記原本保持、または未登録のまま触らず回復可能な移行記録を残す。設定・build成果物・秘密など対象外を取り込む必要はない。manifest未登録だけを根拠に通常保守で原本ファイルを削除しない。所有者承認済みcleanup/消去は別契約。秘密や権限外内容をObjectやエラー報告に複製しない。

未解決で再試行可能な入力は既存pending/failed、理由と回復可能なlocatorを必要に応じ記録。record/assetで原本保持に成功したらhandledにできるが、意味抽出成功と偽らず保守レビューで保留を追跡する。ignoredは方針による意図的除外のみ。parse errorや未対応機能をignoredにしない。cursorは既存取込会計・回復契約に従って進める。新status/queue形式なし。

## 4. 保持と適合性

通常書換えで未知のmanifest extensions、Object extensions/profilesを同じ安定IDに保持し、未知relation pairも保持する。不透明値の変更・削除、Objectの削除/redirect化を解釈不能だけで正当化しない。merge/split/移動/pruneで不透明な意味や参照が変わり得るなら、互換実装と明示レビューで保持または適用可能な許可済み損失を確認するまで保留。許可済み消去は別契約で優先。

参照snapshot比較器は保守的に既存manifest extensions、Object extensions、非brain profiles、未知relation pairの同一ID保持を検査し、喪失する削除/redirect化を拒否し追加を許可。第三者値は不透明として扱い、移行/拡張対応変換器ではない。record/assetの既存厳密バイト保護も維持。隠れた参照・権限・任意未登録ファイル・意味同等性は証明できず、Maintainerが別途確認。Reader起動や索引生成に全tree走査を追加しない。索引は派生でありextensionと明示category markerと[実体グラフ](entity-graph.md)有効時の entity・event 以外のprofile payloadを意図的に省略する。[Taxonomy](taxonomy.md)参照。

[Core](core.md)、[Profiles](profiles.md)、[Migration](migration.md)、[Ingestion](ingestion.md)、[Compaction](compaction.md)、[Presentation](presentation.md)、[Index](index.md)参照。
