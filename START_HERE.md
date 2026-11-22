# START_HERE — 新会话/新工程师从这里开始

> 2026-11-23 立。本文件回答三个问题：**现在跑的是什么、改哪里看哪里、哪些是坑不要碰**。
> 项目全史在 HANDOFF.md（增量式，乱序，见其顶部索引）；本文件只讲现状。

## 现役组件地图（全部在跑的东西）

| 组件 | 位置 | 作用 |
|---|---|---|
| pixelbridge.py | 根目录（约 3800 行） | 像素桥主程序：截屏→解码→规则→发键。`auto` 模式全自动 |
| PixelBridge 插件 | game_addons/PixelBridge/ | 游戏内色块渲染（机密值 SetText 到固定锚点） |
| PBRotate 插件 | game_addons/PBRotate/ | 决策导出：算下一技能 → 写宏 PBRNEXT（当前 v11-gcd） |
| aura_reader_v11.py | tools/ | 光环真值：直接读进程内存，10Hz 写 aura_data.json |
| buff_keeper.py | tools/ | 自动补 buff：读 aura_data.json → PostMessage 按键（/=心火 ,=神圣 .=韧） |
| hp_stream.py | tools/ | 血量数据层：10Hz 写 pb_data.json（**地址表硬编码，重启失效**） |
| lua_probe20.c/.dll | tools/ | 现役进程内探针（校验器旁路 tap v3，解锁器用） |
| CONTRACT.md | 根目录 | 色块协议唯一事实来源（12 格 = 4×3） |
| CD_CHANNEL_SPEC.md | 根目录 | CDMUX/SWDCD/TGTHASH 三格规范 |

## 三条铁律

1. **改色块协议 = CONTRACT.md + PixelBridge.lua + pixelbridge.py 三侧同改**，
   然后跑 `python pixelbridge.py contract` 契约门。
2. **secret 值只可用 `pcall` 布尔判成败，绝不可比较/算术/tostring**
   （本服 UnitPower/UnitHealth(target) 等全是 secret，`v ~= nil` 都会抛错）。
3. **PBRotate 的 decide() 是 v13 冻结区**：CDMUX/SWDCD/TGTHASH 等新数据源
   一律走独立 OnUpdate，绝不碰 decide()。

## 四个不要读（新人陷阱清单）

| 不要读 | 原因 | 该读什么 |
|---|---|---|
| README.md | 描述的是 PBFinal + v10.1 时代，早已过时（有横幅） | 本文件 + CONTRACT.md |
| QUICKSTART.md | 同上，早期工作流 | `python pixelbridge.py --help` / HANDOFF 末尾增量 |
| tools/aura_reader.py 及 v8/v9/v10 | 三代前的老古董，头部硬编码死 PID | tools/aura_reader_v11.py |
| HANDOFF.md 旧增量 | 乱序、部分结论已被后续推翻 | 只读末尾增量 25/26 + 顶部索引 |

## 两周时间线（2026-11-11 ~ 11-23）

- **11-11 ~ 11-12**：私服 API 研究、pixelbridge.py 源码丢失事故（pyc 抢救）
- **11-15 ~ 11-19**：像素桥闭环成型，CDMUX/SWDCD/TGTHASH 通道，探针账本体系
- **11-20**：PostSender 后台发键；用户授权只读进程内存
- **11-22**：血量数据层闭环（hp_stream）；光环层闭环（增量 16）；buff_keeper 上线（增量 18）；aura_reader v3~v9 迭代
- **11-23**：解锁器突破（校验器旁路零击杀）；aura 真值四代收官、v11 第一性原理重写；全库考古清理

## 常驻进程启动

```bash
# 1. 光环真值（常驻，自动探 PID）
I:\Python314\python.exe -X utf8 -u tools/aura_reader_v11.py

# 2. 自动补 buff（读 aura_data.json）
I:\Python314\python.exe -X utf8 -u tools/buff_keeper.py

# 3. 血量数据层（重启后地址失效，需 hp_lock.py 重锁）
I:\Python314\python.exe -X utf8 -u tools/hp_stream.py <pid>

# 4. 像素桥主程序
I:\Python314\python.exe -X utf8 -u pixelbridge.py auto
```
