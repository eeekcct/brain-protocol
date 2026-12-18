# データセットの指標と暦集計

metricのcountは非null数、他は数値列のsum/min/max/mean。非nullなしはcount=0、他null。countの単位1、他は列単位を継承。平均の平均や異なる単位の混合をしない。meanはsum/count。結果はcountとrows（全入力行）を含む。演算はCSV順の有限binary64、非有限中間/結果を拒否、負のゼロを正規化。絶対値9007199254740991超の整数は数値集計未対応、原本保持。

rollup-chart.aggregateはdatetime列time_field、interval(day/month/year)、timezone、field、operation。timezoneは `UTC` または `Asia/Tokyo` のような対応済みの地域形式のIANA識別子とする。公開時に識別子を検証する。タイムゾーン規則の対応は集計ごとに判断し、未対応の集計は実行せず、独立した結果を引き続き利用できる。各時刻を指定地域の現地時刻に変換してから暦で区切り、結果に地域名を含める。未対応の地域はエラーとし、端末の時刻やUTCで代用しない。タイムゾーンデータの規則が結果に影響する場合はその版もキャッシュの識別に含める。YYYY-MM-DD、YYYY-MM、YYYYの昇順、日時欠損は除外数を記録。空期間を作らず日付から完全性を推定しない。各区間はmetric規則。明示的に派生データとして保存しない限り一時結果。
