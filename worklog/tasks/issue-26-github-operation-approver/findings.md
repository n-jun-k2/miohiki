# Issue #26 調査・レビュー所見

## 実行環境上のAgent起動

- `.codex/agents/*.toml` はプロジェクト内の役割定義として管理されるが、現在のAgent起動ツールはカスタム名 `github_operation_approver` を受け付けなかった。
- `.codex/config.toml` にはAgent機能と同時実行数のみがあり、起動コマンドの登録は見つからなかった。
- 実行手順では、カスタム名が使える環境では当該定義を直接起動し、使えない場合は別の利用可能Agentに定義内容を渡して審査だけを行わせる。別Agent自体を起動できなければ対象操作を保留する。
- Codex公式の[Subagents設定](https://developers.openai.com/codex/multi-agent)で対応する機能フラグを確認し、確認Agentはapps、plugins、shell、memories、権限要求を無効化する。`sandbox_mode` や親セッションの権限はAgent個別設定で上書きできないため、制限可能な機能を切り、残る操作禁止は指示として明記する。

## 独立レビュー

- Critical：カスタムAgent定義の起動方法が未定義。Skillにカスタム名の起動、別Agentへの方針注入、実行不能時の停止を明記して対応。
- Warning：PR作成後の差分・本文・CI読み取りも対象か曖昧。各GETを個別申請する旨をSkillと `wf-pr` に記載して対応。
- Warning：payloadの完全一致を判断しにくい。作成時は正確なタイトル・本文・head/base/draft等を審査申請に含め、実行値と一致照合するよう記載して対応。

## 環境判断の補足

Issue #27/PR #28のマージ後に本ブランチを最新 `main` にfast-forwardした。承認ルールの基点はホストOS・Dockerという実行場所のラベルではなく、作業対象（プロジェクトディレクトリ、コンテナ内、ホストOS）で分類される。
