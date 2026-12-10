# Issue #19 起票前レビュー

- レビュー結果: Criticalなし、Warningなし（自己レビュー）。
- Issue #16の最新1枚Pull共有を変更せず、描画済み連続Publisherを別機能として定義。
- メタデータ契約Issue #18を前提に置き、Publisher異常時にIO_ENV表示を阻害しない要件、連番/drop観測、Consumerによる検証を完了条件化。
- GitHub Issue #19として起票し、#18・#20との関連を記録。

## 実装者自己レビュー（2026-12-09）

- Critical: Issue #18設計は提案状態で、Issue #45も未完了。wire metadata、key、Zenoh Sample送信を確定扱いできない。実装ではJSON/Zenoh依存を外し、内部キュー境界に限定。要件は未達。
- Critical: IO_ENVにはBBOX/Track ID描画処理がなく、Captureの生フレームをPublisherへ接続するとIssue Goalに反する。Capture表示経路へは接続していない。実画像E2Eは未達。
- Warning: JPEG符号化はsubmit呼び出しスレッドで実施するため、今後の統合時はCaptureを別に止めないよう測定が必要。実配信時のCPU・memory・遅延は未測定。
- Warning: テストは送信境界fakeを使用し、Zenoh Session・Consumer round-tripは未検証。
- 独立レビュー: 未実施。

## 独立レビュー（2026-12-09）

- Critical: `close()`と`submit()`の競合でSTOP後にフレームがenqueueされ、未送信・未計上となる。lifecycle lock内で状態確認、submit/enqueue、close/sentinel投入を同期することで対応。
- Warning: queue満杯のSTOP投入例外、shutdown timeout後の再close、encode失敗drop未計上。終了時は満杯queue中のpending frameをdrop扱いで取り除いてsentinelを投入する。workerが1秒以内に止まらない場合はTimeoutErrorを出す。encode失敗もdrop countへ追加。
- Warning: 送信失敗テストの後続frame確認が不十分。送信試行2件をassertするテストへ修正。
- Warning: JPEG encodeはsubmit呼び出し側で同期実行される。READMEで送信待ちとencode待ちを区別し、Capture接続時に確認が必要と記載。
- Info: 固定2要素slice等の過剰設計。未使用のencoding enum/sliceを削り、encoder設定を2要素listに簡素化。
- 対応: lifecycle lockでclose/submit admissionとsentinel投入を同期。満杯queueの未送信フレームを終了dropとして集計。timeoutはTimeoutErrorとし、送信回復後のclose再試行を許可。
- 対応: JPEG encode失敗もdrop countへ追加。送信失敗後の次フレーム試行回数を確認するテストへ更新。
- 対応: READMEで同期JPEG encodeと非同期send waitを区別。encoder設定のslice冗長性を削除。
- 再レビュー指摘: 満杯queue close/timeout/retry経路のテスト、終了drop方針の説明、case ID日本語化。
- 対応: queue capacity=1のblocking publisherでclose中drop count、TimeoutError、回復後再closeを確認。close docstringと日本語case IDを更新。
- 最終検証: IO_ENV Docker build成功。pytest collect-only 38件。pytest -v 38 passed。
- 最終レビュー: Criticalなし。close競合・drop計測・timeout retry・送信失敗後処理は解消。shutdown queue/drop/retry専用test、説明、test case IDの最終指摘を反映した後のDocker buildと38 testsを再実行済み。
- 再検証: IO_ENV Docker build成功。pytest collect-only 37件、日本語ID確認。IO_ENV pytest -v 37 passed。
- 再レビュー依頼: 修正反映後の差分に対して未実施。

## IO_ENV実画像表示接続の独立レビュー（2026-12-10）

- Criticalなし。
- Warning: Zenoh Publisher初期化失敗でIO_ENVのCaptureも開始しない。対応: 初期化例外を記録し、PublisherなしでCapture/displayを続ける。回帰テスト追加、再レビュー待ち。
- Warning: JPEG encodeはCapture呼び出しスレッドで同期実行。既存Publisher APIを維持し、この変更では変更しない。フレーム処理時間への影響は実映像で未測定。
- Warning: `annotated-frames/v1` key prefixをraw画像にも使用。metadataの `overlay_profile: raw` で区別するが、annotated専用Consumerとの互換は未確認。
- Warning: 新しいCompose Viewerによる実画像の受信・表示E2Eは未確認。Docker buildと単体テスト成功のみ。
- 再レビュー: Zenoh初期化失敗時のCapture継続修正と回帰テストを確認、指摘解消。残るWarningは同期JPEG符号化によるCapture待ち、および実IO_ENV Capture・実GUIを含むE2E未確認。Criticalなし。
- 追加確認: 独立したDockerコンテナ間でPublisherからViewer本体へJPEGを配信し、decodeされた `48x64` 画像を確認。GUI描画はテスト置換のため、実ウィンドウの表示確認とは区別。
