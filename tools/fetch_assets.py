# -*- coding: utf-8 -*-
"""
把 nisekoi 的横屏 CG（960x640）转成手环版竖屏背景图。

伪横屏原理（与 DONARE 一致）：手环是 336x480 竖屏，用户侧握手腕阅读。
所以背景图要预先顺时针旋转 90°，存成 336x480；用户在竖屏上看到的是
倒转的图，侧握（把头往左歪）时正好是正向的横屏画面。

旋转后尺寸：原图 3:2 = 960x640 → 旋转后 640x960 → 缩放到 336x480。
360/480 的比例与 640/960 相同，所以这一旋转基本不损失画面。
"""
import os, glob, json

SRC = '/tmp/nisekoi/game/data/bgimage'
OUT = '/sdcard/DSH开发文档/nisekoi移植项目/build/src/common'
SCN = '/sdcard/DSH开发文档/nisekoi移植项目/out'

os.makedirs(OUT, exist_ok=True)
from PIL import Image

W, H = 336, 480

def to_watch(im):
    """顺时针 90°（竖屏装横屏内容）→ 等比缩放到 336x480。"""
    im = im.convert('RGB').transpose(Image.ROTATE_270)  # 顺时针 90°
    # 旋转后应是竖图 2:3；按 cover 方式缩放
    src_r = im.width / im.height
    dst_r = W / H
    if src_r > dst_r:
        nh = H; nw = int(round(H * src_r))
    else:
        nw = W; nh = int(round(W / src_r))
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - W) // 2
    top = (nh - H) // 2
    return im.crop((left, top, left + W, top + H))

used = set()
for f in glob.glob(os.path.join(SCN, '*.txt')):
    if os.path.basename(f) == 'manifest.json':
        continue
    for s in json.load(open(f, encoding='utf-8')):
        if 'background' in s:
            used.add(os.path.splitext(s['background'])[0])

n = 0
total = 0
for base in sorted(used):
    if base == 'n_black':
        continue
    src = None
    for ext in ('.jpg', '.png', '.jpeg'):
        cand = os.path.join(SRC, base[2:] + ext)
        if os.path.exists(cand):
            src = cand; break
    if not src:
        print('缺失:', base); continue
    im = to_watch(Image.open(src))
    dst = os.path.join(OUT, base + '.png')
    im.save(dst, 'PNG', optimize=True)
    total += os.path.getsize(dst)
    n += 1
Image.new('RGB', (W, H), (0, 0, 0)).save(os.path.join(OUT, 'n_black.png'), 'PNG')
print('导出背景 %d 张  %.1f MB' % (n, total / 1048576))
