# Zenohフレーム記録向けメタデータ契約を設計する

- Issue: #18
- URL: https://github.com/n-jun-k2/miohiki/issues/18
- 取得日時: 2026-12-01 19:32:51 JST
- 同期日時: 2026-12-01 19:32:51 JST

## Goal

REC_ENVが複数のIO_ENVから受け取る描画済みフレームを一意に識別し、欠落・重複・順序・時刻を判定して保存できるよう、Zenoh上のフレームメタデータ契約と保存時の対応関係を設計する。

本タスクは契約の調査・設計までを対象とし、Publisher、REC_ENV、Zenoh設定の実装は行わない。既存のIO_ENV最新1枚Query/Queryable仕様（Issue #16）は変更しない。

## Context Pointers

- `../../../docs/requirements/mot-project-overview.md` の「処理と表示」「保存と解析」：JPEG連番、日付、フレーム番号、実行ID、カメラIDの整理案。値の確定ではなく設計入力として参照する。
- `src/common/zenoh_frames.py`：既存の固定フレームQuery/Queryable PoCのヘッダー（`id`、`generation`、`size`、`sha256`）。描画済み連続フレームのメタデータ契約とは用途が異なる。
- Issue #16: IO_ENVの最新フレームをZenohで外部提供する仕様。Query/Queryableの最新1枚共有であり、連続記録ストリームを定めていない。https://github.com/n-jun-k2/miohiki/issues/16
- Issue #15: IO_ENVの最新フレーム保持。https://github.com/n-jun-k2/miohiki/issues/15
- [Issue #19: IO_ENVから描画済みフレームをZenohへ連続配信する](https://github.com/n-jun-k2/miohiki/issues/19)：契約を利用する上流Publisher実装。
- [Issue #20: REC_ENVでZenoh経由の描画済みフレームを記録する](https://github.com/n-jun-k2/miohiki/issues/20)：本契約のPublisher/Consumer間の契約利用先。

## Constraints

- 学習なし・CPUで扱える軽量なフレーム連携を前提に、保存・識別に必要な最小メタデータを設計する。
- 合意済み仕様と未決事項を区別し、Zenohキー、メタデータヘッダー／envelope、画像ペイロードの責務と配置を比較して提案する。Zenohの特定機能を先に採用前提としない。
- 少なくとも送信元IO_ENV識別子、カメラ識別子、実行／記録セッション識別子、フレーム連番または一意ID、撮影時刻、画像形式、スキーマ版を検討する。生成時刻・配信時刻、画像寸法、長さ・ハッシュ等は必要性を評価して必須／任意を提案する。
- 時刻の基準・単位・意味、複数ホスト間で時刻を比較する場合の時刻源・同期状態・誤差の扱い（または送信元内の連番だけで順序を判定する方針）、再起動時の連番、同時Publisher間の一意性、重複・順不同・欠番の判定とREC_ENV保存パス／ファイル名・manifestとの対応を定義する。
- BBOXやTrack IDは画像に描画済みであることをフレームレベルで示す必要性を検討する。物体ごとの検出・追跡情報、一般ログ、解析結果をメタデータへ複製することは対象外とする。
- 欠損・不正・未対応版メタデータ、受信時の許容動作と観測方法を提案する。全フレーム配送や遅延上限を保証しない。
- Issue #16のQuery/Queryable最新1枚共有をこの設計に合わせて変更しない。連続フレームを送るIO_ENV PublisherおよびREC_ENVの実装は別タスクとする。
- 本タスクは調査・設計提案までとし、コード、Zenoh設定、保存処理の実装は行わない。

## Done When

- [x] フレーム識別、カメラ／送信元／実行セッション、フレーム順序、撮影時刻、符号化画像を含む必須・任意メタデータ案と各フィールドの意味を示す。
- [x] メタデータをZenohキー、payload envelope／header、画像ペイロードのどこに置くかを比較し、選択案と理由を示す。
- [x] 再起動・複数Publisherを含む識別子の一意性、時刻形式、複数ホスト間の時計同期・誤差の扱いまたは送信元内連番を用いる範囲、重複・順不同・欠番検出規則を定義する。
- [x] REC_ENVのファイル名／ディレクトリおよびmanifestへの写像例を示し、複数カメラ・複数実行の例で衝突しないことを説明する。
- [x] BBOX・Track ID描画済み状態、画像形式・寸法、スキーマ版、チェックサム等の必要性を評価し、最小構成を提案する。
- [x] メタデータ欠落・不正・未知の版・画像ペイロード不正時の扱いと診断情報を提案する。
- [x] Issue #16との境界、IO_ENV PublisherおよびREC_ENVへの依存・引継ぎ内容を記載する。
- [x] REC_ENV起票案へ本タスクを前提契約として追記できるだけの設計成果物と、後続のPublisher／REC_ENV実装Issue案を示す。
