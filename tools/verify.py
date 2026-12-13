# -*- coding: utf-8 -*-
"""静态校验：完全按 DONARE 引擎 detail.ux 的推进规则模拟剧情。"""
import json, os

COMMON = '/sdcard/DSH开发文档/nisekoi移植项目/build/src/common'
CHAPTERS = ['b001','b002','b003','b004','b005','b010','b011','end1','end2','end3','end4']

_cache = {}
def load(c):
    if c not in _cache:
        p = os.path.join(COMMON, c + '.txt')
        _cache[c] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    return _cache[c]

errors = []
visited_chapters = []
maxsteps = 200000

def simulate():
    """按引擎逻辑跑一遍：needle = (chapter, scene, dialogue)"""
    chapter, scene, dia = 'b001', 0, 0
    steps = 0
    while True:
        steps += 1
        if steps > maxsteps:
            errors.append('总步数超限，可能存在死循环'); return
        ch = load(chapter)
        if ch is None:
            errors.append('章节缺失: ' + chapter); return
        if chapter not in visited_chapters:
            visited_chapters.append(chapter)
        if scene >= len(ch):
            # 章末自动 chapter++（DONARE 行为）
            i = CHAPTERS.index(chapter)
            if i >= len(CHAPTERS) - 1:
                errors.append('超出最后一章仍在推进: ' + chapter); return
            chapter = CHAPTERS[i + 1]; scene, dia = 0, 0
            continue
        s = ch[scene]
        # 选项场景
        if 'choices' in s:
            cs = s['choices']
            if not cs:
                errors.append('[%s/%d] 选项为空' % (chapter, scene)); return
            c = cs[0]
            if 'endChapter' in c:
                tgt = c['endChapter']
                if tgt not in CHAPTERS:
                    errors.append('[%s/%d] 选项指向未知章节 %s' % (chapter, scene, tgt)); return
                chapter, scene, dia = tgt, 0, 0
                continue
            scene = scene + c.get('nextScene', 1)
            dia = 0
            continue
        dls = s.get('dialogues') or []
        if dia >= len(dls):
            scene += 1; dia = 0
            continue
        d = dls[dia]
        if 'END' in d:
            return          # 达成结局
        if 'endChapter' in d:
            tgt = d['endChapter']
            if tgt not in CHAPTERS:
                errors.append('[%s/%d] 跳转未知章节 %s' % (chapter, scene, tgt)); return
            chapter, scene, dia = tgt, 0, 0
            continue
        dia += 1

simulate()

print('遍历经过章节:', visited_chapters)
if errors:
    print('\n发现问题:')
    for e in errors: print('  -', e)
else:
    print('线性主线未发现结构问题（每次选项取第一个）')

print('\n各章节自检:')
allok = True
for c in CHAPTERS:
    ch = load(c)
    if ch is None:
        print('  %-5s 文件缺失' % c); allok = False; continue
    miss = set()
    for s in ch:
        bg = s.get('background')
        if bg and not os.path.exists(os.path.join(COMMON, bg)):
            miss.add(bg)
    ln = sum(len(s['dialogues']) for s in ch)
    cs = sum(len(s.get('choices', [])) for s in ch)
    flags = []
    for s in ch:
        for d in (s.get('dialogues') or []):
            if 'endChapter' in d and d['endChapter'] not in CHAPTERS:
                flags.append('跳到未知章节 ' + d['endChapter'])
        for c2 in (s.get('choices') or []):
            if 'endChapter' in c2 and c2['endChapter'] not in CHAPTERS:
                flags.append('选项跳到未知章节 ' + c2['endChapter'])
    if miss: flags.append('缺图 ' + ','.join(sorted(miss)))
    if flags: allok = False
    print('  %-5s 场景=%-3d 文本=%-4d 选项=%-2d %s' % (
        c, len(ch), ln, cs, ('  ⚠ ' + '; '.join(flags)) if flags else 'OK'))
print('\n结论:', '全部通过' if allok and not errors else '存在待修项')
