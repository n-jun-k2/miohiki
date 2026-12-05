# Issue #18 調査記録

確認日: 2026-12-01

## 範囲

REC_ENVが複数IO_ENVから受け取る描画済みフレームを識別し、順序・時刻・欠落を扱ってJPEG連番へ保存する契約を調べた。Issue #16のQuery/Queryableによる最新1枚共有は対象外。

## ローカル資料

- ../../../docs/requirements/mot-project-overview.md はJPEG連番と日付・フレーム番号・実行ID・カメラIDの整理を候補としているが、ID発行元、時刻の意味、連続配信契約は未確定。
- src/common/zenoh_frames.py はid/generation/size/sha256の長さ付きJSON headerを使う固定フレームQuery/Queryable PoC。Pub/Sub連続streamの契約として流用しない。
- Issue #19は描画済み連続配信とPublisher dropの連番観測を挙げる。Issue #20はJPEGを再圧縮せず保存し、source/camera/session/frameを区別し、queue受理数と永続化数を分ける。
- Issue #19/#20は全frameの到達を保証していない。

## 一次資料と確認事実

- [Zenoh Abstractions](https://zenoh.io../../../docs/manual/abstractions/) — keyは階層的なkey expression、encodingは値の形式を示す。Zenoh timestampはfirst-router receptionに関連するHLCで、アプリの撮影時刻を代替しない。
- [Zenoh 1.0 Protocol: PUT and extensions](https://spec.zenoh.io/spec/1.0.0/data-plane/push.html) — attachmentはSampleに付くopaque bytes。添付JSONの意味/schemaはアプリが定義する。
- [Zenoh Python API release 1.10.2](https://zenoh-python.readthedocs.io/_/downloads/en/latest/pdf/) — 2026-12-01時点の文書版は1.10.2で、put attachment引数と受信Sample attachment APIを記載。実コンテナ間round-tripは未検証。
- [Zenoh Python API 1.10.0 reference](https://zenoh-python.readthedocs.io/en/1.10.0/api_reference.html) — Sampleはpayloadとmetadataを持つ。AdvancedPublisher miss detectionはunstable API。
- [RFC 9562 UUID](https://www.rfc-editor.org/rfc/rfc9562.html) — process再起動ごとのsession識別にUUIDv4を候補にできる。
- [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html) — UTC timestamp表現。形式統一はホスト間clock同期を保証しない。

## 配置案の比較

| 配置 | 長所 | 短所・判断 |
|---|---|---|
| 安定stream key + 同一SampleのJPEG payload/JSON attachment | JPEGをそのまま扱い、metadataと同一Sampleで対応付け | attachment schemaと欠落拒否が必要。Python 1.10.2 round-tripを下流で検証。推奨 |
| 同一payloadに長さ付きJSON header + JPEG | 自己完結し、既存PoCにheader例がある | parse/JPEG分離が必要。encodingはimage/jpegでなくenvelope形式。Attachment interop不成立時の改訂案 |
| JSON/base64 | 人に読みやすい | payload膨張とencode/decode。軽量性に合わず不採用 |
| metadataと画像を別Sample | 個別publish可能 | 片方欠落・順不同時にpairingが曖昧。不採用 |

## 推論と限界

1 Sampleに1 JPEGとmetadataを同梱すれば別Sampleを照合する必要がない。ただしZenohの到達・順序保証やREC_ENVの永続化成功を意味しない。アプリ連番はgapを観測できるが欠落原因を特定しない。

Zenoh HLCは通信・storage時刻に使える場合があるが、frame撮影時刻・media PTSではない。session内順序の正本はframe sequenceとする。

## 未確定

camera/device APIのsource timestamp、shared capture groupを渡すorchestrator、終端control eventの順序/遅着猶予、attachment E2E、metadata size/性能、wire SHA-256の必要性。
