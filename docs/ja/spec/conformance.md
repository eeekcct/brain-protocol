# Conformance — 0.1.0-draft

正確な仕様revision、profile、対応機能/媒体/view、証拠を宣言する。profileは独立。

| Profile | 必須契約 |
|---|---|
| Reader | version、ID解決、active一覧、基本検索、認可境界、本文または安全なメタデータへのフォールバック、未対応・部分・縮約の明示 |
| Writer | ID、revision、未知の任意拡張、正本を保持。パス・参照検証、未知必須機能拒否、原子的公開 |
| Maintainer | Writerに加え方針、照合、既存領域レビュー、ステージング、期待revision・保護検査、不明損失の保留、実際の結果の証拠 |

graph/timeline/bookshelf/table/chart/map/gallery/pageは任意能力。対応を宣言し未対応時はフォールバック。pageは順序付きsectionリンク一覧でもよい。AIアルゴリズムやUIは規定しない。conformance/cases.jsonは合成fixtureに対する言語非依存変更と期待結果。Pythonは限定的な参照検証器。認可、意味保持、正確性、実際の原子性は別証拠が必要。

[Extended views](views.md)とSemantic Profileは任意Reader能力で対応名・版を宣言。Writerは未知の外部Profileを保持。取込状態を使うMaintainerは原子的カーソル・再試行契約に従う。conformance/view-cases.jsonはmetric/UTCロールアップ期待値であり、描画や認可の証明ではない。

名前付き射影・共通索引は任意能力。索引公開Writerは正本の完全な厳密転記を検証。Readerはhashと範囲を検査しfallback/部分を明示。通信再利用・認可は別証拠。参照テストはshard生成、古いentry、破損、差分再利用候補、射影・入口参照を検証し、実通信回数は証明しない。

[Compatibility](compatibility.md)で保守的保持とfallbackを定義。参照比較は同一IDの既存不透明値・未知関係を検査するが隠れた参照や未登録ファイル保持は証明しない。

分類対応はbrain:taxonomy-v1で宣言。参照検査はcategory ID、階層、所属参照、機能宣言、射影所属を検証する。比較器は既存category redirectも含め分類ID削除・非category化を保守的に拒否。統合の意味同等性や認可は機械保証しない。

描画・経路の区切り・現地暦の集計・カタログ・タグ語彙は任意能力で、データ全体の機能宣言を要求しない。対応を表明する結果はすべての引数の意味を守り、実行できない結果は未対応と明示する。未知のrequired_featuresには引き続き互換性規則を適用する。`conformance/catalog-cases.json` で正本・全体索引・カタログの結果の一致を検証する。
