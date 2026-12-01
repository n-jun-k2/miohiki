# 議論の結論（提案）

**提案:** streamごとに固定key、1 frameを1 Zenoh Sample、JPEG payload (image/jpeg) + required bounded UTF-8 JSON attachment。Identityは論理IO_ENV、camera、process session UUIDv4、uint64 sequence。Sequenceはoverlay完了後、bounded send queue前に採番。Optional capture_group_idはcamera groupingのみ。Source timeはdomain-tagged、orderはframe_seq。REC archive-start UTC date/recording_idのdirectoryとJSONL manifestへ保存する。終端watermarkはlifecycle control eventとして定義し、orderly stopでbest-effort publish。未着ならtail unknown。

**理由:** Attachment APIはpinned Python docsにあり、JPEGをそのまま保存し、同一Sampleにmetadataを付けられる。複合identityで再起動・複数cameraの衝突を避け、media PTSをcalendar timeと誤認しない。

**代替:** attachment interopが#19/#20のcontainer testに失敗した時だけ、同一Sampleの長さ付きJSON+JPEG envelopeへ明示的に契約改訂する。separate samples/base64は不採用。

**未決/下流確認:** #19/#20でattachment round-trip、payload/dimensions、source timestamp供給、watermark ordering/loss/late window、JPEG validation、queue/persist countersを確認する。異言語/relay保証、clock精度、all-frame deliveryは未検証。
