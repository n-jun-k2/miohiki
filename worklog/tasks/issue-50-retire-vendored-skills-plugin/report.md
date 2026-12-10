# Issue #50 作業報告

## 方針

Software-Engineering-Skills Pluginは引き続き使う。除外するのはリポジトリにコピーされた `plugins/software-engineering-skills/` のGit管理だけとする。登録・有効化・参照まで外した先行変更は依頼範囲を超えていたため戻した。

## 対応

- `.gitignore` にローカルPluginコピーのパスを追加。
- 追跡済みコピーはPRで削除し、作業ツリーにはローカル利用のため残す。
- Plugin登録・有効化・Skill参照・READMEの利用説明を維持。
- PR #52を修正し、Draftのまま人間のレビューに渡す。

## 確認

- ローカルコピーの存在とignore一致を確認。
- 文書・設定変更のみのため単体テストは実施していない。
