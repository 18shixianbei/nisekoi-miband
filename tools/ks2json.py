# -*- coding: utf-8 -*-
"""
把 TyranoScript（.ks）剧本转成 DONARE 手环版使用的 JSON 场景表。

输出格式（沿用 DONARE handheld 的 bXXX.txt 结构，并扩展两个字段）：
[
  {"background": "n_xxx.jpg",
   "dialogues": [ {"character":"トワ", "text":"..."} ]},
  {"background": "n_xxx.jpg", "dialogues": [],
   "choices": [ {"text":"...", "nextScene":3, "top":150} ]}
]

对话字段：
  character  说话人
  text       正文
  endChapter 立即跳转到另一章节（DONARE 原有，逐句都生效）
  END        达成结局，弹出 DONARE 原有的结局页（本移植用它的既有机制）
"""
import re, os, json, collections

SRC = '/tmp/nisekoi/game/data/scenario'
OUT = '/sdcard/DSH开发文档/nisekoi移植项目/out'

TAG   = re.compile(r'\[([a-zA-Z_0-9]+)((?:[^\]]|\](?![^\[]*\]))*)\]')
INNER = re.compile(r'([a-zA-Z_0-9_]+)="([^"]*)"|([a-zA-Z_0-9_]+)=([^\s\]]+)')

def attrs(s):
    d = {}
    for m in INNER.finditer(s):
        if m.group(1): d[m.group(1)] = m.group(2)
        elif m.group(3): d[m.group(3)] = m.group(4)
    return d

def img_name(storage):
    """背景文件名 → 手环资源名（统一 n_ 前缀，避免与其它项目撞名）"""
    if not storage: return None
    b = os.path.basename(storage.strip().strip('/'))
    return 'n_' + b if b else None

# 章节号映射：ks 文件名 → 输出章节名
# 直接对齐 DONARE detail.ux 里写死的 chapterList（不改动该文件）：
#   ['b001','b002','b003','b004','b005','b010','b011','end1','end2','end3','end4']
CHAPTER_ID = {
    'scene1':    'b001',
    'scene2':    'b002',
    'scene3':    'b003',
    'scene4':    'b004',
    'scene5':    'b005',
    'kokuhaku':  'b010',
    'normalend': 'b011',
    'badend':    'end1',
    'trueend':   'end2',
}


def parse(path):
    """切成 op 列表。op = (kind, payload)"""
    ops = []
    text_mode = False
    speaker = ''
    for raw in open(path, encoding='utf-8', errors='ignore'):
        line = raw.rstrip('\n')
        st = line.strip()
        if not st or st.startswith(';'):
            continue
        if st.startswith('*'):
            ops.append(('label', st[1:].strip()))
            continue
        tags = list(TAG.finditer(line))
        plain = TAG.sub('', line).strip()
        # 说话人标记：#名字（块首）
        if plain.startswith('#'):
            speaker = plain[1:].strip()
            for m in tags:
                t, a = m.group(1), attrs(m.group(2))
                if t == 'tb_start_text': text_mode = True
                elif t == '_tb_end_text': text_mode = False
            continue
        for m in tags:
            t, a = m.group(1), attrs(m.group(2))
            if t == 'tb_start_text':
                text_mode = True; speaker = ''
            elif t == '_tb_end_text':
                text_mode = False
            elif t == 'bg':
                if a.get('storage'):
                    ops.append(('bg', img_name(a['storage'])))
            elif t in ('glink', 'button'):
                ops.append(('choice', {
                    'text': a.get('text', ''),
                    'target': a.get('target', '').lstrip('*').strip(),
                    'storage': os.path.basename(a.get('storage', '')).replace('.ks', ''),
                }))
            elif t == 'jump':
                ops.append(('jump', {
                    'storage': os.path.basename(a.get('storage', '')).replace('.ks', ''),
                    'target': a.get('target', '').lstrip('*').strip(),
                }))
            elif t == 'tb_ptext_show':
                txt = a.get('text', '').replace('&nbsp;', ' ').strip()
                if not txt:
                    pass
                elif txt.upper().startswith(('TRUE END', 'BAD END', 'NORMAL END')):
                    # 结局名徽章：交给紧随的 jump 变成 END 字段
                    ops.append(('badge', txt))
                else:
                    # 正文浮层（原作不走对话框，改用弹幕式大字显示）
                    # 移植版没有这个组件，转成普通台词，保证剧情完整
                    face = a.get('face', '')
                    sp = '刹那' if 'cursive' in face else ''
                    ops.append(('ptext', (sp, txt)))
        if text_mode:
            body = TAG.sub('', line).strip()
            if body and not body.startswith('#'):
                ops.append(('text', (speaker, body)))
    return ops


