# 国服魔兽反和谐工具侦察(2026-12-14)

> **更正(02:4x,用户:「这个不是装了么?」)**:本项目**早已建成自研反和谐栈**(挂起启动
> `launch_uncensor_suspended.py` + pin 写环 + `uncensor_truth.py` 真值体检 + UncensorStatus 插件,
> 12-12 用户拍板统一入口 `tools/start_wow_uncensored.cmd`)。官方 exe 此前只下载校验过 v1.24.1
> 从未运行(%LOCALAPPDATA% 无缓存目录实证)。实测当前游戏 pid=32964:
> `uncensor_truth.py` → `{ok:true, byte:0, slots:[0,0], triple_zero:true}` exit 0,反和谐在。
> 本侦察仅为上游参考,官方 v1.36.5 留作备件,**不启动、不替换自研栈**。

## 「能不能用 FA/插件解决」(用户追问,02:4x)

**没有,且不可能有** —— 沿用 12-09 定案(progress.md:935-939):
① 杀写环后 `/console overrideArchive 1` 内存零变化(Lua/控制台写保护);
② 登录 LoadGameCVars 按区域强设回 1,能写也被覆盖;
③ 插件加载晚于档案/模型决定;
④ GitHub 全网插件方案 0 结果(2026-12-14 复测 `weakauras 反和谐` 仍 0)。
插件唯一可用形态 = 只读监控(UncensorStatus 已部署);/reload 换档致部件错配见 12-09 事件。
分工定案:自研写环(唯一写入路径)+ UncensorStatus(报警)+ 官方 exe(备件不启动)。

## 生态考古第二轮(用户:「继续查」,02:5x)

| 线索 | 结果 |
|---|---|
| adavak 全部仓库 | 仅 CNWoW_Patcher 是反和谐本体,其余是 AllTheThings/BigWigs fork 与 ISO 工具,**无插件形态项目** |
| CNWoW_Patcher issues | 仅 PR#11(Defender 误报流程改进,已关);无人讨论插件路线 |
| B 站 BV1epCMzrEfw「最新反和谐插件」(12-06,4590 播放) | 评论区高赞教学=w64devkit 编译 **CNWoW_Patcher** 源码运行 exe——「插件」是口语误称,即本机已备的官方 exe |
| 该视频评论 | 「有效,谢谢主播」(3 赞)与「这个也失效了,貌似」→ UP「大佬在做新的了」——上游同样随客户端更新反复修,与本项目 12-12/12-13 经历一致 |
| NGA tid=47670776「无限服如何反和谐」(回帖至 2026-10) | 游客 403 看不到全文;bing 摘要显示流传方法仍是 Config.wtf 写 `SET overrideArchive "0"` |
| 知乎「永久反和谐」(2024, p/708414895) | 403;标题自证:普遍教程「登录被还原」→ 对抗方法,项目 12-07 已证死 ACL 锁文件路线(deny-write 连读取一起挡) |
| warcraft.wiki.gg OverrideArchive/ViolenceLevel | 无独立条目(404) |
| 搜狗搜索 | 验证码墙;grep.app | Vercel 429;bing「EUI 反和谐」查询被稀释(返回微信垃圾) |

**定案加固**:全网生态(NGA/知乎/B 站/GitHub)反和谐只有两条路线——①Config.wtf 预写(本机 12-07 证死:
启动按区域强设回 1、1-2µs 读走、重写被剥行+清 +R);②外部补丁器内存写(自研 pin / 官方 exe)。
插件/AddOn/FA 形态不存在,且因 Lua 沙箱+protected CVar+加载时序**不可能存在**。

## 自编译复刻 B 站流程(用户:按评论区办法来,03:0x-03:2x)

- 工具链:w64devkit v2.12.0(官方 sha256 `1D484240…556D5E` 校验 ✓;GitHub 直连停滞 7KB/s,经 gh-proxy.com 镜像拉完);
  解压 SFX 用 `-y -o"dir"`(首次 `-o` 在前失败,顺序换后成功);GCC 16.2.0 + windres 2.47。
- 源码:adavak/CNWoW_Patcher master zipball(116,724B)→ `tools/_downloads/CNWoW_Patcher-src/CNWoW_Patcher-master/`。
- 编译坑:DSH 宿主 `TMP=D:\agents\tmp` 写受限 → gcc「Cannot create temporary file」exit 3;设 `TMPDIR/TMP/TEMP=D:\tdsh\wow\.longtask\tmp` 后全绿。
- 产物(源码目录内):
  - `CN-WoW Patcher.exe` 197,120B,SHA256 `6D4E91A3FDC11A57F1CCEC5EB1DC830CBE6EE115D1DAF3AEA8F867C989561B36`(自编译,比官方 157KB 大属 GCC 版本差异)
  - `selftest.exe` 271,665B
- selftest:首跑 15 failures 全因 TEMP 不可写;修 TEMP 后 **0 failure(s) exit 0** ✓(与上游 CI 同绿)。
- 备件格局:自研写环(主)+ 官方预编译 v1.36.5(备 1)+ 自编译 master(备 2)。均未启动,反和谐由写环在 pid 上生效。

## 自编译实测收尾(用户:「还是一样呀」「这个都装过呀」→ 恢复自研,03:1x-03:2x)

- **用户提醒对齐项目史:官方工具 12-09 已实测过且被否**(progress.md:961-970):v1.24.1 校验/路径/portal 全 OK
  但**本机不工作**——0 条 pin 日志、UI 恒「等待游戏启动…」、byte=01 从未写入;根因=官方二进制在本机
  枚举不到 Wow 进程(环境差异,自研复刻可枚举);用户令删除并回滚。
- 本次自编译 v1.36.5 复测**结论相同**:boot_once 拉起 Wow(pid=12300)21s 后进程死、cnwow_pin.log 0 字节
  (Patcher pid=30224 活着但从未 attach)——同 12-09「0 日志」失效模式,不再黑盒调试(12-09 定案)。
- **恢复自研现场**:
  1. Stop-Process CN-WoW Patcher(30224)
  2. `launch_uncensor_suspended.py`:CREATE_SUSPENDED pid=42192 → pin 句柄先于 resume → truth byte=0/slots=0/triple=0 ✓,+10s 双活,优先级 High
  3. `_drive_login.py 42192`:2s 进世界(white=0.03)
  4. `uncensor_truth.py`:exit 0,pid=42192 ✓
- 备件留档不删(源码可审计):官方 v1.36.5 预编译 + 自编译 master(`6D4E91A3…61B36`)。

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
