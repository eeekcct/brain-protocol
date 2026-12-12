# Brain Protocol（日本語版）

人間とAIが個人知識を継続的に蒸留・維持し、異なるビューアで閲覧するための共通規格。特定のビューア、Gitホスト、モデル、保存サービスに依存しない。

**状態:** 0.1.0-draft。破壊的な仕様変更の可能性がある。[英語版](../../README.md) が正本。

- [Core](spec/core.md)：データモデル、ID、出典、関係、保存形式
- [Maintenance](spec/maintenance.md)：蒸留、統合、整理、削除、検証
- [Presentation](spec/presentation.md)：検索、一覧、グラフ、本棚、表、地図
- [Migration](spec/migration.md)：既存Brainの移行
- [知識圧縮の提案](proposals/compaction.md)：保持方式・粒度・圧縮・検証
- [複合表示の提案](proposals/composite-presentation.md)：複数ビューを組み合わせるページ

提案は未確定で、現行スキーマへの追加ではない。既存の参照検証器はファイル形式を検証するが意味的なレビューや提案の実装は含まない。

Python 3.10+ と jsonschema が必要。リポジトリのルートから以下を実行する。

```sh
python -m pip install -r requirements.txt
python tools/validate.py examples/demo
python -m unittest discover -s tests -v
```

公開例は架空データのみとし、実際の個人知識・非公開の識別子・認証情報・ログは含めない。
