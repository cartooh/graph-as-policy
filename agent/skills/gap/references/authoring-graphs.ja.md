[English](authoring-graphs.md) | **日本語**

# グラフの作成

ワークフロー（`workflow.json`、スキーマ v3）は、最上位のステートマシンです。
そのノードは、ツール、スクリプト、ルーター、または**サブグラフ**（タスクが必要とするスキルごとに 1 つ）のいずれかです。
サブグラフは内部のステートマシンを自身で持ち、型付きの入力／出力、終了条件、
事後条件のチェックポイントを宣言します。チェックアウト内では `docs/runtime.md` が完全な仕様です。
本書は実用向けの要約です。

> Claude Code の内部では、グラフを**ここで**、このビルダーのインターフェースを使って手書きで作成します。
> あなたがジェネレーターであり、`gap generate` ではありません（それはヘッドレスパイプラインです。
> SKILL.ja.md §3 を参照）。以下のインターフェースとルールが、構築と検証の対象となるコントラクトです。

## ビルダーのインターフェース（`from gap.builder import Workflow, Subgraph, Ref`）

```python
sg = Subgraph(name="perceive_sg", skill="perceiving-objects-oneshot")
sg.add_input("object_name", type_name="str")     # cross-subgraph input
sg.add_node("observe", type="tool", tool="robot.get_observation")
sg.add_node("perceive", type="script", script="scripts/perceive_simple.py",
            inputs={"cameras": Ref("observe.cameras"),
                    "object_name": Ref("in.object_name")})
sg.add_exit("found")                  # success marker (noop node)
sg.set_on_error("not_found")          # error exit (NOT a declared node)
sg.add_edge("START", "observe"); sg.add_edge("observe", "perceive")
sg.add_edge("perceive", "found"); sg.add_edge("found", "END")
sg.set_outputs(target_obb=Ref("filter_obb.obb"))
sg.add_checkpoint("object_localized", lambda world: ..., rationale="...")
sg.dump_checkpoints_module(path)      # writes checkpoints/<sg>.py sidecar

wf = Workflow(name="task", description="...")
wf.add_subgraph(sg)
wf.add_node("perceive_node", type="subgraph", ref="perceive_sg")
wf.add_node("done", type="end", status="success")
wf.add_node("abort", type="end", status="failure")
wf.add_edge("START", "perceive_node")
wf.add_conditional_edges("perceive_node",
                         {"found": "done", "not_found": "abort"},
                         router_field="exit")
wf.save("my_graph/workflow.json")     # parse + structural validation
wf2 = Workflow.load("my_graph/workflow.json")
```

- ノードの種類: `tool` | `script` | `router` | `subgraph` | `noop` | `end`。
- データフロー: `Ref("node.field.subfield")`、`Ref("in.<input>")`。JSON では
  `{"$ref": "node.field"}` になります。
- ツール名は `gap tools list` が表示するとおりに指定します。`robot.*`/`sim.*`
  は実行時にコネクターが提供します。
- スキルのサブグラフは、そのスキルの SKILL.md にある「recommended
  subgraph state flow」に従ってください。標準のスクリプトと配線が、
  そのスキルが検証されたときのコントラクトです。

### 考案したスキル（`generated=True`）

ステップに合うレジストリのスキルがなくても、既存のツールとカスタム Python で構築できる場合は、
`Subgraph(name=..., skill="<new-name>", generated=True)` を使って、**考案した**スキルをインラインで宣言します
（コーディネーター／コード生成のパスで `spec.declare_subgraph(..., generated=True)` が
運ぶフラグと同じものです）。`skill` 名はカタログに存在しない、新しい kebab-case のラベルです。
設定した `inputs` / `outputs` / `exit_success_values` /
`on_error` が、そのスキルのコントラクトになります。SKILL.md も標準スクリプトもないため、
サブグラフと `type="script"` のファイルの両方を自分で出力します。
ランタイムはそのための一時的な SkillInfo を合成します。構造の検証
（S1-S11、終了条件の整合性、入力／出力のコントラクト、allowed_tools）は引き続き実行されます。
使うのは、単発のタスク固有のマイクロスキルに限ってください。合うものがあるなら
常にレジストリのスキルを優先します。
ヘッドレスパイプライン側の対応する説明は
`docs/source/authoring/generation.md`（"Generated (invented) skills"）にあります。

## 検証 → 実行ループ

```bash
uv run gap run my_graph --validate-only      # rule-coded errors
MUJOCO_GL=egl uv run gap run my_graph --sim libero_object/0
```

ワークフローのルール: **W1** version == 3 · **W2** START からのエッジが 1 本以上 ·
**W3** すべてのエッジの端点が START/END/宣言済みノード/条件付きターゲットのいずれか ·
**W4** END 以外のすべてのノードが START から到達可能 · **W5** END 以外のすべてのノードが
出力エッジを持つ（またはストリーミング／条件付きエッジの始点である）· **W6** conditional_edges の始点が宣言済みで、
ターゲットが有効 · **W7** すべての `subgraph` ノードの `ref` が解決できる · **W8** 宣言された入力が
充足可能（観測ストリームまたは上流の出力）。

サブグラフのルール: **S1/S2** START からの内部の到達可能性 · **S3**
ストリーミングノードは出力エッジを持たない · **S4** `streaming` フラグがスキルのコントラクトと一致する ·
**S5** すべての `$ref` の先頭が宣言済みのプロデューサーである · **S6** 出力が宣言済みノードにバインドされる（END には決してバインドしない）· **S7**
`exit.success_values` が空でない · **S8** 条件付きエッジが
`router_field` を宣言する（ルーターノードでは `null`）· **S9** `on_error` が
宣言済みノードではない · **S10** `on_error` が条件付きエッジのターゲットではない ·
**S11** 成功値がルーターフィールドと整合している。

## プログラムから実行する

```python
import gap
conn = gap.connector.sim("libero", task="libero_object/0",
                         cameras=["agentview", "robot0_eye_in_hand"], seed=0)
result = gap.execute(
    "my_graph", conn,
    skills=None,              # default: resolved registries; or path(s)
    inputs={"object_name": "alphabet soup"},
    checkpoints="warn",       # off | warn | raise
)
# ExecutionResult: success, exit_status, outputs, trace_path,
#                  checkpoint_results, error, duration_s
```

`gap.execute` はワークフローの失敗で例外を送出しません。`result.success` /
`result.error` を確認してください。チェックポイントは `connector.world_snapshot()`
（シミュレーター）に対して評価されます。`raise` は最初の違反で中断します。
実機コネクター（`gap.connector.real("franka"|"ur_zed")`）は
安全ゲートの対象です。スキルの常時ルールを参照してください。

## チェックポイント

事後条件はサブグラフごとに宣言します（`sg.add_checkpoint(name, predicate,
rationale=...)`）。述語は `World` スナップショット（`world.body(name)`、
接触、ロボットビュー）を受け取ります。これらは「グラフが実行された」と
「タスクが達成された」を分けるものです。把持／配置／搬送のすべてについて作成してください。
