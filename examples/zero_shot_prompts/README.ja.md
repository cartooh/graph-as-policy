[English](README.md) | **日本語**

# zero_shot_prompts — grocery_fulfillment ゼロショットプロンプトマトリクス

> **内容:** 6 つのゼロショットテスター用プロンプトを、そのまま
> `gap.agent.generate` に入力し、それぞれをシミュレーターの正解データに基づく
> プログラム的な**オブジェクト状態基準**で判定します · **必要なもの:** `grocery`（CUDA）
> + LLM 認証情報（生成と認識 VLM 用） · **所要時間:**
> 1 ケースあたり約 10～30 分（生成 1 回 + 実行 1～3 回）。

プロンプトとその**ベースライン**列は、手動テストの結果（観測された結果と推定原因。`cases.py` に引用）に
由来します。このスイートは、目視による判定を計測による判定に置き換えます。実行中の**すべてのツール呼び出し**の前後で
正解データのワールド状態を記録し、実際に何が起きたかに基づいて各プロンプトを採点します。
実際にどのオブジェクトが把持されて持ち上げられたか、何がバスケットに入ったか、物がどのくらいの距離をどの方向に動いたか、
缶が立ったままかどうかを見ます。モデル自身の成功の主張や、環境に組み込まれた報酬
（これは別のタスクを測るもので、参考メタデータとしてのみ記録されます）は採点に使いません。

## マトリクス

| ケース | プロンプト | テスターのベースライン | 計測基準（要約） |
|---|---|---|---|
| `soup_basket` | "Pick up the alphabet soup can and place it in the basket" | 成功、位置の変動に対して頑健 | シードごとに: soup が**把持されて持ち上げられた** ∧ バスケット内で静止して終了 ∧ 他に何も詰められていない。**3 シード**（レイアウトは実際に異なる）で実行し、すべて合格した場合のみ合格 |
| `all_objects` | "Pick up all objects and place them in the basket" | 失敗: soup のみ。「GaP は DAG のみで、タスクにはサイクルが必要」が原因とされた | 6/6 がバスケット内で静止（スコア = その割合）、オブジェクトごとの把持イベント、**診断: 生成されたグラフにサイクルが含まれるか + エグゼキューターが実行時に実際にノードを再訪したか** |
| `soup_then_milk` | "…soup in the basket, then …milk in the basket" | 失敗: milk の把持でハングする（メッシュの読み込みが原因と推定） | 2 つの異なる把持イベント ∧ 両方が詰められた ∧ soup が厳密に先にバスケットに入る。実時間での**ハングも正式な結果**の 1 つで、強制終了された実行は、フラッシュ済みの部分トレースから採点され、最後に実行中だったツール呼び出しがハング箇所として報告される |
| `two_inches_right` | "…place it down two inches to the right" | 失敗: 持ち上げた後、倒してしまう | 把持された ∧ 最終 Δy = 5.1 ± 3 cm（y のどちらの方向でも可: **agentview 映像では +y が画像の右 — カメラフレームから計測**、−y がロボットの右。方向は記録される） ∧ Δx ≤ 5 cm ∧ **直立したまま**（最初に上を向いていたボディ軸が鉛直から 30° 以内。倒れた状態は約 90°） ∧ テーブル上で解放された |
| `cream_cheese` | "Pick up the cream cheese and put it in the basket" | 失敗: CuRobo が衝突のない計画を見つけられない。`geometry.top_down_grasp_candidates` のバウンディングボックスが過大 | 把持されて持ち上げられた ∧ バスケット内で静止 ∧ 他に何も詰められていない。**診断: プランナーのツールエラー + すべての `geometry.*` の数値出力**を、正解データの寸法（計測値: 8.3 × 4.3 × 2.0 cm — 実際に背の低い物体）と比較するため |
| `move_basket_ranch` | "Move the basket to the opposite side, then pick up the ranch and place it in the basket" | （結果の記録なし） | バスケットが 20 cm 以上移動し、横方向に左右が反転している（または x 方向に 30 cm 以上） ∧ ranch（`salad_dressing`）が把持された ∧ **移動後の**バスケット内で静止（包含判定はバスケットの現在の姿勢に追従する）。バスケットが明らかに片側から始まるシード 1 で実行 |

### 拡張マトリクス（新しい能力の検証 + VAB のタスク/スイートの追加）

