[English](README.md) | **日本語**

# cable_ur — UR アーム + ZED カメラでケーブル上のマーカーを特定する

> **内容:** 認識のみの UR + ZED コネクター — 動作は構造的に不可能（読み取り専用 RTDE） · **必要なもの:** `real` + ZED SDK + UR アーム · **所要時間:** 数秒 · **安全性:** 最初に [../../docs/safety.md](../../docs/safety.md) をお読みください

認識のみのサンプルです。ケーブル上の白いテープのマーカーを検出し、
セグメンテーションを ZED の深度と統合してワールド座標系の点群にし、
OBB と局所平面をフィットして、ロボットのベース座標系におけるマーカーの 3D 位置と
向きを報告します。その後、`visualize.py` で結果を 3D で確認できます。

これは**スタンドアロンコネクター**の例です。`ur_zed` コネクターは、
モーションスタックを**一切使わずに**、実センサーを GaP グラフに接続します。
環境は ZED（pyzed SDK）から直接キャプチャし、読み取り専用の RTDE で UR の関節状態を読み取ります。
カメラ姿勢は URDF の順運動学とハンドアイキャリブレーションから求めます。
コネクターが登録するのは観測/カメラ系のツール*のみ*です。レジストリには
`robot.go_to_pose` も、グリッパーも、軌道ツールもないため、グラフが誤ってでもアームを動かすことはありません。

```
graph/workflow.json        v3 graph (perceive → filter → OBB → report)
graph/scripts/             DINO+VLM perception + RANSAC plane report
visualize.py               viser viewer for the recorded trace
task.yaml                  task metadata (prompt, suite, cameras)
```

## ハードウェアの前提条件

- **ZED SDK（手動インストール）。** `pyzed` はここでは pip でインストールできません。
  ZED SDK とその Python API を
  <https://www.stereolabs.com/docs/app-development/python/install> からインストールしてください。
  それ以外はすべて `uv sync --extra real`
  （`ur-rtde` / `rtde_receive` を提供します）で揃います。
- ネットワーク経由で到達可能な UR アーム（デフォルト IP は `172.22.22.2`。コネクターに
  `robot_ip=` を渡して変更できます）。使用するのは RTDE の*受信*インターフェースだけで、
  このサンプルがアームに指令を出すことはありません。
- 手首に取り付けた ZED と、`.npy` として保存した 4x4 のカメラ→手首キャリブレーション行列。
  `GAP_UR_ZED_CALIB` にそのパスを指定する（または `calibration_path=` を渡す）必要があります。
  指定しない場合、カメラ姿勢は手首姿勢にフォールバックし、報告される 3D 位置は取り付け分だけずれます。
- FK 用の UR URDF: `GAP_UR_URDF=<path to ur5e.urdf>` を指定するか、未設定のままにして
  `robot_descriptions` の `ur5e_description` を使用します。

## ハンドアイキャリブレーションの作成

