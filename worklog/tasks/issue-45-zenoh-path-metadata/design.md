# Issue #45 設計提案: Zenohフレームの処理経路path

状態: **提案**。本書はIssue #45の設計成果物であり、既存契約の承認状態やIssue #19/#20の実装仕様を変更しない。

## 推奨案

フレームmetadata JSONに、最小の順序付き `path` 配列を持たせる。各イベントは `service`、`action`、`at` の3項目だけとする。pathは、現在のSampleがどの処理を経て派生したかを示す。イベントを追加するConsumerは受信Sampleを書き換えず、出力Sample用にpathをコピーして追記する。

```json
{
  "path": [
    {"service": "io_env", "action": "publish", "at": "2026-12-09T08:00:00.123Z"},
    {"service": "detector", "action": "read", "at": "2026-12-09T08:00:00.140Z"},
    {"service": "detector", "action": "process", "at": "2026-12-09T08:00:00.152Z"},
    {"service": "detector", "action": "publish", "at": "2026-12-09T08:00:00.154Z"},
    {"service": "tracker", "action": "read", "at": "2026-12-09T08:00:00.170Z"},
    {"service": "tracker", "action": "process", "at": "2026-12-09T08:00:00.181Z"},
    {"service": "tracker", "action": "publish", "at": "2026-12-09T08:00:00.184Z"}
  ]
}
```

例はイベント形を示すもので、Zenoh attachmentの配置は既決事項としない。Issue #18のローカル設計書はJPEG payloadと同一SampleのJSON attachmentを提案するが、文書には「実装仕様としての承認前」とある。Issue #45側でも、#18の承認状態を確認してから同じmetadata JSONへの `path` 追加を後続実装へ渡す。

## フィールドとイベントの意味

| field / action | 提案する意味 |
|---|---|
| `service` | 変更されにくい論理サービス識別子。コンテナの一時IDや表示名ではなく、運用設定で一意に割り当てる。提案文字集合は `[A-Za-z0-9_-]{1,64}`。 |
| `action=publish` | 送信Sampleにpathを確定した後、当該サービスがZenoh送信APIを呼び出す直前に発行を試みることを記録する。API成功・Subscriber配送・受信成功の証明ではない。APIが失敗した場合はローカル診断へ記録する。 |
| `action=read` | 派生出力の生成に実際に使った入力Sampleを当該サービスが取得したこと。1つの親Sampleからの派生出力につき、その入力取得を1回記録する。単なる監視・閲覧のみで出力を作らないreadはpathに含めない。 |
| `action=process` | 入力内容または出力内容に関与する変換・判定が完了したこと。素通し転送のように変換・判定をしない場合は省略する。 |
| `action=record` | REC_ENV等が永続化を完了したこと。受信やメモリqueueへの投入だけでは記録済みとしない。新Sampleも生成・発行する場合のみ、その派生pathへ含める。記録のみならmanifest/local logを正本とする。 |
| `at` | 対応イベントを記録する観測点の時刻。`publish`は送信API呼出し直前、それ以外のactionは成功・完了時点とする。UTC RFC 3339、ミリ秒3桁の提案形式（例 `2026-12-09T08:00:00.123Z`）。 |

サービスは出力Sampleを構成する際、実際に行ったactionだけをイベント発生順に追記する。派生出力なら典型例は `read → process → publish`、素通しなら `read → publish`。`publish`だけはSample自身に記録するため送信API呼出し直前の発行試行を表し、API呼出し結果は別のローカル診断で扱う。recordした後に派生Sampleを送る構成なら、その永続化成功も出力pathへ追記する。`read`はその出力作成に使った親Sampleを取得した記録、`process`は出力内容に関与する変換・判定の記録とし、単純閲覧・非関与処理は含めない。

## 時刻・順序と時計同期

- `at` はイベント観測時刻であり、撮影時刻・media PTSを表す既存の `source_time` を置き換えない。
- path配列順が継承された処理系譜の順序の正本。`at` の大小で配列を並べ替えない。
- UTC形式は表記を揃えるが、コンテナ間の時計同期・精度は保証しない。異なるホストの `at` から厳密な遅延や全体時系列を断定しない。
- `publish` は送信APIを呼び出す直前の発行試行であり、ローカルAPI受付成功、配送保証、REC_ENV保存成功を示さない。呼び出し失敗はSample自身に書き戻せないため、ローカル診断が必要。`record` は別の永続化完了点。

