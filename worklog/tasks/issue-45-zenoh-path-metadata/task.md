# Zenohフレームの処理経路メタデータ契約を設計する

- Issue: #45
- URL: https://github.com/n-jun-k2/miohiki/issues/45
- 取得日時: 2026-12-09 (前回取得記録に基づく。正確な時刻は未記録)
- 同期日時: 2026-12-09 17:08 JST

## Goal

Zenohで共有するフレームに、IO_ENVから後続コンテナまでの処理・参照経路が分かる最小のpathメタデータ契約を設計する。

## Context Pointers

- `worklog/tasks/issue-18-zenoh-frame-metadata/design.md`: 描画済みFrameのkey/payload/attachment案。文書内の状態は提案であり、Issue #18の完了状態との整合・承認状態は未確認。
- `worklog/tasks/issue-19-io-env-annotated-publisher/task.md`: IO_ENV Publisher実装の後続Issue。
- `worklog/tasks/pending-20261201_134242-rec-env-recording/task.md`: 起票後のIssue #20（REC_ENV記録）への引継ぎ元。Issue #20の具体的な実装記録は後続で確認する。
- GitHub Issue #45: https://github.com/n-jun-k2/miohiki/issues/45

## Constraints

- 設計提案までとし、Publisher、Consumer、REC_ENV、Zenoh設定やコードを実装しない。
- path履歴は可能な限り簡素にし、各イベントを `{service, action, at}` 形式のobjectとする案を評価する。
- `read`、`process`、`publish`、`record` の意味・記録主体・伝播方法を定義する。
- Zenoh Sample/attachmentの共有・不変性を前提に、参照のみの場合、派生Sample、分岐する処理経路を定義する。
- イベント時刻と既存source_timeを区別し、配列順序、時計同期の限界、時刻比較可能性を明記する。
- pathのサイズ上限と上限超過時の扱いを定義する。無言の履歴切り詰めを避ける。
- Issue #18の既存frame identity/source_time/JPEG形式を変更せず、Issue #16のQuery/Queryable契約も変更しない。#18の提案状態との齟齬は確定扱いせず記録する。
- Issue #19/#20で必要な後続変更と依存関係を示す。

## Done When

- [x] pathメタデータのJSON例、event fieldと許容actionの意味を示す。
- [x] event時刻形式、配列順序、source_timeとの違い、時計同期の限界を定義する。
- [x] publish/read/process/recordの記録責任と、読み取りのみ・派生出力の伝播方法を定義する。
- [x] 分岐した処理経路が混同されない表現とpathサイズ制限・超過時の動作を定義する。
- [x] Issue #19/#20に必要な変更、依存、未決事項を整理する。
- [x] 設計案を独立レビューし、指摘と対応または未解決を記録する。
