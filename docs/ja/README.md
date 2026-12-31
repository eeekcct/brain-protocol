# Brain Protocol（日本語版）

人間とAIが個人知識を継続的に蒸留・維持し、異なるビューアで閲覧するための共通規格。特定のビューア、Gitホスト、モデル、保存サービスに依存しない。

**状態:** 0.1.0-draft。破壊的な仕様変更の可能性がある。[英語版](../../README.md) が正本。

## 仕様と実装ガイド

- [仕様一覧](SPEC.md)で共通データ、保存、保守、クエリの契約を確認する。
- [分野別拡張](spec/extensions/README.md)で作品・製品・取引・創作・走行の宣言を確認する。
- [設計図](spec/extensions/blueprint.md)、[再現レシピと実行記録](spec/extensions/recipes.md)と[3Dモデルとシーン](spec/extensions/scene-3d.md)は任意プロファイル。
- [製作図と独立した再製作の記録](spec/extensions/fabrication.md)では、部品表を定義し、モデルや生成コードを使わずにどの版の設計図を検証したかを記録できる。
- **破壊的変更あり。** [移行ガイド](guides/migration.md)に従い、読み書き両方のコミットを固定する。
- [記述・保守例](guides/authoring.md)と[閲覧実装例](guides/readers.md)は参考資料。

## 試す

Python 3.10+ とrequirements.txtの依存ライブラリが必要。相互運用試験にはNode.js 18以上も使う。リポジトリのルートから以下を実行する。

```sh
python -m pip install -r requirements.txt
python tools/validate.py examples/demo --changeset examples/changeset.json
python tools/validate.py examples/blueprint
python tools/validate.py examples/fabrication
python tools/validate.py examples/recipe
python tools/validate.py examples/scene
python tools/validate.py examples/entity-graph
python tools/neighborhood.py examples/entity-graph watch-1
python tools/running.py examples/entity-graph watch-1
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

[本棚の例](../../examples/bookshelf)で原作・主役のタグ、[保存先の指定](spec/storage.md)、[作品内の章](spec/extensions/publishing.md)を確認できる。保存先の指定と作品内の章は、それぞれ閲覧側の対応が必要。タグと[索引のプレビュー](spec/index.md)は従来の構造でも利用できる。

[計測の例](../../examples/views)では日本時間の月替わりと、別の走行・同時刻・欠測を含む架空データを使う。上の monthly の結果は1月が1 km、2月が9 kmで、route は5区間になる。

公開例は架空データのみとし、実際の個人知識・非公開の識別子・認証情報・ログは含めない。

`--before BASE` は保守的なスナップショット比較であり、更新実行や権限検査ではない。

[計測の分割例](../../examples/measurements)で、過去のCSVを変えずに追記する形式と表の範囲取得を確認できる。[データセット](spec/presentation.md)と[変更計画の照合](spec/maintenance.md)も参照。
