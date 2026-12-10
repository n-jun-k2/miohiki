# Issue #48 実施計画

- 対象Issue: #48
- 作業ブランチ: `codex/issue-48-publisher-resilience`
- 基点: 最新main `50d6d4d` にPR #46 branch `a92cbee` を依存としてfast-forward。Issue #19の未マージ実装を含む。
- 前提: 描画producerは未実装。PR #48はPR #46に依存する。

## 障害方針

- Publisherはbest-effort。Consumer不在はPub/Subで応答がないため検出不能。`put` API成功はConsumer配達確認ではない。
- 失敗したframeは再送せずdropし、連番gapとdrop/failure counter、exception logで観測する。古いframeを積み上げず、映像表示の遅延を避ける。
- Publisherの生成、JPEG encode、sendはworker側で行う。submit側はsequence付与、画像コピー、有界queue投入のみを行う。
- 初期化またはsend失敗後は新しいframeでPublisher再生成を試みる。待機は1s, 2s, 4s, 最大8sの指数backoff。正常なput API returnでbackoffを初期化する。
- `submit` はwaitせず、queue満杯・入力不正・終了状態は戻り値/例外とdrop counterで区別する。closeは既存timeoutを維持し、underlying close exceptionはログとcounterで観測する。
- 再接続を必要とする利用側は`publisher_factory`を指定する。Publisher直接注入は既存instanceを再利用し、自動再生成しない。
- アプリ本体には描画producerもPublisher integrationもないため、取得・表示への非干渉は制御試験で境界を確認し、実IO_ENV統合は未達とする。

## 実装・検証

1. `AnnotatedFramePublisher`へlazy publisher factory、非同期encode、失敗counter、backoff再初期化、best-effort closeを追加。
2. Zenoh初期化/declare/undeclare/session closeの失敗で元例外を保ち、cleanupを試行して状態をclosedに確定する。
3. fake factory/transportで初期化失敗、send失敗→復旧、drop/sequence、close失敗、再起動、新規送信後の表示loop継続を検証。
4. IO_ENV container build、pytest collect-onlyとpytest -v。可能ならZenoh合成Publisher/Consumerの通信断・再接続確認を実行。
5. READMEとreport/worklogを更新し、独立レビュー後にPRを作成。PR #46が未マージの間は依存baseを明示し、Draftとする。

## 未達

- 描画producerがないため、実描画IO_ENVからConsumerまでのE2Eはできない。
- `put`の配達確認がないため、Consumer不在を自動検知できない。配達保証は追加しない。
