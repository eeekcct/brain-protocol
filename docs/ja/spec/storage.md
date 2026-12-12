# Storage — 0.1.0-draft

交換束はUTF-8 brain.json、任意の参照先方針・[取込状態](ingestion.md)、全manifest IDのobjects/<id>/object.jsonを含む。本文・添付はObjectディレクトリ下。生存Object・redirectは各一度列挙しtombstoneと重複しない。未列挙ファイルは正本ではない。homeは任意のpage/collection順序付き一覧。IDはパス・保存基盤から独立。

JSONの重複キーと非有限数は禁止。パスは空でないスラッシュ区切りの相対パスで、ドット・親・バックスラッシュ・コロン・制御文字・symlinkは禁止。束外へのアクセスと入力の実行は禁止。変更は原子的snapshotで公開。Gitは実装例。revisionは論理版で旧バイトの存在を保証しない。ID、revision、redirect、tombstone、宣言済み本文、方針、取込状態、未知の任意Profile/拡張を保持。認可・バックアップ・検証可能な消去は保存基盤の責務。ファイル削除は消去証明ではない。遅延取得・資源制限を推奨し、部分取得を明示。索引は派生データ。

[Index and synchronization](index.md)は任意の共通メタデータshardとsnapshot単位の再利用を規定する。index pathは予約領域で、方針・取込状態を置かない。

未登録ファイルは正規集合外であり廃棄可能を意味しない。[Compatibility](compatibility.md)参照。通常Readerは全列挙不要。
