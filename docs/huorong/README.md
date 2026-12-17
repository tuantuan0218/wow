# 火绒防护配置导出（WoW 工具链白名单）

> 导出自本机火绒安全软件（安装于 `I:\Huorong\Sysdiag`），2026-12-16。
> 火绒没有独立的"沙箱配置文件"；让 WoW 自动化工具链（内存读写 / 注入 / 文件操作）
> 不被拦截的实际配置，就是这份 **HIPS 自定义防护规则 + 自动处理规则**。

## 文件

| 文件 | 来源 | 内容 |
|---|---|---|
| `hips_custom_rules.json` | `C:\ProgramData\Huorong\Sysdiag\hips.db` | 9 条自定义规则（`HipsUser_60`）+ 5 条自动处理规则（`HipsUserAuto_60`） |
| `protection_switches.json` | 同目录 `config.db`（subkey=power） | 19 个防护模块总开关（1=开 0=关） |

## 规则覆盖的进程与放行范围

- 进程：`Battle.net.exe`、`Battle.net-Setup.exe`、`Hearthstone Beta Launcher.exe`、
  `Hearthstone.exe`、`Agent.exe`（战网 Agent）、`World of Warcraft Launcher.exe`、
  `World of Warcraft\_forever_\Wow.exe`
- 放行资源路径：`D:\tdsh\*`（本项目工具链）、`D:\DATA_DIR\*`、`I:\RESCUE_DIR\*`
- 字段含义：`power=1` 启用；`montype=1` 文件类监控；`action_type=15` 动作位掩码（全放行）；
  `pols` 为规则的动作列表；`res_path`/`procname` 支持 `*` 通配。

## 在另一台机器复现（推荐手动录入）

火绒有自我保护且 DB 结构随版本变化，**不建议直接替换 DB 文件**。手动 2 分钟录完：

1. 火绒主界面 → **防护中心** → **高级防护** → **自定义规则** → 添加规则
2. 按 `hips_custom_rules.json` 逐条填：程序路径 = `procname`，
   监控对象/资源路径 = `pols[].res_path`，动作选 **允许**（对应 `action_type=15`），
   勾记录日志（`log: true`）
3. **自动处理规则**：正常使用时火绒弹窗询问 → 选"允许"并勾 **记住本次操作** 即自动生成；
   也可在自定义规则界面直接添加（对应 `auto_rules` 里的 procname/respath 组合）
4. 防护总开关按 `protection_switches.json` 对照 **设置 → 防护中心** 各模块调整即可

## 隐私说明

仅导出规则与开关两张表；`user.db` 中的浏览记录、启动项快照等与本项目无关的表**未导出**。

## 占位符说明

- `DATA_DIR`、`RESCUE_DIR` 为脱敏占位符（替换掉了个人目录名），复现时改成你机器上的实际路径即可。
- 游戏默认安装路径（如 `D:\World of Warcraft`）为通用路径，未做处理。

