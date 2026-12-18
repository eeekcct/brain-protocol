# 記述と保守の例

参考資料。作成者、閲覧アプリ、アダプターが各自で選ぶ実装例。

## テーマ一覧と対象別の索引（参考）

カテゴリは何に関する情報かを示す。コレクションは、その一覧に何を載せるかを決める。例えば、野外調査の手引き、測定器、購入記録には同じ分類を付けられる。テーマ一覧には手引きを載せ、測定器は検索可能な索引に置き、購入記録を測定器に結ぶ。手引きから測定器や観測記録の一覧を直接参照できる。読み手は手引きのそばにリンクを示し、親の一覧には参照先を展開せずに済む。

[分類](../spec/taxonomy.md)を使う場合、例えば次のようにカテゴリと明示した掲載対象の積集合を取る。

```json
{"categories_all":["fieldwork"],"ids":["guide","survey-project"]}
```

増え続ける一覧なら、掲載用のローカルタグや目的に合う型を条件にする。索引には別のクエリを用意する。記事と実体の両方が concept になり得るため、型だけでは区別できない場合がある。名前付きビュー、投影、カタログの内容をクエリと一致させる。読み手が一律に実体を隠すと、実体を探すための索引まで壊れてしまう。

移動には通常の直接参照を使う。[役割付きの関係](../spec/linked-graph.md)を表示するときは方向と条件を保つ。言及から使用実績や所有を推定しない。公開前に変更前後の結果を正規IDで比較し、一覧から移した記録まで入口から辿れるかを確認する。元の分類・出典・関係を保つ。これは既存項目による作成例で、予約タグや新しい機能宣言は追加しない。

## 作品タグの語彙の例（参考）

任意の表記規則として原作ごとに `source-work:<作品名>`、主役ごとに `lead:<人物名>` を付ける。例は `["source-work:霧の港","source-work:時計塔の町","lead:灯","lead:凪","短編"]`。最初の半角コロンだけで分割し、接頭辞の大小文字を区別する。値が空、前後に空白がある場合やその他のタグは通常タグとして扱う。元の文字列と順序を保つ。表示用のラベルから同一人物・原作と主役の対応関係・利用者の好みを推定しない。省略は未記録を示す。根拠に基づいて付与し、不確かな役割は空けておく。

利用側は原作と主役を区別しても、通常タグとして扱ってもよい。接頭辞を予約せず表示位置も指定しない。索引のtagsを使うか、objects射影で `tags` を選ぶ。既存の完全一致条件 `{"type":["work"],"tags_all":["source-work:霧の港","lead:灯"]}` などで絞り込める。タグだけなら章の取得も分類オブジェクトの追加も機能宣言も不要。[架空の本棚例](../../../examples/bookshelf)を参照。

## レビューの周期

毎日：新規情報＋関連知識、加えて既存領域の一定量を確認。毎週相当：重複候補、孤立、古い状態、参照不整合を横断レビュー。毎月相当：分類・粒度・コレクションを再検討。周期は実装・運用設定で変更可。孤立・古さ・閲覧回数のみを削除根拠にしない。

## Markdownリポジトリの取り込み

既存のMarkdownリポジトリを破壊せず、別ブランチまたはコピーで段階的に移行する。

1. READMEと現行のAGENTS.md、保持・公開・アクセス方針を読み、矛盾する場合は既存方針を優先。会話や機密の原本を無断で複製しない。
2. 目次とファイル一覧を走査して、正本候補・原本・成果物・派生情報を分類。意味のまとまりごとに安定IDを割り当てる。既存path→IDの移行表をローカルに持つ。
3. Markdownは原文を保持したままcontentとして移す。出典・日付・確度は既存記録から移し、未知を推測で埋めない。必須日時が不明な場合は移行時点の登録日時として記録し、観測日時とは区別。派生知識の根拠が不明なら元の文書のlocatorを付け、review=unreviewedとする。
4. プロフィール→preference/concept、学習→concept/claim、開発→project/decision、レシピ→conceptまたはwork、創作→work/record、計測→dataset。分類は文書の意味による。既存のフォルダ構造はcollectionで再現できる。
5. 本棚を作品・版・章に写像し、完成原稿のハッシュを比較。索引・一覧は再生成可能な派生データとする。
6. 機械検証＋人間の意味レビュー。固有情報が残ること、出典・リンク・版が解決することを確認。蒸留エージェントをdry-runで試す。Viewerは新形式と既存形式を切り替えて比較する。
7. 移行承認後に切替。旧版を復元できるようにする。ただし明示的な消去要求を履歴保持で妨げない。

## 対象に関する履歴

「黒い時計を買った」という購入記録と、後日の走行記録から同じ個体を指せる。価格は購入記録、距離は走行記録が保持する。同型の2本目には別IDを割り当てる。履歴が増えても1本目の revision を変更する必要はない。

[架空の例](../../../examples/entity-context)には購入者2人、販売店、施設、製品、ソフトウェア、サービス、プロジェクト、自然現象が登場する。構成と購入の数量を意図的に変えてある。

```sh
python tools/validate.py examples/entity-context
python tools/neighborhood.py examples/entity-context board --details --section subject
python tools/neighborhood.py examples/entity-context board --direction in --role brain:item --event-kind purchase --actor jo
python tools/neighborhood.py examples/entity-context board --section configuration
python tools/neighborhood.py examples/entity-context setup --role brain:component
python tools/neighborhood.py examples/entity-context service --actor jo --role brain:instrument
python tools/neighborhood.py examples/entity-context port --section subject
```
