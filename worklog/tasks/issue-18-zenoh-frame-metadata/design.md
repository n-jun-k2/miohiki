# Issue #18 設計提案: 描画済みフレームのメタデータ契約

状態: **提案**（実装仕様としての承認前）。調査・設計のみで、Publisher、REC_ENV、Zenoh設定は実装しない。

## 推奨Sampleとkey

各描画済みフレームを一つのZenoh Sampleとして送る。

- Frame key: **miohiki/io-env/annotated-frames/v1/{io_env_id}/{camera_id}/{publisher_session_id}**
- Payload: JPEG byte列そのまま。Zenoh encodingは **image/jpeg**。
- Attachment: UTF-8 compact JSON metadata。同一Sampleで対応付け、attachment欠落時はREC_ENVがrejectする。
- frame sequenceはkeyに含めずattachmentに置く。keyは安定したstreamを表す。
- key path IDは非空かつ最大64文字のASCII文字列 [A-Za-z0-9_-]{1,64} に制約する。dot、dot-dot、slash、Zenoh wildcard/reserved charactersを許可しない。
- keyのv1は購読用contract major、attachmentのschema_version=1は保存後にも残すmetadata schema版。両者を一致させる。Additive optional fieldはv1内、breaking changeは新major。
- keyとattachmentで重ねるIDが一致しない場合はrejectする。

別Sampleへmetadataと画像を分けるとpairingが曖昧になる。JPEG payload + attachmentはJPEGを包み直さず、同じSampleにmetadataを結び付けられる。Python 1.10.2 API文書上でput/sample attachmentを確認した。Issue #19/#20で同versionコンテナ間round-tripを受入条件とする。そこでattachmentの保持・読取に問題があれば、Issue #18の設計をレビューし、長さ付きJSON header + JPEGの単一payload envelopeへ明示的に改訂する。実装者が無断でwire formatを選び替えない。

## Metadata案

| Field | 必須 | 意味 |
|---|---:|---|
| schema_version | 必須 | integer major schema。初版1。keyのv1と一致。 |
| io_env_id | 必須 | deployment内で安定した論理Publisher ID。hostnameだけに依存しない。 |
| camera_id | 必須 | 設定された安定camera/device ID。keyにも置く。 |
| publisher_session_id | 必須 | Publisher processごとの新UUIDv4。再起動時に更新。keyにも置く。 |
| frame_seq | 必須 | session内のuint64 sequence。0から単調増加し、wrap/resetしない。 |
| source_time | 必須 | domain-tagged time。capture UTC、media PTS、device clock、unknownを区別。 |
| overlay_profile | 必須 | bbox+track_id。この画像にBBOX/Track IDを描画済みと示す。個別Detection/Track値は複製しない。 |
| width_px, height_px | 必須 | JPEG寸法。正の整数で画像と整合する。 |
| Zenoh encoding | 必須 | image/jpeg。JSON attachmentにformatを重複させない。manifestには保存する。 |
| capture_group_id | 任意 | Orchestratorが複数IO_ENVに同じ値を渡す時だけrun groupingに使う。 |
| publisher_observed_at_utc | 任意 | IO_ENV hostが取得・処理した時刻。camera exposure/media PTSとは別。 |
| source_time.clock_sync.state, source_time.clock_sync.uncertainty_ns | 任意 | UTC mappingできるsource clockの同期状態・誤差。測定できた場合だけ。 |
| payload_size_bytes, sha256 | 原則省略 | sizeは受信側で導出。SHA-256はCPU費用を測り、必要時にmanifestで算出。 |

Frame identityは **(io_env_id, camera_id, publisher_session_id, frame_seq)**。別opaque frame_idは不要。再起動時はsession UUIDを更新し、sequenceを0から開始できる。UUIDは実行識別用で、認証・権限情報ではない。

capture_group_idは複数カメラの実験grouping用で、publisher session UUIDやREC_ENVのrecording_idと兼用しない。REC_ENVは自身の新しい保存sessionごとにrecording_idを発行する。

## Source time / order

source_timeは識別値と時刻domainを一体で表し、下記wire schemaに従う。field名・型は規範、数値は整数とする。

