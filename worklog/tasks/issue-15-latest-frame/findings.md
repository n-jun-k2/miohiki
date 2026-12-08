# Issue #15 独立レビュー記録

## 初回レビュー

- **Warning（共有入口）**: `main()` が内部でストアを作るだけでは呼び出し元が同じストアを参照できない。`main(frame_store: LatestFrameStore | None = None)` を追加し、呼び出し側が共有ストアを注入できるよう変更した。未指定時の既存CLI経路もテストに追加。
- **Warning（競合テスト）**: 最初の競合テストはreaderとwriterの重なりを保証しなかった。copy開始・読み取り完了・copy解放のEventを使い、更新中にreaderが旧フレームを取得し、その後に最新フレームへ更新されることを確認するテストへ変更した。

## 再レビュー

- 共有入口の指摘は解消。呼び出し側のストア注入と、従来のストア未指定CLI呼び出しの両方を確認する。
- 競合テストの修正後レビューで同期が確実であることを確認。読み取り完了を待ってからコピーを解放するため、更新中の読み取りが検証される。
- 最終再レビュー: Criticalなし、Warningなし。追加したCLI互換テストにも指摘なし。

## レビュー対象

`src/io_env/frame_store.py`、`src/io_env/main.py`、`tests/io_env/test_frame_store.py`、`tests/io_env/test_main.py`、`README.md`。
