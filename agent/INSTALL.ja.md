[English](INSTALL.md) | **日本語**

> 📝 このページは、2026年12月11日時点の英語版を有志が日本語に翻訳した**非公式の翻訳版**です。内容に相違がある場合は原文が優先されます。

# AI エージェント向け gap スキルのインストール

このスキル（[`skills/gap/SKILL.md`](skills/gap/SKILL.ja.md)）は、コーディングエージェントに gap の操作方法を教えます。
スキルレジストリの検索、ツール／モデルの機能確認、シミュレーターでのグラフ実行、
グラフの生成と手書き、ユニットテスト付きスキルバンドルとレジストリの作成、
トレースのデバッグを行えます。実機ロボットでの実行は、人間の明示的な確認が必須です。

## Claude Code（推奨）

```bash
claude plugin marketplace add graph-robots/graph-as-policy
claude plugin install gap@gap                  # the engine skill
claude plugin install open-robot-skills@gap    # optional: the 17 robot bundle contracts
```

新しいセッションで確認します。*"What robot skills are available?"* と尋ねると、
`gap` スキルが一覧に表示されるはずです（または `/gap:gap` を実行します）。`claude plugin list` で
インストール済みのプラグインを確認できます。スキルの内容をローカルで編集した後は、
`claude plugin marketplace update gap && claude plugin update gap@gap` を実行するか、
`claude --plugin-dir ./agent` + `/reload-plugins` でライブ開発できます。

このリポジトリのチェックアウト内で作業していますか？ `.claude/settings.json` が
すでにマーケットプレイスを参照しています。プロンプトが表示されたらワークスペースを信頼すると、
プロジェクトの全員がスキルを読み込めます。チームでのインストールは
`claude plugin install gap@gap -s project` を使います。

## その他のエージェント（Cursor、Codex CLI、Gemini CLI など）

このスキルは実行可能なペイロードを含まない、プレーンな Markdown です。

```bash
git clone https://github.com/graph-robots/graph-as-policy.git ~/.agents/.gap
ln -s ~/.agents/.gap/agent/skills/gap <your-agent's-skills-dir>/gap
# or copy the directory / paste SKILL.md into your rules file (AGENTS.md, .cursor/rules/...)
```

更新は `git pull` で行います。`references/` ディレクトリには、スキルがリンクしている
詳細な解説が入っています。SKILL.md と同じ場所に置いてください。

## インストール不要の方法

CLI は自己記述的です。任意のエージェントに次を指示してください。

```bash
gap --help          # command tree
gap check           # what can run here (use --format json programmatically)
```

または、スキルのテキストを直接取得させます。
<https://raw.githubusercontent.com/graph-robots/graph-as-policy/main/agent/skills/gap/SKILL.md>
