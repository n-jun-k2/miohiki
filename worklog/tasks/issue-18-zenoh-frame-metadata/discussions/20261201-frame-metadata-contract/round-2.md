# Round 2 — 相互レビューと論点

## 収束

- Attachmentが同一Sampleに付くのでJPEGとJSON metadataの対応が明確。separate samplesはpairing ambiguityを増やす。
- Publisher session UUID、sequence、stable key、REC recording_idを別スコープにする。
- source time、IO_ENV observed time、REC receive timeを分ける。sequenceはsession内order authority。
- Path partitionはsource clockでなくREC archive-start UTC date。filenameはsession+seq。
- Gapは候補でありlate arrivalで解消し得る。

## 判断材料

- Release 1.10.2 Python API docsにput attachment引数がある。API存在は確認済み、対象Container間round-trip未試験。#19/#20 acceptance testにする。
- Optional capture_group_idを必須化するとorchestrator要件を暗黙に増やす。
- Source timestampはUTC、media PTS+rational timebase、device ticks+clock/timebase、unknownを区別。RFC3339形式だけではclock syncを保証しない。
- Watermark 2案: v1 lifecycle eventに入れてorderly stop時best-effort送信するか、internal gapsだけ観測してtailをunknownとするか。前者はfinalizationに役立つが、遅着猶予と未着時statusが必要。delivery guaranteeにはならない。

## Agentの相互レビュー

- software_architect: Attachment案維持、run_id optional、time domain区別、watermarkをorderly stopに使う案。
- requirements_analyst: process UUID/sequence mandatory、shared run_id optional、separate recording_id、sequence boundaryはoverlay後/queue前。
- evaluation_specialist: Watermarkはper-frame metadataでなくlifecycle control。未着時tail unknown。
