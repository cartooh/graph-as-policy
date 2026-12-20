[English](README.md) | **日本語**

> 📝 このページは、2026年12月11日時点の英語版を有志が日本語に翻訳した**非公式の翻訳版**です。内容に相違がある場合は原文が優先されます。

# agent/ — コーディングエージェント連携

このディレクトリは、gap を AI コーディングエージェント向けにパッケージ化したものです。
Claude Code プラグイン（`.claude-plugin/plugin.json` + `skills/gap/`）が含まれ、
エージェントにスキルレジストリの検索、機能の確認、ロボットタスクグラフの
実行・作成・テストの方法を教えます。インストール手順は [INSTALL.ja.md](INSTALL.ja.md) を参照してください。
CLI の変更後に CLI リファレンスを再生成するには、`uv run python agent/scripts/gen_cli_reference.py` を実行します。

`gap.agent` Python パッケージ（`gap/agent/`）とは別物ですのでご注意ください。
こちらはエンジンの LLM によるグラフ生成パイプラインです。
