# Issue #18 議論: 描画済みフレームのmetadata契約

## 議題

複数IO_ENVが配信するBBOX/Track ID描画済みframeをREC_ENVが識別・整理・保存する最小契約を、Zenoh key、Sample metadata、payload、time、sequence、manifestへ分けて提案する。

## 選択肢

1. keyにstream識別、attachmentにmetadata、payloadにJPEG。
2. 同一payloadに長さ付きJSON envelopeとJPEG。
3. metadataとJPEGを別Sampleで送る。

## 制約

- #16のQuery/Queryable最新1枚を変更しない。
- #19 Publisher、#20 REC_ENVは実装しない。
- 軽量、CPU、JPEG再圧縮なし。
- 全frame到達、clock同期、遅延上限を保証しない。
- ローカルPoCは参考であり新契約ではない。

## Round 1担当

software_architect: Zenoh key/payload/attachment。
requirements_analyst: identity/time/order/archive mapping。
evaluation_specialist: REC validation/storage/error behavior。
