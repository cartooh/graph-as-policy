[English](README.md) | **日本語**

# build_a_graph — `gap.builder` で Python からワークフローを作成する

> **内容:** チェックポイント、リカバリー、`--execute` を含む本格的な作成サンプル · **必要なもの:** ビルドのための `uv sync` · **所要時間:** ~1 分

LLM による生成は、グラフの作成手段の 1 つにすぎず、唯一のものではありません。このサンプルでは、
クイックスタート形式の完全なピックアンドプレースのワークフローを、ビルダー API で手作業により構築します。
**ビルダーは `gap generate` と同じ成果物パイプラインです**。同一のワークフローディレクトリ
（`workflow.json` + `scripts/` + `checkpoints/`）を出力し、エージェントの出力と同じパーサーと
構造検証を通り、同じ `gap run` / `gap.execute` で実行できます。

```bash
uv run python examples/build_a_graph/build_graph.py --out my_graph   # build + validate
```

実行すると検証レポートが出力され、実行可能な成果物が残ります。

```
my_graph/
├── workflow.json              # the v3 graph (4 subgraphs + done/abort ends)
├── scripts/                   # canonical bundle scripts, copied verbatim
│   ├── perceive_dino_vlm.py   #   from the open-robot-skills checkout — exactly the
│   ├── compute_align_pose.py  #   per-workflow copies `gap generate` emits
│   ├── compute_drop_pose.py
│   ├── waypoint_move.py
│   └── descend_release.py
└── checkpoints/
    └── grasp_sg.py            # ground-truth `target_held` postcondition
```

## 構築されるもの

このグラフはおもちゃではなく実用的なもので、[libero_quickstart](../libero_quickstart/) の構造を踏襲し、
同じタスク（`libero_object_all_variance/0`）で動作します。

```
START → target → container → grasp → transport → done
           ↘ not_found       ↘ failed   ↘ blocked → abort (open gripper, go home)
```

- **target_sg / container_sg**（`perceiving-objects`）: `robot.get_observation`
  → バンドルの正規の DINO + VLM + SAM3 スクリプト →
  `geometry.filter_and_compute_obb`。出力（`target_obb`、`container_obb`、
  …）は、名前によって下流のサブグラフの入力に結び付けられます。
- **grasp_sg**（`grasping-direct-ik`）: 開く →
  `geometry.top_down_grasp_candidates(obb)` → 高所で事前に回転 →
  直線的に降下（`robot.go_to_pose`、プロセス内 IK — プランナーなし） →
  閉じる。シミュレーターの正解データに対して評価される
  `validate=True` のチェックポイント（`target_held`）で保護されています。
- **transport_sg**（`transporting-objects`）: コンテナ OBB からドロップ姿勢を算出 →
  上昇 + 水平方向のウェイポイント区間 → 降下、解放、後退。

## 20 行でわかるビルダー API

```python
from gap.builder import Workflow, Subgraph, Ref

sg = Subgraph(name="grasp_sg", skill="grasping-direct-ik")
sg.add_input("target_obb", type_name="OrientedBoundingBox")
sg.add_node("open", type="tool", tool="robot.open_gripper")
sg.add_node("compute_grasp", type="tool",
            tool="geometry.top_down_grasp_candidates",
            inputs={"obb": Ref("in.target_obb")})
sg.add_node("descend", type="tool", tool="robot.go_to_pose",
            inputs={"pose": Ref("compute_grasp.candidates.poses.0")})
sg.add_node("close", type="tool", tool="robot.close_gripper")
sg.add_exit("grasped")            # noop success marker
sg.set_on_error("failed")         # any raise → the "failed" exit
for src, dst in [("START", "open"), ("open", "compute_grasp"),
                 ("compute_grasp", "descend"), ("descend", "close"),
                 ("close", "grasped"), ("grasped", "END")]:
    sg.add_edge(src, dst)

wf = Workflow(name="pick_into_basket")
wf.add_subgraph(sg)               # + perception / transport subgraphs
wf.add_node("grasp", type="subgraph", ref="grasp_sg")
# ... conditional edges on each subgraph's exit value ...
wf.save("my_graph/workflow.json")   # parse + structural validation
```

`Ref("node.field.path")` はデータフローの基本要素です（JSON の
`{"$ref": ...}` 形式にシリアライズされます）。`Ref("in.<name>")` は、宣言済みのサブグラフ入力を読み取ります。
サブグラフ間のデータフローには明示的な接続が不要です。`target_obb` という名前のサブグラフ入力は、
同名の上流サブグラフ出力に結び付けられます。

正規のバンドルスクリプトのコピー方法やチェックポイントのサイドカーの書き込み方法を含む
プログラム全体は、[build_graph.py](build_graph.py) を参照してください。

## 実行方法

要件はクイックスタートと同じです（重みをダウンロード済みの `uv sync --extra quickstart` + VLM の認証情報）。

```bash
MUJOCO_GL=egl uv run python examples/build_a_graph/build_graph.py --out my_graph --execute
# or, identically:
MUJOCO_GL=egl uv run gap run my_graph --sim libero_object_all_variance/0
uv run gap viz     # browse the recorded trace
```

open-robot-skills のチェックアウトは自動的に検出されます（`$GAP_SKILLS_PATH`、または
graph-as-policy のチェックアウトの隣にあるチェックアウト）。上書きするには
`--skills /path/to/open-robot-skills` を渡します。

## 次に読むもの

- [generate_a_graph](../generate_a_graph/) — 1 行の指示から LLM パイプラインに
  この同じ成果物を作成させます。
- [libero_quickstart](../libero_quickstart/) — このグラフを手作業で調整してチェックインした
  バリアントで、シミュレーターの正解データに対してエンドツーエンドで実行されます。
- [grocery_packing](../grocery_packing/) — ループ版です。同じ
  認識 → 把持 → 搬送を、すべてのアイテムが箱詰めされるまで繰り返します。
- `docs/runtime.md` — ビルダーが対象とする JSON スキーマとエグゼキューターのセマンティクスです。