def build(name, ops):
    scenes = []
    label_idx = {}
    for i, o in enumerate(ops):
        if o[0] == 'label':
            label_idx.setdefault(o[1], i)

    state = {'bg': None, 'cur': None}
    stats = collections.Counter()

    def new_scene(bg=None):
        s = {'background': bg or state['bg'] or 'n_black.png', 'dialogues': []}
        scenes.append(s); state['cur'] = s
        return s

    def ensure():
        want = state['bg'] or 'n_black.png'
        if state['cur'] is None:
            new_scene(want)
        elif state['cur']['background'] != want or 'choices' in state['cur']:
            state['cur'] = None; new_scene(want)

    def add(sp, txt):
        ensure()
        state['cur']['dialogues'].append({'character': sp, 'text': txt})

    def set_terminal(field, value):
        """把结束标记挂到当前场景最后一句。

        Tyrano 的 tb_ptext_show 徽章后面常紧跟 [bg kuro] + [jump title_screen]，
        徽章本身没有正文。若此时 ensure() 因背景切换新建了空场景，
        要退回上一个有正文的场景挂标记，否则会凭空多出一句空白台词。
        """
        ensure()
        cur = state['cur']
        if not cur['dialogues']:
            # 当前场景是空的（通常是 bg 切换新建的）→ 退回上一场景
            if len(scenes) >= 2 and scenes[-2]['dialogues'] and 'choices' not in scenes[-2]:
                scenes.pop()                 # 丢掉这个空场景
                state['cur'] = scenes[-1]
                cur = state['cur']
            else:
                cur['dialogues'].append({'character': '', 'text': ''})
        dls = cur['dialogues']
        dls[-1].pop('endChapter', None); dls[-1].pop('END', None)
        dls[-1][field] = value

    emitted = {}     # (storage,target) -> 场景起点，避免重复展开
    pending = []     # 待补 toScenes 的分支（本游戏无此行不通，留作断言）

    def run(i):
        visited = set()
        while i < len(ops):
            kind, pay = ops[i]
            if kind == 'label':
                i += 1; continue
            if kind == 'bg':
                state['bg'] = pay; i += 1; continue
            if kind == 'text':
                add(pay[0], pay[1]); stats['line'] += 1; i += 1; continue
            if kind == 'ptext':
                add(pay[0], pay[1]); stats['ptext'] += 1; i += 1; continue
            if kind == 'badge':
                stats['badge'] += 1
                pending.append(('pendingEND', pay))       # 交给紧随的 jump 处理
                i += 1; continue
            if kind == 'choice':
                group = []
                while i < len(ops) and ops[i][0] == 'choice':
                    group.append(ops[i]); i += 1
                # 选项场景
                state['cur'] = None
                base = {'background': state['bg'] or 'n_black.png',
                        'dialogues': [], 'choices': []}
                scenes.append(base)
                ci = len(scenes) - 1
                stats['choice_point'] += 1
                slots = []
                for k, g in enumerate(group):
                    slots.append({'ci': ci, 'k': k, 'g': g[1]})
                # 逐个选项展开分支（同目标只展开一次）
                for slot in slots:
                    g = slot['g']
                    tgt, dst = g['target'], g['storage']
                    if dst and dst != name:      # 跳到别的章节
                        base['choices'].append({
                            'text': g['text'] or '继续', 'top': 0,
                            'endChapter': CHAPTER_ID.get(dst, 'title')})
                        stats['choice_to_chapter'] += 1
                        continue
                    key = (dst, tgt)
                    if key in emitted:           # 两个选项指向同一分支
                        off = emitted[key]
                    elif tgt and tgt in label_idx and tgt not in visited:
                        visited.add(tgt)
                        start = len(scenes)
                        state['cur'] = None
                        run(label_idx[tgt])
                        off = start
                        emitted[key] = off
                    else:
                        off = -1
                    base['choices'].append({
                        'text': g['text'] or '继续', 'top': 0,
                        'nextScene': (off - ci) if off >= 0 else 1})
                # 选项编号去重后重排 top
                for k, c in enumerate(base['choices']):
                    c['top'] = 150 + k * 70
                return
            if kind == 'jump':
                dst, tgt = pay['storage'], pay['target']
                badge = None
                if pending and pending[-1][0] == 'pendingEND':
                    badge = pending.pop()[1]
                if dst and dst != name:
                    if dst == 'title_screen':
                        # A 方案：结局名塞进 END 字段，走 DONARE 原有结局页
                        set_terminal('END', badge or 'END')
                        stats['end'] += 1
                    else:
                        set_terminal('endChapter', CHAPTER_ID.get(dst, 'title'))
                        stats['chapter_jump'] += 1
                    state['cur'] = None
                    return
                if tgt and tgt in label_idx and tgt not in visited:
                    visited.add(tgt)
                    i = label_idx[tgt]; continue
                state['cur'] = None
                return
            i += 1
        return

    run(0)
    return scenes, stats


def main():
    order = ['scene1', 'scene2', 'scene3', 'scene4', 'scene5',
             'kokuhaku', 'normalend', 'badend', 'trueend']
    os.makedirs(OUT, exist_ok=True)
    manifest, allstats = [], collections.Counter()
    for name in order:
        p = os.path.join(SRC, name + '.ks')
        ops = parse(p)
        scenes, stats = build(name, ops)
        allstats.update(stats)
        cid = CHAPTER_ID[name]
        json.dump(scenes, open(os.path.join(OUT, cid + '.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        manifest.append(dict(chapter=cid, source=name,
                             scenes=len(scenes),
                             lines=sum(len(s['dialogues']) for s in scenes),
                             choices=sum(len(s.get('choices', [])) for s in scenes)))
    json.dump(manifest, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('章节 %d  场景 %d  文本 %d  选项按钮 %d  结局 %d  章跳 %d' % (
        len(manifest), sum(m['scenes'] for m in manifest),
        sum(m['lines'] for m in manifest),
        sum(m['choices'] for m in manifest),
        allstats['end'], allstats['chapter_jump']))
    for m in manifest:
        print('  %s %-10s scenes=%-3d lines=%-4d choices=%d' %
              (m['chapter'], m['source'], m['scenes'], m['lines'], m['choices']))

if __name__ == '__main__':
    main()
