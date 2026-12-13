# -*- coding: utf-8 -*-
"""
生成预览图（按真实界面参数渲染，非真机截图）。

【关键坐标关系】
- 手环是 336(宽) x 480(高) 竖屏，manifest designWidth=336，代码里 1px = 物理 1px。
- 背景图 n_*.png 已是「把横屏 CG 顺时针转 90°」的成品，竖屏直接铺满。
- 文字层是 480x160 的横条，绕左上角 rotate(90deg)，覆盖左侧 160 宽的面板。
- 用户侧握手腕时：竖屏逆时针看 90° → 得到 480x336 横屏画面，
  此时背景内容回正、文字层内文字为正。

因此本脚本直接生成「侧握横屏态」480x336：
  背景 = n_*.png 逆时针转 90°
  文字 = 按横屏逻辑坐标直接排版（最接近用户真实观感）
"""
import os, json
from PIL import Image, ImageDraw, ImageFont

BASE = '/sdcard/DSH开发文档/nisekoi移植项目'
COM = os.path.join(BASE, 'build/src/common')
OUT = os.path.join(BASE, 'preview')
os.makedirs(OUT, exist_ok=True)

FONT = '/system/fonts/NotoSansCJK-Regular.ttc'
SW, SH = 480, 336      # 侧握横屏画布
P = (90, 100, 112)     # #5A6470

def font(sz):
    return ImageFont.truetype(FONT, sz)

def bg_side(name):
    """背景：n_*.png 逆时针转 90° → 480x336 正向画面"""
    p = os.path.join(COM, name)
    if not os.path.exists(p):
        return Image.new('RGB', (SW, SH), (0, 0, 0))
    im = Image.open(p).convert('RGB')
    if im.size != (336, 480):
        im = im.resize((336, 480), Image.LANCZOS)
    return im.transpose(Image.ROTATE_90)

