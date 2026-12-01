# Issue #18 起票前レビュー

- 判定: Criticalなし、Warningなし。Info（複数ホスト間の時計同期・誤差）を本文へ反映。
- 反映後に本文を自己確認し、時刻比較か送信元内連番に限定する判断がDone Whenに含まれることを確認。
- GitHub Issue #18として起票し、#19・#20との依存関係を相互リンク。

## 設計案の独立レビュー

- 2026-12-01 19:40:12 JST: 初回はCriticalなし、Warning 3件（capture group path衝突/session内変更、gap確定後遅着、wire schema/JPEG寸法）。設計案で衝突回避・session固定・遅着gap訂正・規範JSON例・SOF寸法照合を定義。
- 2026-12-01 19:40:12 JST: 再レビューでsource_time.clock_syncの表とJSON配置不一致を指摘。metadata field表をJSONの配置へ統一。#19/#20引継ぎの重複を除去。ID allowlistを[A-Za-z0-9_-]、最大64文字に固定。
- 2026-12-01 19:40:12 JST: 最終レビューはCritical/Warningなし。Infoとして終端event再受信を冪等に扱う規則を追加。コンテナ間attachment round-trip等の実装検証は#19/#20へ引継ぎ。
