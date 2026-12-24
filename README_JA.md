# TruthSayingEngine

文章を読んで、書き手が「何を守ろうとしていて、何に怒っているのか」を一文で言い当てる解析器です。さらに、書き手が他者を批判するときに使った基準を、書き手自身の側にもそのまま当てはめ直し、適用のしかたに非対称がないかを調べます。

LLMや埋め込みは使っていません。辞書(キーワード)と文の骨組みだけで判定する、透明なルールベースの基準線です。どのスコアも、どの語・どの文から出てきたかを追えます。

## できること

**1. 通常解析 `analyze()`**

- 守られている価値(真実、理性、説明責任、透明性など)
- 侵害とみなされているもの
- 懸念の対象
- 感情(anger / concern)と確信度

これらを集計し、「あなたは、〇〇を壊す△△に怒っている。」という形の一文(Truth Saying)を返します。証拠が足りないときは無理に言い切らず、「生成できない」と返します。

**2. 自己適用解析 `analyze_reflexive()`**

他者側の文章と自己側の文章を比べ、次のような非対称を検出します。

| 基準 | 見ているもの |
|---|---|
| 解像度の非対称 | 他者には「単純化」「ステレオタイプ」と言いながら、自分側は「実直」「かけがえのない」で済ませていないか |
| 説明責任基準の非対称 | 他者には根拠や検証を求め、自分側は「信頼」「秩序」で片づけていないか |
| 同調批判の非対称 | 他者の忖度や同調を責め、自分側の同型には触れていないか |
| 因果スコープの非対称 | 原因をどこまで遡って帰属させているか |
| 普遍化の非対称 | 他者の局所事例を文明・人類レベルまで一般化し、自分側は局所に留めていないか |

## 辞書パック

対象ドメインごとに辞書を切り替えられます。

- `claude_opus_5_5`(既定)
- `gemini_4_hydrogen`
- `gpt_6_3_relational`（対人関係・防衛表現候補）

```python
engine = TruthSayingEngine(lexicon="gemini_4_hydrogen")
```

## 使い方

Python 3.11以上、標準ライブラリだけで動きます。

```sh
# テスト
python -m pytest -q

# 自己適用解析のサンプル
python examples/reflexive_example.py

# ファイル1つを通常解析
PYTHONPATH=. python -m truth_saying.cli your_text.txt
```

```python
from truth_saying import TruthSayingEngine

engine = TruthSayingEngine()
r = engine.analyze(text)
print(r.statement, r.confidence)

rr = engine.analyze_reflexive(external_text, internal_text,
                              external_target="欧米", internal_target="日本")
print(rr.recursive_truth_saying)
for b in rr.blind_spots:
    print(b.criterion, b.score, b.explanation)
```

サンプルの出力例:

```
あなたは、欧米の局所的な問題を文明・人類レベルまで一般化する一方、日本の同型問題はそこまで普遍化していない可能性がある。
self_application_score: 0.725
```

## 構成

```
truth_saying/
  engine.py           入口(analyze / analyze_reflexive)
  scoring.py          価値・侵害・対象・感情のシグナル抽出
  frames.py           文の骨組みからの対象抽出、修辞プロファイル
  self_application.py 自己適用(非対称)解析
  lexicons/           辞書パック
examples/             サンプル
tests/                テスト
```

## 限界

- キーワードの一致に基づくので、皮肉、否定、文脈による意味の反転は拾えません。
- 結果は「書き手がそう考えている可能性」の提示であって、書き手の内心を断定するものではありません。
- 将来はLLM、埋め込み、構文解析器に置き換えられるよう、判定部分を分けてあります。

## 関連リポジトリ

