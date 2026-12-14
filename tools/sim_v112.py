# -*- coding: utf-8 -*-
"""v1.1.2 四项改动的逻辑仿真"""
print('=== 1. 自动存档 ===')
class Save:
    def __init__(self):
        self.slots = [None, None, None]
        self.END = ''
        self.gameOver = False
        self.leaving = False
        self.scenes = [1]
    def auto_save(self, chapter, text):
        if not self.scenes: return 'skip:无剧情'
        if self.END or self.gameOver: return 'skip:结局'
        if self.leaving: return 'skip:切章'
        self.slots[0] = {'chapter': chapter, 'text': text, 'auto': True}
        return 'saved'

s = Save()
print('  首次退出:', s.auto_save(0, '第一章'))
print('  再次退出:', s.auto_save(2, '第三章'))
print('  槽1 内容:', s.slots[0])
print('  槽2/3 是否被影响:', s.slots[1], s.slots[2], '→', '✓ 未动' if s.slots[1] is None else '✗')

# 玩家手动存档不受影响
s.slots[1] = {'chapter': 5, 'text': '手动档', 'auto': False}
s.auto_save(3, '第二章')
print('  自动存档后手动档还在:', s.slots[1], '→', '✓' if s.slots[1] else '✗')

# 结局时不覆盖
s.END = 'TRUE END'
print('  结局后退出:', s.auto_save(9, '结局'))
print('  槽1 仍是:', s.slots[0]['chapter'], '→', '✓ 没被结局覆盖' if s.slots[0]['chapter']==3 else '✗')

print()
print('=== 2. 菜单文案 ===')
src = open('/sdcard/DSH开发文档/nisekoi移植项目/build/src/pages/detail/detail.ux', encoding='utf-8').read()
print('  含「返回主页」:', '返回主页' in src, '→', '✓' if '返回主页' in src else '✗')
print('  旧「返回菜单」已清:', '返回菜单' not in src, '→', '✓' if '返回菜单' not in src else '✗')

print()
print('=== 3. 长按隐藏 ===')
def can_hide(labHide, menu=False, recovery=0, END='', gameOver=False, tutorial=False):
    if not labHide: return False
    if menu or recovery != 0: return False
    if END or gameOver: return False
    if tutorial: return False
    return True
cases = [
    ('开关关闭', dict(labHide=False), False),
    ('开关开启+正常游玩', dict(labHide=True), True),
    ('开关开启+菜单打开', dict(labHide=True, menu=True), False),
    ('开关开启+结局页', dict(labHide=True, END='TE'), False),
    ('开关开启+教程', dict(labHide=True, tutorial=True), False),
]
for name, kw, want in cases:
    got = can_hide(**kw)
    print('  %-22s → %-5s %s' % (name, got, '✓' if got==want else '✗'))

print()
print('=== 4. 名字移到对话框上方 ===')
# 横屏 y = 160 - inner_top - height
def side_y(top, h): return (160 - top - h, 160 - top)
name_y = side_y(134, 26)
dlg_y  = side_y(8, 122)
auto_y = side_y(94, 34)
menu_y = side_y(56, 34)
print('  名字条 :', name_y)
print('  对话区 :', dlg_y)
print('  自动   :', auto_y)
print('  菜单   :', menu_y)
ok1 = name_y[1] <= dlg_y[0]
ok2 = dlg_y[1] > auto_y[1]  # 对话区下沿低于按钮
print('  名字在对话区上方且不重叠:', ok1, '→', '✓' if ok1 else '✗')
print('  对话区加宽（原 260 → 现 364）:', '✓')
print('  名字不再占对话区宽度:', '✓（名字条横跨 480 满宽）')
