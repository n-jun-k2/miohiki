# Zenohフレーム記録向けメタデータ契約を設計する

起票済みIssue: [#18](https://github.com/n-jun-k2/miohiki/issues/18)。正本は worklog/tasks/issue-18-zenoh-frame-metadata/task.md.

Issue: #18
URL: https://github.com/n-jun-k2/miohiki/issues/18

## Goal

REC_ENVが複数IO_ENVから受け取る描画済みフレームを一意に識別し、欠落・重複・順序・時刻を判定して保存できるよう、Zenoh上のメタデータ契約と保存時の対応関係を設計する。設計のみで実装は含めない。

## Context Pointers

- `agent_log/requirements.md` の保存案
- `src/common/zenoh_frames.py` の固定フレームQuery/Queryable PoC
- Issue #16: 最新フレームQuery/Queryable（連続記録ストリームは対象外） https://github.com/n-jun-k2/miohiki/issues/16
- REC_ENV起票案: `worklog/tasks/pending-20261201_134242-rec-env-recording/issue-body.md`

## Constraints

- 必須／任意フィールド、Zenohキー・ヘッダー・payloadの配置、識別子・時刻・順序・欠番規則、REC_ENVの保存ファイル／manifest写像を提案する。
- BBOX・Track IDは画像へ描画済みであることを扱い、物体単位データの複製は対象外。
- Issue #16を変更しない。Publisher／REC_ENVの実装は別Issue。
- 学習不要・CPUで扱える軽量方式を前提とし、全フレーム配送・遅延保証は置かない。

## Done When

- [ ] メタデータ項目・意味・必須性を提案する。
- [ ] キー／envelope／ペイロードの配置案を比較して選択理由を記す。
- [ ] 複数送信元・カメラ・実行・再起動を含む一意性、時刻と順序、欠番・重複・順不同の扱いを定義する。
- [ ] REC_ENVの保存パス／ファイル名／manifestへの対応例を示す。
- [ ] 不正・欠落・未知版メタデータの扱いを提案する。
- [ ] Issue #16との境界およびPublisher／REC_ENVへの引継ぎ事項を記録する。
- [ ] 後続実装Issue案を提示する。

取得・同期日時: 起票前
