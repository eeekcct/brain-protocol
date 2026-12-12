# Knowledge lifecycle — 0.1.0-draft

任意のlifecycle.maturityは整理度であり、正しさ・本人の習熟度ではない。fragment（断片）、draft（整理途中）、established（根拠と範囲が整理済み）、synthesized（体系化）。逆方向の変更も可能。成熟度だけで圧縮を許可しない。

verified_atは実質的な最終検証日時。整形・取込日時ではなくupdated_at以下。review_dueはverified_atより前にしない。review_onは再検討契機。期限到来はレビュー候補であり、誤り・削除許可・再検証実行保証ではない。不明日時は省略し、確度・矛盾する根拠を保持する。

scopeは従来の文字列またはsubject必須、versions（厳密なラベルで範囲演算なし）、environment、context任意の構造。欠損は不明で普遍を意味しない。意味と適用範囲が整合する場合に統合し、ラベル一致だけで同一と断定しない。異なる版・環境は別主張または明示範囲を用いる。タグ・別名も同義の場合だけ整理する。
