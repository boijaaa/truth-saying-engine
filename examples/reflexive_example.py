from pathlib import Path
import sys

# 未インストール状態でもリポジトリ直下から実行できるようにする。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from truth_saying import TruthSayingEngine


external = '''
欧米社会の問題は、宗教や歴史、思想、文化、
さらには文明や人類社会そのものの問題である。
対象を単純化し、自分たちを普遍として神格化する傾向もある。
'''

internal = '''
日本では一部の大学や雑誌、行政組織に局所的な問題がある。
一方で日本社会は実直で秩序を守る。
'''

engine = TruthSayingEngine()

result = engine.analyze_reflexive(
    external,
    internal,
    external_target="欧米",
    internal_target="日本",
)

print(result.recursive_truth_saying)
print("self_application_score:", result.self_application_score)

for x in result.blind_spots:
    print()
    print(x.criterion, x.score)
    print(x.explanation)
