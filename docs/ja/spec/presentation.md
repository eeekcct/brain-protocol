# Presentation — 0.1.0-draft

## 1. Reader契約
manifestからobjectsを発見し、メタデータを先に索引化する。本文・添付は必要時にロード可能であるべき。タイトル、要約、型、タグ、別名、状態、関係、根拠、日時は共通に解釈できる。基本一覧、ID解決、本文/添付のフォールバックは必須。権限のない情報は索引・検索・キャッシュに出さない。activeのみを通常一覧に含め、archive/supersededは明示的に選択して表示。redirectは通常一覧から外し、旧リンクから正本へ遷移する。tombstoneは削除済みとして扱う。検索用索引は派生データであり正本ではない。

## 2. Collection
type=collection の `data` は `query` と `views`。queryは type配列、tags_all、status配列、ids配列のAND。各配列の意味：type/status/idsはOR、tags_allは全一致。省略statusはactive。collection自身とredirectは結果に含めない。idsはredirectを解決し正本IDで重複排除してから他条件とAND。不明・tombstone IDは無効参照。並びは sort（title/created_at/updated_at/observed_at/valid_from と asc/desc）、同値はID昇順、欠損値は末尾。文字列はUnicodeコードポイント順、日時は実際の時刻順。queryなしは通常の全active一覧。任意コード、SQL、JavaScriptを実行しない。

コレクションは順序付きビューを宣言する。基本一覧へのフォールバックは必須。[任意のビュー](extensions/views.md)に入力規則を定める。

## 3. 作品・読書

作品・版・章の識別とバイト範囲は[出版](extensions/publishing.md)に従う。

## 4. Dataset
v0.1ではUTF-8 CSV（ヘッダー付き）を対象とする。単一ファイルの場合、data.pathはcontentに宣言したCSV、columnsはname/type（string/number/integer/boolean/datetime）と任意のunit。空欄はnull。ヘッダー順をcolumnsと一致させ、列名を重複させない。integerはASCIIの `[+-]?[0-9]+`。numberはASCIIの数字を1桁以上含む十進数とし、符号・小数点・指数部（`[eE][+-]?[0-9]+`）は任意。前後の空白や桁区切りを許さずセル全体を照合する。booleanはtrue/false、numberは有限、datetimeはオフセット付き日時。chartのyはnumber/integer、map列もnumber/integerで単位degree。範囲外や欠損は表示しない。CSVを数式として実行しない。大きいデータは部分読み込みと上限を明示する。画像、PDF、音声、3D等はmedia_typeを宣言し、対応可能なReaderで表示するがv0.1の描画方式は規格化しない。

### 追記できるデータセット

CSVの指定方法はどちらか一方とする。単一ファイルには `data.path` を使う。追記形式では空でない順序付き配列 `data.parts` を使い、manifestのrequired_featuresに `brain:dataset-parts-v1` を宣言する。すべてのファイルで列定義・単位・閲覧権限・保持条件を共通にする。各要素には、そのオブジェクトのprimaryかつtext/csvとして宣言した重複のない相対パス、正確なバイト数、小文字のSHA-256、ヘッダーを除いた論理レコード数 `rows` を記録する。引用符内の改行はCSVの規則に従い、行数も合計も非負の安全な整数とする。

partsの配列順、各ファイル内の記録順に読む。すべてのファイルに同じ列名を同じ順序で記したヘッダーを付ける。ファイル境界で同時刻の順序・経路の区切り・欠測・集計・暦の区間を変えない。同じ値の計測も別の記録として扱う。重複取込は追記前に[取込元の識別子](ingestion.md)で判定する。公開側は全ファイルの宣言・ヘッダー・型・サイズ・ハッシュ・行数を照合し、取込状態と一括で公開する。

通常の追記では既存の記述子と順序・ファイル・列定義を保つ。末尾に新規パスのprimary CSVを追加し、データセットのrevisionを増やして索引を更新する。単一CSVのパス・primary宣言・バイト列・列定義を維持すれば、そのまま先頭ファイルにできる。既存の添付ファイルは転用しない。並べ替え・書き換え・削除・単位変更は別途レビューした移行、または派生元を明示する新しいデータセットとして扱う。関連する記録を取込期間や容量に応じてまとめる。行ごと、ファイルごとにオブジェクトIDを発行する必要はない。

### 表の範囲取得

公開時に検証済みの固定スナップショットでは、行数を使って指定範囲と重なるファイルだけを取得できる。対象の正本メタデータを確認し、読み出す各ファイルを最後まで照合してから結果を返す。必要なファイルに問題がある場合は読み飛ばさない。集計・経路は対象全件を必要とする。offsetはそのスナップショット内の0始まりの論理行番号で、別のスナップショットでは位置を保証しない。

参照実装の表は出典IDとrevision、columns、offset、total、items、next_offset（末尾ではnull）を返す。値はCSVの文字列を保ち、欠損はnull。

## 5. Reader向け共通検索
タイトル・別名・タグ・summary・型・IDを基本対象とする。本文検索、見出し索引、形態素解析、埋め込みは拡張。検索対象範囲を明示し、未取得・未対応を一致なしと断定しない。リンク、バックリンク、出典、版は共通データから導出する。索引更新はsnapshot単位で切り替える。MCP/HTTPとの接続は将来アダプターとして検討する。

## 6. 複合ページ
page.data.sectionsは1〜100の順序付き項目。各項目は一意の安定idとlabel、およびobject（page/collection以外の詳細表示）またはcollectionとview（そのcollection内の安定view ID）を持つ。型確認前にredirectを解決。pageの入れ子は不可。本文は複製しない。manifest.homeは任意のpage/collection ID順序付き一覧で、正本へ解決し重複排除する。省略時は通常検索とactiveのpage/collectionを提供。レイアウトはReaderの責務。未対応は理由付きリンク・一覧・メタデータへフォールバックし、空・利用不能・部分取得・圧縮済みを区別。各sectionに認可を適用する。

事前集約した型付きデータセットも表示できる。

[追加ビュー](extensions/views.md)と[暦集計](query/aggregates.md)は各仕様、表示粒度は[Derivation](derivation.md)に従う。従来の追加ビュー提案に優先する。

[Entry points and projections](projections.md)でquery拡張・名前付き射影・任意の既定viewと入口を定義する。端末のナビゲーション配置は独立。

[Compatibility](compatibility.md)に従い欠損・未対応・不正・部分・空を区別。認可済みファイル探索は未登録ファイルを別表示できる。