このサンプルに必要な `.npy` は、**カメラ座標系 → 手首座標系**を表す 4x4 行列です。
UR5e の手首に取り付けた ZED 用に作成するには、
[TobiasRecker/zed_hand_eye_calibration](https://github.com/TobiasRecker/zed_hand_eye_calibration)
を使用します。ChArUco ボードを印刷し、`capture_sample.py` で手首姿勢を 20～40 件キャプチャしてから、
`compute_handeye.py`（`cv2.calibrateHandEye`、Tsai）を実行します。
その結果を持ち込む際の注意点が 2 つあります。

- `compute_handeye.py` はカメラ→tool0 の変換（および ROS の `static_transform_publisher` 引数）を**出力**しますが、
  ファイルには書き出しません。出力された 4x4 行列は、たとえば
  `np.save("camera_to_wrist_transform.npy", T_cam2gripper)`
  のようにご自身で保存してください。
- このフレームは ROS の規約に従っています。親が `tool0`、子が ZED の**左レンズ光学フレーム**です。
  コネクターはこの行列を URDF の手首リンクに適用します。正確な規約は `gap/envs/ur_zed_env.py` を参照し、
  `visualize.py` で妥当性を確認してください。描画されたカメラの錐台が物理的な取り付け位置にあり、
  点群がアームのワークスペースに重なっている必要があります。

## 実行

```bash
# Validate the graph (no hardware needed):
uv run gap run examples/cable_ur/graph --validate-only

# Live perception run:
GAP_UR_ZED_CALIB=/path/to/camera_to_wrist_transform.npy \
uv run gap run examples/cable_ur/graph --real ur_zed
```

プログラムからの実行（より多くのオプションを指定できます）:

```python
import gap

conn = gap.connector.real(
    "ur_zed",
    robot_ip="172.22.22.2",
    calibration_path="/path/to/camera_to_wrist_transform.npy",
)
result = gap.execute("examples/cable_ur/graph", conn)   # skills auto-discovered
conn.close()
```

レポートノードは、ベース座標系とカメラ座標系でのマーカー位置を出力し、
`/tmp/white_tape_location.json` に書き出します。

## 可視化

```bash
uv run python examples/cable_ur/visualize.py     # latest outputs/run_*
uv run python examples/cable_ur/visualize.py --trace outputs/run_20260610_120000 \
    --calib /path/to/camera_to_wrist_transform.npy
```

記録された関節構成での UR、カメラの錐台（キャプチャした画像付き）、
認識した点群、OBB、フィットした平面を viser で描画します。

## 認識の要件

認識スクリプトは、open-robot-skills のツールバンドル経由で Grounding-DINO + SAM3 + ホスト型 VLM を呼び出します
（GPU のモデル重みと、`OPENROUTER_API_KEY` または vertex のセットアップが必要です）。
open-robot-skills の README を参照してください。`graph/workflow.json` 内のプロンプト
（`object_name`、`dino_prompt`、`text_prompts`）は、黒いケーブル上の白いテープの帯を対象としています。
お使いのマーカーに合わせて編集してください。

## ケーブルプロジェクト全体（関連リポジトリ）

このサンプルは、より大きなケーブル操作プロジェクトの認識段階にあたります。モーション側は
スタンドアロンの ROS 1 スタックにあり、このコネクターには意図的に含めて**いません**
（読み取り専用であることが設計上のポイントです）。パイプラインの残りが必要な場合は、次を参照してください。

- [TobiasRecker/usb_c_insertion](https://github.com/TobiasRecker/usb_c_insertion)
  — 同じ UR5e + ZED の構成による、力ガイド付き USB-C 挿入
  （ツイスト制御、マーカーに対するビジュアルサーボ、平面に基づく
  ヨー整列、スパイラル探索、力制御による挿入）。そのビジョン実行サービスは、このサンプルの
  レポートノードが書き出す JSON をそのまま使用します。ただし、その launch ファイルのデフォルトは
  `/tmp/green_sticker_location.json` で、このサンプルは
  `/tmp/white_tape_location.json` に書き出します。両者をつなぐ際は、launch 引数をそのパスに向ける
  （またはファイルをコピーする）必要があります。
- [TobiasRecker/zed_hand_eye_calibration](https://github.com/TobiasRecker/zed_hand_eye_calibration)
  — 上記のハンドアイキャリブレーションのワークフロー。
- [TobiasRecker/vertical_cable_routing](https://github.com/TobiasRecker/vertical_cable_routing)
  と [TobiasRecker/debug_gui](https://github.com/TobiasRecker/debug_gui)
  — デュアルアームの ABB YuMi によるプロジェクトのケーブル配線側
  （学習ベースのケーブルトレース、クリップごとの経路計画、デュアルアームでの
  受け渡し）。ロボットは異なりますが、同じケーブルを扱っており、「マーカーを見つける」の次に何が来るかを知る参考になります。
