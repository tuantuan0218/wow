# 国服魔兽反和谐工具侦察(2026-12-14)

用户需求:「有没有反和谐的 fa」→ 找国服《魔兽世界》反和谐方案/文件。本机游戏目录 `D:\World of Warcraft\_forever_`(无限服)。

## 结论:有,GitHub 开源,2026-12 仍活跃

### 1. Windows 版(本机适用):adavak/CNWoW_Patcher ⭐225
- 仓库:https://github.com/adavak/CNWoW_Patcher
- 最新版:v1.36.5(2026-12-13 发布,侦察当天前一天);Apache-2.0,C/Win32 单文件 exe(157KB),零依赖。
- 功能:
  - 反和谐:`overrideArchive` 写 0(模型/骷髅等),仅处理 `portal=CN`;启动前 10s 满速、后 10s 每 50ms 补写。
  - 暴力表现:`violenceLevel` 写 2(zhCN/koKR 会被钳回 1,工具负责等进世界那次钳回再补写)。
  - 载入界面:仅正式服+zhCN,DB2 `ClientDisplayExpansion` 6→11。
- 用法:运行 `CN-WoW Patcher.exe` 保持后台,游戏从战网启动;支持全部国服客户端(含无限服 `_forever_`);可多开;单实例;首次自动扫偏移,更新后自动重扫。
- 注意:游戏若管理员运行,工具也需管理员;慢机器自动开注入(INI `inject=1`),注入需给杀软加白;日志/缓存在 `%LOCALAPPDATA%\CN-WoW Patcher\`。
- 已落盘:`tools/_downloads/CNWoW_Patcher-v1.36.5.zip` + 同名解压目录。
- 校验:zip SHA256 `B74F3E39...D08337` = GitHub API asset digest ✓;exe SHA256 `B847675E...86D75` = release body 官方值 ✓。

### 2. macOS 移植:vecelli12/CN_WoW_Uncensor_Patch_macOS ⭐31
- https://github.com/vecelli12/CN_WoW_Uncensor_Patch_macOS(2026-12-12 更新,v2.4.7)
- Apple Silicon only;需 `csrutil enable --without debug`;显式支持 `_retail_`/`_forever_`,README 致谢 Windows 原版 adavak/CNWoW_Patcher。

### 3. 表情恢复 addon:Kumodatsu/wow-decensor(1★,2022,GPL-3.0)
- https://github.com/Kumodatsu/wow-decensor — 恢复 /moan、/spit 等被删表情,Lua 插件,与模型反和谐无关。

## 原理备忘
- 现代 CASC 客户端磁盘文件受战网校验,反和谐主流路线 = 运行时内存补丁(只改内存、不动磁盘文件);CNWoW_Patcher 即此路线,对游戏进程读写最长到进程启动后 2 分钟。
- 未实测运行;exe 已备妥待用户决定是否启动。