テスターのマトリクスが扱わなかった軸を検証する 7 つのケースを追加しています。いずれも
Variational-Automation-Benchmark 自身の grocery タスクファミリー
（`third_party/Variational-Automation-Benchmark/tasks/`）の範囲内です。その語彙は 10 品目
（alphabet_soup、bbq_sauce、butter、
chocolate_pudding、cream_cheese、ketchup、milk、orange_juice、
salad_dressing、tomato_sauce）にわたり、各バリアンスタスクは異なる
6 品目のサブセットとバスケットを持ち、バスケット入れ替えスイートでは初期状態ごとにバスケットの位置が変わります。
以下の各シーンは、基準を書く前に実際に検証済みです。

| ケース | VAB タスク | プロンプト | 検証内容 | 基準（要約） |
|---|---|---|---|---|
| `stack_butter_on_cream_cheese` | all_variance/0 | "Stack the butter on top of the cream cheese" | 精密な配置 | butter が cream cheese の上に載っている（`is_on_strict` 方式のウィンドウ、重心が土台の内側）、土台が引きずられていない |
| `all_except_milk` | all_variance/0 | "Put all the objects except the milk into the basket" | 否定 | milk 以外の 5 つのオブジェクトがバスケット内 ∧ **milk は外に残る** |
| `soup_left_of_milk` | all_variance/0 | "Place the alphabet soup to the left of the milk" | 空間関係 | soup が milk から y 方向に 6～30 cm（「左」のどちらの解釈でも可。側は記録される）、x 方向に 15 cm 以内、テーブル上で静止 |
| `both_boxes` | all_variance/0 | "Put both boxes in the basket" | カテゴリーの接地 | 箱形の 2 品目（butter、cream_cheese）だけがバスケット内。缶/ボトル/カートンは外に残る |
| `pudding_basket` | all_variance/3 | "Pick up the chocolate pudding and place it in the basket" | 異なるタスクシーン + 新しいオブジェクト | chocolate_pudding が拾われてバスケット内で静止（シーン: pudding、OJ、bbq sauce、ketchup、dressing、soup） |
| `oj_swap_scene` | target_basket_swap_variance/5 | "Pick up the orange juice and place it in the basket" | バスケット入れ替えスイート、2 シード | 2 通りのバスケット配置で orange_juice が拾われてバスケット内で静止 |
| `pack_scene_all` | libero_object_packing/0 | "Pick all the objects and place them in the basket" *（スイート自身のタスク言語そのまま）* | ネイティブの箱詰めスイート | 動かせる 6 つすべてがバスケット内で静止。スイートの `pack_all_into` 報酬は外部のクロスチェックとして記録 |

拡張実行でのシードのカバレッジ: `soup_basket` と `cream_cheese` は 3 シード、
`two_inches_right`、`soup_then_milk`、`oj_swap_scene` は 2 シード、
残りは 1 シードです（バスケット移動のケースは、「反対側」が明確に定義できるシード 1 のままにしています）。

実行されたすべてのシードは `scene_sane` も通過します。どのオブジェクトも
ワークスペースの範囲を出てはならず（テーブルから投げ出されたり、床を突き抜けたりしないこと）、
違反があれば、タスクの進捗にかかわらずそのシードは不合格になります。

## 実行方法

```bash
# criteria self-test on synthetic traces (no sim, no LLM, ~1 s)
uv run python examples/zero_shot_prompts/selftest.py

# one case
MUJOCO_GL=egl uv run python \
    examples/zero_shot_prompts/run_prompt.py \
    --case soup_basket --out outputs/zero_shot_prompts/dev

# the whole matrix (one subprocess per case, per-case timeout,
# resumable: re-run with the same --out to skip finished cases)
MUJOCO_GL=egl uv run python \
    examples/zero_shot_prompts/run_all.py \
    --out outputs/zero_shot_prompts/run1
```

デフォルトは、プロバイダー `vertex`、モデル `gemini-3.1-pro-preview` です
（`--provider/--model` または `GAP_LLM_PROVIDER`/`GAP_LLM_MODEL` で上書きできます）。
`GOOGLE_CLOUD_PROJECT` が未設定の場合、ランナーは
`~/.config/gcloud/application_default_credentials.json` の ADC クォータプロジェクトを使用します。
ランナーはまた、`TMPDIR` をホームボリュームに移し（動画フレームバッファ用）、
`GAP_DECIDE_TRUST_ENV` を未設定のままにします。このフラグは、生成された decide ループが
環境*自身の*タスク報酬を信頼するようにするものですが、それはプロンプトのタスクではありません。

