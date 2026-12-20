[English](authoring-bundles.md) | **日本語**

# スキルバンドルとツールバンドルの作成

バンドルはレジストリ内の 1 つのディレクトリです。フォルダーが種類を表します。

| | `tools/<name>/`（ツールバンドル） | `skills/<name>/`（スキルバンドル） |
|---|---|---|
| 内容 | モデルベースの型付き呼び出し可能オブジェクト | マニピュレーションの戦略 |
| コード | `@tool` 関数を持つ `tools.py` | `scripts/*.py` の標準スクリプト（+ `tools.py` 内の任意のクラスベースの呼び出し可能オブジェクト） |
| 宣言するもの | `gap.tools: {name: summary}` | `gap.allowed_tools`、`gap.exit_conditions`、出力/入力、スクリプト |
| 例 | sam3、grounding-dino、geometry、curobo、vlm | perceiving-objects-oneshot、grasping-short-axis、transporting-objects |

どちらの種類も `gap skills new <name> --kind tool|skill
[--registry NAME]` でスキャフォールドできます。`tests/test_<name>.py` も書き出されます。

> **`gap_core` とは？** `gap-core` / `gap-runtime` のワークスペース分割以降、バンドルの作成者が依存するのは **`graph-as-policy-core`**（約 150
> MB）のみです。fastapi、JAX、MuJoCo は含まれません。安定した作成用のインターフェース
> （`@tool`、型、エラー、`Skill`/`SkillMeta`/`Param`/`Serving`）は
> `gap_core.*` にあり、ランタイムのシンボル（`gap.execute`、`gap.connector`、
> `gap.agent`）は完全版の `graph-as-policy` ディストリビューションに残ります。

## SKILL.md コントラクト

フロントマター（Agent Skills 仕様 + 1 つの `gap:` キーの下に置く GaP 拡張）:

```yaml
---
name: my-skill                       # == directory name; ≤64 chars, kebab-case
description: One-line summary. ...   # ≤1024 chars; MUST contain "Use when …"
license: MIT
compatibility: requires gap>=0.1
metadata: {category: perception, tags: [perception, gpu]}
gap:
  requires: {gpu: true, env: [MY_KEY], env_any: [A, B], weights: true}
  # tool bundles:
  tools:
    - my-tool.detect: One-line summary of the @tool function.
  # skill bundles:
  allowed_tools: [robot.get_observation, grounding-dino.detect]
  exit_conditions: {found: "...", not_found: "..."}
  produces_outputs: {"<name>_obb": OrientedBoundingBox}
  required_inputs: {object_name: str}
  canonical_scripts:
    - perceive_simple: scripts/perceive_simple.py
  prompts: {vlm_pick: prompts/vlm_pick.md}
  references:
    - {title: Pipeline invariants, path: references/invariants.md}
  hard_rules: [invariants.md#emit-both-obb-and-mask]
  streaming: false
---
```

パーサー/バリデーター（`gap skills check`）が強制する厳格なルール:
`name` はディレクトリ名と同一。description が存在し、1024 文字以下で、「Use when/for/…」の合図を含むこと。GaP の拡張キーは `gap:` の下にのみ置くこと（トップレベルに置くとエラー）。宣言するツール名は `<bundle>.<fn>` の名前空間付きであること（`robot.*`/`sim.*` はコネクター用に予約）。参照されるすべてのリソースパスが存在すること。`allowed_tools` はコネクターのツールと、宣言されたすべてのバンドルのツールに対して解決されること。
`produces_outputs`/`required_inputs` は gap.schema の型名を使うこと。バンドルごとに pip extra を 1 つ。`gap.requires` のキーは
`gpu`/`env`/`env_any`/`weights` に限られること（タイプミスは拒否されます）。プランナーにとって重要な本文のセクションは、`## When to use`、`## When NOT to use`、
`## Recommended subgraph state flow`（スキル）、`## Gotchas`（ツール）です。

## requires: — `gap check` にバンドルを保証させる

基本的な問いは「このバンドルはここで実行できるか？」です。次のように宣言します。
`gpu: true`（NVIDIA GPU が必要）、`env: [VARS...]`（すべて必須）、
`env_any: [A, B]`（少なくとも 1 つ）、`weights: true`（初回使用時にダウンロード）。
`requires: {}` は「明示的に何も必要としない」ことを意味します。重みを持つバンドルは、`tools.py` の `prefetch()` の隣に**ファイルシステムのみを参照する**フックを追加できます。

```python
def weights_cached() -> bool | None:   # never downloads, never imports torch
    from huggingface_hub import try_to_load_from_cache
    return isinstance(try_to_load_from_cache(MODEL_NAME, "config.json"), str)
```

## コードのコントラクト

スキルスクリプト（`scripts/*.py`）— エグゼキューターが呼び出す純粋関数:

