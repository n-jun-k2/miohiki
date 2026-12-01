# Issue #18 調査・設計報告

- Issue: [#18 Zenohフレーム記録向けメタデータ契約を設計する](https://github.com/n-jun-k2/miohiki/issues/18)
- 報告日: 2026-12-01 19:40:12 JST
- 状態: 調査・設計完了。設計内容は提案であり、実装契約としての承認待ち。

## 結果

描画済みIO_ENVフレームをREC_ENVで識別・記録する最小契約を提案した。各フレームを一つのZenoh Sampleにし、JPEGをpayload、UTF-8 JSONをrequired attachmentとして持たせる。安定stream key、送信元/camera/session/sequenceのidentity、source timeのdomain、保存manifestとの対応を設計資料に記載した。

本タスクでは、既存のlatest-frame Query/Queryableとは分離した連続記録契約を扱う。Issue #16の固定フレーム共有は変更しない。

## 主な設計提案

- Frame key: miohiki/io-env/annotated-frames/v1/{io_env_id}/{camera_id}/{publisher_session_id}
- Payload/encoding: JPEG bytes / image/jpeg。JPEGを再圧縮しない。
- Attachment: required compact JSON。version、identity、sequence、domain-tagged source time、描画profile、画像寸法を規定。
- Frame identity: (io_env_id, camera_id, publisher_session_id, frame_seq)。Publisher sessionごとにUUIDv4を発行し、sequenceは0から増加する。
- Sequenceはoverlay後、送信queue投入直前に割り当てる。queue-full dropでも番号を消費する。
- source timeはcapture UTC、media PTS、device clock、unknownを区別する。順序の正本はsession内sequenceとし、受信時刻やZenoh HLCを撮影時刻として扱わない。
- REC保存pathはarchive開始UTC日、recording ID、group segment、camera/source/session、sequenceから構成する。capture groupがない値と実IDが衝突しない規則を定義。
- 正常停止時のbest-effort session-end event、設定可能なlate_frame_grace_ms、gapの暫定/確定/遅着解消、異常停止時の不完全tailを規定。全frame deliveryは保証しない。
- JPEG SOFで寸法を確認してmetadataと照合する案を示し、完全なentropy decodeは契約条件にしない。
- 終端event重複は同内容なら冪等に扱い、同identityの異なるwatermarkはrejectする提案を追加。

## 文献・既存手法の比較

Zenoh attachmentはSampleに付くopaque dataで、JSON schemaはアプリ側契約として定義する必要がある。Zenoh timestampはsource capture timeの代替にしない。RFC 3339はUTC表記を定めるが時計同期を保証せず、UUIDv4はprocess session識別候補として利用できる。

参照した一次資料: [Zenoh Abstractions](https://zenoh.io/docs/manual/abstractions/)、[Zenoh PUT/attachment protocol](https://spec.zenoh.io/spec/1.0.0/data-plane/push.html)、[Zenoh Python API](https://zenoh-python.readthedocs.io/_/downloads/en/latest/pdf/)、[RFC 9562 UUID](https://www.rfc-editor.org/rfc/rfc9562.html)、[RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html)。

配置比較では、JPEG payload + same-Sample attachmentを推奨し、別Sample分割やJSON/base64を不採用とした。attachmentのPython APIは公式文書で確認したが、実際のIO_ENV/REC_ENVコンテナ間round-tripは未検証であり、Issue #19/#20の受入確認とした。round-tripに問題があれば、長さ付きJSON+JPEG単一payload envelopeへ契約を明示改訂する。

## 独立レビュー

複数ラウンドの設計議論後、独立レビューを実施。初回のCriticalはなく、path衝突、gap確定後の遅着、規範wire schema/JPEG寸法検証の指摘を設計へ反映した。再レビューのsource clock field配置と引継ぎ記述の重複も修正した。最終レビューはCritical/Warningなし。終端control event重複の冪等性はInfoとして挙がったため、提案に追加した。

## 未検証・後続確認

- PinしたZenoh Python版を用いたattachmentの送受信round-trip。
- 実IO_ENVがsource capture time、PTS、device clockのどれを提供できるか。
- Control eventとframeの実到着順、RECのlate window設定値、終了後遅着の運用。
- JPEG SOF検証の実装範囲、壊れたentropy streamへの診断。
- CPU負荷、attachmentサイズ、drop/persist countersの実測。

これらはPublisher/REC_ENV実装段階で確認し、時刻精度やall-frame deliveryは主張しない。本タスクは設計提案のみのため、コード変更や実装テストは行っていない。

## 成果物

- research.md: ローカル構成・一次資料・配置比較・未検証事項
- design.md: wire contract、identity/time/sequence、gap/watermark、storage mapping、validationと後続Issue引継ぎ
- discussions/20261201-frame-metadata-contract/: 3ラウンドの独立議論と合意案
- findings.md: 起票前確認および独立レビュー所見
