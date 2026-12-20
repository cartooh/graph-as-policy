[English](troubleshooting.md) | **日本語**

# トラブルシューティング

最初に必ず `gap check` を実行してください。NOT READY の行にはすべて修正のヒントが付いています。
次に、失敗した実行のトレースを確認します。

## インストール／環境

| 症状 | 原因 → 対処 |
|---|---|
| `uv sync` → "does not appear to be a Python project" | サブモジュールが初期化されていません → `git submodule update --init`（クローン時は `--recurse-submodules` を付けます） |
| `uv sync` が `open-robot-skills` を解決できない | 隣接するチェックアウトがありません → graph-as-policy の隣に open-robot-skills をクローンします（エンジンの `uv sync` はパスソースのメタデータのためにこれを必要とします） |
| cuRobo のビルドに失敗する | `CUDA_HOME` が未設定です → `CUDA_HOME=/usr/local/cuda uv sync --extra grocery`（cuRobo はインストール時に CUDA を JIT コンパイルします） |
| シミュレーターのウィンドウ／レンダリングのエラー、EGL の assert | ヘッドレス GL が選択されていません → `MUJOCO_GL=egl`（NVIDIA ドライバーと EGL が必要です） |
| sam3 のインストールで numpy が競合する | 想定どおりの動作です。レジストリの pyproject が sam3 の厳密な固定（`numpy>=1.26`）を上書きします。`uv sync` を使い、手作業で pip しないでください |
| ゲート付き HF の重みで 401 | `export HF_TOKEN=...` を実行してから `gap skills check --download` を実行します |
| コンパイラに言及する Triton/JIT の `FileNotFoundError` | 古い `$CC` が存在しないコンパイラを指しています → `CC` を unset するか、実在するコンパイラを指定します（sam3 の NMS JIT） |
| `gap generate` が認証情報のエラーを出す | プロバイダーが設定されていません → `export OPENROUTER_API_KEY=...`（または `--provider vertex`。vertex は gcloud ADC を使います: `gcloud auth application-default login`） |
| バンドルが NOT READY: 依存関係の不足 | レジストリ内で `uv sync --extra <bundle>`（または `pip install '<dist>[<bundle>]'`）を実行します。正しいコマンドは `gap check` が表示します |
| 重みが "unknown / not cached" | `gap skills check --download` で事前取得します。それ以外では無害です（初回使用時にダウンロードされます） |

## 検証の失敗（`gap run --validate-only`）

エラーにはルールコードが示されます。`references/authoring-graphs.ja.md` の
W1–W8 / S1–S11 の要約を参照してください（完全な仕様: `docs/runtime.md` §5）。
よくある原因: プロデューサーではないノードへの `$ref`（S5）、
宣言済みノードと衝突する `on_error` の値（S9）、`router_field` のない条件付きエッジ（S8）、
上流のどこにもバインドされないサブグラフの入力（W8）、
存在しないツール名（`gap tools list` で確認してください）。

## 実行時の失敗

実行のたびにトレースディレクトリが書き出されます（デフォルトは `outputs/run_<timestamp>`）。

- `dag_trace.json` — ノードごとの入力、出力、タイミング、エラー、
  およびツールレベルのサブコール（`record_subcall` エントリ）。最初にこれを読んでください。
- ノードごとのアセット（画像、点群、プラン）。トレースから参照されます。
- チェックポイントの結果 — モードが `warn` の場合、事後条件の失敗はログに記録されて継続し、
  `raise` の場合は実行が中断されます。

ツール: `gap viz`（`outputs/` を対象とした対話型ブラウザー、localhost:9432）、
`gap trace-diff <a> <b>`（2 つの実行を整列し、分岐した箇所を報告します。
「昨日は動いた」という場合に最適です）。ガード: 認識／プランニング／シミュレーターステップの
呼び出し回数の上限は `safety_limits`（タスク YAML または `GAP_MAX_*` 環境変数）から決まります。
上限に達するのはグラフ設計上の問題の兆候であり、やみくもに引き上げる値ではありません。

## コード生成の失敗（`gap generate`）

パイプラインは検証エラーに対してスクリプト修正ループを再試行します。それでも失敗する場合は、
出力された検証の問題を読んでください。多くは、コーディネーターが必須入力をバインドしていない
スキルが原因です。より豊富なコンテキストが助けになります。
関連するバンドルが READY であること（`gap check`）を確認してプランナーがそのツールを認識できるようにし、
指示は具体的にしてください（"pick up the alphabet soup and place it in the basket" のようにし、
"tidy up" のようにはしないでください）。

## ベンチマーク

成功率を主張するには `gap benchmark <yaml> --gate` が必要です（YAML でスイート／タスク／
試行回数／しきい値を固定します）。シミュレーターでの 1 回の成功はスモークであり、結果ではありません。
`--resume` で中断したグリッドを再開できます。