```python
from typing import TypedDict
from gap_core.skills import load_prompt

class Output(TypedDict):
    found: bool
    score: float

def run(ctx, *, cameras, object_name: str, min_score: float = 0.0) -> Output:
    obs = ctx.tool("robot.get_observation")
    det = ctx.tool("grounding-dino.detect", image=..., query=object_name)
    prompt = load_prompt(__package__, "vlm_pick", object_name=object_name)
    ...
    return {"found": True, "score": 0.9}      # clean exits, not exceptions
```

`ctx` が提供するもの: `ctx.tool(name, **kwargs)`、`ctx.publish(value)`
（ストリーミング）、`ctx.cancel_token.raise_if_set()`、
`ctx.observation_stream.latest(timeout)`。長時間実行されるステートフルなスキルは `gap_core.skills.Skill` をサブクラス化します（インスタンスは 1 回の実行内の訪問をまたいで保持されます。`gap.streaming: true` を設定し、ティックごとに `ctx.publish` を呼びます）。

ツール関数（`tools.py`）:

```python
from typing import TypedDict
from gap_core.tools import tool

class DetectResult(TypedDict):
    detections: list[dict]

@tool(name="my-tool.detect", summary="One-liner.", tags=("perception",))
def detect(image, query: str, threshold: float = 0.3) -> DetectResult:
    model = _get_model()        # lazy singleton — heavy imports INSIDE
    ...
```

**遅延 import の規律（テストで強制）:** `tools.py` を import しても、torch/transformers/cuda ライブラリを import してはなりません。モデルは、ロック付きのシングルトンで最初の呼び出し時に読み込みます。型付きのシグネチャは重要です。GaP はそれをイントロスペクトして、`gap tools show` とコード生成プロンプトが表示するツールスキーマにします。

## ポリシーバンドルの作成

3 つ目の種類 `kind=policy` は `<registry>/policies/<name>/` に置かれ、学習済みポリシーサーバー（VLA、拡散、IL）をコネクターの背後でラップします。成果物がスクリプトや `@tool` の呼び出し可能オブジェクトではなく、*重み + サービングのエントリポイント*である場合に使います。SKILL.md には `gap.serving:` ブロックを追加します。

```yaml
gap:
  serving:
    command: "uv run python -m my_policy.serve --port {port}"
    protocol: websocket            # or stdio-msgpack
    env: [HF_TOKEN, GAP_DEVICE]
    requires_gpu: true
    weights_uri: "hf://my-org/my-policy-libero@v0.3"
```

`gap.execute` はコマンドを起動し、プロトコルで接続し、コネクターを通して観測/アクションをルーティングします。動作する例は open-robot-skills の
`policies/pi05-libero` と `policies/molmoact-libero` を参照してください。

## 依存関係

レジストリの `pyproject.toml` に、バンドルごとに pip extra を 1 つ、バンドル名を冠して宣言し（なければ `[]`）、`uv lock` を実行します。別のバンドルの Python を import してはいけません。`ctx.tool(...)` の呼び出しと `allowed_tools` で組み合わせてください。

## テスト

デフォルトは CPU のみです。レジストリの pytest 設定は `gpu`/`llm` マーカーを除外します。`gap.testing` のパターン:

```python
from gap.testing import FakeContext, make_test_observation

def test_happy_path(skills_registry):
    obs, gt = make_test_observation([("cube", (0, 0, 0.03), (0.06,) * 3)])
    ctx = FakeContext({
        "grounding-dino.detect": {"detections": [...]},   # canned responses
        "vlm.query": {"text": "A"},
        "robot.go_to_pose": [ok1, ok2],                    # sequenced
    })
    script = skills_registry.get("my-skill").canonical_scripts["example"].module
    out = script.run(ctx, cameras=obs["cameras"], object_name="cube")
    assert out["found"] and ctx.call_count("vlm.query") == 1
    assert ctx.calls_to("grounding-dino.detect")[0].kwargs["query"] == "object."
```

実モデルのスモークテスト: `@pytest.mark.gpu` / `@pytest.mark.llm`。明示的に
`gap skills test my-skill -- -m gpu` で実行します。グラフレベルのチェック:
`gap.testing.assert_graph_valid(graph, skill_registry=..., tool_registry=...)`。

## PR 前のチェックリスト

```bash
uv run gap skills check          # format + import probe: PASS, no WARN
uv run gap skills test my-skill  # the bundle's unit tests
uv run pytest tests -q           # whole-registry suite stays green
uv run gap check                 # bundle READY (or honest about requires)
uv lock                          # if deps changed
```

加えて、description に「Use when …」の合図があること。`requires:` が宣言されていること（ツールバンドルでは必須）。モジュールレベルで重い import がないこと。カタログがエラーなく再生成できること
（`gap skills table --format markdown`）。
