[English](README.md) | **日本語**

# ステアリング付きポリシー — ホバリングしてから VLA に引き継ぐ

> **内容:** ハイブリッドグラフ: 認識 + ターゲット上方でホバリングし、その後 VLA ポリシーに制御を引き継ぐ · **必要なもの:** `quickstart` + `policy` + LLM key · **所要時間:** 試行あたり数分

学習済みポリシーを幾何学的な認識で*ステアリング*する、2 つのハイブリッドグラフです。OBB 認識でターゲットを特定し（配置が乱された状況でも頑健です）、デカルト空間のアプローチでエンドエフェクターをオブジェクトの**上方**の安全な位置に事前配置します。その後で初めて、閉ループの VLA ポリシーに制御を渡します。これにより、ポリシーは学習分布に近いポーズから開始できます。

- **`graph_loop/`** — 全アイテムを片付けるループです。`capture` がエピソード開始時のアームポーズを記録します。各イテレーションでそのポーズに `reset` し、次のアイテムを認識（`perceiving-objects-oneshot`。VLM が "none" と答えるとループがきれいに終了します）、その OBB の上方へアプローチします。続いてポリシースキルの `.run` ツール（例: `pi05-libero.run`）がアイテムを拾って*置き*、グリッパーの開→閉→開のサイクルが一巡した時点で終了します。
- **`graph_grasp/`** — VLA による把持と幾何学的な配置を分担する構成です。ポリシーが担当するのは器用な把持だけで（終了は、保持して持ち上げたことの VLM による確認で判定します。開発ツリーではグリッパーの*把持*検出器を使っていましたが、移植されたエンジンには含まれていません。下記の注記を参照してください）、その後 `place_above_basket.py` がまっすぐ上昇し、高い位置で搬送し、バスケットの OBB の上へ降下して解放します。

## 実行する

```bash
uv sync --extra quickstart --extra policy   # + the openpi websocket client
```

グラフはポリシー**スキル**（例: `pi05-libero`）を参照し、そのプリセットサーバーはランチャーが自動的に起動します（初回使用時にチェックポイントをダウンロードします。`$GAP_OPENPI_DIR` に [openpi](https://github.com/Physical-Intelligence/openpi) のチェックアウトが必要です）。代わりにそのサーバーを手動で起動する場合（例: 複数の実行で共有する場合）は、次のようにします。

```bash
uv run gap policy serve pi05-libero --port 9100
```

その上で、`{{policy_id}}` を `pi05-libero` のようなポリシースキル名に具体化します（`pi05-libero.run` ツールになります。ベンチマークハーネスはセルごとにこれを行います。単独で実行する場合は、プレースホルダーを sed で置換するか、ワークフローをテンプレート化してください）。

```bash
MUJOCO_GL=egl uv run gap run examples/steered_policy/graph_loop \
    --sim libero_object_all_variance/0
```

## 注記

- ポリシーノードはスキルの `.run` ツール（例: `pi05-libero.run`）を名前で指定し、**`policy_id` は持ちません**。モデルはスキルが管理します。グラフスコープの `observation_stream` を読み取り、`gripper_cycle` / VLM / `max_windows` で終了します。同じタスクファミリーに対する MolmoAct の代替として `molmoact-libero` があります。
- 開発ツリーとの `graph_grasp` の差分: `gripper_grasp_termination`（開→閉して保持の検出）は、ポリシーループの開発ブランチ版にしか存在しませんでした。忠実に移植されたエンジンはサイクル検出と VLM による終了判定を提供するため、把持ステージでは `termination_prompt: "Is the object held in the gripper and lifted off the surface?"` を使用します。
- アプローチ用スクリプトは、現在のエンドエフェクターの回転を意図的に保持し、厳しい `move_tolerance`（0.003）と十分なステップ予算を用いて、引き継ぎ時のプロプリオセプションが学習分布内に収まるようにしています。調整の根拠はスクリプトの docstring を参照してください。
