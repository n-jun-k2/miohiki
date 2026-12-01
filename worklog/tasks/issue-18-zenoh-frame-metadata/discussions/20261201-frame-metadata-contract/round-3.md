# Round 3 — 統合案の最終確認

- **Watermark:** per-frame metadataではなくv1 stream lifecycle control eventとして定義。Publisherはnormal stopでbounded queue drain後、last_assigned_seqをbest-effortで送る。RECは受信後late/reorder grace後にgapをfinalize。event未着・異常停止時tailはunknown/incomplete。ACK/all-frame guaranteeは含めない。
- **Identity echo:** keyとmetadataのID重複はmanifestの自己記述と不一致検出に使う。値不一致はreject。opaque frame_idを追加しない。
- **Time:** source_timeからhost-observedを外し、別fieldにする。Unknown可、sequenceがorder authority。Media PTSにtimebaseとmeasured/derived provenance。
- **Attachment:** Python 1.10.2 docsにAPI確認。container round-trip未検証であり、下流test gate。失敗時はwire contract revision。
- **Storage:** REC archive-start UTC date/recording_id。capture_group_id optional。manifestでreceived/persistedを分離。

全roundでdelivery guaranteeやstrict cross-host chronologyを主張しなかった。
