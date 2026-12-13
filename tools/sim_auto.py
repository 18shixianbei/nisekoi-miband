# -*- coding: utf-8 -*-
"""
自动播放逻辑仿真：把 detail.ux 里的状态机搬到 Python，验证时序规则。
覆盖：
  1. 文本播完 → 600ms 后自动推进
  2. 选项场景 → 不推进，等玩家选
  3. 成绩菜单打开 → 不推进（且在打开瞬间取消排队）
  4. 结局达成 → 不推进
  5. 关闭自动播放 → 不推进
"""
import json, os

COMMON = '/sdcard/DSH开发文档/nisekoi移植项目/build/src/common'
AUTO_DELAY = 600

class Sim:
    def __init__(self, chapter='b001'):
        self.chapter = chapter
        self.scenes = json.load(open(os.path.join(COMMON, chapter + '.txt'), encoding='utf-8'))
        self.scene = 0
        self.dia = 0
        self.canContinue = False
        self.autoPlay = True
        self.autoWait = False
        self.autoTimer = None
        self.menu = False
        self.recovery = 0
        self.END = ''
        self.gameOver = False
        self.inChoice = False
        self.leaving = False
        self.events = []
        self.clock = 0

    def can_auto_next(self):
        if not self.autoPlay: return False
        if self.leaving: return False
        if self.menu: return False
        if self.recovery != 0: return False
        if self.END != '': return False
        if self.gameOver: return False
        if self.inChoice: return False
        sc = self.scenes[self.scene]
        if 'choices' in sc: return False
        return True

    def cancel(self):
        self.autoWait = False
        self.autoTimer = None

    def schedule(self):
        if not self.can_auto_next(): return
        if self.autoWait: return
        self.autoWait = True
        self.autoTimer = self.clock + AUTO_DELAY

    def load_scene(self, i):
        self.cancel()
        self.scene = i
        self.dia = 0
        sc = self.scenes[i]
        if 'choices' in sc:
            self.inChoice = True
            self.canContinue = True
            return
        self.inChoice = False
        self.show_dialogue()

    def show_dialogue(self):
        self.canContinue = False
        # 文本"立即"播完（仿真不考虑逐字时长）
        self.canContinue = True
        self.schedule()

    def next_dialogue(self):
        if self.leaving or self.menu or self.recovery != 0 or self.END != '' or self.gameOver:
            return
        sc = self.scenes[self.scene]
        if 'choices' in sc: return
        if not self.canContinue: return
        self.canContinue = False
        dls = sc.get('dialogues') or []
        cur = dls[self.dia]
        if 'END' in cur:
            self.cancel(); self.END = cur['END']; self.events.append('END:' + cur['END']); return
        if 'endChapter' in cur:
            self.cancel(); self.events.append('CHAPTER:' + cur['endChapter']); return
        if self.dia < len(dls) - 1:
            self.dia += 1
            self.show_dialogue()
        elif self.scene < len(self.scenes) - 1:
            self.load_scene(self.scene + 1)

    def tick(self, dt):
        """推进时钟；若到点则触发自动推进"""
        self.clock += dt
        if self.autoTimer is not None and self.clock >= self.autoTimer:
            self.autoTimer = None
            self.autoWait = False
            if not self.can_auto_next(): return
            if not self.canContinue: return
            self.events.append('AUTO@%d' % self.clock)
            self.next_dialogue()

# --- 场景1：正常自动播放 ---
print('=== 场景 1：正常自动推进 ===')
s = Sim()
s.show_dialogue()   # 第1句播完
n0 = s.dia
for _ in range(3):
    s.tick(AUTO_DELAY)
print('  推进次数:', len([e for e in s.events if e.startswith('AUTO')]), '| 从 dia', n0, '到', s.dia)
_ok = len([e for e in s.events if e.startswith('AUTO')]) >= 3
print('  结果:', ('✓ %dms 后自动推进' % AUTO_DELAY) if _ok else '✗ 未推进')

# --- 场景2：选项场景不推进 ---
print('\n=== 场景 2：选项场景 ===')
s = Sim()
s.load_scene(7)   # b001 第7场是选项
print('  inChoice =', s.inChoice, '| canAutoNext =', s.can_auto_next())
s.tick(AUTO_DELAY * 3)
auto_cnt = len([e for e in s.events if e.startswith('AUTO')])
print('  自动推进次数:', auto_cnt, '→', '✓ 等玩家选' if auto_cnt == 0 else '✗ 错误推进')

# --- 场景3：开菜单取消 ---
print('\n=== 场景 3：开菜单后不推进 ===')
s = Sim()
s.show_dialogue()
s.autoTimer = s.clock + AUTO_DELAY
s.menu = True          # openMenu 会 cancel
s.cancel()
s.tick(AUTO_DELAY * 3)
auto_cnt = len([e for e in s.events if e.startswith('AUTO')])
print('  自动推进次数:', auto_cnt, '→', '✓ 被取消' if auto_cnt == 0 else '✗ 仍在推进')

# --- 场景4：结局 ---
print('\n=== 场景 4：结局后不推进 ===')
s = Sim()
s.END = 'BAD END1 「自失」'
s.autoPlay = True
s.tick(AUTO_DELAY)
print('  canAutoNext =', s.can_auto_next(), '→', '✓' if not s.can_auto_next() else '✗')

# --- 场景5：关闭自动播放 ---
print('\n=== 场景 5：关闭自动播放 ===')
s = Sim()
s.autoPlay = False
s.show_dialogue()
s.tick(AUTO_DELAY * 3)
auto_cnt = len([e for e in s.events if e.startswith('AUTO')])
print('  自动推进次数:', auto_cnt, '→', '✓ 不推进' if auto_cnt == 0 else '✗ 错误推进')

print('\n=== 汇总 ===')
print('自动播放规则验证完毕')
