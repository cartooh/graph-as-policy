[English](README.md) | **日本語**

# libero_quickstart — スープ缶をバスケットに入れる

> **内容:** 実際の視覚モデル → OBB 把持 → 搬送までを一気通貫で実行し、正解データで検証するメインのサンプル · **必要なもの:** `quickstart` + GPU + LLM キー · **所要時間:** ~25–55 秒/試行

GaP のエンドツーエンドのクイックスタートです。完全に手書きされた静的なワークフローグラフが、
実際の視覚モデル（Grounding DINO + SAM3 + ホスト型 VLM）で対象物体とコンテナを認識し、
融合した 3D 有向バウンディングボックスから真上からの把持を導出します。続いて、
direct-IK による位置合わせ後に降下する把持で物体を持ち上げ、バスケットに入れます。
成否はシミュレーター自身の成功判定と、正解データに基づく `target_held` チェックポイントで検証されます。

## 実行方法

GaP のチェックアウトから実行します（open-robot-skills をその隣にクローンしておきます）。

```bash
uv sync --extra quickstart            # engine + LIBERO sim + perception models
uv run gap skills check --download    # verify bundles + prefetch weights (~3.5 GB)
export OPENROUTER_API_KEY=...          # VLM provider — alternatives below

MUJOCO_GL=egl uv run gap run examples/libero_quickstart/graph \
  --sim libero_object_all_variance/0
uv run gap viz                        # browse the recorded trial
```

- open-robot-skills のチェックアウトは自動的に検出されます（`$GAP_SKILLS_PATH`、または
  graph-as-policy のチェックアウトの隣にあるチェックアウト）。`--skills PATH` で上書きできます。
- `--validate-only` を付けると、グラフを実行せずに検証のみ行います。
- `--checkpoints warn`（デフォルト）では、各サブグラフの後に `graph/checkpoints/` 内の
  正解データに基づく事後条件チェックポイントを評価します（シミュレーターのみ）。
  `grasp_sg.target_held` は、`close` の後にグリッパーが実際に缶を保持していることを、
  特権的な接触情報で検証します。
- トレース（ノードごとの入出力、すべてのモデル呼び出し、レンダリングされたフレーム）は
  `outputs/run_<timestamp>/` に保存されます。

## 2 つのバリアント

| グラフ | 把持戦略 | 必要なもの |
|---|---|---|
| `graph/`（**デフォルト**） | direct-IK による位置合わせ後に降下（`grasping-direct-ik` スキルのレシピ）: OBB 上方の安全な高さで把持ヨー角まで事前に回転し、真下に降下して、閉じる | `--extra quickstart` |
| `graph_planner/` | 同じ把持候補に対する CuRobo のゴールセットプランニング（`grasping-with-planner`）: RGB-D から衝突ワールドを再構築し、到達可能な最良の候補まで衝突のない関節軌道を計画する | `--extra grocery`（CUDA ビルド、下記参照） |

`graph_planner/` は、開発ツリーの `libero_pro/graph_cartesian_obb` サンプルを忠実に移植したものです。
デフォルトの `graph/` は把持サブグラフだけをプランナー不要のレシピに置き換えているため、
クイックスタートでは CuRobo のインストールが不要です。認識と搬送は同一です。

`--extra quickstart` は、torch、torchvision、SAM3（git SHA 固定）、Grounding DINO（transformers）、
および CPU ジオメトリ依存パッケージを導入します。これらはコミット済みの `uv.lock` で固定されています。
モデルの重み（`facebook/sam3`、`IDEA-Research/grounding-dino-base`）は、初回呼び出し時に
HuggingFace からダウンロードされます。（pip での同等の手順は
[メイン README](../../README.ja.md) を参照してください。）

## うまくいかない場合

試行が失敗したとき、トレースはほとんどの場合、把持の動作ではなく認識に原因があることを示します。

- **対象物体の誤認識** — DINO + VLM による曖昧性解消が誤った検出を選ぶと、
  把持動作自体は正しく実行されても、別の物体の位置で行われます。
  `target_held` チェックポイントの失敗として現れます。
- **コンテナの認識** — バスケットの OBB が退化していたり大きすぎたりすると、
  ドロップ姿勢がずれ、保持していた物体がバスケットの横（またはふち）に置かれます。
  プランナー版も同じ認識サブグラフを共有しているため、CuRobo でもこれらは回復できません。

