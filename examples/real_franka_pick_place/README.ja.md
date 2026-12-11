[English](README.md) | **日本語**

# real_franka_pick_place — 実機 Franka で Jello の箱をバケツへ

> **内容:** robots_realtime ブリッジ経由の Franka + Robotiq ピック＆プレースループ · **必要なもの:** `real` + Franka/Robotiq/ZED · **所要時間:** サイクルあたり数秒 · **安全性:** 最初に [../../docs/safety.md](../../docs/safety.md) をお読みください

テーブル上のすべての Jello ゼラチンの箱を拾い、白いバケツに入れます。認識サブグラフがテーブルが片付いたと報告するまで、
`perceive_target → grasp → transport` をループします。Robotiq グリッパーと ZED カメラを備えた Franka Panda 上で動作し、
[robots_realtime](../../third_party/robots_realtime) ブリッジ経由で駆動します。

```
graph/workflow.json        v3 graph (hand-migrated from the dev tree's v2 schema)
graph/scripts/             perception + approach/align/drop scripts
task.yaml                  task metadata (prompt, suite, cameras)
```

## 安全上の注意 — 実行前にお読みください

このサンプルは実機のロボットアームを動かします。

- **常に E-stop を手の届く範囲に置いてください。** 最初の実行の前に動作を確認してください。
- **ワークスペースを片付けてください**: アームの到達範囲内に人がいないこと、タスク対象以外に壊れやすい物がないこと、
  ケーブルやカメラの三脚がスイープ領域の外にあることを確認してください。
- コネクターは、realtime クライアントが接続する前に**ホールドホーム**コマンドをあらかじめ設定します。
  そのため、起動時にアームが Viser のギズモ目標へ飛ぶことなく姿勢を保持します。それでも、
  ホーム姿勢に近い妥当な構成のアームで開始してください。
- `robot.go_home` は**実機ロボットでは無効**です（コネクターは警告をログに出力し、何も行いません）。
  シミュレーター経路のブラインドなホーム移動は、シーンの中を薙ぎ払う可能性があるためです。
  実行の前後には、手動で空いた空間へ移動してください。`abort` 終了ノードのリカバリーはグリッパーを開くだけです。
- `graph/workflow.json` のアプローチ高さとドロップ時のクリアランスは、特定のテーブル高さに合わせて調整されています。
  最初の下降の前に、ご自身のセットアップに照らして再確認してください。

## ハードウェアのセットアップ（rr-session）

robots_realtime スタックは、バージョン固定のサブモジュールとして同梱されており、**独立した**プロセスと環境で動作します。
GaP がこれをインポートすることはありません。

```bash
git submodule update --init third_party/robots_realtime
cd third_party/robots_realtime && uv sync   # one-time; needs the Franka/robotiq extras
```

セッション設定は
`third_party/robots_realtime/configs/franka/franka_robotiq_client.yaml` です。
`RobotNode`（Franka + Robotiq）、ZED の `CameraNode`、そして GaP の msgpack サーバー
`127.0.0.1:9000` に接続する `FrankaOscClientCartesianAgent` クライアントで構成されています。
お使いのセルに合わせて、カメラの `device_id`、外部パラメータファイル、ロボット設定を調整してください。

ワイヤープロトコル（双方向とも、4 バイトのビッグエンディアン長 + numpy 対応の msgpack でフレーミング）:
クライアントは観測 `{left: {joint_pos[8]}, <camera>: {images, depth_data, intrinsics,
pose_mat}}` を送信し、50 Hz で再配信されるアクション `{timestamp, left: {joint_pos[7],
gripper}}` を受信します。

## 実行

```bash
# Validate the graph first (no hardware needed):
uv run gap run examples/real_franka_pick_place/graph --validate-only

# Full run — spawns rr-session automatically, waits for the first camera
# frame, then executes the graph:
uv run gap run examples/real_franka_pick_place/graph --real franka
```

2 ターミナルでのデバッグ手順（realtime クライアント自身のログ/TUI を確認できます）:

```bash
# terminal 1
uv run --directory third_party/robots_realtime \
    rr-session configs/franka/franka_robotiq_client.yaml

# terminal 2
uv run gap run examples/real_franka_pick_place/graph --real franka --no-rr-autostart
```

プログラムからの実行:

```python
import gap

conn = gap.connector.real("franka")           # rr_autostart=True, port 9000
result = gap.execute("examples/real_franka_pick_place/graph", conn)
conn.close()
```

起動が `wait_ready` で止まった場合は、タイムアウトエラーがどのワイヤー段階が無反応か
（クライアント未接続 / カメラノードが配信していない / RGB キーがない）を示します。
あわせて、そこで案内される rr-session のログも確認してください。

## 認識の要件

認識サブグラフは、open-robot-skills のツールバンドル経由で Grounding-DINO + SAM3 + ホスト型 VLM を呼び出します。
そのため、`grounding-dino` と `sam3` のモデル重みを備えた GPU と、設定済みの VLM プロバイダー
（`OPENROUTER_API_KEY` または vertex のセットアップ）が必要です。open-robot-skills の README を参照してください。

## v2 → v3 移行メモ

開発ツリーのソースグラフはスキーマ v2（`states`/`transitions`、
状態ごとの `on_success`/`on_failure`）でした。ここで適用したマッピングは次のとおりです。

- v2 の各サブグラフ状態 → v3 のノード。直線的な `on_success` の連鎖 →
  `edges`。
- サブグラフ内のすべての `on_failure` ターゲットを、単一の
  `on_error` 終了シンボルにまとめました（v3 では失敗はエッジではなく例外です）。
- v2 の終端状態 → `exit.success_values` に列挙された `noop` ノード。
- v2 の `transitions` → トップレベルの `conditional_edges` マッピング
  （`transport → perceive_target` のループを含みます）。
- サービス/スキル状態 → `type: tool` ノード（`gripper.Open` →
  `robot.open_gripper`、`RobotControl.GoToPose` → `robot.go_to_pose`、
  `top_down_grasp_poses_from_obb` → `geometry.top_down_grasp_candidates`、
  `filter_and_obb` → `geometry.filter_and_compute_obb`）。
- 到達不能だった v2 の `slip` 終了状態は削除しました。
