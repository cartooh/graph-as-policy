[English](README.md) | **日本語**

# grocery_fulfillment — 受け入れベンチマーク

> **内容:** 主力の受け入れファミリー: タスクごとに LLM が生成するグラフ（手書きは一切なし） · **必要なもの:** `grocery` (CUDA) + LLM key · **所要時間:** 数分（スモーク）

主力のタスクファミリーです。*説明された*食料品を拾ってバスケットに入れます。variational-automation ベンチマークにあらかじめ組み込まれた、ポーズ・順列・バスケット入れ替えのバリエーションの下で実行します。グラフは `gap.agent.generate`（`llm_generation` モード）で**タスクごとに生成**され、手書きのものはありません。完全な設定はリリースゲートを兼ねます。`--gate` を指定すると、いずれかのセルが設定の `gate_threshold` を下回った場合に `gap benchmark` が 0 以外で終了します。

## 実行する

```bash
# add --extra vertex: the configs below pin the vertex provider, whose SDK
# (google-genai) is engine-side for graph generation
CUDA_HOME=/usr/local/cuda uv sync --extra grocery --extra vertex
uv run gap skills check --download

# the 20-trial smoke (tasks 0-1)
MUJOCO_GL=egl uv run gap benchmark examples/benchmark/grocery_acceptance_smoke.yaml --gate

# the full acceptance gate (interruptible; --resume continues)
MUJOCO_GL=egl uv run gap benchmark examples/benchmark/grocery_acceptance.yaml --gate --resume
```

グラフ生成用の LLM 認証情報も必要です。設定では `gemini-3.1-pro-preview` を使う Vertex が指定されています。設定の `llm:` ブロックを切り替えれば `openrouter` も使えます。

## レシピ（そのまま移植）

[`examples/benchmark/grocery_acceptance.yaml`](../benchmark/grocery_acceptance.yaml):
タスクごとに 1 つのスイートがあり、タスク別に整えたオブジェクト記述子（`target` / `expected_label` / `shape_hint`。これらのヒントはコード生成プロンプトに追加され、結果を左右します）、余裕を持たせた試行ごとのタイムアウト（ゴールセットプランナーが姿勢ごとの反復にフォールバックすると、平たい箱の把持計画は正当に長くかかります）、動画の記録が設定されています。

## サンプルグラフ

[`sample_generated_graph/`](sample_generated_graph) は、タスク 0（"Pick the blue and yellow alphabet soup can and place it in the basket"）に対する `gap.agent.generate` の出力です。コーディネーターがタスクを 2 つの `perceiving-objects` サブグラフ（ターゲット、次にバスケット）→ `grasping-with-planner` → `transporting-objects` に分解し、サブグラフエージェントが内部のステートマシンとスクリプトを作成しました。さらにチェックポイントエージェントが `validate=True` の事後条件を付与しています。これらの事後条件は、`gap.execute(checkpoints="warn"|"raise")` が各サブグラフの終了時にシミュレーターの正解データに対して検証します。具体的には、認識 OBB が特権オブジェクトポーズの許容範囲内にあること、把持後に保持されていること、ドロップポーズがバスケットの空洞内にあること、バスケット内で静止していることです。

その把持サブグラフ（`grasp_sg`）は、[grocery_packing](../grocery_packing/) の `grasp_move.py` と同じ調整済みの把持レシピを、単一オブジェクトの場合に絞り込んだものです（`scripts/grasp_sg/grasp_descend_linear.py`）。

```
open → top_down_grasp_candidates → grasp_descend_linear → observe → close
```

- **高速パス（デフォルト）:** 上昇し、オブジェクトの上方で XY 方向に移動し（把持ヨー角に合わせて回転）、その後 `curobo.plan_directed_linear`（`allowed_axes=["Z"]`、`orientation_mode="LOCK"`）による**軸固定の直線 Z 降下**でオブジェクトに接近します。完全な鉛直方向で、横方向のずれはありません。プランナーのゴールセットとは異なり、*平たい*オブジェクト（例: クリームチーズの箱）も、上から降ろすだけで把持できます。
- **フォールバック:** 直線の解が実行不可能な場合（固定された上向きの手首では IK が解けない遠い端のアイテムなど）、衝突を考慮する CuRobo プランナーに引き継ぎます。このプランナーは候補全体の扇形から、到達可能で衝突のない手首姿勢を探索します。
- **深さ:** 認識された上面付近で浅く把持します。指がテーブルに当たらないよう、オブジェクトの底面よりわずかに上を下限とします。平たい箱でも中間の高さでしっかり把持でき、背の高いカートンは手のひらで倒されません。

生成不要で、直接実行できます（認識用 VLM の認証情報は引き続き必要です）。

```bash
MUJOCO_GL=egl uv run gap run examples/grocery_fulfillment/sample_generated_graph \
  --sim libero_object_all_variance/0 --checkpoints warn
```

正常な実行では、缶とバスケットを認識し、把持して配置し、7 つのチェックポイントをすべて通過します。セッション内の初回実行では、ビジョンモデルのコールドロードと CuRobo の CUDA カーネル JIT（約 40 秒）という一度きりのコストがかかるため、ノードごとの所要時間が安定するまで数分余計にかかります。

## 次のステップ

- [benchmark](../benchmark/) — すべてのベンチマーク設定、ゲートの挙動、再開時の動作。
- [grocery_packing](../grocery_packing/) — すべてを箱詰めするループ。このファミリーは、その把持・搬送レシピを共有しています。
- [generate_a_graph](../generate_a_graph/) — このベンチマークがグリッド規模で駆動する生成パイプライン。
