[English](README.md) | **日本語**

# GaP サンプル

エンドツーエンドのクイックスタートからリリースゲート、実機ロボットまで、学習の順序に沿って並べたサンプルです。
インストールは
[README › クイックスタート](../README.ja.md)に従ってください。**必要なもの** 列には
バンドルのインストール（`uv sync && uv run gap skills install --all`
で全セットが入ります）に加え、必要な認証情報やハードウェアを記載しています。**所要時間** は
定常状態の実時間です。セッションの最初の実行では、コールドスタート時の視覚モデルのロードや、
CuRobo のサンプルでは 1 回限りの CUDA カーネル JIT（約 40 秒）といった一度きりのコストが加わるため、
記載した試行あたりの所要時間に落ち着くまで数分かかります。

## はじめに

ゼロから検証済みの実行までです。

| サンプル | 内容 | 必要なもの | 所要時間 |
|---|---|---|---|
| [libero_quickstart](libero_quickstart/) | エンドツーエンドの代表例: DINO + SAM3 + VLM による認識 → OBB 把持 → 搬送。シミュレーションの正解データで検証 | `uv sync` + `gap skills install --all` + GPU + LLM key | ~25–55 s/trial |
| [grocery_packing](grocery_packing/) | 実際の**逆向きエッジ**を持つ静的グラフ: 認識 → 把持 → 搬送をすべてのアイテムがバスケットに入るまでループし、特権情報を使わない VLM で終了を判定 | `uv sync` + `gap skills install --all` (CUDA) + GPU + LLM key | ~min/item |

## グラフの作成と生成

同じ成果物を作る 2 つの方法です。`gap.builder` による手作業と、1 つの指示から作る LLM パイプラインで、
どちらも同じバリデーターを通り、同じ `gap run` で実行できます。

| サンプル | 内容 | 必要なもの | 所要時間 |
|---|---|---|---|
| [build_a_graph](build_a_graph/) | 完全なオーサリング例: 4 つのサブグラフ、正解データのチェックポイント、リカバリアクション、任意の `--execute` | `uv sync` | ~1 min |
| [generate_a_graph](generate_a_graph/) | 指示 → 検証済みワークフローディレクトリ。CLI と Python、すべてのプロバイダーに対応 | `uv sync` + LLM key | minutes |
| [agent_quickstart](agent_quickstart/) | ステップバイステップ: Claude Code（1 つのスキル）が一文からグラフを生成 → 検証 → シミュレーション実行 → 動画 | `uv sync` + `gap skills install --all` + GPU + LLM key + Claude Code | ~10 min |

## ベンチマークと評価

リリースを判定する設定です。

| サンプル | 内容 | 必要なもの | 所要時間 |
|---|---|---|---|
| [grocery_fulfillment](grocery_fulfillment/) | 主力の受け入れテストファミリー: グラフは**タスクごとに LLM が生成**し、手書きは一切なし | `uv sync` + `gap skills install --all` (CUDA) + LLM key | minutes (smoke) |
| [benchmark](benchmark/) | グリッドハーネスの設定: 1 セルのスモーク → 位置バリエーション（posvar）グリッド → リリースゲート（`--gate` は設定のしきい値を下回ると非ゼロで終了） | `uv sync` + `gap skills install --all` (CUDA) + LLM key | minutes → hours |

## 学習済みポリシー

グラフとポリシーは補完し合う関係にあります。グラフは学習済みポリシーをステアリングし、
そのためにデータを収集し、検証します。

| サンプル | 内容 | 必要なもの | 所要時間 |
|---|---|---|---|
| [steered_policy](steered_policy/) | ハイブリッドグラフ: 認識してターゲットの上空でホバリングし、制御を VLA（vision-language-action）ポリシーに引き渡す | `uv sync` + `gap skills install --all` + LLM key | ~min/trial |
| [collect_and_train](collect_and_train/) | スクリプト化されたエキスパートとしてのグラフ → HDF5/LeRobot データセット → 外部で学習 → ポリシーをグラフに戻す | `uv sync` + `gap skills install --all` + LLM key | collection: s/episode |

## 実機ロボット

**これらはハードウェアを動かします。何よりも先に [../docs/safety.md](../docs/safety.md) をお読みください。**

| サンプル | 内容 | 必要なもの | 所要時間 |
|---|---|---|---|
| [cable_ur](cable_ur/) | 認識のみの UR + ZED コネクター。読み取り専用の RTDE により、構造上モーションは不可能 | `uv sync` + `gap skills install --all` + ZED SDK + UR arm | seconds |
| [real_franka_pick_place](real_franka_pick_place/) | robots_realtime ブリッジ経由の Franka + Robotiq によるピック＆プレースのループ | `uv sync` + `gap skills install --all` + Franka/Robotiq/ZED | s/cycle |

## サンプルの追加

各サンプルがタイトルの直下に置いているヘッダーストリップの形式に合わせてください。

```markdown
> **What:** <one clause> · **Needs:** <install line + credential/hardware> · **Time:** <estimate>
```

**必要なもの**と**所要時間**の値は、このギャラリーのそのサンプルの行と一字一句同じにする必要があります。
**内容**は簡潔にまとめても構いません。実機ロボットのサンプルでは、末尾に
`· **Safety:** read [../../docs/safety.md](../../docs/safety.md) first` を追加します。
評価の数値はサンプルのドキュメントに載せないでください。動作の説明はここに、
結果はベンチマークの実行出力に置きます。
