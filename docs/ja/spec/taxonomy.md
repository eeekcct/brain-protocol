# 分類とTaxonomy — 0.1.0-draft

## 1. 軸の分離

core typeは知識の性質で、主題ではない。profileは構造的意味、media typeは符号化、tagは自由ラベル、relationは関係、collectionはqueryによる集合。固定の世界共通分類は不要。主題・用途分類は任意でBrain自身が持つ。分野ごとにcore typeを追加せず、既定分類への押込みを強制しない。

categoryは通常のconcept Objectに `profiles["brain:taxonomy"] = {"version":1,"data":{"kind":"category"}}` を付けたもの。安定Object ID、title、aliases、summary、provenanceを用いる。既存の空taxonomy profile（concept/collection）は説明用途のままで分類ノードにならない。concept以外のcategory markerは不正。同名・同aliasは許容し、同一性や意味同等性の証明にしない。物理pathやUIアイコン・色・ナビゲーションと独立。

## 2. 階層と直接所属

categoryの既存part_of relationが上位categoryを表す。親は0個以上、複数親可。redirect解決後の親は全てcategory concept。必須の木でなく有向非循環グラフ。自己参照と循環を禁止。他relationの意味は従来通り。

redirectでもcategoryでもない通常Objectは任意classifications（1〜100個、一意のcategory ID）を持てる。省略は直接所属の記録なしで、該当分類が存在しないという証拠ではない。直接redirectで正規IDに解決・重複除去し、未知/tombstone/非categoryは不正。category自体はclassificationsでなく階層を用いる。祖先への自動所属は保存しない。Readerは正本を複製せず複数groupに同一Objectを表示できる。

categoryのstatusと所属は独立。archived/supersededへの明示参照は有効、statusを開示して所属の無断削除や代替をしない。結果Objectには通常のactive既定を適用。意味が同等な統合のみ安定IDのredirectで表す。改名・階層移動・再分類でIDを変えない。統合済みcategoryのredirectも、現行Objectからの参照がなくなった後のsnapshotで分類IDとして保持する。追加の同等統合時は最終categoryへ直接解決し、通常保守で別用途への再利用や独立categoryとしての復活を行わない。曖昧な分割は複数先redirectでなくレビューと明示的な所属/queryの再割当。

## 3. QueryとProjection

collection queryの任意categories_all、categories_any、categories_none。all/anyは非空、noneは空可。各最大100個の一意IDを正規category IDに解決。既存type/ids/tags/statusと全条件AND。各categoryの一致は直接所属、include_descendants=true時は自身または到達可能な子孫への直接所属。既定false、指定時はcategory条件必須。否定は記録済み所属の除外であり、想定し得る主題全ての否定ではない。文章・ラベル・folder・alias・一般part_ofから所属を推測しない。

名前付きobjects projectionでclassificationsを選択可（正規直接IDの昇順重複なし、記録なしは[]）。group_by=categoryは出力Objectを各直接所属のgroupへ、記録なしはnull groupへ。祖先query展開と独立し、所属を捏造しない。items・matched/returnedは一意で、group内での重複所属を許す。group件数合計はreturnedを超え得る。keyは正規IDの文字昇順・null末尾、所属順序は結果順。描画時は認可済みtitle/statusだけ用いる。

未対応・権限外・不完全な分類metadataを否定一致や完全な未分類groupにしない。権限外分類・所属・件数を漏らさない。完全な認可済みquery範囲を確認できないReaderはCompatibilityに従い部分/利用不能を報告。Brain横断分類・認可定義ではない。

## 4. 機能宣言と索引

明示category、classifications、category query/projection項目を使うsnapshotはmanifest.required_featuresにbrain:taxonomy-v1を必須宣言。旧Readerが所属条件を黙って無視しないようにする。対応実装は分類query/projectionの意味を理解するか影響結果を明示拒否し、未対応Writerは意味上の書込拒否。従来の説明用空taxonomy profileのみなら宣言不要。

既存任意indexにclassificationsと明示category profile markerだけ含める。階層は索引内part_of等metadataから導出。新path、category別fetch、全tree列挙、永続推移閉包不要。認可境界は維持。参照Resolverは解決ごとに隣接グラフと直接所属mapを構築し、category queryごとに候補IDを一度計算。本文再帰取得や全祖先組の事前展開はしない。資源上限を適用。参照検証はローカル正本metadataを走査し、本番通信実装ではない。

## 5. 保守

分類は変化する解釈。原本record/asset、安定IDを保持し、未分類を許容、不確かな所属を確定事実と区別。通常知識/変更計画に根拠・理由を記録可。category ID参照・query・entry point・索引再生成を同一snapshotで照合して原子的公開。分類やcollection廃止を理由に知識を消さない。保守的比較器は既存category IDの削除・非category化を拒否し、categoryへのredirectは許容。既存category redirectはcategory redirectとして保持。明示レビュー済み移行/消去は別。曖昧ラベル・継承所属を含む統合の意味レビューは別途必要。自動分類アルゴリズムやMaintenanceを超える必須周期は規定しない。

[Compatibility](compatibility.md)、[Profiles](profiles.md)、[Projections](projections.md)、[Index](index.md)参照。
