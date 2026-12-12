# Derived data and projection — 0.1.0-draft

任意derivationはsourceの厳密なID/revision、method、人間向けrecipe、reproducibleを示す。source ID一意。redirectは探索用で過去バイトの証明ではない。未来revision・依存循環・不明またはtombstone ID参照は禁止。prune時は根拠を捏造せず依存する派生参照も整合させる。全sourceが同一ID・revisionの現行正本として利用可能で、さらにその派生依存も最新の場合だけ最新扱い。変更・redirect・過去版欠損は古い/利用不能とし、別revisionを無断代用しない。reproducible=trueは再生成可能という主張であり、削除前に検証する。実行コードや削除許可ではない。完全保持・認可・保持方針を優先し、派生キャッシュで正本を置換しない。

overview（題・要約・型・scope）、standard（概要とprimary本文）、full（標準に添付・関係・根拠）を取得粒度として使える。別々の保存正本を作らない。欠損する要約・根拠は正本として生成せず、省略または生成プレビューと明示する。全粒度に認可を適用。古い派生結果は明示または理由付き非表示。参照だけで原本・過去版・再生成条件が利用可能とは限らない。

決定的な集計とUTCロールアップは[Views](views.md)。任意フィルタパイプライン・結合・式・IANAタイムゾーン集計・自動キャッシュ再生成は将来課題。discover/search/get/expand/project/queryおよびplan/diff/validate/compact/audit/applyなどの操作APIは将来候補。通信・変更APIは未規定。計画と実行結果を区別する。

[Entry points and projections](projections.md)で有界な名前付きobjects/metric/rollupを追加。キャッシュ/事前計算は全依存・query所属・認可範囲と照合する。任意pipelineと自動代替は将来。
