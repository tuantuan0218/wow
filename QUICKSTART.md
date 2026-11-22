> ⚠ **本文档已过时（2026-11-23 考古标注）**：描述的是早期 PBFinal + PBRotate v10.1 + press_macro 工作流，现行体系为 PBRotate v10.4 + pixelbridge.py auto 模式。仅作历史参考。

# 无限私服 API 研究工具包

## 快速开始

### 1. 登录游戏
启动 Wow.exe，输入账号密码，选择角色进入世界。

### 2. 插件自动激活
进入世界后，两个插件自动运行：
- **PBFinal**：自动采样实验数据（战斗/脱战对照）
- **PBRotate v10.1**：自动开始输出循环（写宏 PBRNEXT）

### 3. 配置宏
```
/macro → 找到 PBRNEXT → 拖到动作条 → 绑定一个键
```

### 4. 启动按键脚本
```
cd D:\tdsh\wow
I:\Python314\python.exe -X utf8 press_macro.py --key <你绑的键>
```

### 5. 验证
打一场战斗，聊天框输入 `/pbr101` 查看统计。
然后输入 `/reload`，说一声，我出最终判定。

## 研究成果

| 层 | 发现 | 验证方法 |
|---|---|---|
| 文档 | 479 函数 / 34 谓词 / 30 位标志 | 官方 APIDocumentation |
| 运行期 | 6,183 + 4,940 函数 | _G 反射 |
| 二进制 | 100% 偏移溯源 | Wow.exe 字符串扫描 |
| 行为 | 光环封锁模式零矛盾 | 200 采样 |
| 签名 | 4,203 本 build 签名 | Usage 消息提取 |
| 私服 | 329 个双方共用 API | 交叉验证 |

## 关键结论

1. **`issecretvalue()` 全局函数存在**（RestedXP/ForeverHub 确认）
2. **冷却数值未污染路径可读**（RestedXP 直接做算术）
3. **EditMacro 是唯一合法的"插件施法"通道**
4. **`C_AssistedCombat.GetNextCastSpell` 是官方轮询接口**
5. **注册表运行时混淆**（六方法穷举证明，静态提取不可能）
