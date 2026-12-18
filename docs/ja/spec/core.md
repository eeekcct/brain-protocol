# Core — 0.1.0-draft

## 1. 目的・適合性
MUST は必須、SHOULD は理由のある例外を許す推奨、MAY は任意。規格は知識の意味と交換可能な表現を定める。保存基盤、認証、通信、LLM、UIは別責務とする。Reader、Writer、Maintainerを独立した適合プロファイルとし、未対応機能は明示する。v0.1の相互運用対象はローカルファイル束であり、Gitは任意。ネットワークAPIは定めない。

## 2. IDとスナップショット
論理IDは `(brain_id, object_id)`。ASCII小文字、数字、ハイフンで1–64字、先頭は英数字。UUID等を推奨。改名・移動・改稿でIDを変えず廃止IDを再利用しない。日時はRFC 3339のオフセット付き。revisionは正整数で意味のある変更時に増加。交換形式と原子的公開は[Storage](storage.md)を参照。

時刻を比較・整列するときはオフセットを反映し、小数秒を全桁保持する。扱えない精度は明示し、異なる瞬間を同順位にしない。

## 3. Object
共通必須属性は id, type, title, revision, status, created_at, updated_at。任意属性 language, summary, tags, aliases, scope, temporal, content, relations, provenance, data, retention, history, extensions。`scope` は知識の適用範囲、`temporal` は観測日時・有効期間であり保存日時とは異なる。未来の推測を現在の事実にしない。

| type | 意味 |
|---|---|
| record | 原始記録・出来事・会話や観測の記録 |
| concept | 体系化された知識・説明 |
| claim | 検証可能な主張・仮説 |
| experience | 経験・教訓 |
| decision | 採否・理由・制約 |
| preference | 好み・方針 |
| project | 活動の現在状態 |
| work | 作品（版・章の順序を持つ） |
| dataset | 構造化データ |
| asset | 画像・音声・動画・3D等の実体 |
| collection | 知識の論理的な集合と表示定義 |
| page | Object・Collectionの順序付き複合ページ |

型は主たる意味を表し、複合内容は許容する。小さな事実すべてを別オブジェクトにする必要はない。意味のあるまとまり単位を推奨。`status` は active / archived / superseded。`redirect` は統合されたIDの別表現で、本文を持たず target と revision を持つ。廃止IDは `brain.json` の tombstones で保持（プライバシー消去は例外）。孤立したオブジェクトは不正とは限らない。

個別に参照、出典管理、共有、改訂、保持する内容には独立したIDを使う。親と一緒に管理できるファイルは親にまとめる。見出しやファイルの区切り、データの行ごとに機械的に分割しない。論理リンクの宛先は引き続きオブジェクトIDとする。対応する場面では宣言済みファイルの指定や版IDと章IDで内部の位置を示す。

## 4. 本文と関係
content は role（primary / attachment / cover / [chapter](extensions/publishing.md)（要機能宣言））、相対 path、media_type の配列。通常の知識はMarkdownを推奨。テキスト・CSV・画像・PDF等も宣言できる。バイナリは本文から独立したファイル。リモート取得、HTML/スクリプト実行、パス逸脱、シンボリックリンク追跡を規格は要求しない。Readerは信頼できない入力として処理し、未対応形式にはメタデータと理由を表示する。Markdown内リンクは通常の相対リンクも許すが、オブジェクト間の論理リンクは `relations` を正本とする。

関係は方向を持つ `type,target`（同一BrainのID）。related_to, part_of, derived_from, depends_on, supports, contradicts, supersedes, implements, references を標準語彙とする。逆向き表示はReaderが導出し、逆リンクの重複保存は不要。未知関係は意味を推測せず保存・表示する。`part_of` の循環は禁止。redirect は直接active/archived/supersededな実体に解決し、連鎖・循環を許さない。[グラフ拡張](linked-graph.md)で関係ごとの根拠を追加できる。Brain間参照には専用のプロファイルを使う。revision付き根拠の現在revisionが異なる場合は、過去版を取得できなければその旨を明示する。現在の本文で過去版を代用しない。

## 5. 根拠・確度
provenance は `assertion`（observation / statement / inference / hypothesis / opinion / mixed）、`review`（unreviewed / confirmed / disputed）、sources（object IDまたは外部 locator、任意の revision/selector）、任意の agent。locator は参照文字列であり取得を指示しない。記録できない原本を捏造しない。個別の根拠が混在する場合は本文にも節単位で区別し、重要な独立主張にはclaimを用いてよい。derived knowledgeにはprovenanceを必須とする（concept, claim, experience, decision, preference, project）。外部資料・本人発言・AI推論を混同しない。review=confirmedは誰が何を確認したかを根拠とともに扱うべきで、真理を保証しない。原本を無条件に全保存する必要はなく、記録範囲・秘密・同意・著作権を優先する。

## 6. 拡張と互換性
manifestの protocol=brain と version=0.1.0-draft を照合する。未知のバージョンを既知とみなさない。追加情報は extensions の名前空間付きキー（例 org.example:score）へ置く。Readerは未対応の拡張を無視でき、Writerは理解できない拡張を保存時に保持する。未知の必須機能が宣言された場合は書込みを拒否し、閲覧は可能範囲を明示する。JSON Schemaは構造検証、意味的制約は別の検証を必要とする。規格への適合は認証・暗号化・安全性の保証ではない。

[Compaction](compaction.md)と[Conformance](conformance.md)も参照。

追加任意属性profiles、lifecycle、derivationと構造化scopeは[Profiles](profiles.md)、[Lifecycle](lifecycle.md)、[Derivation](derivation.md)に従う。

[Compatibility](compatibility.md)で未分類原本、未知任意値、不正データ、未対応機能の扱いを定義する。

任意classificationsは型、profile、tag、物理pathと独立した安定category IDの所属を記録。[Classification and taxonomy](taxonomy.md)参照。

統合後にリダイレクトとして残したIDを通常保守で新たな実体に再割当てしてはならない。統合先をさらに統合するときは同じスナップショットで最終参照先に更新し、リダイレクトのrevisionを上げる。

通常の保守では継続する実体の作成時点を維持し、更新時点を過去に戻さない。時差の異なる同一時点は等しい。リダイレクトの宛先変更は、従来の宛先自身が適用後に同じ新しい正本を指す場合に限る。

[実体グラフ](entity-graph.md)は同じ有向の組に役割を追加する任意機能。出来事は発信元に記録し、逆参照は正規IDから導出する。

[対象・構成・本人の履歴](entity-context.md)は、提供元・実装技術・所在地・販売者・構成を表す役割と、取引の明細や構成要素の任意の数量 `quantity` を定める。
