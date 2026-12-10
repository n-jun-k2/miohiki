# Issue #19 実施計画

- 対象ブランチ: `feature/19-annotated-publisher-followup`
- PR: #46（Draft）
- 基点: PR #46 の部分実装。Issue #45 の設計PR #47を含む最新mainを確認。
- 作業領域: `C:\Users\n-jun-k2\.codex\worktrees\issue-19-annotated-publisher\miohiki`

## 設計・実装

1. 描画済み入力をJPEG化し、最大2枚の非同期送信キューへ渡す。
2. Zenoh 1.10.2 SessionとPublisherを再利用し、JPEGとJSON attachmentを同一Sampleで送る。
3. attachmentへsource_time、stream identity、連番・寸法および `io_env/publish/at` path eventを格納する。
4. issue #18の任意clock_syncを保持し、不正なsource_timeを拒否する。
5. 独立Consumerスクリプトと合成Publisherスクリプトを既存service-a/io-envイメージで実行できるようにする。
6. 現行IO_ENVに描画producerがないため、Capture生フレームを接続しない。実描画E2Eは未達として記録する。

## Done When

- キュー上限、overflow、dropとsequence動作、およびattachment契約をIO_ENV単体テストで確認する。
- Zenoh peerを別コンテナで起動し、payloadとattachmentの同一Sample受信を確認する。
- 通信切断、再起動、複数送信元の順序・gap、実描画E2E、Zenoh込み性能は、実装/環境が成立する範囲で検証し、未達理由を記録する。
- README、task、report、worklogを結果と同期する。

## 2026-12-09 実施

- Dockerでlock、image build、pytest collect-only、pytest -vを実施。47件成功。
- 独立Zenoh peerのConsumerでJPEG payload、key、identity、source_time、path attachmentを受信確認。
- 独立レビューの指摘に対応し、再テストと再レビューを実施。
