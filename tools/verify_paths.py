# -*- coding: utf-8 -*-
"""穷举全部选项组合，验证每条路径最终都能抵达结局（迭代写法，避免递归过深）。"""
import json, os

COMMON = '/sdcard/DSH开发文档/nisekoi移植项目/build/src/common'
CHAPTERS = ['b001','b002','b003','b004','b005','b010','b011','end1','end2','end3','end4']

_c = {}
def load(c):
    if c not in _c:
        p = os.path.join(COMMON, c + '.txt')
        _c[c] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    return _c[c]

def advance(chapter, scene, dia, choice_pick):
    """单步推进；返回到达的结局名或 None。choice_pick 决定选项走第几个。"""
    steps = 0
    trail = []
    while True:
        steps += 1
        if steps > 20000:
            return ('__LOOP__', trail)
        ch = load(chapter)
        if ch is None:
            return ('__MISSING_' + chapter, trail)
        if chapter not in trail:
            trail.append(chapter)
        if scene >= len(ch):
            i = CHAPTERS.index(chapter)
            if i >= len(CHAPTERS) - 1:
                return ('__OVERFLOW__', trail)
            chapter = CHAPTERS[i + 1]; scene = 0; dia = 0
            continue
        s = ch[scene]
        if 'choices' in s:
            cs = s['choices']
            k = choice_pick(len(cs), chapter, scene)
            c = cs[k]
            trail.append('选:%s' % c['text'][:14])
            if 'endChapter' in c:
                chapter = c['endChapter']; scene = 0; dia = 0
            else:
                scene = scene + c.get('nextScene', 1); dia = 0
            continue
        dls = s.get('dialogues') or []
        if dia >= len(dls):
            scene += 1; dia = 0; continue
        d = dls[dia]
        if 'END' in d:
            return (d['END'], trail)
        if 'endChapter' in d:
            chapter = d['endChapter']; scene = 0; dia = 0; continue
        dia += 1

# 主路径：每个选项点都选第 0 个 / 第 1 个 …… 组合爆炸太大，
# 本作选项点仅在 b001(3处) 与 b002(1处) 与 b010(2处)，穷举 2^6=64 条足够
import itertools
choice_points = {}
for cid in CHAPTERS:
    ch = load(cid)
    if not ch: continue
    for si, s in enumerate(ch):
        if 'choices' in s:
            choice_points[(cid, si)] = len(s['choices'])

print('选项点:', {('%s/%d' % k): v for k, v in choice_points.items()})

results = {}
for combo in itertools.product(*[range(n) for n in choice_points.values()]):
    keys = list(choice_points.keys())
    mapping = dict(zip(keys, combo))
    def pick(n, ch, sc):
        return mapping.get((ch, sc), 0) % n
    end, trail = advance('b001', 0, 0, pick)
    results.setdefault(end, []).append(trail)

print('\n共尝试 %d 条路径，抵达:' % sum(len(v) for v in results.values()))
ok = True
for end, trails in sorted(results.items()):
    mark = ''
    if end.startswith('__'):
        mark = '  ⚠ 异常'; ok = False
    print('  %-34s × %d 条%s' % (end, len(trails), mark))

print('\n结论:', '全部路径都能正常收尾' if ok else '存在异常路径')
