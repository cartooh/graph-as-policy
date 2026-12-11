[English](README.md) | **日本語**

# grocery_packing — ループですべての物体をバスケットに箱詰めする

> **内容:** 本物の**逆向きエッジ**を持つピックアンドプレースのグラフ。
> すべての食料品がバスケットに入るまでループします · **必要なもの:** `uv sync` + `gap skills
> install --all`（CUDA） + GPU + LLM キー · **所要時間:** 1 アイテムあたり数分 · **成果物:**
> そのまま実行できる静的な `workflow.json`（v3）。

[build_a_graph](../build_a_graph/) が説明された 1 つの物体を取り上げるのに対し、このサンプルは
**ループ**します。テーブル上の次の物体を認識し、プランナーのレシピで把持し、バスケットに搬送した後、
認識へ**戻って**繰り返します。ベンチマークがすべてのアイテムの配送完了を報告するまで続きます。

これは自己完結した静的グラフで、`packing_graph/workflow.json` とそれが参照する
`scripts/` で構成されます。ビルド手順はなく、他の v3 グラフと同様に読み込んで実行します。

```
packing_graph/
├── workflow.json            # the v3 graph: 3 subgraphs + done/abort ends
└── scripts/
    ├── perceive_dino_vlm.py # DINO + VLM tournament + SAM3 → world-frame cloud
    ├── exterior_view.py     # keep only the agentview cam (drop the wrist)
    ├── route_next_object.py # loop control: all-packed → done, else found/none
    ├── grasp_move.py        # VAB-style grasp approach (rise → XY → straight-Z)
    ├── transport_move.py    # VAB-style transport into the basket (straight-Z)
    └── place_release.py     # open gripper + linear retract
```

## ループ

```
START ──→ perceive_next ──found──→ grasp ──grasped──→ transport ──┐
            │  │ none                 │ failed           │ blocked │ placed
  not_found │  ↓                      ↓                  │         │
            ↓  done (clean           abort ←─────────────┘         │
          abort  success exit)                                     │
            └──────────────── perceive_next ←──────────────────────┘
                    THE BACKWARD EDGE (transport → perceive_next)
```

`transport --placed--> perceive_next` は本物のサイクルです。エグゼキューターは、すでに完了したノードに解決される
条件付きエッジをループとして扱い、ループ本体（`perceive_next`、`grasp`、`transport`）をリセットして
再実行します。サブグラフ間のストアは最新の生成元の値を保持するため、各イテレーションでは
新たに認識された `target_obb` を把持し、新たに認識された `container_obb` に置きます。つまり、
ループの先頭は毎回、次のアイテムとバスケットの**両方**を再度位置特定します。
`GAP_ITERATION_CAP` が暴走ループに上限を設けます。逆向きエッジの
セマンティクスは `docs/runtime.md` §7.2 を参照してください。

## サブグラフ

- **perceive_next_sg**（`perceiving-objects`）は**ループの先頭**で、**毎イテレーション**、
  ピックの両端を位置特定します。
  `get_observation → exterior_view → perceive("basket") →
  filter_and_compute_obb → perceive("grocery item") → decide`。
  1 回だけ実行する独立したコンテナサブグラフはありません。バスケット（`container_obb`）は次のアイテムと一緒に
  毎回再認識されるため、配置姿勢は常に現在のシーンを反映します
  （そのぶん、イテレーションごとに認識が 1 回余分に必要です）。アイテムのピックを正しく保つ工夫が 2 つあります。
  - perceive ノードは `object_description`（*「缶、箱、紙パック、瓶、ボトルなどの包装された食料品。
    ウィッカーのバスケットや収納容器は決して対象にしない」*）を渡すため、VLM のペアワイズトーナメントは、
    テーブル上に本物のアイテムがあるかぎり、バスケットよりそちらを優先します。
  - `decide`（`route_next_object.py`）はループの停止シグナルで、シミュレーターの特権的な判定ではなく、
    パスごとの **VLM による完了チェック**です（下記参照）。

- **grasp_sg** — `open → top_down_grasp_candidates → grasp_move → observe →
  close`。`grasp_move.py` は **VAB のアプローチレシピ**です。ホバー高さまで上昇（直線のデカルト移動）し、
  物体の上へ XY 方向に移動（デカルト移動）してから、cuRobo の**軸拘束**付き直線プラン
  （`plan_directed_linear`、`allowed_axes=["Z"]`、`orientation_mode="LOCK"`）で物体に向かって真下に降下します。
  曲線的な IK の経路ではなく、確実に垂直に降下します。

- **transport_sg** — `transport_move → release`。`transport_move.py` は持ち上げ、バスケットの上へ XY 方向に移動した後、
  同じ軸固定の真下への降下でバスケットの*中へ*入れます。`place_release.py` はグリッパーを開き、
  直線的に後退します。

## 終了条件 — 特権なし、VLM で検証

`route_next_object.py` は特権的なシミュレーターのシグナルを必要としないため、同じポリシーが
実機ロボットでもそのまま動作します。シグナルは階層化されています。

1. **VLM による完了チェック（主）。** 毎パス、外部視点のフレームを VLM に送ります。
   *「すべての食料品がバスケットの中に置かれましたか？」* 確信のある YES → **`none` → done（成功）**。
   このチェックは STOP を強制するだけで、NO（または VLM が利用不可）でもループの継続は強制されないため、
   下記のガードによって終了は引き続き保証されます。
