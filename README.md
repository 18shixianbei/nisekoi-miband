# 爱上了你的冒牌货 · 小米手环 Vela 移植

把 TyranoScript 游戏《キミのニセモノに恋をする》的**剧情**移植到小米手环，
界面完全沿用 [donare-miband](https://github.com/18shixianbei/donare-miband) 的框架。

## 一、产物

```
dist/com.18sxb.nisekoi.debug.1.1.1.rpk
```

包名 `com.18sxb.nisekoi`，桌面名「爱上了你的冒牌货」，版本 1.1.1。

> 各版本改动见 [CHANGELOG.md](CHANGELOG.md)。

## 二、界面未改动的验证

`pages/index/index.ux`、`pages/detail/detail.ux` 从 DONARE 仓库原样拷贝，
**一个字符没改**。编译后用同一个 aiot-toolkit 2.0.5 重编 DONARE 原版做对照：

| 产物 | 结果 |
| --- | --- |
| `pages/index/index.js` | md5 完全一致 |
| `pages/detail/detail.js` | md5 完全一致 |
| `app.js` | 唯一差异是包名/桌面名（因为改名） |

章节文件名直接对齐 `detail.ux` 里写死的 `chapterList`，因此不必改它：

| chapterList | 实际章节 |
| --- | --- |
| b001 | scene1 序章 |
| b002 | scene2 |
| b003 | scene3 |
| b004 | scene4 |
| b005 | scene5 |
| b010 | kokuhaku 告白 |
| b011 | normalend |
| end1 | badend |
| end2 | trueend |
| end3 / end4 | 占位（本作无此章，防误点卡死） |

## 三、剧情移植情况

| 项目 | 数量 |
| --- | --- |
| 章节 | 9（主线 6 + 结局 3） |
| 场景 | 121 |
| 正文 | 1350 行（与原文逐章零差异） |
| 选项点 | 6 处 / 12 个按钮 |
| 结局 | 5 个（BAD×3 / NORMAL / TRUE） |

结局用 `END` 字段弹出结局页。注意：结局判定必须在**任意一句**都生效——
原实现只在章节最后一场检查，导致第一章中段的 BAD END1/BAD END2 无法触发，
v1.1.0 已修复。

## 四、图片处理

原 CG 是 960×640 横屏整图（背景与人物已合成，无独立立绘层）。
按 DONARE 的伪横屏规则：**逆时针旋转 90°** → 缩放裁切到 336×480。
侧握手腕阅读时画面为正向。

## 五、已验证 / 未验证

已验证（静态）：
- 64 条选项路径全部穷举，全部正常收尾，5 个结局全可达，无死循环
- 每章正文行数与 TyranoScript 源脚本逐章一致
- 所有背景图引用都存在，无缺图
- 界面代码与仓库逐字节一致

未验证：真机表现（当前未接手环）。选项按钮位置、字号、伪横屏手感需实机确认。

## 六、构建

```bash
cd "/sdcard/DSH开发文档/nisekoi移植项目"
sh build.sh            # 开发包
sh build.sh release    # 发布包（需 sign/ 证书）
```

`/sdcard` 不支持软链接，脚本会自动同步到 `/root/vela-build/nisekoi` 再编译。

## 七、目录

```
nisekoi移植项目/
├── build/                     # 工程源码
│   ├── src/
│   │   ├── manifest.json
│   │   ├── app.ux
│   │   ├── pages/index/       # 原样拷贝自 donare-miband
│   │   ├── pages/detail/      # 原样拷贝自 donare-miband
│   │   └── common/            # 剧情 JSON + 背景图 + 图标
│   └── package.json
├── tools/
│   ├── ks2json.py             # .ks → 剧情 JSON 转译器
│   ├── fetch_assets.py        # 背景图旋转裁切
│   ├── verify.py              # 章节结构自检
│   └── verify_paths.py        # 64 条路径穷举
├── CHANGELOG.md               # 更新日志
├── out/                       # 转译中间产物
├── dist/                      # rpk
└── sign/
```

## 八、版权

原作版权归原作者所有。本移植仅在原作者允许范围内进行，
**禁止二次配布和售卖**。
