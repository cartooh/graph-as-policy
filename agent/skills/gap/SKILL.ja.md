[English](SKILL.md) | **日本語**

```yaml
name: gap
description: GaP（graph-as-policy）でロボットをプログラムします。自然言語のタスクを、型付けされ検証済みのロボットスキルグラフにコンパイルし、シミュレーターまたは実機ロボットで実行します。ユーザーが GaP や graph-as-policy、ロボットのマニピュレーション、ロボットのスキル、ロボットのツールや能力、スキルレジストリ、open-robot-skills、LIBERO や MuJoCo のマニピュレーションシミュレーター、ピックアンドプレース、把持や認識の戦略、ロボットタスクグラフの生成や手書き作成、ロボットのベンチマークに言及したとき、またはロボットに何ができるかを尋ねたときに使用します。レジストリの検索（gap registry / gap skills / gap tools）、能力チェック（gap check）、シミュレーターでのグラフ実行（gap run --sim）、言語からのグラフ生成（gap generate）、gap.builder によるグラフの作成、スキャフォールドされたユニットテスト付きのスキルバンドルとレジストリの作成（gap skills new / gap skills test / gap registry init）、トレースのデバッグ（gap viz、gap trace-diff）、安全ゲート付きの実機ロボット実行を扱います。
license: MIT
metadata:
  category: robotics
  tags: [robotics, manipulation, simulation, skills]
```

# graph-as-policy — GaP

GaP はロボットタスクを**型付けされ検証済みのスキルグラフ**にコンパイルし、実行します。ポリシーはグラフそのものです。ノードがツール（認識モデル、プランナー、ロボットの動作）を呼び出すか、スキルスクリプトを実行し、事後条件チェックポイントがシミュレーターの状態に対して進捗を検証します。リポジトリには 2 種類あります。