実時間は A100 1 枚で 1 試行あたり約 25–55 秒です（1 つのプロセス内ではモデルが試行をまたいで常駐します。
セッションの**最初**の試行はモデルのコールドロードが発生し、エンドツーエンドで数分かかることがあります）。

## VLM プロバイダー

認識パイプラインは、ホスト型 VLM（`vlm.query`）で DINO の検出結果を曖昧性解消します。
デフォルトのプロバイダーは OpenRouter です。

```bash
export OPENROUTER_API_KEY=...                  # default provider; model override:
export GAP_VLM_MODEL=gemini-3.1-pro-preview    # optional (unset = gemini-3.1-flash-lite-preview)
```

別の方法として、アプリケーションのデフォルト認証情報を使った Vertex AI があります
（上記の結果はこちらで計測しました）。

```bash
gcloud auth application-default login
export GAP_VLM_PROVIDER=vertex
export GAP_VLM_PROJECT_ID=<your-project>
export GAP_VLM_REGION=global
export GAP_VLM_MODEL=gemini-3.1-pro-preview
```

OpenAI 互換の任意のエンドポイント（ローカルの vLLM など）も使えます。
`GAP_VLM_BASE_URL` をそのエンドポイントに向けてください（`GAP_VLM_MODEL` も併せて指定します）。
デフォルトの `openrouter` プロバイダーも、すでに OpenAI 互換プロトコルを使用しています。

## プランナー版

`graph_planner/` を実行するには、先に CuRobo（CUDA ビルド）をインストールし、
`gap run` をそのグラフに向けます。

```bash
CUDA_HOME=/usr/local/cuda uv sync --extra grocery
MUJOCO_GL=egl uv run gap run examples/libero_quickstart/graph_planner \
  --sim libero_object_all_variance/0
```

## グラフの構造

```
START → target → container → grasp → transport → done
            ↘ not_found      ↘ failed   ↘ blocked → abort (open gripper, go home)
```

- **target_sg**（`perceiving-objects`）: 1 回の観測に対する DINO 検出 + ペアワイズ VLM による
  クロップのトーナメント + SAM3 の認識パスを実行し、ワールド座標系の点群に逆投影します。
  その後 `geometry.filter_and_compute_obb` で対象物体の有向バウンディングボックスを当てはめます。
- **container_sg**（同じバンドル）: バスケットの DINO + VLM 認識 → コンテナ OBB。
- **grasp_sg**（`graph/` では `grasping-direct-ik`）: `robot.open_gripper` →
  `geometry.top_down_grasp_candidates(obb)` → OBB 上面の 15 cm 上に位置合わせ姿勢を計算 →
  `robot.go_to_pose`（高所で回転） →
  `candidates.poses[0]` まで真下に `robot.go_to_pose` →
  `robot.close_gripper`。
  `graph_planner/` では代わりに次の流れになります: 対象の上方へアプローチ →
  再観測 → `geometry.build_world_config`（RGB-D から衝突シーンを構築し、
  対象を SAM3 マスクで切り抜く） → 全把持候補に対する `curobo.plan_to_grasp_poses` →
  `robot.execute_trajectory`。
- **transport_sg**（`transporting-objects`）: コンテナ OBB からドロップ姿勢を算出 →
  上昇 + 水平方向の `robot.go_to_pose` ウェイポイント → 降下、開放、
  `robot.go_home`。

`graph*/scripts/` 配下のスクリプトは、open-robot-skills 内の正規のバンドルスクリプト
（`skills/<bundle>/scripts/`）をワークフローごとにコピーしたものです。サブグラフの
`skill:` フィールドが所有バンドルを指定するため、スクリプトはそのパッケージ配下で
インポートされます（プロンプトの読み込み、同階層のインポート）。

## 次のステップ

- [build_a_graph](../build_a_graph/) — このグラフを `gap.builder` を使って Python で作成します。
- [generate_a_graph](../generate_a_graph/) — 1 つの指示から LLM パイプラインにこのグラフを作成させます。
- [grocery_fulfillment](../grocery_fulfillment/) — 同じスキルをもとに構築された、
  生成グラフの受け入れベンチマークです。
