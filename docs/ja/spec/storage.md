# Storage — 0.1.0-draft

以下は共通規則と従来形式を定める。[ページ分割](paging.md)を宣言した場合は所属、投影、CSV断片、受領記録の物理配置にその規則を優先する。Writerは不透明なJSON数値を丸めず保持する。正確に処理できない場合は再書き込みを中止する。

交換束はUTF-8 brain.json、任意の参照先方針・[取込状態](ingestion.md)、各IDにつき1つの `object.json`（既定は `objects/<id>/object.json`）を含む。本文・添付はObjectディレクトリ下。生存Object・redirectは各一度列挙しtombstoneと重複しない。未列挙ファイルは正本ではない。homeは任意のpage/collection順序付き一覧。IDはパス・保存基盤から独立。

JSONの重複キーと非有限数は禁止。パスは空でないスラッシュ区切りの相対パスで、ドット・親・バックスラッシュ・コロン・制御文字・symlinkは禁止。束外へのアクセスと入力の実行は禁止。変更は原子的snapshotで公開。Gitは実装例。revisionは論理版で旧バイトの存在を保証しない。ID、revision、redirect、tombstone、宣言済み本文、方針、取込状態、未知の任意Profile/拡張を保持。認可・バックアップ・検証可能な消去は保存基盤の責務。ファイル削除は消去証明ではない。遅延取得・資源制限を推奨し、部分取得を明示。索引は派生データ。

[Index and synchronization](index.md)は任意の共通メタデータshardとsnapshot単位の再利用を規定する。index pathは予約領域で、方針・取込状態を置かない。

未登録ファイルは正規集合外であり廃棄可能を意味しない。[Compatibility](compatibility.md)参照。通常Readerは全列挙不要。

## 保存先の指定

`brain.json` に空でない対応表 `"object_roots": {"harbor": "works"}` を置く場合、`required_features` に `brain:object-roots-v1` が必要。キーはredirectを含む `objects` のIDに限る。値はIDと同じ書式のディレクトリ名1つで、`index` と `objects` は指定不可。指定時は `<root>/<id>/object.json`、この例では `works/harbor/object.json` を使う。未指定IDは従来どおり。保護ファイルや章を含む本文のパスは各オブジェクトのディレクトリからの相対指定とする。指定先と方針・取込状態のファイルは重ねない。

索引の有無を問わず、固定したスナップショットの対応表で解決する。全件走査や型・分類からの推測を避け、指定先がなくても旧パスを代用しない。派生索引で対応表を上書きしない。既存の無関係なファイルを保持し、移動先が衝突する場合は中止する。移動だけならIDとrevisionを維持し、対応表・ファイル・変更した索引を一括公開する。機能未対応時は[互換性規則](compatibility.md)に従う。

各オブジェクト直下のobject.jsonはメタデータ専用とし、コンテンツに指定しない。保守方針と取込状態は互いに別ファイルとし、manifest、既定・指定先のオブジェクトディレクトリ、索引用の領域と重複させない。索引の書き出し先に旧索引の記述子にないファイルがあれば上書きを拒否する。
