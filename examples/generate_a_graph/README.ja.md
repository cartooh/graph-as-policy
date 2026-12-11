[English](README.md) | **日本語**

# generate_a_graph — 指示 → 検証済みワークフロー

> **内容:** 指示から検証済みのワークフローディレクトリを生成。CLI + Python、全プロバイダー対応 · **必要なもの:** `uv sync` + LLM キー · **所要時間:** 数分

正規の生成フローです。1 つの自然言語の指示が LLM エージェントパイプライン
（コーディネーター → サブグラフごとのエージェント → チェックポイントエージェント → 検証 + スクリプト修正ループ）
を通り、型付けされ検証済みのワークフローディレクトリとして出力されます。これは
[gap.builder](../build_a_graph/) で手作業により作成し、`gap run` で実行するものと**同じ成果物**です。

## CLI

生成に必要なのは、エンジン（`uv sync`）、このリポジトリの隣にある open-robot-skills のチェックアウト、
そして LLM の認証情報だけです。

```bash
export OPENROUTER_API_KEY=...   # default provider; see "Providers" below

uv run gap generate "pick up the alphabet soup can and place it in the basket" --out my_graph
```

open-robot-skills のチェックアウトは自動的に検出されます（`$GAP_SKILLS_PATH`、または
graph-as-policy のチェックアウトの隣にあるチェックアウト）。上書きするには `--skills /path/to/open-robot-skills` を渡します。
`--provider`、`--model`、`--config <yaml>` でパイプラインを調整できます。

## Python

```python
import gap

graph = gap.agent.generate_sync(
    "pick up the alphabet soup can and place it in the basket",
    out_dir="my_graph",          # skills= omitted -> auto-discovered
)
print(graph)                     # the graph, as terminal text (below)
print(graph.path)                # the written workflow folder
print(sorted(graph.code))        # every generated source file
```

`print(graph)` は、ワークフローを罫線文字のテキストとして描画します。`gap generate` が出力するものと同じです。
チェックイン済みの
[sample_generated_graph](../grocery_fulfillment/sample_generated_graph) の例を示します。

```text
task_00
Pick the blue and yellow alphabet soup can and place it in the basket.

START
  │
  ▼
┌─ target_sg ───────────────────────────────────────── perceiving-objects ─┐
│ observe ─▶ perceive ─▶ filter_obb                                        │
└──────────────────────────────────────────────────────────────────────────┘
  │ found                                                    abort ▶ ✗ abort
  ▼
┌─ container_sg ────────────────────────────────────── perceiving-objects ─┐
│ observe ─▶ perceive ─▶ filter_obb                                        │
└──────────────────────────────────────────────────────────────────────────┘
  │ found                                                    abort ▶ ✗ abort
  ▼
┌─ grasp_sg ─────────────────────────────────────── grasping-with-planner ─┐
│ open ─▶ compute_grasp ─▶ approach ─▶ observe ─▶ build_world ─▶ plan      │
│   ─▶ execute ─▶ close                                                    │
└──────────────────────────────────────────────────────────────────────────┘
  │ grasped                                                  abort ▶ ✗ abort
  ▼
┌─ transport_sg ──────────────────────────────────── transporting-objects ─┐
│ compute_drop ─▶ move_above ─▶ release                                    │
└──────────────────────────────────────────────────────────────────────────┘
  │ placed ▶ ✓ done                                          abort ▶ ✗ abort

✓ done (success)   ✗ abort (failure, recovery: open_gripper, go_home)
```

（`gap.viz.to_text(workflow)` は、任意のワークフローの辞書またはディレクトリを同じ形式で描画します。
`gap.agent.generate` は非同期版です。）
[generate.py](generate.py) は、これを小さな CLI にまとめたものです。

```bash
uv run python examples/generate_a_graph/generate.py "pick up the milk and put it in the basket"
```

## 出力ディレクトリの内容

```
my_graph/task_00/           # = graph.path
├── workflow.json           # the v3 graph: top-level DAG + one entry per subgraph
├── scripts/                # agent-authored scripts referenced by type:script nodes
│   ├── perceive_dino_vlm.py
│   ├── plan_grasp.py
│   └── ...
├── checkpoints/            # LLM-authored postcondition sidecars per subgraph
│   ├── grasp_sg.py         #   (validate=True predicates, enforced against
│   └── transport_sg.py     #    sim ground truth at subgraph exit)
├── agent_traces/           # per-agent LLM transcripts for debugging
└── multi_agent_meta.json   # pipeline provenance (models, retries, timings)
```

`gap.agent.generate_sync` は、このフォルダーを `graph.path` としてそのまま返します。
[grocery_fulfillment/sample_generated_graph](../grocery_fulfillment/sample_generated_graph)
は、その一例を未編集のままチェックインしたものです。

## 結果の検証と実行

```bash
uv run gap run my_graph/task_00 --validate-only           # structural + skill checks
MUJOCO_GL=egl uv run gap run my_graph/task_00 \
  --sim libero_object_all_variance/0                      # execute on LIBERO
uv run gap viz                                            # browse the trace
```

Python では次のようにも書けます: `gap.execute(graph.path, gap.connector.sim("libero", task=...))`。

## プロバイダー

| プロバイダー | セットアップ |
|---|---|
| `openrouter`（デフォルト） | `export OPENROUTER_API_KEY=...`。デフォルトモデルは `gemini-3.1-flash-lite-preview`（`--model gemini-3.1-pro-preview` または `GAP_LLM_MODEL` で上書き）。他の OpenAI 互換サーバー（ローカルの vLLM など）を使うには、`--config` の YAML で `llm: {provider: openrouter, endpoint: ...}` を指定します |
| `vertex` | `gcloud auth application-default login`、`export GOOGLE_CLOUD_PROJECT=...`（`GOOGLE_CLOUD_REGION` は任意、デフォルトは `global`）。呼び出しごとに指定する方法（`--provider vertex`、デフォルトモデルは `gemini-3.1-flash-lite-preview`、`--model <m>` で上書き）か、シェルごとに一度指定する方法（`export GAP_LLM_PROVIDER=vertex GAP_LLM_MODEL=<m>`）があり、SDK も含める必要があります: `uv run --extra vertex gap generate ...`。Gemini モデルのみ対応 |

`--provider/--model` で呼び出しごとに選択するか、`--config` で渡す設定 YAML ですべて
（温度、リトライ、エージェントごとのモデル）を固定できます。

## ベンチマーク規模での生成

1 つのグラフの生成が基本単位です。ベンチマークのハーネスは、同じパイプラインをタスク × シードのグリッドに対して実行します。
代表的なレシピは [grocery_fulfillment](../grocery_fulfillment/) を参照してください。
姿勢 / 順列 / バスケット入れ替えのバリエーションのもとで食料品の指示に対して `gap generate` を実行し、
設定の `gate_threshold` でゲートします。
