# Ingestion state — 0.1.0-draft

manifestの任意ingestion pathはingestion.schema.jsonに従うローカルUTF-8 JSONを指す。継続状態であり資格情報・スケジューラではない。source IDは一意。項目の同一性は(source ID, opaque key, アダプタ定義の安定入力バイトのSHA-256)。同じkeyでdigestが異なる入力は別版。バイト正規化はアダプタが別途説明する。同一組は重複禁止。cursorはsource固有の任意不透明値。秘密・認可URL・私的な原本をkey/cursorに入れない。

pending/failedは再試行対象、handledは取り込み・照合成功、ignoredは方針に従う意図的除外。failed/ignoredは理由必須。任意objectsは現行正本への参照で、redirect解決する。権限の根拠にせず、削除時は参照を整理する。処理済み事実は維持できる。

知識更新と処理状態を原子的に公開する。cursorを進めて飛ばす全項目がhandled/ignoredまたは再試行可能な状態として永続化済みであること。失敗を入力なしと混同しない。同一入力は冪等に照合する。重複防止・未処理・対象範囲を再構築できる場合だけ受領記録を圧縮する。固定削除ノルマなし。異なるアダプタ間でcursorを共有しない。権限消失は明示。状態にも可視性・消去方針を適用する。
