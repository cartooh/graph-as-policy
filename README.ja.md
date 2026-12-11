[English](README.md) | **日本語**

> 📝 このページは、2026年12月11日時点の [英語版 README](README.md)（[原文](https://github.com/graph-robots/graph-as-policy)）を有志が日本語に翻訳した**非公式の翻訳版**です。内容に相違がある場合は原文が優先されます。

<div align="center">

# Graph-as-Policy
<h3 align="center">
  <strong>🧪 BETA CODE RELEASE</strong> | <em>Beta</em> | July 1, 2026
</h3>



**CoRL 2026** · [論文 (arXiv)](https://arxiv.org/abs/2607.05369) · [プロジェクトページ](https://graph-robots.github.io/gap/)

🆕 **2026年11月 — セルフラーニングパイプラインをオープンソース化しました。**
[**agentic-self-learning**](https://github.com/graph-robots/agentic-self-learning)
· [論文 (arXiv)](https://arxiv.org/abs/2611.09030)
· [プロジェクトページ](https://graph-robots.github.io/agentic-self-learning/)

**グラフがポリシーです。**
GaP は *Variational Automation* を対象としています。これは、ロボットが一度だけ解くのではなく、
多様に変化する多数のインスタンス（物体の形状や姿勢が変わります）にわたって、
持続的かつ確実に実行しなければならないタスクです。GaP は自然言語のタスクを、
モジュール化されたスキルからなる型付きの検証済み計算グラフにコンパイルし、
シミュレーションで自己改善したうえで、ブラックボックスのポリシーではなく
そのグラフをシミュレーターと実機ロボット上で実行します。

[![License: Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Skills: open-robot-skills](https://img.shields.io/badge/skills-open--robot--skills-orange.svg)](https://github.com/graph-robots/open-robot-skills)
[![Docs](https://img.shields.io/badge/docs-quickstart-0f766e.svg)](https://cartooh.github.io/graph-as-policy/ja/getting-started/quickstart.html)

![GaP on real robots — grocery packing, popcorn, tool packing, USB-C insertion](docs/assets/real_robots_strip.gif)

<sub>実機ロボット上で動作する GaP です。自然言語のタスクから生成したグラフを
シミュレーションで改良し、ハードウェアで実行しています。左から右へ、食料品の箱詰め
（Franka、10 倍速）、ポップコーン（ストーブを使う長期ホライズンの操作、16 倍速）、
タグ付きビンへの工具と充電器の箱詰め、USB-C の挿入（力覚フィードバック付き UR5）です。</sub>

</div>

```python
import gap

conn   = gap.connector.sim("libero", task="libero_object/0")
result = gap.execute("examples/libero_quickstart/graph", conn)
graph  = gap.agent.generate_sync("pick the soup can and put it in the basket")
print(graph)                  # the policy, as a graph
gap.viz.serve("outputs")      # browse the recorded trial
```

スキルは、隣り合う
[**open-robot-skills**](https://github.com/graph-robots/open-robot-skills)
リポジトリ（Anthropic Agent Skills 形式、コントリビュート可能）にあり、
パスで検出されます。2 つのリポジトリを並べてクローンすれば、すべてのコマンドがスキルを見つけられます。

## クイックスタート

**要件:** **NVIDIA RTX 4090 1 枚（VRAM 24 GB 以上、Linux + EGL）**、
LLM の API キー（OpenRouter / Vertex）、および
[uv](https://docs.astral.sh/uv/) が必要です。初回実行時に約 3.5 GB のモデル
重みをダウンロードします。ゲート付きの SAM3 の重みはデフォルトの認識パスに含まれるため、
実際には初回実行の前に `HF_TOKEN`（SAM3 へのアクセス権を持つ無料の
[HuggingFace トークン](https://huggingface.co/settings/tokens)）も必要です。

```bash
git clone --recurse-submodules https://github.com/graph-robots/graph-as-policy.git
#   ^ submodules are required (vendored sim stack) — if you already cloned
#     plain, run: git submodule update --init --recursive
git clone https://github.com/graph-robots/open-robot-skills.git    # sibling, auto-discovered
cd graph-as-policy
uv sync                                  # engine + LIBERO sim (now baseline)
# `uv sync --extra vertex` instead if you'll use --provider vertex for codegen
uv run gap skills install --all          # per-bundle venvs (sam3, cuRobo, vlm, …)
#   --all includes the heavyweight learned-policy bundles; for one example,
#   `gap skills install --workflow <graph-dir>` installs just what it uses

export HF_TOKEN=...                      # for the gated SAM3 weights
uv run gap skills check --download       # weight prefetch (SAM3 + GDINO) + capability gate

# Pick one LLM provider for codegen + the in-graph VLM. openrouter is the
# default; for vertex, see `docs/source/authoring/llm-providers.md`.
export OPENROUTER_API_KEY=...
MUJOCO_GL=egl uv run gap run examples/libero_quickstart/graph \
  --sim libero_object_all_variance/0
uv run gap viz                           # browse the trial at localhost:9432
```

クローン → 実行 → 生成 → トレースの一連の手順は、
**[15 分間のツアー](https://cartooh.github.io/graph-as-policy/ja/getting-started/quickstart.html)**
をご覧ください。

## サンプル

| サンプル | 内容 |
|---|---|
| [libero_quickstart](examples/libero_quickstart/) | 代表例: 視覚 → OBB 把持 → 搬送、正解データで検証 |
| [grocery_packing](examples/grocery_packing/) | ループですべてのアイテムを箱詰め: 実際の逆向きエッジを持つグラフ |
| [generate_a_graph](examples/generate_a_graph/) | 指示 → 検証済みワークフローディレクトリ。すべての LLM プロバイダーに対応 |
| [build_a_graph](examples/build_a_graph/) | `gap.builder` による Python でのフルオーサリング: チェックポイント、リカバリ |
| [agent_quickstart](examples/agent_quickstart/) | Claude Code + 1 つのスキル: 一文 → グラフ → シミュレーションでの成功 |
| [grocery_fulfillment](examples/grocery_fulfillment/) | 主力の受け入れテストファミリー。グラフはタスクごとに LLM が生成 |
| [benchmark](examples/benchmark/) | グリッドハーネス: スモーク → posvar → リリースゲート |
| [steered_policy](examples/steered_policy/) | 認識とホバリングを行い、学習済み VLA ポリシーに引き継ぐ |
| [collect_and_train](examples/collect_and_train/) | スクリプト化されたエキスパートとしてのグラフ → データセット → 学習 → ポリシーノード |
| [cable_ur](examples/cable_ur/) | 実機 UR + ZED による認識（動作は無効化） |
| [real_franka_pick_place](examples/real_franka_pick_place/) | robots_realtime 経由の実機 Franka によるピック＆プレース |

インストールに必要なものと所要時間の見積もりを含む全サンプルの一覧は、
**[examples/README.ja.md](examples/README.ja.md)** にあります。実機ロボットのサンプルについては、
先に [docs/safety.md](docs/safety.md) をお読みください。

## セルフラーニングパイプライン

シミュレーションでグラフを自己改善するループは、
**[agentic-self-learning](https://github.com/graph-robots/agentic-self-learning)**
として公開されています。
コーディングエージェント（Claude Code または Codex）が GaP の `workflow.json` ポリシーを書き、
[RoboSimStudio](https://github.com/robosimstudio/robosimstudio)
のタスク上で実行し、構造化されたシミュレーションのフィードバックを読み取って、グラフを書き直します。
研究で扱ったすべてのフィードバック条件（状態、関係、または視覚フィードバック、空間の記述方法、
エピソード単位・モーション単位・ノード単位のタイミング）は設定項目になっており、
[open-robot-skills](https://github.com/graph-robots/open-robot-skills) のスキルは
エージェントのスキルライブラリとして組み込まれます。

これは *A Controlled Study of Models, Skills, Feedback, and Curriculum
in Agentic Robotics*（[arXiv](https://arxiv.org/abs/2611.09030) ·
[プロジェクトページ](https://graph-robots.github.io/agentic-self-learning/)）に付随するものです。

## ドキュメント

ドキュメントサイト全体: **<https://cartooh.github.io/graph-as-policy/ja/docs/index.html>**

- [クイックスタート（15 分間のツアー）](https://cartooh.github.io/graph-as-policy/ja/getting-started/quickstart.html) — クローン → 実行 → 生成 → トレース
- [ランタイムとスキーマ](https://cartooh.github.io/graph-as-policy/ja/reference/workflow-schema.html) — ワークフロー JSON、エグゼキューターのセマンティクス、チェックポイント
- [スキルのオーサリング](https://cartooh.github.io/graph-as-policy/ja/skills/authoring-bundles.html) — Agent Skills 形式、`gap.requires:` フロントマター
- [LLM プロバイダー](https://cartooh.github.io/graph-as-policy/ja/authoring/llm-providers.html) — openrouter / vertex
- [スキルレジストリ](https://cartooh.github.io/graph-as-policy/ja/skills/registries.html) — `--skills`、`$GAP_SKILLS_PATH`、`gap registry …`
- [CLI リファレンス](https://cartooh.github.io/graph-as-policy/ja/reference/cli.html) — すべての `gap` サブコマンド
- [安全性](https://cartooh.github.io/graph-as-policy/ja/real-robots/safety.html) — 実機ロボットのサンプルを動かす前に必ずお読みください

## Claude Code と AI エージェントでの利用

GaP には、上記のワークフローを AI コーディングエージェントに教えるエージェントスキル
（[`agent/`](agent/)）が付属しています。

```bash
claude plugin marketplace add graph-robots/graph-as-policy
claude plugin install gap@gap
```

そのうえで、*「このロボットは今何ができますか？」*、*「クイックスタートのグラフを
シミュレーションで実行して」*、*「食料品を箱詰めするグラフを生成して」*、*「この
試行はなぜ失敗したの？」* のように尋ねてください。実機ロボットのコマンドは、人間による明示的な
確認がなければ実行されません。その他のエージェント（Cursor、Codex など）やインストール不要の方法については、
[agent/INSTALL.md](agent/INSTALL.md) をご覧ください。

## 引用

研究で GaP をお使いの場合は、CoRL 2026 の論文を引用してください。

```bibtex
@inproceedings{chen2026gap,
  title     = {GaP: A Graph-as-Policy Multi-Agent Self-Learning Harness
               for Variational Automation (VA) Tasks},
  author    = {Chen, Kaiyuan and Xie, Shuangyu and Fu, Letian and Yu, Justin and
               Pacini, William and Bajamahal, Sandeep and Kim, Hudson and
               Drake, Jaimyn and Kim, Daehwa and Xue, Haoru and Francis, Jonathan and
               Juette, Christian and Schaldenbrand, Peter and Seker, Muhammet Yunus and
               Wickramarachchi, Ruwan and Yoo, Uksang and Wang, Guanzhi and
               Murali, Adithyavairavan and Sundaralingam, Balakumar and
               Sastry, S. Shankar and Huang, Spencer and Zhu, Yuke and
               Fan, Linxi and Goldberg, Ken},
  booktitle = {Conference on Robot Learning (CoRL)},
  year      = {2026},
  url       = {https://arxiv.org/abs/2607.05369}
}
```

セルフラーニングパイプライン
（[agentic-self-learning](https://github.com/graph-robots/agentic-self-learning)）
をお使いの場合は、次も併せて引用してください。

```bibtex
@misc{chen2026controlled,
  title         = {A Controlled Study of Models, Skills, Feedback, and Curriculum
                   in Agentic Robotics},
  author        = {Chen, Kaiyuan and Zhu, Xinyue and Xie, Shuangyu and Yoo, Uksang and
                   Luong, Thi Thu Phuong and Gualtieri, Marcus and Juette, Christian and
                   Ren, Liu and Huang, Spencer and Goldberg, Ken},
  year          = {2026},
  eprint        = {2611.09030},
  archivePrefix = {arXiv},
  primaryClass  = {cs.RO},
  url           = {https://arxiv.org/abs/2611.09030}
}
```

## ライセンスと謝辞

graph-as-policy と open-robot-skills は Apache-2.0 でライセンスされており、
サードパーティの成果の上に成り立っています。LIBERO/LIBERO-PRO、Variational-Automation-Benchmark、robosuite、
robots_realtime、pyroki、SAM3、Grounding DINO、および（任意で）NVIDIA
cuRobo です。謝辞の一覧表は **[NOTICE.md](NOTICE.md)** をご覧ください。
