# 宏准备指引（给 owner 的 30 秒操作卡）

> T3 侦察结论 2026-12-20：**好消息——什么都不用配，直接能跑。**
> AHInteract 插件走的是 Bindings.xml **绑定键**方案，不是动作条宏。
> 插件登录时 `auto_bind()` 已自动挑空闲键绑定，双实证：
> - `WTF/Account/155878451#2/bindings-cache.wtf`：`bind SHIFT-F8 AHI_INTERACT`
> - `WTF/Account/155878451#2/SavedVariables/AHInteract.lua`：`boundKey = "SHIFT-F8"`
>
> macros-cache.txt 里没有 /focus+InteractUnit 宏**不构成断点**——
> 插件自带 TargetUnit 兜底（按名字找拍卖师→交互），无需手动 /focus。

## 现状（已就绪 ✅）

| 项 | 真值 | 状态 |
|---|---|---|
| AHI_INTERACT 绑定键 | **SHIFT-F8**（F8 本身空闲） | ✅ 双证一致 |
| 投递通道 | keybd_event 硬件事件（`--open-mode hw`） | ✅ 支持 SHIFT-F8 组合键 |
| 备选回退 | 小键盘点 `NUMPADDECIMAL` = 原生 INTERACTTARGET | ✅ 已绑 |
| Python 侧默认键 | `ah_session.py` 默认自动侦察（当前解析为 SHIFT-F8） | ✅ 已对齐 |

## 唯一要做的事：登游戏验证 10 秒

1. 登录角色（拍卖行角色「本地词元每天-不限次数六米」）。
2. 聊天框输入：`/ahi hint`
3. 期望输出：`当前绑定键：SHIFT-F8（AHI_INTERACT）`
   - 若不是 SHIFT-F8：以该输出为准，跑脚本时加 `--key 输出的键名`。
4. （可选实弹）站到拍卖师旁边，选中拍卖师按 **Shift+F8**：
   - 期望聊天框：`[AHI] AHI_OK 拍卖师在目标位，已交互`，拍卖行窗口打开。

## 仅当 SHIFT-F8 失效时（按需，30 秒）

游戏内依次粘贴（一次一条，回车执行）：

```
/console SET bindUISavedOnAccount "0"
```
（确保绑定存角色档，避免多角色互覆；现档本就是账号级，通常无需执行）

换绑到另一个确认空闲的键（例：CTRL-F8）：

```
/run SetBinding("CTRL-F8","AHI_INTERACT"); SaveBindings(GetCurrentBindingSet())
```

验证：

```
/ahi hint
```

然后跑脚本时显式指定：`python tools/ah_session.py --once --key CTRL-F8`

## 绝不要做的

- ❌ 不要手动在 macros-cache.txt 里加宏（改宏要 /reload，且绑定键方案根本不需要宏）。
- ❌ 不要按脚本键时角色在战斗中/加载中（键会吞）。
- ❌ 不要改 `WTF` 下任何文件——脚本侧全部只读侦察。
