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
work.data は shelf（任意）、editions（順序付き）、各editionはid/title/chapters、各chapterはid/title/object。章は他Objectへの参照とし、同一作品内で版ID、同一版内で章IDを一意とする。版を自動的に他の版へ置換しない。完成版の章本文を指すObjectは不変として扱い、改稿は新しい章Objectと版IDを割り当てる。変更のない章は既存Objectを共有できる。v0.1のファイル束は過去revisionの復元を必須としないため、完成版の保持をGit履歴だけに依存させない。表紙はcontent role=cover。読書位置はReader側の利用者データでありBrain本文の正本とは別管理。推奨キーは brain ID、work ID、edition ID、chapter ID、chapter revision、段落位置（正規化テキストのハッシュ＋出現順位）と見出し。更新で復元不能なら章先頭に戻すなど理由を表示する。本文が取得できない場合に補完しない。

## 4. Dataset
v0.1ではUTF-8 CSV（ヘッダー付き）を対象とする。data.pathはcontentに宣言したCSV、columnsはname/type（string/number/integer/boolean/datetime）と任意のunit。空欄はnull。ヘッダー順をcolumnsと一致させる。booleanはtrue/false、numberは有限、datetimeはオフセット付き日時。chartのyはnumber/integer、map列もnumber/integerで単位degree。範囲外や欠損は表示しない。CSVを数式として実行しない。大きいデータは部分読み込みと上限を明示する。画像、PDF、音声、3D等はmedia_typeを宣言し、対応可能なReaderで表示するがv0.1の描画方式は規格化しない。

## 5. Reader向け共通検索
タイトル・別名・タグ・summary・型・IDを基本対象とする。本文検索、見出し索引、形態素解析、埋め込みは拡張。検索対象範囲を明示し、未取得・未対応を一致なしと断定しない。リンク、バックリンク、出典、版は共通データから導出する。索引更新はsnapshot単位で切り替える。MCP/HTTPとの接続は将来アダプターとして検討する。

## 6. 複合ページ
page.data.sectionsは1〜100の順序付き項目。各項目は一意の安定idとlabel、およびobject（page/collection以外の詳細表示）またはcollectionとview（そのcollection内の安定view ID）を持つ。型確認前にredirectを解決。pageの入れ子は不可。本文は複製しない。manifest.homeは任意のpage/collection ID順序付き一覧で、正本へ解決し重複排除する。省略時は通常検索とactiveのpage/collectionを提供。レイアウトはReaderの責務。未対応は理由付きリンク・一覧・メタデータへフォールバックし、空・利用不能・部分取得・圧縮済みを区別。各sectionに認可を適用する。

事前集約した型付きデータセットも表示できる。

追加ビューとUTC集計は[Extended views](views.md)、表示粒度は[Derivation](derivation.md)に従う。従来の追加ビュー提案に優先する。

[Entry points and projections](projections.md)でquery拡張・名前付き射影・任意の既定viewと入口を定義する。端末のナビゲーション配置は独立。

[Compatibility](compatibility.md)に従い欠損・未対応・不正・部分・空を区別。認可済みファイル探索は未登録ファイルを別表示できる。
