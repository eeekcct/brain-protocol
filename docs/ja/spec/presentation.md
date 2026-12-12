# Presentation — 0.1.0-draft

## 1. Reader契約
manifestからobjectsを発見し、メタデータを先に索引化する。本文・添付は必要時にロード可能であるべき。タイトル、要約、型、タグ、別名、状態、関係、根拠、日時は共通に解釈できる。基本一覧、ID解決、本文/添付のフォールバックは必須。権限のない情報は索引・検索・キャッシュに出さない。activeのみを通常一覧に含め、archive/supersededは明示的に選択して表示。redirectは通常一覧から外し、旧リンクから正本へ遷移する。tombstoneは削除済みとして扱う。検索用索引は派生データであり正本ではない。

## 2. Collection
type=collection の `data` は `query` と `views`。queryは type配列、tags_all、status配列、ids配列のAND。各配列の意味：type/status/idsはOR、tags_allは全一致。省略statusはactive。collection自身とredirectは結果に含めない。idsを指定した場合も他の条件とAND。並びは sort（title/created_at/updated_at/observed_at/valid_from と asc/desc）、同値はID昇順、欠損値は末尾。文字列はUnicodeコードポイント順、日時は実際の時刻順。queryなしは通常の全active一覧。任意コード、SQL、JavaScriptを実行しない。

| View kind | 意味と対象 |
|---|---|
| list | 汎用一覧。常にフォールバック可能 |
| graph | 対象と参照関係。許可済みノードのみ |
| timeline | 指定の日時fieldがあるObjectを並べる |
| bookshelf | workだけを棚へ表示。作品・版・章の順序を維持 |
| table | datasetの型付き列と行を表示 |
| chart | datasetの x/y列を用いて可視化。数値単位を保持 |
| map | datasetの緯度・経度列で点を表示（WGS84度）。経路の描画は将来仕様 |
| gallery | assetとcover/attachmentの対応画像を表示 |

viewsは順序付きの `{kind,label,...}`。table/chart/mapにはdataset ID、chartにはx/y、mapにはlatitude/longitudeを指定する。指定datasetはquery結果に含まれる必要がある。timelineには date_field。対応していないviewは一覧に戻り、理由を表示する。表示ヒントにレイアウト、UI色、画面遷移、特定アプリの識別子は含めない。

## 3. 作品・読書
work.data は shelf（任意）、editions（順序付き）、各editionはid/title/chapters、各chapterはid/title/object。章は他Objectへの参照とし、同一作品内で版ID、同一版内で章IDを一意とする。版を自動的に他の版へ置換しない。完成版の章本文を指すObjectは不変として扱い、改稿は新しい章Objectと版IDを割り当てる。変更のない章は既存Objectを共有できる。v0.1のファイル束は過去revisionの復元を必須としないため、完成版の保持をGit履歴だけに依存させない。表紙はcontent role=cover。読書位置はReader側の利用者データでありBrain本文の正本とは別管理。推奨キーは brain ID、work ID、edition ID、chapter ID、chapter revision、段落位置（正規化テキストのハッシュ＋出現順位）と見出し。更新で復元不能なら章先頭に戻すなど理由を表示する。本文が取得できない場合に補完しない。

## 4. Dataset
v0.1ではUTF-8 CSV（ヘッダー付き）を対象とする。data.pathはcontentに宣言したCSV、columnsはname/type（string/number/integer/boolean/datetime）と任意のunit。空欄はnull。ヘッダー順をcolumnsと一致させる。booleanはtrue/false、numberは有限、datetimeはオフセット付き日時。chartのyはnumber/integer、map列もnumber/integerで単位degree。範囲外や欠損は表示しない。CSVを数式として実行しない。大きいデータは部分読み込みと上限を明示する。画像、PDF、音声、3D等はmedia_typeを宣言し、対応可能なReaderで表示するがv0.1の描画方式は規格化しない。

## 5. Reader向け共通検索
タイトル・別名・タグ・summary・型・IDを基本対象とする。本文検索、見出し索引、形態素解析、埋め込みは拡張。検索対象範囲を明示し、未取得・未対応を一致なしと断定しない。リンク、バックリンク、出典、版は共通データから導出する。索引更新はsnapshot単位で切り替える。MCP/HTTPとの接続は将来アダプターとして検討する。

複数ビューのページ構成と追加ビューは[複合表示の提案](../proposals/composite-presentation.md)。現行の必須機能ではない。
