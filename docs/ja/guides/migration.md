# 5b0d93d 時点のドラフトからの移行

破壊的変更を含む。新旧ともに `0.1.0-draft` のため、移行元と移行先で使うコミットをそれぞれ固定する。公開前に読み書き両方の処理系を更新する。[移行時の保護規則](../spec/migration.md)も参照。

## コピーを調べる

認可済みの移行元を従来のツールで検証する。新しいリポジトリからコピーに対して `python tools/inspect_migration.py PATH` を実行する。ページ分割を含む登録済みメタデータと保守方針を読み、追加する分野ID、廃止プロファイル別の件数、レビュー予算の有無を返す。書き込みは行わない。移行元の妥当性やラベルの同義性は判定しない。

## 移行先を準備する

1. [拡張一覧](../spec/extensions/README.md)に従って報告されたIDを `required_features` に追加する。既存のグラフ・文脈・作品内の章・型付き関係などの宣言を残す。不透明な役割は親機能の有効化前に意味を確認する。既存の出来事名と十進値を維持する。歩行には走行拡張なしで `brain:distance` を使える。
2. manifest が参照する保守方針の `review_budget` を運用設定に移し、値を確認してから方針ファイルの項目を削除する。操作の許可、条件、保護型は維持する。周期に共通の既定値はない。
3. `brain:architecture`、`brain:book`、`brain:model-3d` v1、`brain:comparison`、`brain:learning-path` は廃止する。利用中のものは版と内容を保ったまま管理下の名前空間へ移す。架空例では `example:architecture` を使用。キーが衝突したら中断する。参照、保護指定、セレクタを照合し、変更したオブジェクトの revision と更新日時を進める。ID、版、本文のバイト列を維持する。保護対象の変更は別途審査する。
4. 該当する索引、カタログ、ページ、外部参照の固定値を再構築する。`python tools/validate.py PATH` で検証し、移行元とID集合、保護対象のバイト列、クエリ結果、リンク、根拠、再試行状態を比較する。通常の `--before` は両方が現行仕様に適合することを前提とし、この移行の承認には使えない。レビュー後に原子的に切り替える。

## ツールの変更

利用集計は `python tools/running.py examples/entity-graph watch-1` で独立した結果を取得する。従来の `neighborhood.py --usage` と `Neighborhood.usage` は廃止。Python では tools を検索パスに加えて `running.running_usage(graph, ident)` を使う。ローカルの `filter_catalog` と `work_labels` は `recipes.local_search` に移動した。描画、しおり、タグの表示、実行周期は各実装で管理する。

新しい `brain:model-3d` v2 は、GLBを照合した上で明示的に登録する。旧マーカーの版番号だけを変えてはならない。開発途中の `brain:scene-3d` に単体GLBの model と sha256 を記録した場合も、内容を確認し、モデルのプロファイルに移す。シーンには配置を記録する。