- [residual-processing-variables](https://github.com/boijaaa/residual-processing-variables)
- [hoho-consciousness-engine](https://github.com/boijaaa/hoho-consciousness-engine)
- [Structural-Intervention-Engine](https://github.com/boijaaa/Structural-Intervention-Engine)（SIE）：手で書いた因果グラフで「次に何を変えるか」を探す

## 対人関係辞書 v2.0

```python
from truth_saying import TruthSayingEngine

engine = TruthSayingEngine(lexicon="gpt_6_3_relational")
result = engine.analyze("会いたい。仕方がなかった。考えないようにした。")
for item in result.diagnostics["defense_candidates"]:
    print(item["label"], item["hits"], item["sentence"])
```

CLI では python -m truth_saying.cli --lexicon gpt_6_3_relational your_text.txt を使用します。
通常解析で保護価値14種、侵害14種、対象10種を扱います。防衛表現9種は語句一致の候補で、採点には加算しません。
sentence_index は既存の evidence と同じ0始まりの文ブロック番号です。sentence はその中の該当文です。
否定や引用、発話者の区別は行いません。修復行動などには日常的な用法もあり、心理状態は確定できません。

保護価値と侵害の各項目を concepts（概念）、predicates（述語）、expressions（日常表現）に整理し、採点時は同じ重みで照合します。

### 価値の衝突・自己適用・時系列

```python
from truth_saying import TruthSayingEngine
engine = TruthSayingEngine(lexicon="gpt_6_3_relational")
r = engine.analyze("自分で決めたい。しかし、安心も欲しい。")
print(r.diagnostics["value_conflicts"])
rr = engine.analyze_reflexive("全て報告してほしい。", "報告しなくていい。", "部下", "自分")
print(rr.recursive_truth_saying)
history = engine.analyze_timeline([
    ("異動前", "安心より自由を優先する。"),
    ("異動後", "自由より安心を優先する。"),
])
print(history["changes"])
```

- v1.2 は6組の価値が逆接を挟む場合に候補を返します。同じ文か直前の文を参照し、indices は units で句点等を分割した後の0始まりの番号です。
- v1.3 は他者への要求と自分への許容をこの順で渡します。自由、忠誠、受容、情報開示、依存、役割の優先、尊厳の7軸で照合し、blind_spots に追加します。スコアは語の一致に基づく目安です。
- v2.0 は同じ主体の本文を時系列順に渡します。時期名は一意にしてください。periods に根拠文と各価値の出現文数・割合・衝突候補・明示的な優先表現を保存します。changes の delta は後期の割合から前期の割合を引いた差です。空の時期を挟む比較は None です。priority_change は両期に「を優先する」「が最優先」などの明示表現があり、検出した価値の集合が変わった場合にだけ返します。話者は自動識別しません。引用、否定、皮肉や第三者への言及で誤検出し得ます。

## v2.1 文脈解析と辞書比較

通常の analyze() と analyze_timeline() は従来の採点を維持します。
次の例は Python 3.11 以上でリポジトリ直下から実行できます。

```python
from truth_saying import TruthSayingEngine
from truth_saying.evaluation import evaluate

pack = "gpt_6_3_relational"
engine = TruthSayingEngine(lexicon=pack)
text = "部長は社員の自由を尊重する。本人に相談せず決定した。"
r = engine.analyze_context(text, speaker="部長")
print(r.diagnostics["clauses"])
print(r.diagnostics["action_conflicts"])
print(engine.analyze_reflexive("社員は申請すべきだ。", "役員は申請しなくていい。").diagnostics["standards"])
print(engine.compare_packs("私は自由と事実を重視する。")["shared"])
print(evaluate([("自由を求める。", ["autonomy"]), ("自由を求めていない。", [])],
               pack, ["autonomy"]))
```

CLI 例
```sh
python -m truth_saying.cli --lexicon gpt_6_3_relational --speaker 部長 --compare input.txt
```

- clauses は原文の節、文字位置 [start,end)、行為者候補 actor、相手候補 affected、否定と引用のフラグ、辞書一致語を保存します。selected の節だけで通常解析を行います。speaker 省略時は一人称と主語省略を残し、指定時は指定名と主語省略を残します。通常の evidence は抽出後の節に対するものです。
- 第3辞書の action_conflicts は自律・尊厳・相互性・信頼に関する表明と、その後3節以内の行為を照合します。indices は clauses の添字です。standards は第3辞書の自己適用解析で、同じ動作名に対する義務と免除、禁止と許可を両方向で探します。従来の固定基準は併用します。
- compare_packs は全辞書を順に実行します。results に各結果、shared に複数辞書の一致語、unique に単独辞書の一致語を格納します。共通語でも意味や分類が同じとは限りません。
- evaluate は辞書別の正解ラベル付きデータで検証します。kind は values または violations です。指定ラベルごとの有無を全例で合算し、適合率・再現率・F1・偽陽性率と誤りの例を返します。分母がゼロの場合は None です。
- 日本語の限定的な文型に基づく候補です。省略、指示語、複雑な否定、引用の入れ子、伝聞、仮定、複数の話者は誤判定し得ます。通常解析・既存の固定基準・時系列には文脈フィルターがかかりません。テストは動作確認用で、実際の文章に対する精度は未測定です。
