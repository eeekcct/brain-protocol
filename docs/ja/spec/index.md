# Index and synchronization — 0.1.0-draft

## スナップショット

Readerは同時に一つの不変かつ認可済みsnapshotを利用する。adapterがsnapshot識別子と安定したrepository識別子を与え、表現は保存基盤に依存する。manifest・索引・Objectメタデータ・本文・添付を同じsnapshotで解決する。pathや論理revisionの一致だけで異なるsnapshotを混ぜない。Git commitは実装例。

更新確認は起動・明示refresh・制限付き周期などReaderの責務。タブ切替やローカル検索で毎回通信する必要はない。並行要求を集約し、再試行・並列度を制限してrate limitを尊重し、古い/不完全な結果を明示する。認可はキャッシュ再利用に優先し、hash一致はアクセス許可でない。

## 共通メタデータ索引

manifestは任意の `index: {version:1, shards:[{path,sha256,size,count}]}` を宣言できる。pathは予約済みindex/<id>.json内で一意。manifest、方針、取込状態、正本をこの名前空間に置かない。非空shardはindex-shard.schema.jsonに従うUTF-8 JSONで、{version:1,entries:[{sha256,size,metadata}]}。descriptorはshardの厳密なバイトの小文字SHA-256・バイトサイズ・件数。entryは正本object.jsonの厳密なバイトのSHA-256とサイズ。sizeは正の安全整数、デコード/再直列化前に測定し、宣言値が小さくても独立した受信上限を適用する。Git blob IDではなく、発行者の認証にもならない。

shard内はObject ID昇順、分割方法・shardの順序はWriterが決める。差分を減らす安定分割を推奨。全shardのID集合はmanifest.objectsと完全一致し、重複・tombstone不可。空Brainはshardゼロ可。

生存Objectのmetadataは正本の存在するid,type,title,revision,status,created_at,updated_at,language,summary,tags,aliases,scope,temporal,content,relations,history,lifecycle,derivation,classificationsを厳密に転記。作品内の章がある場合、索引のcontent配列からrole `chapter` の項目だけを除き、順序を保ち、空になっても配列を残す。ハッシュは正本object.json全体が対象。作品のタグ・表紙・その他の宣言は索引に残す。正本は同じmanifestの[保存先指定](storage.md)に従って解決する。collection/page/datasetはdata全体、workはdata.shelfだけ（なければ空data）。その他の型のdata、provenance、retention、extensionsと明示category marker（brain:taxonomyのdata.kind=category）以外のprofilesは省略。markerを厳密転記。redirectは全体を転記。content宣言はバイトを含まない。版・章、他のProfile、根拠は必要時取得。索引を独立の書込正本にしない。

参照生成器はASCII IDのSHA-256を使い、既定は初期単一shard、任意で1/2桁の16進prefix。上限超過時は次のhash桁で再帰分割し、過去の生成分割境界を維持して通常削除で無関係なshardを結合しない。既定512KiB、単一entryが超過したら打切りせず拒否。分割アルゴリズム自体は規定しない。Writerがサイズ・件数を選べる。Readerは資源上限を明示し、黙って打ち切らず分割または索引省略を選ぶ。スキーマ上限は4096 shard、各10万entry。実装は小さい上限を明示できる。

## 本棚を直接開く

索引にはactiveで派生元も現行のコレクションのうち、IDがある本棚ビューについて、コレクションIDとビューIDの組ごとに1件の `shelves` 記述子を追加できる。全体索引のshardとは別の派生結果である。記述子は `collection`、`view`、`path`、`size`、`sha256`、表示作品の重複なし件数 `count` を持つ。manifestスキーマに従い、index/ 内でパスを重複させない。サイズとハッシュの対象はファイルの正確なバイト列。各ファイルはshelf.schema.jsonに従い512 KiB以内とする。超過した場合は結果ごと省略する。記述子がなければ通常の経路で解決するか、利用不能と示す。

[射影](projections.md)と同じ条件、順序、件数制限、グループを計算する。射影がなければクエリの順序、未指定ならID昇順とする。その後で作品だけを残し、グループにも同じ絞り込みを適用して順序を維持し、空のグループを除く。`limited` は作品に絞る前に件数制限で一致項目を除外したかを示す。表示作品のうち古い派生情報のIDを `stale_ids` に含める。各行にはID・タイトル・状態・revision、存在する場合はタグと棚、正本object.jsonのサイズとSHA-256を記録する。章一覧や本文は含めない。公開側は所属の変化も含めて認可された全体から各結果を再計算・照合し、manifestと一括で公開する。コレクションのrevisionだけで再利用を判断しない。

各行に、存在すれば `summary` と `aliases` も写す。画像の表紙があれば宣言順にpathとmedia_typeを `covers` に含め、なければ省略する。画像を取得する前に、正本の作品と宣言、認可、パス、メディア対応を確認する。グループ化した本棚は `group_by` と `groups` の両方を持ち、グループ内は本棚順で、全行をいずれかに含める。複数所属は分類だけに許す。分類キーがnullでない場合に限り、解決済みの分類名titleと状態statusを付ける。

参照実装の `filter_shelf` はID・タイトル・型・あらすじ・別名・タグを対象に、NFKC正規化と小文字化を行い、空白区切りの全語で部分一致検索する。`tags_all` は指定したタグすべての完全一致を求める。元の順序と件数制限の有無を維持し、グループと古い派生情報のIDを結果に絞って空グループを除く。結果はその本棚に限定した一時データとする。