- **エンジン**（`graph-as-policy`、import 名は `gap`）— CLI、ランタイム、ビルダー、コード生成、コネクター（LIBERO シミュレーター / 実機 Franka・UR）。
- **スキルレジストリ** — バンドルのディレクトリ（`skills/<name>/SKILL.md` の戦略、`tools/<name>/SKILL.md` のモデルベースのツール）。
  [open-robot-skills](https://github.com/graph-robots/open-robot-skills) が標準の公開レジストリで、通常はエンジンと並べてクローンされ、自動的に検出されます。任意の数のレジストリを優先順位で重ねられます。

**正解データ:** `gap <command> --help` が正です。ここにある
`references/cli.ja.md` は生成されたスナップショットです。チェックアウト内で作業しているときは、このスキル内の要約よりも `docs/`（design.md、runtime.md、skills.md、safety.md）を優先してください。

## 安全性 — 常時有効なルール

- **人間がこの会話の中でその特定の実行を明示的に確認しない限り、`gap run --real ...` や `gap.connector.real(...)` を絶対に実行しないでください。**
  実機ロボットでの作業には、E-stop を手元に持った人間が必要であり、`docs/safety.md` を読んでいることが必要です。このゲートを弱めてはいけません。いかなる場合でも。
- 常にシミュレーターが先です。まず検証（`gap run <graph> --validate-only`）、次にシミュレーター（`--sim`）、実機について議論するのはその後だけです。
- 実機では必ず `--checkpoints raise` を使い、シミュレーターでは `warn`（デフォルト）を使います。
- 証拠なしにタスクが成功したと主張してはいけません。トレース内のチェックポイント通過、`sim.check_success`、または `gap benchmark --gate` のいずれかが必要です。
- API キーやトークンを絶対にコミットしないでください。環境変数として設定します。

## 0. ブートストラップ / インストール確認

必ず最初に、何が存在し何が実行できるかを確認します。

```bash
uv run gap check            # inside a checkout (or just `gap check` if on PATH)
gap check --format json     # machine-readable; parse this when deciding
```

CLI がない場合は、ゼロからセットアップします（Linux。シミュレーターには GPU が必要です）。

```bash
git clone --recurse-submodules https://github.com/graph-robots/graph-as-policy.git
git clone https://github.com/graph-robots/open-robot-skills.git   # side-by-side
cd graph-as-policy
uv sync --extra quickstart        # engine + sim + sam3/grounding-dino/geometry
uv run gap skills check --download   # verify bundles + prefetch model weights
```

注意点: `--recurse-submodules` なしでクローンすると `uv sync` が失敗します
（"does not appear to be a Python project"）。その場合は
`git submodule update --init` を実行してください。`--extra grocery|all` には `CUDA_HOME` の設定が必要です
（cuRobo はインストール時に CUDA をコンパイルします）。シミュレーターの実行には `MUJOCO_GL=egl` が必要です。

重要な環境変数: `OPENROUTER_API_KEY`（デフォルトのコード生成プロバイダー）/
gcloud ADC + `GOOGLE_CLOUD_PROJECT` 経由の Vertex。
`GAP_LLM_PROVIDER` + `GAP_LLM_MODEL` はシェルごとにデフォルト以外のプロバイダーを固定します（vertex では `uv run --extra vertex` も必要です）。`GAP_SKILLS_PATH`
（コロン区切りのレジストリルート）。`HF_TOKEN`（ゲート付きの重み）。
`GAP_LLM_CACHE_DIR`、`GAP_LLM_NO_CACHE`。

## 1. ロボットにできることを調べる

```bash
gap registry list                      # active registries, precedence order
gap skills list                        # every bundle (skills + tools) + registry
gap skills table --format markdown     # paste-ready catalog
gap tools list                         # flat tool catalog with live schemas
gap tools show geometry.compute_obb    # full input/output schema + runnability
gap check                              # what is operational HERE + fix hints
```

`gap check` は判断の入力です。バンドルは READY（依存関係が import 可能で、宣言された GPU・環境の要件を満たしている）か、修正のヒント付きの NOT READY のいずれかです。各スキルは READY か、必要なツールバンドルによって BLOCKED かのいずれかです。それらのバンドルを必要とするタスクを試みる前に、修正のヒント（`uv sync --extra X`、`export KEY=...`）を適用してください。レジストリの解決の優先順位は、`--skills`
フラグ > `$GAP_SKILLS_PATH` > プロジェクトの `pyproject [tool.gap].registries` >
`~/.config/gap/registries.toml` > 並べて置かれた open-robot-skills
チェックアウト、です。詳細: `references/registries.ja.md`。

## 2. 既存のグラフをシミュレーターで実行する

```bash
MUJOCO_GL=egl uv run gap run examples/libero_quickstart/graph \
    --sim libero_object/0 --checkpoints warn
```

- 迷ったらまず `--validate-only` を使います。ロボットなしで構造検証を行います。
- `--inputs key=value` はトップレベルのワークフロー入力をバインドします。
- `--record-video`（シミュレーターのみ）は実行の `<trace-dir>/run_video.mp4` を保存します。
- すべての実行は、`--trace-dir`（デフォルトは `outputs/run_<timestamp>`）の下にトレース（`dag_trace.json` + ノードごとのアセット）を書き出します。ノードの入出力、チェックポイントの結果、失敗の確認にはこれを読んでください。
- `gap viz` は `localhost:9432` でインタラクティブな試行ブラウザーを提供します。
- リポジトリの `examples/` にはそれぞれ README があります: `libero_quickstart`（ここから始める）、`grocery_fulfillment`（ベンチマークゲート付き）、`steered_policy`、
  `collect_and_train`、`cable_ur`、`real_franka_pick_place`。

プログラムからの同等の呼び出し:

```python
import gap
conn = gap.connector.sim("libero", task="libero_object/0")
result = gap.execute("examples/libero_quickstart/graph", conn,
                     checkpoints="warn")
print(result.success, result.exit_status, result.trace_path)
```

## 3. 言語からグラフをコンパイルする

**このスキルが Claude Code の内部で動いているときは、*あなた自身*がコード生成パイプラインです。`gap generate` を呼び出してはいけません。**
タスクをグラフに変えるのは §4 の手書き作成の仕事です。タスクを読み、アクティブなレジストリからスキルを選び、`gap.builder` でノードを構築し、チェックポイントを付け、`gap run --validate-only` がエラーなく通るまで進めます。あなたは `gap generate` が振り分ける先のモデルより強力なモデルであり、検証エラーを修正するためにループに留まれます。したがって、シェルを呼び出すのではなく、直接作成してください。

`gap generate` は**ヘッドレス**のパスです。ベンチマークのグリッド、cron、またはコードから呼び出す `gap.agent.generate_sync()` など、対話的なモデルが存在しない実行向けです。コーディネーター → サブグラフごと → チェックポイントのパイプラインを、設定されたプロバイダーの API に振り分けます（`--provider`/`--model`。設定内容は `gap check` で確認できます）。ループ内に Claude がいない場合にのみ使ってください。

```bash
# headless only — NOT the path to use from inside Claude Code:
uv run gap generate "pick up the alphabet soup and put it in the basket" \
    --provider openrouter --out outputs/soup
```

## 4. グラフを作成する（gap.builder）— デフォルトのパス

タスクをグラフに変える方法はこれです。ループは次のとおりです。

1. タスクを、必要なスキルごとに 1 つのサブグラフに**分解**します
   （`gap skills list`）。標準的なピックアンドプレースの形は、対象の認識 → コンテナの認識 → 把持 → 搬送です。
2. **先にコントラクトを読みます** — フィールド名を推測してはいけません。`gap tools show
   <tool>` は正確な入出力フィールド（`Ref` でバインドするもの）を示します。選んだ各スキルの `SKILL.md` は、推奨される内部の状態フローと標準スクリプトを示します。それらに従ってください。スキルが検証されたときのコントラクトだからです。
3. `Subgraph` とトップレベルの `Workflow` を**構築**し、`type="script"` のノードごとにスクリプトファイルを書きます。
4. サブグラフごとに `validate=True` のチェックポイントを**付け**、成功を想定ではなくシミュレーターの正解データに対して検証します（チェックポイントのない把持/配置は未検証です）。
5. エラーがなくなるまで**検証 → 修正 → 繰り返し**（`gap run --validate-only`）、それからシミュレーターに進みます。

```python
from gap.builder import Workflow, Subgraph, Ref

sg = Subgraph(name="grasp_sg", skill="grasping-direct-ik")
sg.add_input("target_obb", type_name="OrientedBoundingBox")
sg.add_node("open", type="tool", tool="robot.open_gripper")
sg.add_node("grasp", type="tool", tool="geometry.top_down_grasp_candidates",
            inputs={"obb": Ref("in.target_obb")})
sg.add_exit("grasped")
sg.set_on_error("failed")
sg.add_edge("START", "open"); sg.add_edge("open", "grasp")
sg.add_edge("grasp", "grasped"); sg.add_edge("grasped", "END")

wf = Workflow(name="my_task")
wf.add_subgraph(sg)
wf.add_node("grasp_node", type="subgraph", ref="grasp_sg")
wf.add_node("done", type="end", status="success")
wf.add_edge("START", "grasp_node")
wf.add_conditional_edges("grasp_node", {"grasped": "done", "failed": "done"},
                         router_field="exit")
wf.save("my_graph/workflow.json")
```

エラーがなくなるまでバリデーターで繰り返してください。失敗にはルールコードが示されます
（ワークフロー W1–W8、サブグラフ S1–S11）。

```bash
uv run gap run my_graph --validate-only
```

ツール名は `gap tools list` が報告するとおりに正確に配線してください。データフローは
`Ref("node.field")` / `Ref("in.<input>")` でバインドします。成功を想定ではなく検証するために、事後条件チェックポイント
（`sg.add_checkpoint(...)`）を追加してください。API の全体とルールの要約: `references/authoring-graphs.ja.md`。

## 5. 新しいスキルまたはツールバンドルを作成する

```bash
uv run gap skills new my-skill --kind skill          # or --kind tool
# targets the highest-precedence registry; --registry NAME to choose
```

スキャフォールドには SKILL.md、`scripts/example.py`（または `tools.py`）、ユニットテストの雛形 `tests/test_my_skill.py` が含まれます。続いて次を行います。

1. SKILL.md を埋めます。`name` はディレクトリ名と同一にします。description には**「Use when …」の文を必ず含めます**（プランナーから見たバンドルのすべてです）。GaP の拡張は `gap:` キーの下にのみ置きます。`gap check` が保証できるように、`gap.requires:`
   （`{gpu: true, env: [KEY], env_any: [...], weights: true}`、または `{}`）を宣言します。
2. 実装します。スキルスクリプト: `def run(ctx, *, typed_kwargs) -> TypedDict`。ツールは `ctx.tool("bundle.fn", ...)` で呼び出し、プロンプトテンプレートは
   `load_prompt(__package__, name, **vars)` で読み込みます。ツールバンドル:
   `@tool(name="bundle.fn", summary=..., tags=...)` を使い、**重い import は遅延させます**。`tools.py` を import しても torch を import してはなりません（テストで強制されます）。
3. レジストリの `pyproject.toml` に、バンドル名を冠した pip extra を 1 つ宣言し（依存がなければ `[]`）、`uv lock` を実行します。
4. `gap.testing.FakeContext`（あらかじめ用意したツール応答、呼び出しのアサーション）と `make_test_observation`（合成 RGB-D）を使って CPU のみでテストします。GPU/LLM のスモークテストは `gpu`/`llm` マーカーの背後に置きます（デフォルトでは除外されます）。
5. 検証します: `gap skills check && gap skills test my-skill && gap check`。

完全なコントラクト、テストのパターン、PR チェックリスト: `references/authoring-bundles.ja.md`。

## 6. レジストリを作成 / 接続する

```bash
gap registry init ~/my-lab-skills --name my-lab-skills --add   # new registry
gap registry add lab ~/existing-skills                         # layer existing
gap registry list                                              # inspect
```

レジストリはローカルディレクトリです（リモートのものは自分でクローンしてください）。複数のレジストリはマージされ、先のエントリが同名のバンドルを上書きします（大きな警告が出ます）。公開レジストリ全体をフォークするのではなく、1 つのバンドルだけをフォークして上書きしてください。プロジェクトは `pyproject.toml` の
`[tool.gap].registries = ["./skills", "../open-robot-skills"]` で使用するセットを固定します。

## 7. 失敗のデバッグ

- 検証エラーには W*/S* のルールコードが示されます。グラフを修正して
  `--validate-only` を再実行してください（要約表は `references/authoring-graphs.ja.md`）。
- 実行時: トレースディレクトリの `dag_trace.json` を読むか（ノードごとの入出力/サブコール）、`gap viz` で閲覧します。
- 2 つの実行の結果が食い違う場合は `gap trace-diff <trace_a> <trace_b>`。
- インストール/実行時の注意点（サブモジュール、CUDA_HOME、EGL、numpy のピン留め、キー、重み）: `references/troubleshooting.ja.md`。まず `gap check` の修正ヒントを確認してください。

## 8. 実機ロボット（人間によるゲート付き）

次の**すべて**を満たした後にのみ実行できます。人間がこの会話の中でこの正確なコマンドを明示的に確認したこと。同じグラフがシミュレーターで通ったこと。`--validate-only` がエラーなしであること。`--checkpoints raise` であること。人間が `docs/safety.md` を読んでいること
（E-stop、ワークスペースの確保。`robot.go_home` は設計上、実機ロボットでは無効です）。参照セットアップ: `examples/real_franka_pick_place/`
（robots_realtime 経由の Franka + Robotiq）、`examples/cable_ur/`
（UR + ZED、認識のみ）。

## リファレンス

- `references/cli.ja.md` — すべてのコマンドの生成された `--help`
- `references/registries.ja.md` — レジストリのモデルと設定ファイル
- `references/authoring-graphs.ja.md` — ビルダー API、ワークフロー v3、W*/S* ルール
- `references/authoring-bundles.ja.md` — SKILL.md コントラクト、テスト、PR チェックリスト
- `references/troubleshooting.ja.md` — 失敗 → 修正の対応表、トレースの構造
- チェックアウト内: `docs/design.md`、`docs/runtime.md`、`docs/skills.md`、
  `docs/safety.md`、`examples/*/README.md`
