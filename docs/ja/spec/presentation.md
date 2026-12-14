# Presentation — 0.1.0-draft

## 1. Reader契約
manifestからobjectsを発見し、メタデータを先に索引化する。本文・添付は必要時にロード可能であるべき。タイトル、要約、型、タグ、別名、状態、関係、根拠、日時は共通に解釈できる。基本一覧、ID解決、本文/添付のフォールバックは必須。権限のない情報は索引・検索・キャッシュに出さない。activeのみを通常一覧に含め、archive/supersededは明示的に選択して表示。redirectは通常一覧から外し、旧リンクから正本へ遷移する。tombstoneは削除済みとして扱う。検索用索引は派生データであり正本ではない。

## 2. Collection
type=collection の `data` は `query` と `views`。queryは type配列、tags_all、status配列、ids配列のAND。各配列の意味：type/status/idsはOR、tags_allは全一致。省略statusはactive。collection自身とredirectは結果に含めない。idsはredirectを解決し正本IDで重複排除してから他条件とAND。不明・tombstone IDは無効参照。並びは sort（title/created_at/updated_at/observed_at/valid_from と asc/desc）、同値はID昇順、欠損値は末尾。文字列はUnicodeコードポイント順、日時は実際の時刻順。queryなしは通常の全active一覧。任意コード、SQL、JavaScriptを実行しない。

| View kind | 意味と対象 |
|---|---|
| list | 汎用一覧。常にフォールバック可能 |
| graph | 対象と参照関係。許可済みノードのみ |
| timeline | 指定の日時fieldがあるObjectを並べる |
| bookshelf | workだけを棚へ表示。作品・版・章の順序を維持 |
| table | datasetの型付き列と行を表示 |
| chart | datasetの x/y列を用いて可視化。数値単位を保持 |
| map | datasetの緯度・経度列で点を表示（WGS84度）。経路はrouteを使用 |
| gallery | assetとcover/attachmentの対応画像を表示 |

viewsは順序付きの `{kind,label,...}`。任意の安定idは同一collection内で一意。table/chart/mapにはdataset ID、chartにはx/y、mapにはlatitude/longitudeを指定する。指定datasetはquery結果に含まれる必要がある。timelineには date_field と任意の history_of（対象ID）。[Compaction](compaction.md)の保持範囲に従う。対応していないviewは一覧に戻り、理由を表示する。表示ヒントにレイアウト、UI色、画面遷移、特定アプリの識別子は含めない。

## 3. 作品・読書

作品は任意の棚と順序付きの版を持つ。版にはID、タイトル、順序付きの章がある。版IDは作品内、章IDは版内で一意とする。各章はID・タイトルと次のどちらか一つを持つ。同一版に両方式の章を混在できる。

- `object` はredirectを解決し、primaryのテキストを持つオブジェクトを参照する。個別に参照・共有する記録に適する。
- `path` にはmanifestの `required_features` に `brain:local-chapters-v1` が必要。作品自身のcontent宣言のうち、roleが `chapter` でメディア型が `text/*` の一件とパスが完全一致すること。[保存規則](storage.md)に従い、`object.json` は指定不可。章ファイルを宣言できるのは作品だけで、各ファイルを少なくとも一つの章から参照する。作品内の章は次のバイト範囲で指定する。

### 複数の章を一つのファイルに保存する

作品内の章は `path`、0始まりのバイト位置 `offset`、正のバイト数 `length` を必須とする。作品のcontent宣言にはファイル全体の正確なバイト数 `size`（1〜524288）と小文字の `sha256` を含める。この2項目はroleが `chapter` の場合に限る。メディア型が同じ連続した章のUTF-8原文を、区切りの追加・再符号化・改行変換をせずに連結できる。1章でも範囲を明記する。例の `{"id":"clock","title":"時計塔","path":"chapters/dawn.md","offset":61,"length":43}` は先頭を0とした61〜103バイト目を選ぶ。

各範囲はファイル内に収まり、単独でUTF-8として読めること。全版を通じ、同一ファイルの異なる範囲は隙間や重複なく全体を覆うこと。完全に同じ範囲は共有できる。読む順番は版内の章配列で決める。選択した作品と、本文ファイル全体のサイズ・ハッシュを検証してから該当範囲だけを切り出して表示する。同じ認可済みスナップショット内では次の章にも同じファイルを再利用できる。認可失効やスナップショット切替時はキャッシュを破棄する。アクセス条件・保持条件が異なる内容をまとめない。