閲覧側は固定したmanifestと対象の1ファイルだけで本棚を開ける。記述子、容量、ハッシュ、スキーマ、コレクションとビューのID、件数、各IDの一意性とmanifestへの所属、グループと古い派生情報の参照を確認する。選んだ作品を行の情報と照合してから版を開く。件数制限や派生情報の古さを明示する。検証済み本棚の範囲はそのビューだけに限り、全体検索の完了を意味しない。暫定一覧・別スナップショット・不一致ファイルで代用しない。参照実装の `read_shelf` と `read_work` は認可済みで固定されたローカルのスナップショットが前提。認可、スナップショットの有効期間、通信はアダプターが管理する。

## 全件検証前の任意のプレビュー

よく表示する情報を先頭のshardに置いてよい。閲覧側は同じスナップショットの先頭から一部を読み、認可済みのactiveなタイトルやタグを暫定一覧として明示できる。機能対応、descriptorの一意性、各取得済みshardのサイズ・ハッシュ・スキーマ・件数・順序・IDの重複とmanifestへの所属を先に確認する。パスや順序から網羅性を推測しない。検証済み索引から切り離し、検索の完了・コレクションの所属・リンク解決・該当なしの判断に使わない。検証失敗、スナップショットの変更、認可の失効時は破棄する。全件検証の要件は維持する。

参照生成器の `--split-inactive` はactiveとredirectを先に、archivedとsupersededを後に置く。上限超過時はSHA-256のビット単位で分け、同じ方式の既存境界を残す。prefix長は0とする。方式変更時は再分割される場合がある。通常のv1 descriptorを使う。参照実装の `read_preview` は全件が偶然含まれていても部分結果を返す。通信の時間測定や画面の描画は含まない。

## 更新手順

1. 認可済みsnapshotを解決しmanifest取得。同一snapshotかつ認可継続なら検証済みデータを再利用。
2. 新descriptorとサイズ/hashが一致しrepository/Brain/認可範囲で許容される厳密なキャッシュバイトのみ再利用。その他は新snapshotから取得。Git差分・ETag・blob ID等は最適化に使えるが、欠損・打切り・非祖先・利用不能のdiff時はmanifest/descriptor照合に戻る。diffは完全性の証明でない。
3. サイズ・hash・件数・順序・所属・redirectを検証し、manifestと索引を一緒に切替。不完全な索引を完全な検索結果としない。正本object.json取得時はentry size/hashとmetadata転記を照合。不一致なら索引無効。
4. 正本メタデータ・本文・添付は必要時取得。snapshotをまたぐバイト再利用は信頼できるadapterのblob IDなどで同一バイトと検証でき、かつ認可範囲内の場合のみ。論理revisionだけでは不足。
5. 削除・変更項目を現行索引から外す。キャッシュ・派生索引・入口にも認可/消去方針を適用。許容される旧snapshotは別に明示し、古い索引で削除済み/権限外の知識を最新表示しない。

索引なし・未対応・不正時は正本を明示上限内で解決するか利用不能/部分状態を報告。新旧shardを無断混合しない。正常な索引の再検証だけのために全正本を先読みしない。Writerが完全な正本比較を行い、Readerは取得した正本を都度検証する。hash検査は意味的正しさの証明でない。

## 公開と参照ツール

Writerはステージングsnapshotで索引を生成・照合し、metadataとhashを検証して知識変更・manifest・shardを原子的に公開する。閲覧中のlive bundleを直接更新しない。不要になった生成shardを公開対象から除く。履歴・キャッシュ消去は別。要約・pathを含む複製にも正本と同じ認可・保持方針を適用。全entryにアクセスできないReaderへ全体shardを公開しない。認可済みsnapshotまたは索引なしを使用する。hashはプライバシー保護でない。

`tools/build_index.py ROOT [--prefix-length 0|1|2] [--max-shard-bytes N]` はローカルのステージング領域用。検証器は正本と照合し、shard plannerは同一repositoryの明示確認とBrain ID/version一致を条件に再利用/取得候補を計算する。呼出側が認可・キャッシュバイトを検査し、ネットワーク同期は実装しない。通信、API制限、条件付き要求、batch、archive取得、Git差分APIはadapterの選択。

## Adapter設計の参考（非規範）

- [OCI content descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md)のサイズ・digest原則を採用するがOCI包装形式は採用しない。
- [HTTP caching (RFC 9111)](https://www.rfc-editor.org/rfc/rfc9111.html)の検証と鮮度の分離を参考にする。条件付き要求は認可範囲を超えた再利用許可ではない。
- [GitHub API best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)を参考に、要求数・条件付き検証・rate limitを管理。manifestと既知index path取得の前に全tree列挙は不要だが固定snapshot内の通常ファイル/path安全性は検証する。通常ファイル探索のtree列挙は遅延可能。Git commit IDはsnapshot固定用で宣言hashの代用でない。検証前にBOM除去、改行正規化、JSON再直列化をしない。

取得、ローカルキャッシュ、解析、view解決を分離。索引で基本検索・入口・collection所属・Object射影を解決し、全版/省略項目は正本を遅延取得する。要求を集約し、選択済み射影が必要とするまでdatasetを取得しない。任意先読みをナビゲーション必須にしない。

索引から所属と分類markerを取得し、認可済みmetadataで階層とquery所属をローカル解決する。分類別ファイルや本文の追加取得を要求しない。

公開時の検証を終えた認可済みの固定スナップショットでは、参照Resolverはオブジェクト射影に全体索引を検証して使い、派生依存の循環や古さをメタデータで確認する。データセット表示ではさらに所属条件と列を検査し、選択した正本と索引の一致を確かめ、宣言されたCSVを公開側と同じ規則で読む。ハッシュの対象はobject.jsonだけなので、CSVも必ず同じスナップショットから取得する。索引が壊れていればエラーとする。索引がない場合と公開時は全件検証を行う。
