[English](README.md) | **日本語**

# AI コーディングエージェント（Claude Code）で GaP を操作する

このサンプルで紹介する手順は実際に実行したものです。以下のコマンドと出力はすべて実際のセッションから取得しています。**スキルを 1 つだけ持たせた Claude Code が、1 文から pick-and-place のグラフを生成して検証し、そのグラフを LIBERO シミュレーター上で実行してクリームチーズをバスケットに入れました（75 秒、動画あり）。**

ここには 2 つのエージェント層が登場します。混同しないでください。

```
Claude Code ──(the `gap` skill)──▶ drives the CLI: gap check / generate / run / skills …
                                         │
                                         ▼
                            GaP's own codegen agent (`gap generate`)
                                         │  reads bundle SKILL.mds from disk
                                         ▼
                       skill registries (e.g. ../open-robot-skills)
```

Claude Code に必要なのは **`gap` スキルだけ**です。
[open-robot-skills](https://github.com/graph-robots/open-robot-skills)
のロボット用バンドルは、GaP の*内部の*コード生成エージェントがディスク上のファイルとして利用します。Claude Code にインストールする必要はありません。

## 0. 前提条件（初回のみ）

```bash
git clone --recurse-submodules https://github.com/graph-robots/graph-as-policy.git
git clone https://github.com/graph-robots/open-robot-skills.git   # side-by-side
cd graph-as-policy
uv sync --extra quickstart            # engine + sim + perception bundles
uv run gap skills check --download    # verify bundles + prefetch weights (~3.5 GB)
```

生成用の LLM プロバイダーと、VLM 認識バンドル用のプロバイダーを選びます（設定状況は `gap check` で確認できます）。

```bash
export OPENROUTER_API_KEY=...         # simplest: one key drives both
```

または Vertex AI を使います（API キーは不要で、gcloud ADC を利用します）。シェルごとに 1 回（または `.bashrc` に）設定すれば、フラグなしの `gap generate "<task>"` だけで動作します。

```bash
gcloud auth application-default login                  # once
export GOOGLE_CLOUD_PROJECT=<your-project>
export GAP_LLM_PROVIDER=vertex GAP_LLM_MODEL=<gemini-model>   # codegen
export GAP_VLM_PROVIDER=vertex GAP_VLM_PROJECT_ID=$GOOGLE_CLOUD_PROJECT \
       GAP_VLM_REGION=global GAP_VLM_MODEL=<gemini-model>     # perception bundle
```

uv に関する注意点が 1 つあります。`uv run` のたびに SDK を含めてください。素の `uv run` はプロジェクトの venv を再同期し、SDK を再び削除してしまいます。

```bash
uv run --extra vertex gap generate "<task>"
```

## 1. エージェントスキルをインストールする（初回のみ）

```bash
claude plugin marketplace add graph-robots/graph-as-policy
claude plugin install gap@gap
```

新しい Claude Code セッションで確認します。*"What robot skills are
available?"* と尋ねると、`gap` が一覧に表示されるはずです。このチェックアウト内で作業している場合、スキルの内容は [agent/skills/gap/](../../agent/skills/gap/) にあります。他のエージェント（Cursor、Codex など）については [agent/INSTALL.md](../../agent/INSTALL.md) を参照してください。

## 2. Claude Code にグラフを依頼する

記録したセッションで使用したプロンプトです。

> Using your gap skill: generate a robot task graph for "pick up the
> cream cheese and put it in the basket" with output directory
> outputs/agent_gen_test. Then validate the generated graph without
> running any simulator or real robot.

エージェントが行うこと（すべてスキルが教えています。同じ 3 つのコマンドを手動で実行することもできます）。

```bash
uv run gap check                                   # capability report first
uv run gap generate "pick up the cream cheese and put it in the basket" \
    --out outputs/agent_gen_test
# vertex variant (verified):
#   GOOGLE_CLOUD_PROJECT=<proj> uv run --extra vertex gap generate "..." \
#       --provider vertex --model <gemini-model> --out outputs/agent_gen_test
uv run gap run outputs/agent_gen_test/task_00 --validate-only
```

期待される終了結果は `OK: 0 errors` と、次のワークフローディレクトリです。

```
outputs/agent_gen_test/task_00/
├── workflow.json      # 4 subgraphs: perceive_target, perceive_container,
│                      #   grasp_target (grasping-with-planner),
│                      #   place_target (transporting-objects)
├── scripts/           # the canonical skill scripts the graph calls
├── checkpoints/       # generated postcondition predicates
└── agent_traces/      # the codegen agents' own transcripts
```

記録したセッションでは、エージェントの最初の `gap generate` が vertex SDK の不足でエラーになりました。エージェントはエラーを読み、`uv sync --inexact --extra vertex` を実行して、再試行で成功しました。この自己修復は、スキルのトラブルシューティング手順が意図どおりに機能した結果です。

## 3. シミュレーターで実行する（動画あり）

クリームチーズのシーンは、`libero_object_all_variance` スイートのタスク **1**（従来の LIBERO の番号付け）です。

```bash
MUJOCO_GL=egl uv run gap run outputs/agent_gen_test/task_00 \
    --sim libero_object_all_variance/1 \
    --record-video --trace-dir outputs/agent_gen_sim
```

記録された結果です。

```
SUCCESS (exit=success, 75.0s)
trace: outputs/agent_gen_sim
checkpoint: ... name='target_held'      passed=True   ← gripper held the cream cheese
checkpoint: ... name='target_in_basket' passed=True   ← it ended up in the basket
video: outputs/agent_gen_sim/run_video.mp4 (506 frames)
```

生成された*認識監査*用のチェックポイントが `passed=False`（例: `target_obb_matches_truth`）と報告されることもあります。これらはロボット座標系の認識 OBB と、ワールド座標系の特権ポーズを比較しています。したがって、生成された述語における座標系の不一致であり、タスクの失敗ではありません。物理的なチェックポイント（`target_held`、`target_in_basket`）が正解データです。チェックポイントはデフォルトで `warn` モードで実行されるため、どちらの場合でも実行は継続します。

## 4. 確認とデバッグ

```bash
uv run gap viz          # browse trials at localhost:9432 —
                        # video, graph swimlane, per-node I/O, masks, plans
```

あるいは mp4 を直接開く、`outputs/agent_gen_sim/dag_trace.json` を読む、`gap trace-diff <a> <b>` で 2 つの実行を比較する、といった方法もあります。

## 5. 反復する

- エージェントにグラフの修正や拡張を依頼します（`workflow.json` やスクリプトを編集して再検証します）。`gap.builder` で手作業で作成することもできます（[build_a_graph](../build_a_graph/)）。
- 不足している機能がある場合は、`gap skills new my-skill --kind skill` で**ユニットテスト付き**のバンドルを雛形として生成し、`gap skills test my-skill` で実行します。独自のレジストリは公開レジストリの上に重ねられます（`gap registry init`）。
- 成功率を主張するには、1 回の成功ではなく `gap benchmark <yaml> --gate`（[benchmark](../benchmark/)）が必要です。

**安全性:** このスキルは実機ロボットのコマンドを厳格にゲートしています。エージェントは、明示的な確認なしに `gap run --real ...` を実行しません（シミュレーターが先です）。ハードウェアを扱う前に、必ず [docs/safety.md](../../docs/safety.md) をお読みください。