def ctext(d, box, s, sz, fill=(255, 255, 255)):
    """在矩形 box 内居中写字（整数坐标，避免浮点导致偏移）"""
    x = int((box[0] + box[2]) // 2)
    y = int((box[1] + box[3]) // 2)
    d.text((x, y), s, font=font(sz), fill=fill, anchor='mm')

# ============================================================
# 1. 游玩界面（对话中，含自动播放按钮）
#    竖屏左侧 160 宽文字面板 → 横屏状态即底部 160 高面板
# ============================================================
def page_game():
    im = bg_side('n_towa_cafe_egao.png')
    ov = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    TOP = SH - 160   # 176
    # 底部面板
    d.rectangle([0, TOP, SW, SH], fill=(90, 100, 112, 168))
    d.rectangle([0, TOP, SW, TOP + 3], fill=(40, 46, 54, 160))
    # 角色名胶囊（横屏左端）
    d.rounded_rectangle([20, TOP + 66, 120, TOP + 100], 17, fill=P)
    ctext(d, (20, TOP + 66, 120, TOP + 100), '永远', 18)
    # 对话文字（横屏中部）
    lines = ['「你看！樱花好漂亮啊」', '「啊，好像还有小摊呢」',
             '「秋君，有什么想吃的吗？」', '身旁传来她雀跃般的声音']
    y = TOP + 22
    for ln in lines:
        # anchor='lm'：以左侧中线为基准，正好落在行高中心，不会顶出面板
        d.text((134, y), ln, font=font(19), fill=(255, 255, 255), anchor='lm')
        y += 32
    # 自动播放按钮（菜单上方）
    d.rounded_rectangle([400, TOP - 76, 464, TOP - 46], 15, fill=(63, 143, 107))
    ctext(d, (400, TOP - 76, 464, TOP - 46), '自动·开', 13)
    # 菜单按钮
    d.rounded_rectangle([400, TOP - 34, 464, TOP - 4], 15, fill=P)
    ctext(d, (400, TOP - 34, 464, TOP - 4), '菜单', 16)
    im = im.convert('RGBA')
    im.alpha_composite(ov)
    return im.convert('RGB')

# ============================================================
# 2. 主界面
#    竖屏左侧 72 宽按钮竖排 → 横屏状态即底部横排
# ============================================================
def page_home():
    im = bg_side('cover.png')
    ov = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # 竖屏 left:4 宽72 高72，top 依次 4/84/164/244/324/404
    # 横屏后：贴底部（y: SH-76 ~ SH-4），x 从 4 开始每 80 一个
    names = ['开始', '继续', '设置', '收集', '关于', '退出']
    x = 4
    for n in names:
        d.rounded_rectangle([x, SH - 76, x + 72, SH - 4], 10, fill=P)
        ctext(d, (x, SH - 76, x + 72, SH - 4), n, 22)
        x += 80
    im = im.convert('RGBA')
    im.alpha_composite(ov)
    return im.convert('RGB')

# ============================================================
# 3. 收集页
# ============================================================
def page_collect():
    im = Image.new('RGB', (SW, SH), (20, 24, 30))
    d = ImageDraw.Draw(im)
    d.text((SW // 2, 26), '结局收集', font=font(24), fill=(255, 255, 255), anchor='mm')
    defs = json.load(open(os.path.join(COM, 'endings.txt'), encoding='utf-8'))['list']
    got = {0, 2}
    y = 56
    for i, it in enumerate(defs):
        if i in got:
            d.rounded_rectangle([20, y, 460, y + 36], 8, fill=(58, 65, 73))
            d.text((240, y + 18), it['name'], font=font(16), fill=(255, 255, 255), anchor='mm')
        else:
            d.rounded_rectangle([20, y, 460, y + 36], 8, fill=(86, 93, 102))
            d.text((240, y + 18), 'No.%d' % (i + 1), font=font(14), fill=(122, 130, 140), anchor='mm')
        y += 40
    d.text((240, y + 14), '已收集 2 / 5', font=font(14), fill=(143, 184, 216), anchor='mm')
    d.rounded_rectangle([145, y + 32, 335, y + 70], 8, fill=P)
    d.text((240, y + 51), '返回', font=font(17), fill=(255, 255, 255), anchor='mm')
    return im

# ============================================================
# 4. 设置页
# ============================================================
def page_settings():
    im = Image.new('RGB', (SW, SH), (20, 24, 30))
    d = ImageDraw.Draw(im)
    for x0, x1, label in [(30, 220, '保存'), (260, 450, '退出')]:
        d.rounded_rectangle([x0, 14, x1, 54], 8, fill=P)
        d.text(((x0 + x1) / 2, 34), label, font=font(17), fill=(255, 255, 255), anchor='mm')
    for x0, x1, label in [(30, 220, '开发者选项'), (260, 450, '实验室')]:
        d.rounded_rectangle([x0, 62, x1, 102], 8, fill=P)
        d.text(((x0 + x1) / 2, 82), label, font=font(17), fill=(255, 255, 255), anchor='mm')
    rows = [('显示速度 40', 118), ('文字大小 22', 164)]
    for label, y in rows:
        d.rounded_rectangle([70, y, 126, y + 38], 8, fill=P)
        d.text((98, y + 19), '−', font=font(20), fill=(255, 255, 255), anchor='mm')
        d.text((240, y + 19), label, font=font(17), fill=(255, 255, 255), anchor='mm')
        d.rounded_rectangle([354, y, 410, y + 38], 8, fill=P)
        d.text((382, y + 19), '+', font=font(20), fill=(255, 255, 255), anchor='mm')
    d.rectangle([20, 214, 460, 300], fill=(38, 42, 48))
    d.text((30, 226), '这是一个文字显示样本。', font=font(20), fill=(255, 255, 255))
    d.text((30, 258), '文字大小和显示速度可随时调整。', font=font(20), fill=(255, 255, 255))
    return im

# ============================================================
# 5. 选项界面
# ============================================================
def page_choice():
    im = bg_side('n_towa_cafe_magao.png').convert('RGBA')
    ov = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # 轻微压暗，让选项按钮更突出
    d.rectangle([0, 0, SW, SH], fill=(0, 0, 0, 70))
    opts = ['我是你的男朋友哦', '我是你的「彼ピ」（小男朋友）哦']
    y = 176
    for o in opts:
        d.rounded_rectangle([40, y, 440, y + 50], 10, fill=P)
        d.text((240, y + 25), o, font=font(18), fill=(255, 255, 255), anchor='mm')
        y += 64
    im.alpha_composite(ov)
    return im.convert('RGB')

# ============================================================
# 6. 实验室
# ============================================================
def page_lab():
    im = Image.new('RGB', (SW, SH), (20, 24, 30))
    d = ImageDraw.Draw(im)
    d.text((SW // 2, 22), '实验室', font=font(22), fill=(255, 255, 255), anchor='mm')
    rows = [('沉浸式阅读  已关闭', '开启后不显示人物立绘和背景'),
            ('保持屏幕常亮  已开启', '游玩时阻止屏幕自动熄灭'),
            ('自动播放  已开启', '开启后游玩界面出现「自动」按钮'),
            ('重置新手教程', '下次进入游玩界面重新显示操作说明')]
    y = 50
    for name, desc in rows:
        d.rectangle([20, y, 460, y + 54], fill=(38, 42, 48))
        d.text((34, y + 12), name, font=font(16), fill=(255, 255, 255))
        d.text((34, y + 34), desc, font=font(12), fill=(150, 158, 168))
        y += 58
    d.text((240, 306), '实验性功能，功能并不稳定，且可能随时被移除',
           font=font(12), fill=(224, 122, 122), anchor='mm')
    return im

pages = [
    ('home',     page_home,     '主界面'),
    ('game',     page_game,     '游玩界面'),
    ('choice',   page_choice,   '选项界面'),
    ('collect',  page_collect,  '收集'),
    ('settings', page_settings, '设置'),
    ('lab',      page_lab,      '实验室'),
]

made = []
for key, fn, label in pages:
    im = fn()
    im.save(os.path.join(OUT, key + '.png'))
    made.append((key, label, im))
    print('  %-9s %-10s %s' % (key, label, im.size))

CW, CH, GAP = SW, SH, 12
cols, rows = 3, 2
sheet = Image.new('RGB', (cols * CW + GAP * (cols + 1), rows * CH + GAP * (rows + 1)), (16, 18, 22))
for i, (key, label, im) in enumerate(made):
    r, c = divmod(i, cols)
    sheet.paste(im, (GAP + c * (CW + GAP), GAP + r * (CH + GAP)))
allp = os.path.join(OUT, 'all.png')
sheet.save(allp)
print('\n总览:', allp, sheet.size)
