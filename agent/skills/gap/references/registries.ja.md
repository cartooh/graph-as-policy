[English](registries.md) | **日本語**

# スキルレジストリ

**レジストリ**は、バンドルのローカルディレクトリです。`skills/<name>/` 配下のマニピュレーション戦略と、
`tools/<name>/` 配下のモデルを用いたツールバンドルで構成され、それぞれが `SKILL.md` を持つ
Agent-Skills 形式のディレクトリです。
[open-robot-skills](https://github.com/graph-robots/open-robot-skills) は標準の公開レジストリですが、
GaP はこれをあくまで一例として扱います。研究室やプロジェクトは独自のレジストリを持ち込み、重ねて使います。

## 解決順序（最初に見つかったものがそのレイヤーを決定）

1. `--skills PATH` フラグ／`skills=` 引数 — 繰り返し指定可能で、優先順位順、
   **完全な上書き**です（ほかは一切マージされません）。
2. `$GAP_SKILLS_PATH` — `os.pathsep` 区切りのリスト（単一のパスは従来どおりの意味を保ちます）。
   こちらも完全な上書きで、すべてのエントリが有効なレジストリである必要があります。
3. プロジェクト設定: `[tool.gap]` テーブルを持つ、最も近い `pyproject.toml`（カレントディレクトリから上へたどります）:

   ```toml
   [tool.gap]
   registries = ["./skills", "../open-robot-skills"]  # relative to this file
   ```

4. ユーザー設定 `~/.config/gap/registries.toml`。`gap registry add/remove` で管理されます
   （最後に追加したものが先頭）:

   ```toml
   [[registry]]
   name = "lab-skills"
   path = "/home/u/lab-skills"
   ```

5. 自動検出: GaP のチェックアウトまたはカレントディレクトリの隣にある
   `open-robot-skills` のチェックアウト（ドキュメントに記載の並置レイアウト）。

レイヤー 3～5 はマージされ（プロジェクト、ユーザー、自動の順）、パスで重複排除されます。
`gap registry list` は、有効なレジストリの集合を出所付きで表示し、
設定されているが壊れているエントリも表示します。

## シャドーイング

マージされたカタログは、有効なすべてのレジストリの和集合です。優先順位の高いレジストリが名前を確保したバンドルは、
それより下位にある同名のバンドルを**シャドーイング**します。最初のものが優先され、強い警告が出ます。
これは、公開されているスキルを自分のフォークで上書きするためにサポートされている方法です。
自分のレジストリを前に置き、バンドルに同じ名前を付けます。
1 つのレジストリ内で名前が重複するとハードエラーになります。優先順位を変更するには
新しいプロセスが必要です（バンドルのモジュールはプロセスごとに 1 回だけインポートされます）。

## コマンド

```bash
gap registry init <path> [--name N] [--add]   # scaffold a new registry
gap registry add <name> <path> [--user|--project]
gap registry remove <name> [--user|--project]
gap registry list [--format json]
```

`init` は `pyproject.toml`（バンドルごとに pip の extra を 1 つとする規約、
gpu/llm マーカー付きの pytest 設定）、`tools/`、`skills/`、
`tests/conftest.py`（セッションスコープの `skills_registry`/`tool_registry`
フィクスチャ）、および README をスキャフォールドします。このリリースではレジストリは**ローカルパス**です。
リモートのものは自分でクローンしてから `gap registry add` を実行してください。

## レジストリの構造

```
my-lab-skills/
├── pyproject.toml      # [project].name = registry/dist name; one extra per bundle
├── tools/<bundle>/     # SKILL.md + tools.py (@tool functions)
├── skills/<bundle>/    # SKILL.md + scripts/ + prompts/ + references/
└── tests/              # conftest.py + test_<bundle>.py per bundle
```

ディレクトリは、`tools/` または `skills/` のルートを持った時点でレジストリとみなされます。
バンドルは、有効な `SKILL.md` を持った時点でカタログに表示されます。
`gap check` は、レジストリ自身の pyproject からインストールのヒントを導出します
（`uv.lock` がある場合は `uv sync --extra <bundle>`、ない場合は
`pip install '<dist>[<bundle>]'`）。
