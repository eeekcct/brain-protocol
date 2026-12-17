# Brain Protocol（日本語版）

人間とAIが個人知識を継続的に蒸留・維持し、異なるビューアで閲覧するための共通規格。特定のビューア、Gitホスト、モデル、保存サービスに依存しない。

**状態:** 0.1.0-draft。破壊的な仕様変更の可能性がある。[英語版](../../README.md) が正本。

- [Core](spec/core.md)：データモデル、ID、出典、関係、保存形式
- [Maintenance](spec/maintenance.md)：蒸留、統合、整理、削除、検証
- [Presentation](spec/presentation.md)：検索、一覧、グラフ、本棚、表、地図
- [Migration](spec/migration.md)：既存Brainの移行
- [Storage](spec/storage.md)：保存形式
- [Compaction](spec/compaction.md)：保持方式・保護単位・粒度
- [Conformance](spec/conformance.md)：適合プロファイルと共通試験

- [Profiles](spec/profiles.md)
- [Lifecycle](spec/lifecycle.md)
- [Ingestion](spec/ingestion.md)
- [ページ分割による保存](spec/paging.md)
- [Derivation and projection](spec/derivation.md)
- [Extended views](spec/views.md)
- [Entry points and projections](spec/projections.md)
- [Index and synchronization](spec/index.md)
- [Compatibility and unavailable data](spec/compatibility.md)
- [Classification and taxonomy](spec/taxonomy.md)
- [実体・出来事・直接のつながり](spec/entity-graph.md)
- [対象・構成・本人の履歴](spec/entity-context.md)
- [対象の説明・Webリンク・属性の根拠](spec/reference-details.md)
- [関係の意味・根拠・探索・Brain間参照](spec/linked-graph.md)

圧縮、複合ページ、Profile、ライフサイクル、取込、派生・追加ビューは正式ドラフト契約。参照ResolverはObject射影・metric・指定地域での暦集計・地図の点・経路区間を計算し、描画実装ではない。検証器は意味レビューや認可を保証しない。

[名前付き射影の共通カタログ](spec/index.md)を必要に応じて生成し、[連続する章](spec/presentation.md)を検証可能なUTF-8ファイルにまとめられる。作品内の章にはバイト範囲の指定が必須。読み書きは同じドラフトのコミットに固定する。

Python 3.10+ とrequirements.txtの依存ライブラリが必要。相互運用試験にはNode.js 18以上も使う。リポジトリのルートから以下を実行する。

```sh
python -m pip install -r requirements.txt
python tools/validate.py examples/demo --changeset examples/changeset.json
python tools/validate.py examples/entity-graph
python tools/neighborhood.py examples/entity-graph watch-1 --usage
python tools/validate.py examples/entity-context
python tools/neighborhood.py examples/entity-context board --direction in --role brain:item --event-kind purchase --actor jo
python tools/neighborhood.py examples/entity-context setup --role brain:component
python tools/validate.py examples/reference-details
python tools/neighborhood.py examples/reference-details clock --details
python -m unittest discover -s conformance/tests -v
python tools/view_resolver.py examples/demo activity monthly
python tools/view_resolver.py examples/measurements activity table --offset 1 --limit 1
python tools/view_resolver.py examples/views activity monthly
python tools/view_resolver.py examples/views activity route
python tools/view_resolver.py examples/bookshelf library by-shelf --projection
python tools/paged.py pack examples/bookshelf /tmp/brain-paged
python tools/view_resolver.py /tmp/brain-paged library by-shelf --projection --limit 1
python tools/paged.py unpack /tmp/brain-paged /tmp/brain-flat
python conformance/paging_scale.py
```

[本棚の例](../../examples/bookshelf)で原作・主役のタグ、[保存先の指定](spec/storage.md)、[作品内の章](spec/presentation.md)を確認できる。保存先の指定と作品内の章は、それぞれ閲覧側の対応が必要。タグと[索引のプレビュー](spec/index.md)は従来の構造でも利用できる。

[計測の例](../../examples/views)では日本時間の月替わりと、別の走行・同時刻・欠測を含む架空データを使う。上の monthly の結果は1月が1 km、2月が9 kmで、route は5区間になる。

公開例は架空データのみとし、実際の個人知識・非公開の識別子・認証情報・ログは含めない。

`--before BASE` は保守的なスナップショット比較であり、更新実行や権限検査ではない。

[計測の分割例](../../examples/measurements)で、過去のCSVを変えずに追記する形式と表の範囲取得を確認できる。[データセット](spec/presentation.md)と[変更計画の照合](spec/maintenance.md)も参照。