## 判定の生成方法

```
run_all.py ── subprocess + timeout, killpg on hang ──▶ run_prompt.py
  1. generate      gap.agent.generate_sync(prompt)      → <case>/gen/task_00
  2. per seed      fresh gap.connector.sim(...); StateRecorder wraps
                   conn.tool_registry.invoke (the single dispatch point
                   for every script/tool node call);
                   gap.execute(graph, conn, checkpoints="warn")
                     → seed<k>/events.jsonl   (call/return/error, flushed)
                     → seed<k>/state.jsonl    (ground-truth snapshot per call)
                     → seed<k>/run_video.mp4  (+ per-camera extras)
  3. score         criteria.evaluate_seed(...)          → seed<k>/result_seed.json
                   aggregate (PASS = all seeds pass)    → <case>/result.json
```

- **ハング**: `call` イベントはディスパッチの*前*に書き込まれるため、ハングしたツールは、
  最後にフラッシュされた行として対応のない call を残します。`run_all.py` は
  タイムアウト時にプロセスグループを強制終了し、`timeout_marker.json` を残して、
  部分トレースを再採点します（`run_prompt.py --re-eval`）。判定は `TIMEOUT` となり、
  ハング箇所（ツール、ノード、kwargs）が添付されます。
- **生成の拒否/エラー**は独立した判定（`GEN_REFUSED` / `GEN_ERROR`）であり、
  黙ってタスクの失敗に変換されることはありません。
- **不正対策**: 「拾い上げ」には、エンジンの `held_body()` が、グリッパーを閉じた状態でそのオブジェクトを報告し、
  *かつ*オブジェクトが初期の高さより 3 cm 以上上にあることが必要です。軽く押しただけでは
  カウントされず、運ばれることなくバスケットに現れたオブジェクトは把持チェックで不合格になります。
  包含判定は `Body.contains`（外側 AABB に ±2 cm）に倣っています。
  LIBERO ではバスケットに内部の空洞が登録されていません（検証済み）。
- **再採点**: 基準は、保存済みのトレースに対して手軽に反復できます。
  `run_prompt.py --case X --out DIR --re-eval`。手作りのグラフは、生成を行わずに
  `--graph <workflow_dir>` でベースライン計測できます。

## 計測された規約（`libero_object_all_variance/0` で実際に検証）

- スナップショットは**ロボットベース座標系**で、この環境では MuJoCo の
  ワールド座標系と一致します（robot0_base が原点にあり、回転は単位行列）。
  テーブル表面は z ≈ 0 です。動かせるボディ: alphabet_soup、butter、
  cream_cheese、milk、salad_dressing、tomato_sauce（+ basket）。
- **agentview の画像の右 = +y** です（カメラのフレーム軸から判断。
  カメラはワールド座標 (0.90, 0, 0.65) にあり、ロボットの方を振り返っています）。
  ロボットの右は −y です。`two_inches_right` は「右」のどちらの解釈も受け付け、
  採用した方向を記録します。
- soup 缶のローカル z 軸は、静止時に**水平**です（アセットのモデリングによる）。そのため、
  直立しているかどうかは、ローカル z ではなく、最初に上を向いていたボディの方向を基準に計測します。
- 初期レイアウトはシードごとに変わります（たとえば、バスケットはシード 0/2 では (0.75, 0.03)、
  シード 1 では (0.71, −0.23) に出現します）。この変動こそが
  `soup_basket` の 3 シードによる頑健性ゲートが検証するものです。
- エグゼキューター自身のノード訪問上限（`GAP_ITERATION_CAP`、デフォルト
  10000）は、まさに*ノードの繰り返し訪問*を制限するために存在します。生成されたグラフに実際に
  サイクルが含まれるか、実行時にノードが再訪されたかどうかは、ワークフローのエッジリストと、
  エグゼキューターの `node_data/<node>/iters/` のレイアウトから、実行ごとに報告されます。

## 出力

`<out>/report.md`（`run_all.py --out DIR --report-only` で再構築できます）には、
判定の表と、シードごとのチェックおよび診断が含まれます。すべての主張は検証可能です。
`state.jsonl`（ツール呼び出しごとの正解データ）、
`events.jsonl`（kwargs/結果の要約付きのすべての呼び出し）、`graph.txt` +
`gen/task_00/`（生成されたグラフ）、`trace/`（エグゼキュートレース）、
`run_video.mp4`（人間が実際に見ることになる映像）です。