| kind | 必須field | 意味 |
|---|---|---|
| capture_utc | timestamp (RFC 3339 UTC string, Z) | sourceが実capture UTCを提供する場合。 |
| media_pts | ticks, time_base: {num, den}, provenance: measured または derived | video presentation time。num/denは正整数。calendar timeではない。 |
| device_clock | ticks, clock_id, time_base: {num, den} | backend/device clock。UTC mappingがなければ他hostと比較しない。 |
| unknown | kindのみ | source timeなし。受信時刻を撮影時刻の代用にしない。 |

### Normative JSON wire schema

Frame attachment必須field: schema_version (integer 1)、io_env_id、camera_id、publisher_session_id (UUIDv4 string)、frame_seq (uint64)、source_time、overlay_profile (bbox+track_id)、width_px/height_px (正整数)。capture_group_idとpublisher_observed_at_utcは任意。各IDは非空・最大64文字の [A-Za-z0-9_-]{1,64} 文字列（publisher_session_idはUUIDv4）とする。未知optional fieldは無視し、未知schema majorはrejectする。

    {
      "schema_version": 1,
      "io_env_id": "io-01",
      "camera_id": "cam-front",
      "publisher_session_id": "2f6b45d1-c036-4d1b-8ca8-35f43445fc41",
      "frame_seq": 42,
      "source_time": {"kind": "media_pts", "ticks": 126000,
                      "time_base": {"num": 1, "den": 90000},
                      "provenance": "measured"},
      "overlay_profile": "bbox+track_id",
      "width_px": 1920,
      "height_px": 1080,
      "capture_group_id": "run-7",
      "publisher_observed_at_utc": "2026-12-01T09:30:00Z"
    }

他のsource_time形: capture UTCは{"kind":"capture_utc","timestamp":"2026-12-01T09:30:00Z"}、device clockは{"kind":"device_clock","ticks":12345,"clock_id":"camera-clock-1","time_base":{"num":1,"den":1000000}}、不明は{"kind":"unknown"}。UTC同期状態・誤差を測定できた場合のみsource_time.clock_syncにstate (synced/unsynced/unknown)と非負整数uncertainty_nsを記録する。不明なら省略する。

正常停止control attachment必須field: schema_version、同一3 ID、event=session_end、last_assigned_seq (uint64、空sessionはnull)。同じIDのstream-control keyへ送る。

    {"schema_version":1,"event":"session_end","io_env_id":"io-01",
     "camera_id":"cam-front","publisher_session_id":"2f6b45d1-c036-4d1b-8ca8-35f43445fc41",
     "last_assigned_seq":42}

key majorとschema_versionは一致必須。保存版の正本はattachmentのschema_versionとし、manifestにも記録する。

IO_ENVのwall timeはpublisher_observed_at_utc、REC_ENVの受信時刻はmanifestのreceived_at_utcとする。両方ともsource timeを置換しない。厳密な順序はframe_seqだけで判定する。Cross-publisher時刻比較は比較可能なUTC source timeと同期誤差が分かる場合のみ。Zenoh HLCは撮影時刻・session sequenceとして使わない。

## Sequence、欠番、終端

- frame_seqの採番境界: frame取得とBBOX/Track ID描画を完了し、outgoing bounded queueへ投入する直前。queue-full dropでも番号を消費する。そこより前の意図的skipはstream対象外。
- high-water mark飛越しをmissing range候補とし、後着で解消する。gapだけからPublisher queue / transport / REC queueの欠落原因を断定しない。Issue #19のPublisher drop countersで補う。
- 正常停止時のterminal control event案: **miohiki/io-env/stream-control/v1/{io_env_id}/{camera_id}/{publisher_session_id}** にevent=session_end、同一identity、last_assigned_seq、schema versionを入れ、bounded queueのdrain後にbest-effort送信。空streamはlast_assigned_seq=null。
- control event受信時、#20はREC単調時計でlate_frame_grace_ms (REC設定値)の猶予を開始し、その値をrecording.jsonへ保存する。普遍的遅延上限は仮定しない。猶予後、last_assigned_seqまでの未着番号をfinalized_missingとして確定する。event欠落/異常停止時はtailをunknown/incompleteとし、liveliness timeoutからfinal seqを推定しない。
- 同じstream identity・last_assigned_seqの終端event再受信は冪等な重複として扱い、猶予期限を再延長しない。同identityで異なるlast_assigned_seqが届いた場合はconflictとしてrejectし、watermarkを変更しない。
- gap確定後、録画中に同identity frameが遅着した場合は画像を保存しmanifestへlate_after_finalization eventを追記する。番号を現在のmissing集合から除きresolved_lateにするが、過去のmissing記録は履歴として保持する。異contentは既定のconflict規則。録画終了後の遅着はreject理由を記録する。
- abrupt process loss、通信断、終端event欠落では末尾の欠番を完全には特定できない。全frame deliveryや遅延上限は保証しない。

