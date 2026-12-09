# Issue #19 作業途中報告

## 実施内容

描画済みフレームを受けるJPEG化とbounded queueの内部部品、sequence/drop計測、非同期送信境界を追加した。キューは最大2フレームを保持し、満杯時は新規フレームをdropしてsequence欠番とdrop countを残す。READMEには開発中APIと未接続理由を記載した。

## 検証

- IO_ENV Docker image build: 成功。
- pytest collect-only: 最終38件収集、日本語IDを確認。
- IO_ENV pytest -v: 最終38 passed。
- 追加性能測定: IO_ENV Docker上で1920x1080 synthetic frame 300枚をJPEG quality 85で符号化。warmup 20枚後、平均2.028 ms/frame、p95 2.337 ms/frame、平均104,379 bytes/frame、壁時計0.609 s、process CPU 0.792 s。Zenoh送信とCaptureを含まない参考測定。
- メモリ: process peak RSS 66,096 KiB。warmup後の基準値も同じであり、encoder追加分を分離できなかったためメモリ使用量の完了判定には使わない。
- 独立レビューでCriticalとWarningを受けて修正。再レビューでCriticalと前回Warningの解消を確認し、終了経路の専用テスト・説明・case IDを追加修正して再検証済み。
- 独立レビュー: Critical 1件・Warning複数・Info 1件を受けて修正。最終レビューでCriticalなしを確認。終了経路テスト・docstring・case IDも修正し、再検証済み。
- 独立したZenoh Consumer、Sessionの再起動、同一Sample attachment、実描画フレームE2E、性能測定: 未実施。

## 未達と依存

- Issue #18設計は提案段階、Issue #45は未完了。このためZenoh key、attachment、path event、Sample送信契約を実装していない。
- Issue #45はGitHub上でOpen、Done When未達。path契約設計ができるまでattachment組立てを保留する。
- 現行IO_ENVにBBOX/Track ID描画producerが存在しない。Capture生フレームをannotatedとして誤配信しないため、実行経路にPublisherを接続していない。
- この状態ではIssue #19のDone Whenを満たさず、部分実装として扱う。

## 提出

- Draft PR: https://github.com/n-jun-k2/miohiki/pull/46
- 実装commit: `613f3755f4a8b57779caf74323d16e84fe3399c3`
- PR head SHA: `613f3755f4a8b57779caf74323d16e84fe3399c3`
- GitHub combined status: status checksなし。

## 再開点

1. Issue #18の基本メタデータ契約を実装対象として確定する。
2. Issue #45のpath形式が確定したらSample attachmentを実装する。
3. 描画済みフレームproducerとの接続点を決める。描画自体はこのIssueのPublisherが担わない。
4. Zenoh Session/Publisher/ConsumerのCompose round-trip、異常系、CPU/memory/遅延と実画像E2Eを検証する。