2. **環境の判定（副、シミュレーター専用のバックストップ）。** `sim.check_success` をポーリングします。
   `task_completed` は、環境が自身の `step()` でキャッシュした成功判定を読み取ります。評価のたびに
   配送済みの物体をテレポートさせる、状態を持つ `pack_all_into` 述語を再評価することはありません。
   シミュレーター以外のコネクターでも問題なく処理が進むようにラップされています。
3. **進捗なしガード。** *同じ*対象（点群の重心が 3 cm 以内）を 3 パス連続で再認識した場合、
   直前の把持 + 搬送のサイクルで何も変わらなかった（配送すればそのアイテムは消える）ことを意味するため、
   `none` になります。30 パスの上限が、病的な交互パターンのバックストップとなります。ガードの状態は
   トレースディレクトリごとに管理されるため、ベンチマークのワーカーが 1 つの試行の状態を次の試行へ
   持ち越すことはありません。
4. **認識。** それ以外の場合: アイテムが返されれば `found`（把持する）、
   何も返されなければ `none`。

`none` は通常の終了であり（`on_error` ではありません）、完了が失敗に見えることはありません。

## 箱詰めベンチマーク（配送時にテレポート）

デフォルトのタスクは **Variational-Automation-Benchmark** のすべて箱詰めするスイート
（`libero_object_packing`）です。物体がバスケットの中に落ち着いた瞬間、
`pack_all_into` 述語がそれを*配送済み*とマークし、環境がその物体を**墓場の姿勢にテレポート**
（シーンの外へ）して、`completion_rate = delivered /
total` をスコアとして計上します。配送された物体はテーブルから消えるため、次の
`perceive_next` は*次の*物体を見つけます。すべて箱詰めされると `task_completed` が
発火し、ループが終了します。グラフは純粋なポリシー（認識 / 把持 / 搬送）のままで、
テレポートとスコアは*ベンチマーク*が担当します。

## 実行方法

`perceiving-objects` の重み、CuRobo（`uv sync --extra grocery`）、VLM の認証情報、
そしてエグゼキューターの逆向きエッジのサポート（このチェックアウトに含まれています）が必要です。

```bash
# Runs against the VAB pack-all suite; a run video is recorded by default
# to <trace-dir>/run_video.mp4 (pass --no-video to skip it).
MUJOCO_GL=egl uv run gap run examples/grocery_packing/packing_graph \
    --sim libero_object_packing/0
uv run gap viz     # browse the recorded trace — perceive_next is visited once per object
```

`open-robot-skills` のチェックアウトは自動的に検出されます（`$GAP_SKILLS_PATH` または
隣接するチェックアウト）。上書きするには `--skills /path/to/open-robot-skills` を渡します。
VLM のプロバイダーとモデルは `GAP_VLM_PROVIDER` / `GAP_VLM_MODEL`（およびプロバイダーの認証情報）から取得されます。

デフォルトの配置では、ループはパスごとに 1 アイテムずつ配送し、最後の配送の次のイテレーションで
正常に終了します。他の CuRobo サンプルと同様に、セッションの最初の実行では、1 回限りのコスト
（ビジョンモデルのコールドロード + CuRobo の CUDA カーネル JIT、約 40 秒）が発生し、
その後イテレーションごとの所要時間が安定します。

## 自分で生成する

上記の静的グラフは、タスク文から `gap generate` が生成するものでもあります。
`perceiving-next-item` / `grasping-with-planner` / `transporting-objects` スキルが
このサンプルのスクリプトと同じ調整済みレシピを備えているため、生成されたループは
構造も動作もこのサンプルと一致します。

```bash
# LLM codegen (needs an LLM credential; Vertex shown — OpenRouter also works):
export GAP_LLM_PROVIDER=vertex GAP_LLM_MODEL=gemini-3.1-pro-preview \
       GOOGLE_CLOUD_PROJECT=<your-project>       # + `gcloud auth application-default login`
uv run gap generate "Pick all the objects and place them in the basket" \
    --provider vertex --model gemini-3.1-pro-preview

# Run the generated graph on the same suite:
MUJOCO_GL=egl uv run gap run outputs/generated_<timestamp>/task_00 \
    --sim libero_object_packing/0
```
**ベンチマークに関する注意:** `gap benchmark` は、試行ごとの安全ガードを*単一*のピック向けのサイズで適用します
（`max_perception_calls: 50` など）。6 アイテムを箱詰めするループは約 6 倍の作業を行うため、
ベンチマークの YAML で上限を引き上げてください。そうしないと、ワーカーがループの途中でエピソードを強制終了します。

```yaml
safety_limits: {max_perception_calls: 400, max_planning_calls: 200, max_sim_steps: 40000}
```

## 次に読むもの

- [build_a_graph](../build_a_graph/) — このグラフの単一物体版です。
- [grocery_fulfillment](../grocery_fulfillment/) — このサンプルが把持・搬送のレシピを踏襲している、
  LLM 生成の受け入れベンチマークです。
- `docs/runtime.md` §7.2 — エグゼキューターが実装するループ（逆向きエッジ）のセマンティクスです。