一括取込では上限を設けて複数の章をまとめることを推奨する。参照実装の `pack_chapters` は128 KiBを目安とし、次の章を足すと超える場合は新しいファイルを始める。単独で超える章は512 KiBまで1ファイルにする。これを超える入力は切り捨てずに拒否する。登録前に明示的に分割するか、独立した記録として扱う。新版では変更のない範囲を共有し、新規部分だけをまとめる。登録済みの版の詰め直しは移行レビューの対象。

登録済みの各版は保護対象。新版を加える際は既存の版の相対順を維持する。章の順序・定義・本文のバイト列を維持する。新版では作品のrevisionを上げて章ファイルを追加できる。改稿には新版ID、変更した章には新しい章IDとパスを割り当てる。変更のない章はファイルを共有できる。必要な本文を同じスナップショットに残し、Git履歴だけに依存せず、別の版を黙って代用しない。表紙にはrole `cover` を使う。

読書位置は閲覧側で管理する。Brain・作品・版・章のIDに、必要に応じて段落ハッシュ・出現順・見出しを組み合わせる。外部参照は対象IDとrevision、作品内の章は宣言済みパスと検証した本文の同一性を確認する。タグだけの変更で位置を失う必要はない。復元できない場合や本文を取得できない場合は理由を示す。

### 作品タグの語彙の例（参考）

任意の表記規則として原作ごとに `source-work:<作品名>`、主役ごとに `lead:<人物名>` を付ける。例は `["source-work:霧の港","source-work:時計塔の町","lead:灯","lead:凪","短編"]`。最初の半角コロンだけで分割し、接頭辞の大小文字を区別する。値が空、前後に空白がある場合やその他のタグは通常タグとして扱う。元の文字列と順序を保つ。表示用のラベルから同一人物・原作と主役の対応関係・利用者の好みを推定しない。省略は未記録を示す。根拠に基づいて付与し、不確かな役割は空けておく。

利用側は原作と主役を区別しても、通常タグとして扱ってもよい。接頭辞を予約せず表示位置も指定しない。索引のtagsを使うか、objects射影で `tags` を選ぶ。既存の完全一致条件 `{"type":["work"],"tags_all":["source-work:霧の港","lead:灯"]}` などで絞り込める。タグだけなら章の取得も分類オブジェクトの追加も機能宣言も不要。[架空の本棚例](../../../examples/bookshelf)を参照。

## 4. Dataset
v0.1ではUTF-8 CSV（ヘッダー付き）を対象とする。data.pathはcontentに宣言したCSV、columnsはname/type（string/number/integer/boolean/datetime）と任意のunit。空欄はnull。ヘッダー順をcolumnsと一致させ、列名を重複させない。integerはASCIIの `[+-]?[0-9]+`。numberはASCIIの数字を1桁以上含む十進数とし、符号・小数点・指数部（`[eE][+-]?[0-9]+`）は任意。前後の空白や桁区切りを許さずセル全体を照合する。booleanはtrue/false、numberは有限、datetimeはオフセット付き日時。chartのyはnumber/integer、map列もnumber/integerで単位degree。範囲外や欠損は表示しない。CSVを数式として実行しない。大きいデータは部分読み込みと上限を明示する。画像、PDF、音声、3D等はmedia_typeを宣言し、対応可能なReaderで表示するがv0.1の描画方式は規格化しない。

## 5. Reader向け共通検索
タイトル・別名・タグ・summary・型・IDを基本対象とする。本文検索、見出し索引、形態素解析、埋め込みは拡張。検索対象範囲を明示し、未取得・未対応を一致なしと断定しない。リンク、バックリンク、出典、版は共通データから導出する。索引更新はsnapshot単位で切り替える。MCP/HTTPとの接続は将来アダプターとして検討する。

## 6. 複合ページ
page.data.sectionsは1〜100の順序付き項目。各項目は一意の安定idとlabel、およびobject（page/collection以外の詳細表示）またはcollectionとview（そのcollection内の安定view ID）を持つ。型確認前にredirectを解決。pageの入れ子は不可。本文は複製しない。manifest.homeは任意のpage/collection ID順序付き一覧で、正本へ解決し重複排除する。省略時は通常検索とactiveのpage/collectionを提供。レイアウトはReaderの責務。未対応は理由付きリンク・一覧・メタデータへフォールバックし、空・利用不能・部分取得・圧縮済みを区別。各sectionに認可を適用する。

事前集約した型付きデータセットも表示できる。

追加ビューと指定地域での暦集計は[Extended views](views.md)、表示粒度は[Derivation](derivation.md)に従う。従来の追加ビュー提案に優先する。

[Entry points and projections](projections.md)でquery拡張・名前付き射影・任意の既定viewと入口を定義する。端末のナビゲーション配置は独立。

[Compatibility](compatibility.md)に従い欠損・未対応・不正・部分・空を区別。認可済みファイル探索は未登録ファイルを別表示できる。
