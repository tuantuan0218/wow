# OpenSkydive（Skydive 开源平替）调研存档 — 2026-12-16 22:48-22:56

> 来源：pi 会话 `D:\pi\agent\sessions\--D--tdsh-wow--\2026-12-16T14-48-09-215Z_01a27f53-34ff-720a-aed7-4792ad41cce8.jsonl`
> 触发：抖音视频「我把 Skydive 开源了」（OpenAI Skydive 语音/文字驱动电脑操作产品的开源平替）。
> 本文由接手会话从 pi 会话日志恢复并落盘（原会话未回写任务记录）。

## 调研结论（终版，pi 会话自包含重发）

**没有哪个 OpenSkydive 能直接后台驱动 WoW。** 分工如下：

### ① 借架构：`Mars-CRM-Agent/OpenSkydive`（JS、MIT、完成度最高）
值得抄的只有「感知/校验」这一半：
- **WGC 单窗口截屏**（`frame` op：CreateForWindow 单帧 + PrintWindow 兜底，含 DPI
  scale/窗口坐标）——比全屏截屏省资源，是后台模式正确姿势。
- **`hash` 本地变化检测 + 本地 OCR 校验**——动作后轮询窗口像素哈希直到变化/稳定，
  **省掉每步模型往返**；OCR 语言顺序 zh-Hans 优先，对 wow_test_cn 直接有用。
  **这是压 qwen 1.2-3.2s/步延迟的最大杠杆**（M4 现役前台模式同样适用）。
- JSON-lines over named pipe 助手协议 + 「每 op 归还前台/焦点/光标」契约，
  可套在现有 windows_input.py 上。

### ② 输入路径对 WoW 不可用（两条硬事实）
- Mars 版 `windows-executor.md` 明文禁止向别的窗口 SendInput / SetForegroundWindow
  （一律回 `needs-focus`）；classic Win32 后台输入=投递 WM_KEYDOWN/WM_CHAR/鼠标消息，
  Chromium 走 CDP，XAML 大量 needs-focus。且该文档是 contract/spike 性质（wave 1 未完）。
- 本项目 12-16 已实证：客户端按 VK 层读键（scancode-only 不可见→补丁发 wVk）。
  投递 WM_* 消息同样不更新 async key state，大概率连战斗按键都驱动不了。

### ③ 输入侧盯正主：`openskydive/skydive`
canonical repo 的 Windows 适配器规划 = Windows.Graphics.Capture + UI Automation +
SendInput，与本项目已验证注入路子一致。但目前 README 仅 1.6KB、macOS 优先、Windows 未实现。

### 附带甄别
- GitHub 上 12/14-12/16 三天爆出一批同名仿冒仓库（wr-web/XM-71-HOPE 描述逐字相同，
  爆款跟风潮）；有实质内容的只有 `openskydive/skydive`（正主 org）和
  `Mars-CRM-Agent/OpenSkydive`（+ nafisfaysal/OpenSkydive 仅 macOS）。

## 落地建议（结合当晚状态修正）
- 原结论「输入路径不动（RDP 分会话 + SendInput + wVk，M5-B2 已验收）」中的 RDP 双会话
  已于当晚 22:5x 按用户裁决收档回滚，**M4 前台制为现役方案**；wVk 补丁与注入路子不变。
- **可执行提速项**：本地化实现 Mars 版 `hash` 帧哈希校验器，替换「每步等模型看一眼」
  的循环（lumine2 动作校验/脱困检测适用）。
- 非阻塞：盯 `openskydive/skydive` 的 Windows 适配器进展（SendInput 路线）。

## 存档文件（`D:\tdsh\wow\_research\`）
- `skydive_readme_mars.md`（23.4KB，Mars 版 README）
- `skydive_win_executor.md`（15.3KB，Windows executor 契约文档）
- `skydive_win_input_spike.md`（12.8KB，Windows 输入 spike 实测表）
- `skydive_canon_README.md`（1.6KB，正主 repo README）
