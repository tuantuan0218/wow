# game_addons/ — 游戏内插件清单

> 2026-11-23 立。本目录是游戏安装目录
> `D:\World of Warcraft\_forever_\Interface\AddOns\` 中 PB* 插件的镜像。
> **改完这里记得同步过去**（或反向核对后再改）。

## 三态约定

- `.toc` = 启用（游戏加载）
- `.toc.disabled` = 停用（游戏不加载）
- 改名即时生效于下次 reload / 重启，无需删文件。

## 现役（2 个）

| 插件 | 作用 |
|---|---|
| **PixelBridge** | 色块协议主插件：机密值 SetText 渲染到 4×3 锚点（规范见 ../CONTRACT.md） |
| **PBRotate** | 决策导出：算下一技能 → 写宏 PBRNEXT；SKILLMASK/DOTSECS 格（当前 v11-gcd） |

## 实验已结束（2026-11-23 停用，结论已入档）

| 插件 | 曾经用途 |
|---|---|
| PBFinal | 早期自动采样实验（QUICKSTART 时代产物） |
| PBDirect | 插件决策直发施法探索（结论：被 ADDON_ACTION_FORBIDDEN 拦截） |
| PBProbeGoal | CD/名字非视觉通道探针（结论入 CD_CHANNEL_SPEC.md，v1.3） |

## 停用历史（保持 disabled）

| 插件 | 说明 |
|---|---|
| PBAPI / PBChan / PBDebug / PBLog | 早期研究/调试通道 |
| PBProbe / PBProbeCD | 早期探针（PBProbeCD 由 PBProbeGoal 接替，见账本 #11） |
| PBReader / PBStatus | 像素回读实验 |

## 备注

- `PBProbe2.lua`（曾误存于 PBChan/，无独立 toc）已移至 `../archive/probes/PBProbe2.lua`。
- 各插件 SavedVariables 落盘于游戏目录 WTF 下，勿混入本镜像。

## ⚠ 镜像与 live 目录已知漂移（2026-11-23 复核）

live = `D:\World of Warcraft\_forever_\Interface\AddOns\`：

| 项 | live 现状 | 说明 |
|---|---|---|
| PBChan | `.toc` **启用中** + `.toc.disabled` 并存，且仍有 `PBProbe2.lua` | 与本镜像（停用）矛盾——是否停用待用户拍板；其 toc 引用着 PBProbe2.lua，勿单独删 |
| PBSlot | **启用中** | 本镜像无此插件（未入库），不在上表覆盖范围 |
| PBRotate | 曾有 `.toc.disabled` 残留 | 2026-11-23 已清（`.toc` 启用中，无影响） |
