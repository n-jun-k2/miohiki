# research

Issue #32。調査日: 2026-12-04。状態: 調査を完了し、後続の明示指示でrepo-local Plugin登録を実施。Codexアプリでの取得・ロード確認は未実施。

既存16 Skillsと8 Agentsを確認。既存フローはIssue承認、GitHub操作ゲート、作業ログ、ブランチ/PR、テスト規則を相互参照し、READMEやworklogにも参照がある。`.claude/`は存在しない。外部workflowによる置換は重複/衝突があるため推奨しない。

| 候補 | 概要・ライセンス | 判定 |
|---|---|---|
| obra/superpowers | Codex Plugin、brainstorming/TDD/plan/review等、MIT | 全量非推奨。既存承認・計画・検証と重複。 |
| K-Dense scientific-agent-skills | 177科学Skill、MIT表記、選択導入可能。MOT/SOT専用なし。Kalarisと派生重複。 | 全量非推奨、個別監査要。 |
| Kalaris research-agent-skills | v1.2.0 manifestは283 Skill、MIT rootと第三者notice。citation-verificationはPython標準中心だがCrossref/DataCite/OpenAlex/arXivへ通信。 | 単一Skill案を検討後、ユーザーの後続指示でPlugin全体をrepo-local登録。利用Skillは個別に選び、内容妥当性は評価しない。SHA固定必須。 |
| crabin/research-autopilot | 実験自動化Skill、MIT root表記、同梱suiteはCC BY-NC 4.0通知。 | 見送り。ライセンス境界と自律実験の影響。 |

Agents: algorithm_engineer、critical_reviewer、evaluation_specialist、github_operation_approver、mot_researcher、project_secretary、requirements_analyst、software_architect。設定はagents enabled/max 3。

推奨: 既存資産を維持。必要ならcitation-verificationのみ固定版で検討し、任意呼出し、公開書誌のみ、通信先明示、API失敗は未確認、既存approval/worklog/Docker規則優先。正例/不一致/API停止/部分応答を評価。rollbackは追加物だけ。全Skill個別監査、固定commit再確認、実ネットワーク評価は未実施。

出典: [OpenAI Skills](https://developers.openai.com/plugins/concepts/skills), [Superpowers README](https://github.com/obra/superpowers/blob/main/README.md), [K-Dense README](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/README.md), [Kalaris citation verification](https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/main/skills/citation-verification/SKILL.md), [Autopilot license](https://raw.githubusercontent.com/crabin/research-autopilot/main/references/academic-research-skills/LICENSE).

## 固定版と最終状態（2026-12-04）

公式 Releases は v1.2.0 を最新と表示し、タグは署名済みcommit `a74b0db`。タグ版の citation-verification SKILL frontmatter は MIT、Python 3.9+標準ライブラリ、Crossref/DataCite/OpenAlex/arXivのnetwork必須と明記する。`verify_citations.py` はurllibでこれらへ最大3回再試行付きHTTPアクセスを行う。`--annotate` はBibTeXを変更するため、採用時の手順では使用しない。評価結果は人手確認を要する。

固定版出典: [v1.2.0 release](https://github.com/KalarisLabs/research-agent-skills/releases/tag/v1.2.0), [tagged SKILL.md](https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/v1.2.0/skills/citation-verification/SKILL.md), [tagged script](https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/v1.2.0/skills/citation-verification/scripts/verify_citations.py). Release/assetsにはSHA256SUMSがあるとCLI docsは説明する。取得後はchecksumを記録する。

初期案はcitation-verification単体の任意試用だったが、その後ユーザーがSuperpowersとResearch Agent Skillsの両方をこのプロジェクトに入れてrepo-local設定を有効にするよう明示したため、作業範囲を更新した。現在は両Pluginを `.agents/plugins/marketplace.json` に登録し、`.codex/config.toml`で有効化済み。citation-verificationを個別にvendoringしたコピーはなく、Research Agent Skills Pluginから利用する。実際のPlugin取得・新規セッションでの認識は未確認。
