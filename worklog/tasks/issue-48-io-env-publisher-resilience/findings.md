# Issue #48 独立レビュー結果

## Warning — shutdown timeout後のworker再回収

- 対象: `src/io_env/annotated_publisher.py` の `AnnotatedFramePublisher.close()`
- 根拠: 初回closeがtimeoutした後、再closeでSTOP指示を再投入しなかった。
- 対応: workerが生存中の再closeで、pending frameをdropしてSTOPを再投入するよう修正。
- 状態: 対応済み。Docker pytest 62件成功、再レビューで解消を確認。

## Warning — 再接続factoryの利用条件

- 対象: `publisher`直接注入と`publisher_factory`のAPI利用条件。
- 根拠: 直接注入では送信失敗後も同じPublisherを使い、自動再生成しない点がREADMEに明示されていなかった。
- 対応: README・planに、再接続を必要とする場合はfactoryを使い、直接注入は再生成しないことを追記。
- 状態: 対応済み。

## Info — backoffテストの実時間依存

- 対象: `tests/io_env/test_annotated_publisher.py` のfactory backoff試験。
- 根拠: 1秒待ちを実時間sleepで検証し、実行時間とタイミング依存がある。
- 対応: 変更なし。現状成功しており、clock注入はタスク範囲に比べ過剰となるため受容。
- 状態: 受容。修正後もDocker pytest 62件成功。

## レビュー範囲

annotated publisher、Zenoh publisher cleanup、両モジュールのIO_ENV pytest、README、Issue #48 task/planを確認した。初回レビュー後に修正箇所を再確認し、Warning解消・残指摘なし。修正後pytestはメインがDockerで62件成功を確認。
