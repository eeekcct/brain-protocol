# Core — 0.1.0-draft

## 1. 目的・適合性
MUST は必須、SHOULD は理由のある例外を許す推奨、MAY は任意。規格は知識の意味と交換可能な表現を定める。保存基盤、認証、通信、LLM、UIは別責務とする。Reader、Writer、Maintainerを独立した適合プロファイルとし、未対応機能は明示する。v0.1の相互運用対象はローカルファイル束であり、Gitは任意。ネットワークAPIは定めない。

## 2. 最小ファイルバインディング
ルート `brain.json` は必須。`objects/<id>/object.json` を正本とし、本文・添付は同じディレクトリ以下に置く。`brain.json` の `objects` は全IDの索引（各IDを一度だけ列挙）。ファイル名ではなく `(brain_id, object_id)` が論理ID。ASCII小文字、数字、ハイフンで1–64字。UUID等の安定IDを推奨。タイトル変更・移動・改稿でIDを変えず、消したIDを再利用しない。バインディング外の実装も同じモデルへ写像できること。JSONはUTF-8、重複キー禁止、非有限数禁止。日付はRFC 3339のオフセット付き日時。`revision` は正整数、同じIDの意味のある変更で増加。複数更新はスナップショット単位で原子的に公開する。

## 3. Object
共通必須属性は id, type, title, revision, status, created_at, updated_at。任意属性 language, summary, tags, aliases, scope, temporal, content, relations, provenance, data, extensions。`scope` は知識の適用範囲、`temporal` は観測日時・有効期間であり保存日時とは異なる。未来の推測を現在の事実にしない。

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

型は主たる意味を表し、複合内容は許容する。小さな事実すべてを別オブジェクトにする必要はない。意味のあるまとまり単位を推奨。`status` は active / archived / superseded。`redirect` は統合されたIDの別表現で、本文を持たず target と revision を持つ。廃止IDは `brain.json` の tombstones で保持（プライバシー消去は例外）。孤立したオブジェクトは不正とは限らない。

## 4. 本文と関係
content は role（primary / attachment / cover）、相対 path、media_type の配列。通常の知識はMarkdownを推奨。テキスト・CSV・画像・PDF等も宣言できる。バイナリは本文から独立したファイル。リモート取得、HTML/スクリプト実行、パス逸脱、シンボリックリンク追跡を規格は要求しない。Readerは信頼できない入力として処理し、未対応形式にはメタデータと理由を表示する。Markdown内リンクは通常の相対リンクも許すが、オブジェクト間の論理リンクは `relations` を正本とする。

関係は方向を持つ `type,target`（同一BrainのID）。related_to, part_of, derived_from, depends_on, supports, contradicts, supersedes, implements, references を標準語彙とする。逆向き表示はReaderが導出し、逆リンクの重複保存は不要。未知関係は意味を推測せず保存・表示する。`part_of` の循環は禁止。redirect は直接active/archived/supersededな実体に解決し、連鎖・循環を許さない。外部Brainへの参照はv0.2以降。revision付き根拠の現在revisionが異なる場合は、過去版を取得できなければその旨を明示する。現在の本文で過去版を代用しない。

## 5. 根拠・確度
provenance は `assertion`（observation / statement / inference / hypothesis / opinion / mixed）、`review`（unreviewed / confirmed / disputed）、sources（object IDまたは外部 locator、任意の revision/selector）、任意の agent。locator は参照文字列であり取得を指示しない。記録できない原本を捏造しない。個別の根拠が混在する場合は本文にも節単位で区別し、重要な独立主張にはclaimを用いてよい。derived knowledgeにはprovenanceを必須とする（concept, claim, experience, decision, preference, project）。外部資料・本人発言・AI推論を混同しない。review=confirmedは誰が何を確認したかを根拠とともに扱うべきで、真理を保証しない。原本を無条件に全保存する必要はなく、記録範囲・秘密・同意・著作権を優先する。

## 6. 拡張と互換性
manifestの protocol=brain と version=0.1.0-draft を照合する。未知のバージョンを既知とみなさない。追加情報は extensions の名前空間付きキー（例 org.example:score）へ置く。Readerは未対応の拡張を無視でき、Writerは理解できない拡張を保存時に保持する。未知の必須機能が宣言された場合は書込みを拒否し、閲覧は可能範囲を明示する。JSON Schemaは構造検証、意味的制約は別の検証を必要とする。規格への適合は認証・暗号化・安全性の保証ではない。
