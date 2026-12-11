[English](README.md) | **日本語**

# benchmark — `gap benchmark` の設定

> **内容:** グリッドハーネスの設定: 1 セルのスモーク → posvar グリッド → リリースゲート · **必要なもの:** `grocery` (CUDA) + LLM key · **所要時間:** 数分 → 数時間

1 セルのスモークからリリース受け入れゲートまでのベンチマーク設定です。ハーネスは設定をセルのグリッド（`modes × families ×
variations × task_ids × seeds`）に展開し、各セルを実行（生成と実行のいずれか、または両方）して、`summary.json` / `summary.tsv` と、まとめた動画を設定の `output_dir` 配下に書き出します。

## 実行する

```bash
CUDA_HOME=/usr/local/cuda uv sync --extra grocery   # the benchmark families plan with CuRobo
export OPENROUTER_API_KEY=...                       # codegen + VLM (or vertex)
MUJOCO_GL=egl uv run gap benchmark examples/benchmark/smoke.yaml
```

| 設定 | 概要 |
|---|---|
| [smoke.yaml](smoke.yaml) | 1 タスク × 1 シードの動作確認（数分） |
| [posvar.yaml](posvar.yaml) | posvar バリエーションファミリーに対するグリッド |
| [grocery_acceptance_smoke.yaml](grocery_acceptance_smoke.yaml) | ゲートの 20 試行スモーク（タスク 0–1） |
| [grocery_acceptance.yaml](grocery_acceptance.yaml) | **リリースゲート**: 完全な受け入れグリッド。設定の `gate_threshold` でゲートされます |

## ゲートの挙動

```bash
MUJOCO_GL=egl uv run gap benchmark examples/benchmark/grocery_acceptance.yaml --gate --resume
```

- `--gate` は、`success_rate` が設定の `gate_threshold` を下回ると 0 以外で終了します。CI やリリースチェックリストにそのまま組み込めます。
- `--resume` は、結果がすでに `output_dir` にあるセルをスキップしてサマリーを再構築します。長時間の受け入れ実行も中断に耐えられます。
- セルは並列のワーカープロセスで実行されます。EGL レンダリングは `GAP_MUJOCO_EGL_DEVICES=0,1,2` で複数の GPU に分散でき、ワーカー数は設定で上限を設けられます。

## 結果を読む

```bash
uv run gap viz            # browse every cell's trace + video
column -ts$'\t' outputs/<run>/summary.tsv
```

`summary.json` にはタスクごとのピボット（タスク別・シード別の成功率と完了率）が含まれており、プログラムで処理する用途に使えます。

## 次のステップ

- [grocery_fulfillment](../grocery_fulfillment/) — 受け入れファミリーが実際に行うことと、チェックイン済みの生成グラフ。
