# -*- coding: utf-8 -*-
"""
严格按 detail.ux 的 nextDialogue 逻辑模拟，验证每个选项组合能否抵达结局。
关键：END 判定必须在"任意一句"都生效（本次修复点）。
"""
import json, os, itertools

COMMON = '/sdcard/DSH开发文档/nisekoi移植项目/build/src/common'
CHAPTERS = ['b001','b002','b003','b004','b005','b010','b011','end1','end2','end3','end4']
_c = {}
def load(c):
    if c not in _c:
        p = os.path.join(COMMON, c + '.txt')
        _c[c] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    return _c[c]

def ending_id(e):
    return e[:e.index('「')].strip() if '「' in e else e

def run(pick):
    """pick(chapter,scene,n) -> 选项下标"""
    ch_name, si, di = 'b001', 0, 0
    steps = 0
    trail = []
    while True:
        steps += 1
        if steps > 20000: return ('__LOOP__', trail)
        ch = load(ch_name)
        if ch is None: return ('__MISSING_' + ch_name, trail)
        if ch_name not in trail: trail.append(ch_name)
        if si >= len(ch):
            i = CHAPTERS.index(ch_name)
            if i >= len(CHAPTERS) - 1: return ('__OVERFLOW__', trail)
            ch_name = CHAPTERS[i + 1]; si = 0; di = 0; continue
        s = ch[si]
        if 'choices' in s:
            cs = s['choices']
            if not cs: return ('__EMPTY_CHOICE__', trail)
            k = pick(ch_name, si, len(cs)) % len(cs)
            c = cs[k]
            trail.append('选:' + c['text'][:12])
            if 'endChapter' in c:
                ch_name = c['endChapter']; si = 0; di = 0
            else:
                si = si + c.get('nextScene', 1); di = 0
            continue
        dls = s.get('dialogues') or []
        if di >= len(dls):
            si += 1; di = 0; continue
        d = dls[di]
        # 修复后的引擎顺序：END 优先判定（任意位置）
        if 'END' in d:
            trail.append('END:' + d['END'])
            return (d['END'], trail)
        if 'endChapter' in d:
            ch_name = d['endChapter']; si = 0; di = 0; continue
        di += 1

# 收集全部选项点
pts = {}
for cid in CHAPTERS:
    ch = load(cid)
    if not ch: continue
    for i, s in enumerate(ch):
        if 'choices' in s:
            pts[(cid, i)] = len(s['choices'])

print('选项点:', {'%s/%d' % k: v for k, v in pts.items()})
res = {}
keys = list(pts.keys())
for combo in itertools.product(*[range(n) for n in pts.values()]):
    m = dict(zip(keys, combo))
    def pick(c, s, n):
        return m.get((c, s), 0)
    end, trail = run(pick)
    res.setdefault(end, []).append(trail)

print('\n=== 结局覆盖（共 %d 条路径）===' % sum(len(v) for v in res.values()))
ok = True
for end in sorted(res):
    cnt = len(res[end])
    flag = ''
    if end.startswith('__'):
        flag = '  ⚠ 异常'; ok = False
    print('  %-32s × %-3d %s' % (end, cnt, flag))

defs = json.load(open(os.path.join(COMMON, 'endings.txt'), encoding='utf-8'))
want = [x['id'] for x in defs['list']]
got = set(ending_id(e) for e in res if not e.startswith('__'))
missing = [w for w in want if w not in got]
print('\n=== 对照 endings.txt ===')
print('应有:', want)
print('实达:', sorted(got))
print('缺失:', missing if missing else '无')
print('\n结论:', '全部结局可触发' if ok and not missing else '仍有问题')
