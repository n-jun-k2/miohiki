# Issue #32: 外部 Plugin 活用に向けた Skills・Agents と開発フローの整理

正本: https://github.com/n-jun-k2/miohiki/issues/32 （作成応答 2026-12-04 13:59 JST）

## Goal
既存 Skills・Agents と外部候補を比較し、プロジェクト固有機能を保全する移行計画を作成する。

## Context Pointers
- AGENTS.md と .codex/guidelines/ の承認・Git・worklog 規則
- .agents/skills/、.claude/、.codex/agents/ と関連設定・文書
- https://github.com/obra/superpowers
- https://github.com/K-Dense-AI/scientific-agent-skills
- https://github.com/KalarisLabs/research-agent-skills
- https://github.com/crabin/research-autopilot

## Constraints
- 今回は調査・比較・移行計画まで。既存 Skills・Agents の削除、設定変更、外部 Plugin インストールは移行計画に対するユーザーの一括承認後。
- 既存の未コミット変更を保全し、コンテナ内で作業する。
- ライセンス、個別 Skill、依存関係、Codex 対応、権限と外部通信を確認し、未確認事項を明記する。

## 後続指示による承認範囲の更新

2026-12-04、ユーザーは「両方とも入れ」「このプロジェクトにだけ有効化」と明示。これにより当初の調査・計画限定を更新し、Superpowers v7.0.2とResearch Agent Skills v1.2.0のrepo-local Marketplace登録、プロジェクト内有効化を承認範囲に含めた。個人設定のMarketplace追加やOS権限変更は行わない。

## Done When
- [x] 既存資産の責務、発動条件、入出力、依存・参照、固有処理を棚卸しする。
- [x] 外部候補の実際の定義と比較し、判定、影響、失われる機能を記録する。
- [x] ライセンス・セキュリティ・依存関係と移行時の影響を調査する。
- [x] 移行対象、手順、検証、ロールバック、残課題を worklog に記録し、一括承認を依頼する。
- [ ] 承認後の移行と検証結果を記録する。

Marketplace登録と設定検証は完了。Codexアプリ再起動後のMarketplace refresh・Plugin cache展開・Skillロード確認を行うまで、最終項目は未完了とする。
