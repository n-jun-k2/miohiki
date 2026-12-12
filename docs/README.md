# ドキュメント索引

プロジェクトの要件、設計、計画、調査・検証結果をまとめています。各文書には策定時点の情報や未決事項が含まれるため、適用する際は本文の状態と関連資料を確認してください。

## 要件

- [MOT 要件定義書](requirements/mot-requirements.md)：現行要件の集約。項目ごとに合意状態と未決事項を記載。
- [プロジェクト要件の概要](requirements/mot-project-overview.md)：背景、検討経緯、合意済み方針と提案。
- [SOT と Detection の対応付け方針](requirements/sot-detection-evaluation.md)：承認済みの検討方針と未決事項。
- [要件定義書テンプレート](requirements/requirements-specification-template.md)：新しい要件定義書のひな形。

## 計画と検証結果

- [IO_ENV―Track_ENV 間の Zenoh 受け渡し構成案](architecture/io-track-zenoh-validation.md)：今後の開発の主軸となる構成。固定BBOXを使う初期検証から進め、通信契約とデータ保持方式は今後決定する。
- [Zenoh によるデータ共有への移行計画](plans/zenoh-container-data-sharing.md)：2026-11-28 に承認された計画。実施状況は検証記録を参照。
- [Zenoh データ共有 PoC の検証記録](research/zenoh-poc-results.md)：検証環境、実施結果と未検証事項。

## RDMA の検討資料

RDMA の双方向 READ は実装・検証を完了していません。後続の Zenoh への移行とその背景は、調査結果と上記の計画・検証記録を参照してください。

- [RDMA PoC の調査結果と Zenoh 移行](research/rdma-poc-outcome.md)：検証時の制約と移行の経緯。
- [RDMA Pull の技術選定レビュー](research/rdma-python-technology-review.md)：技術選定時の方針と未確認事項。
- [RDMA Pull の検証方針](rdma-pull-validation-policy.md)：サービス A・B 間の検証方針とレビュー追記。
- [RDMA Pull PoC 実装計画](plans/rdma-pull-poc.md)：策定時点の実装計画。
- [RDMA Pull PoC 詳細設計案](architecture/rdma-pull-poc.md)：初期検証用の設計案と未確認事項。
