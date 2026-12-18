# Entry points and projections — 0.1.0-draft

## 入口

manifestは順序付きentry_pointsを任意宣言できる。各項目は一意の安定id、label、target Object ID。任意viewまたはprojection（両方不可）は対象collection内の安定ID。redirect解決後に検証する。単純targetは任意の生存Objectを参照可能。従来のhomeは既定page/collection一覧として独立維持。collectionの任意default_viewは宣言済み安定view ID。省略時は最初のviewまたは安全な一覧。entry_points省略時はhomeと通常検索から発見し、空配列は推奨入口なし。

入口は人間・AI・ツール共通。projection入口は構造化結果を示し、Readerは互換viewまたは安全な表/一覧を使える。アイコン、タブ数、メニュー配置、色、端末設定、実行コードは規定しない。入口は認可や先読みを強制しない。Readerの配置・個人上書きは別管理し、repository/Brain識別子と安定entry/Object/view IDに紐付け、path/labelを識別子にしない。欠損した上書きを勝手に別対象へ変更しない。

Writer/Maintainerは毎回参照を検証し、整理・削除時に入口・既定view・projection・page参照を照合する。意味保持する改名/redirectでは入口IDを維持し、意味が変わる対象には新ID。active・認可規則を迂回せず、明示されたarchived/supersededは状態表示する。

## Query

既存queryに任意tags_any（非空、いずれか一致）とtags_none（いずれも一致しない）を追加。全条件AND、欠損条件は制限なし、空tags_noneは除外なし。既存redirect/active既定/sort/欠損値規則に従う。未知・権限外を存在しないと断定しない。任意式・リモート結合・暗黙の外部取得・scriptは不可。

## 名前付きProjection

collection.data.projectionsは任意の一意ID付き有界定義。宣言的なデータ結果であり保存複製・画面配置ではない。描画なしで取得できる。全て認可済みsnapshotとcollection query範囲に従い、dataset型射影はquery結果内のdatasetを参照。未対応/不明は明示し、結果を捏造しない。

| kind | 定義 | 出力 |
|---|---|---|
| objects | 任意select/sort/group_by/limit | 順序付き項目、matched/returned、stale IDs、任意group |
| metric | dataset, field, operation | 値・単位・count・rows |
| rollup | dataset, aggregate | 指定地域の暦バケット・件数・missing_time |

objectsはquery選択→sort→limit→groupと項目選択の順。projection.sortがquery.sortに優先、双方なしはID昇順。Presentationの文字/時刻・欠損末尾・同値ID規則。limitはgroup前の全体上限（指定時1〜10000）で完全性の意味ではない。select既定はtitle/type/status/revision、idは常に出力し選択欠損値はnull（classificationsのみ直接所属記録なしの場合[]）。selectはスキーマ列挙のみ、shelfはwork.data.shelfを表す。任意JSON path式なし。group_byはtype/status/shelf/category。groupはkey（文字列/null）と順序付き所属ID、key文字昇順・null末尾。items内でObjectを複製しない。category groupは複数所属を許容。出力はkind, source（collection ID/revision）, matched（limit前）, returned, items, stale_ids、任意groups。stale_idsは派生が古い出力Objectを示す。派生collection自体は最新であること。結果はcollection revisionだけでなく認可済みsnapshotに依存。部分範囲を明示し、権限外件数を漏らさない。

metric/rollupは[集計クエリ](query/aggregates.md)の演算・単位・指定タイムゾーンの暦・制限・欠損規則を厳密に再利用。独立出力kindはmetric/rollup、sourceは正本dataset ID/revision。1定義1集計。複数定義は同じdatasetバイトを再利用可。

## Viewと事前計算

list/summary/bookshelfはobjects projectionを参照でき、独自に分類/並替えしない。bookshelfはworkのみ描画。選択ID・順序・分類を守る。selectは構造化結果の項目指定で認可ではなく、描画側は対象IDの許可済み追加メタデータを取得可能。metric/rollup-chartは対応するmetric/rollup projectionか従来のinline dataset/field/aggregateのいずれか一方。既存定義は有効。見た目は指定しない。未対応を明示し、許可された通常collection一覧に戻す場合も射影結果と偽らない。

重い計算は[Derivation](derivation.md)に従う明示的な派生datasetと保持範囲で公開、またはadapterの一時結果キャッシュを利用する。再利用は厳密な定義・全依存とquery所属snapshot（追加/削除含む）・認可範囲を照合。collection revision単独では不足。同等性・依存・範囲が不明な事前計算を無断代用しない。型付き事前計算datasetは直接利用可。汎用自動materialization/キャッシュ代替、任意pipeline、結合は将来。schedule、実行関数、HTTP API、個別viewer設定は規定しない。

参照Resolverは独立したobjects/metric/rollupと、projection付きlist/summary/bookshelf（データ結果のみ）・metric/rollup-chartを解決する。描画・本番認可は実装しない。

[Taxonomy](taxonomy.md)で分類条件、子孫選択、所属項目射影、重複所属groupを追加。他のgroupは従来通り互いに素。

objects射影は参照するビューがなくても任意の[カタログ](index.md)として公開できる。同じ射影を使うビューは結果を共有する。表示側での絞り込みは射影の件数制限後に行い、元の収録範囲を明示する。