このterminal eventはper-frame metadataでなくstream lifecycle契約。Publisherは平常終了時に送る案。配送ACK、再送、all-frame guaranteeは含まない。

## REC_ENV保存対応

Archive path案:

    <root>/<archive_start_utc_date>/<recording_id>/<group-segment>/<camera_id>/<io_env_id>/<publisher_session_id>/frame_<frame_seq:012d>.jpg

group-segmentはcapture_group_idなしなら予約値no-capture-group、ありならgroup-<capture_group_id>。そのため実値no-capture-groupはgroup-no-capture-groupとなり欠損と衝突しない。同一publisher session内でcapture_group_idは不変、変更Sampleはrejectする。group切替は新publisher_session_idを使う。

例:

    recordings/2026-12-01/rec-uuid/group-run-7/cam-front/io-01/2f6b.../frame_000000000042.jpg
    recordings/2026-12-01/rec-uuid/no-capture-group/cam-rear/io-02/a8b1.../frame_000000000042.jpg
    recordings/2026-12-01/rec-uuid/group-no-capture-group/cam-rear/io-02/new-session/frame_000000000000.jpg

日付はREC_ENVのarchive開始UTC日で固定し、source timeから計算しない。recording_idはREC起動時に新規発行し、再起動で既存pathを上書きしない。全IDをpath-safeとして検証する。

- frames.jsonl: 永続化成功frameのidentity、metadata、Zenoh key、encoding、dimensions、received UTC、byte length、relative pathを対応付ける。SHA-256は任意。
- recording.json: recording_id、開始/停止UTC、close state、source/session、accepted/persisted/rejected/duplicate/conflict/drop/gap counters。
- gap/watermarkはframe fileのstatusに混ぜずsummary/eventとして記録する。received/queue-accepted/persistedは別count。
- JPEG byte列を再圧縮せず保存。Existing pathはoverwriteしない。同identity・同contentはduplicate no-op、同identity・異contentはconflict rejectし既存保持。keyとmanifest identityの一致を記録する。

## 受信検証と異常時

| 入力 | 提案動作 |
|---|---|
| attachmentなし、不正JSON、必須field欠落/型不正、keyとmetadata不一致 | final pathに保存せずreject。reason counter/structured diagnosticを記録。 |
| 未対応schema major | rejectし、理解できない必須fieldを無視して成功扱いしない。 |
| 未知optional field | additive v1 fieldとして無視。既知fieldを保持。 |
| encodingがimage/jpegでない、payload empty/基本JPEG signature不正 | reject。JPEG markerのSOFから寸法を読みmetadataと照合する。完全なentropy decodeは要件とせず、検査水準をmanifest/diagnosticに記録。 |
| 同identity duplicate | same contentならno-op、異contentならconflictで既存保持。 |
| 新seqのout-of-order到着 | seq pathに保存しlate eventを記録。arrival順で上書きしない。 |
| sequence gap | provisional range。後着でresolve。watermark後のgrace期限でfinalize。終端未着ならtail unknown。 |
| write error | persisted countに含めず、queue acceptedと永続化失敗を区別。partial fileを完成JPEGとして扱わない。 |

## Issue #16境界・引継ぎ

Issue #16の最新1枚Query/Queryable (id, generation, size, sha256)は別契約のまま維持する。新key/attachment/continuous Publisher/stream-end eventをQuery PoCへ混ぜない。

- **Issue #19 Publisher**: key/encoding/attachment、identity/time、sequence境界、session内capture_group_id固定、queue-drop counters、session-end、attachment round-tripを適用。
- **Issue #20 REC_ENV**: exact JPEG保存、SOF寸法検証、metadata/key検証、path/manifest、重複/競合、accepted-vs-persisted、late windowとgap訂正を適用。
- Attachment E2E、JPEG SOF寸法、timestamp供給、watermark順序/欠落動作を下流で検証。delivery guaranteeや時計精度は主張しない。
