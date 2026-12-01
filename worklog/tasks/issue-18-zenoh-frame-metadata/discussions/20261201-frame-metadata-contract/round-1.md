# Round 1 — 独立提案の要約

## software_architect

1 Sample/frameを推奨。安定stream key、JPEG payload + image/jpeg、JSON attachment。sequenceはmetadata側。既存length-prefixed envelopeはattachment interop問題時の代替。key majorとmetadata schema versionの双方を使うなら一致検証する。Identity echoはmanifestの自己記述に有用。

## requirements_analyst

Frame identityは(io_env_id, camera_id, publisher_session_id, frame_seq)。publisher_session_idはprocess restartごとにUUIDv4。sequenceはbounded queue前に採番。shared run_idはcamera群のcorrelation用でrecording_idと別。Timestampにはsource domainを含め、clock-sync不明時は別host順を断定しない。

## evaluation_specialist

MetadataとJPEGは同一Sample。attachmentを推奨しつつpinned binding round-tripを下流統合testで確認。RECはJPEGを保存し、invalid/unsupportedを成功扱いしない。same identity/same bytesはno-op、same ID/different bytesはconflict。Manifestでsource timeとreceive timeを分ける。

## 対立点

- run_idは必須frame IDでなく、複数camera grouping時のoptional候補。
- UTC stringだけではmedia PTS/device clockを表せない。
- Sequence jumpは即時確定lossでなく、末尾gapはfinal sequence signalがないと判定できない。
