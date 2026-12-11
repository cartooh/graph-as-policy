[English](README.md) | **日本語**

# デモンストレーションの収集 → ポリシーの学習 → グラフでの実行

> **内容:** スクリプト化されたエキスパートとしてのグラフ → HDF5/LeRobot データセット → 外部で学習 → ポリシーをグラフに戻す · **必要なもの:** `quickstart` + `policy` + LLM キー · **所要時間:** 収集: エピソードあたり数秒

データループ全体を扱います。検証済みの GaP グラフが**スクリプト化されたエキスパート**として動作し、その実行が
デモンストレーションデータセットになります。外部のレシピでそのデータセットから VLA ポリシーを学習し、
学習済みポリシーは GaP 独自の**ポリシースキル**ノードとして戻ってきます（同梱の `pi05-libero` / `molmoact-libero`
スキルと同様）。データ収集時と同じ認識によってステアリングされます
（[`../steered_policy/`](../steered_policy) を参照）。

## 1. 収集

```bash
uv sync --extra quickstart --extra policy   # sim + perception + openpi client

uv run python examples/collect_and_train/collect.py --episodes 50 --out demos.hdf5 \
    --graph examples/libero_quickstart/graph
```

各エピソードは、焼き込み済みの新しいバリエーションシードにリセットされ、制御ステップごとに次の内容が記録されます。
カメラごとの RGB（`/observations/<camera>_rgb`、uint8）、
自己受容状態（`/observations/state`、float32）、指令されたアクション
（`/actions`）、報酬、成功フラグ付きのエピソード境界です。
記録は `gap.connector.collector.DataCollector` が行います。

## 2. 変換と学習（外部）

HDF5 のレイアウトは LeRobot のデータセットフィールド
（`observation.images.*`、`observation.state`、`action`、エピソードインデックス）に直接対応します。
`lerobot/scripts/push_dataset_to_hub.py` 方式のローダー、または約 30 行のカスタム `LeRobotDataset.from_raw`
アダプターで変換し、`success=True` のエピソードに絞り込んだうえで、お好みのレシピで学習してください。
たとえば [LeRobot](https://github.com/huggingface/lerobot) の ACT/diffusion ベースラインや、
[OpenPI](https://github.com/Physical-Intelligence/openpi) のファインチューニング
（`pi05` 設定）が使えます。モデルのホスティングはご自身で行ってください。GaP に必要なのは
websocket ポリシーサーバーだけです。

## 3. 学習済みポリシーの提供と実行

同梱のポリシースキル（`pi05-libero` /
`molmoact-libero`）を参照するグラフは、そのプリセットを自動的に起動するため、セットアップは不要です。
そのサーバーを手動で起動する場合や、独自のチェックポイントを提供する場合は次のようにします。

```bash
uv run gap policy serve pi05-libero --port 9100   # run a shipped preset by hand
# your own checkpoint: package it as a policy-skill bundle, or for a one-off
# add policies: {my_policy: {start_cmd: "... --port {port}"}} to the task yaml

MUJOCO_GL=egl uv run gap run examples/steered_policy/graph_loop \
    --sim libero_object_all_variance/0
```

ステアリング付きグラフは、認識した物体の上方でホバリングし、制御をポリシーに引き渡します。
引き渡し時の姿勢は、この収集スクリプトが生成した分布と一致します。どちらも同じ OBB 認識とアプローチを
使っているためです。
