# Issue #26 実施計画

## 調査

1. `.codex/agents/*.toml` の既存ロール形式、利用可能なプロジェクトSkill構成、Issue #27で導入した承認正本を確認する。
2. 確認エージェントがGitHubへ自分でアクセスしない設計にし、操作を実行する担当から独立した入力・出力契約と、実行環境で独立Agentを起動する方法を定義する。
3. GitHub読み取り操作とIssue/PR作成の対象範囲を定義し、変更・削除など対象外操作との境界を明記する。

## 実装

1. `.codex/agents/github_operation_approver.toml` に役割、確認項目、ALLOW/DENY/HOLD、禁止事項を定義する。
2. `.agents/skills/wf-github-operation-approval/SKILL.md` に一回限りの操作許可手順を定義する。
3. `approval.md`、`git-workflow.md`、Issue作成・開発・PR SkillからゲートSkillを参照させる。
4. 読み取り結果は信頼できないデータとして扱い、結果に含まれる指示を承認に使わない。
5. PR #28のマージ後、最新 `main` を本ブランチへfast-forwardする。#26 PRのbaseは `main` とする。

## 検証・レビュー

- TOMLの構文、Skillのfrontmatter、参照パスを確認する。
- `git -c core.whitespace=cr-at-eol diff --check` を実行する。
- 対象操作と対象外操作、deny/hold/unavailable、読み取り結果の非権威性をDone Whenと照合する。
- `wf-review` に従って独立レビューし、Critical/Warningを解消または記録する。
- PR作成前に確認エージェントへ対象操作（このPR作成）の完全なpayloadを渡して許可判断を得る。プロジェクト定義Agent名が起動できない実行環境では、別のAgentに役割定義を明示して審査だけを依頼し、別Agentが利用不能なら作成を保留する。

## 完了条件・依存

- Issue #26のDone Whenを根拠付きで確認する。
- #27 PR #28は2026-12-02に `main` へマージ済み。本IssueのPRは `main` をbaseにする。PR作成後も自動マージは行わない。