## 伝播・参照のみ・分岐

Zenoh Sampleとそのmetadata/attachmentは発行時の値として扱い、Consumerが共有入力へ追記しない。

1. IO_ENVは初期フレームのpathに `publish` を記録する。
2. Consumerが後続Sampleを作る場合、元pathをコピーし、その派生に実際に関係した `read`、`process`、`record`、`publish` を発生順に追記して出力する。
3. 参照だけで出力しないConsumerの閲覧履歴は、共有pathに後から追加できない。必要ならConsumer-local log/metricに記録する。全参照者を共有ヘッダーで追跡する機能は本提案の対象外。
4. 複数出力へ分岐する場合は各出力が入力pathの共通prefixをコピーし、それぞれのイベント列を独立に持つ。一方の分岐のイベントをもう一方や元Sampleに書き戻さない。本案は1つの親Sampleを引き継ぐ線形なpathであり、複数親Sampleを合成する出力は親系譜をすべて曖昧なく表せないため対象外とする。合成系譜を追う必要があれば、親IDや複数pathを含む別設計が必要。

例: `IO_ENV publish → A read/process/publish → B read/process/publish`。Aが派生出力を作らず閲覧だけなら、そのreadは次のSampleのpathには現れない。

## path長の提案上限

初期値の**暫定推奨**として、1 pathにつき最大32イベント、`service`は最大64文字のASCII ID、`at`は固定24文字のUTC RFC 3339ミリ秒表記、actionは上記4値に制限する。pathはUTF-8 compact JSONでシリアライズし、最大5 KiBとする。規範上限はイベント数とbyte数の両方とし、追加時にどちらかを超えた場合は新しい派生Sampleの発行を拒否し、サービス側の診断/counterへ記録する。履歴を黙って切り詰めない。元Sampleや他の分岐は影響を受けない。

これらは既存の実測や一般的な最大処理深度から導いた確定値ではない。32件と5 KiBは小さな上限候補であり、Issue #19/#20実装前に想定chain、metadata serialization、drop/可用性要件で検証する。上限拒否は追跡可能性を保つ代わりに、その派生出力を失う。変更が必要なら実装前に本提案の再確認を行う。

## 後続Issueへの引継ぎ

- **Issue #19 / IO_ENV Publisher:** #18のmetadata配置・schema承認後、初期フレームにIO_ENV `publish`（送信API呼出し直前の発行試行）を追加する。pathのJSON検証/上限、超過時の派生Sample拒否と診断、API呼出し失敗のローカル診断を受け持つ。配送成功は記録しない。
- **Issue #20 / REC_ENV:** 入力Sampleのpathを検証・保存manifestへ保持する。REC_ENV自身の成功した `read`/`record` は受信Sampleへ遡及追記しない。REC_ENVが派生Sampleも送る場合、その新Sampleへコピー・追記する。
- **両Issue:** path attachment round-trip、欠落/不正action/時刻/上限、分岐時の入力不変性を実コンテナ間で検証する。実装前に#18との統合位置、service ID命名、時刻精度、上限値を確定する。
- **Issue #16:** Query/Queryableの最新1枚契約は変更しない。

## 合意・未決・制約

**本討議で推奨する案:** 3-field eventのordered array、Sample immutable、pathを単一親から派生するSample系譜に限定、読み取りのみはlocal log、`publish`は送信API呼出し直前の発行試行、因果順は配列順、分岐はcopy-on-output、無言の切り詰め禁止。

**未決:** #18の設計資料が実装契約として承認済みか、service IDの実際の名前/複数instance規則、UTCミリ秒精度、32 events/5 KiB上限と拒否動作が性能・可用性に適合するか、`process`を含める処理境界の具体例、複数親を合成する処理を将来追跡対象にするか。これらは本提案だけで既決扱いにしない。

本提案は全Subscriberの閲覧監査、認証、配送保証、処理結果やDetection値の記録を提供しない。
