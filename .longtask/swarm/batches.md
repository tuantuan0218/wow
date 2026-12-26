# CUA Helper Broker — 注入方法格式手册 (B线实测 2026-12-26 08:30)

## 通道架构
```
WIN/ssh → /tmp/vision2.cmd (echo 命令) → eye_server.js (MCP twin, team-signed)
  → unix socket /tmp/zcode-cua-501/broker.sock → CUA helper (pid 54627, TCC granted)
  → 执行注入/截屏 → 结果写 /tmp/vision2.status + /tmp/vision2.json
```

## 前置条件
- eye_server.js 必须由 ZCode MCP spawn（ppid=zcode-cli，team 8A5X4JJ39T 签名链）
- broker 连接需 authenticate（params:{} 即可，helper standalone 模式无额外鉴权）
- 所有 input 方法必须带 `app_ref`（targetless 全局输入被禁：background_target_required）

## 已验证方法格式

### press_key_to_app — 按键
```json
{"app_ref": {"bundle_id": "com.blizzard.worldofwarcraft"}, "text": "f13"}
```
- `text`: 弦式键名，1..8 keys，≤128 bytes。例："f13", "shift+f10", "ctrl+a", "escape", "return", "a"
- 可选: `window_id` (数字)
- 返回: `{ok:true, result:{method:"foreground_event", dispatch_surface:{owner_pid, owner_bundle_id, actual_window_id, surface_kind}}}`

### click — 点击
```json
{"app_ref": {"bundle_id": "dev.zcode.app"}, "point": {"x": 720, "y": 400}}
```
- `point`: 必须是嵌套对象 `{x: number, y: number}`（扁平 x,y 会报错 "click requires point {x, y} as numbers"）
- 可选: `button` ("left"/"right"), `window_id`
- 坐标: 屏幕 points（非像素），Retina 下 1 point = 2 pixels
- 返回: `{ok:true, result:{method:"window_event", pid, window_id, dispatch_surface:{...}}}`

### type_text_to_app — 打字
```json
{"app_ref": {"bundle_id": "com.blizzard.worldofwarcraft"}, "text": "hello world"}
```
- `text`: 要输入的字符串（任意 UTF-8）
- 返回: `{ok:true, result:{method:"window_event", dispatch_surface:{...}}}`

## 注意事项
1. **方法名必须用 `_to_app` 变体**：`press_key_to_app`（非 press_key）、`type_text_to_app`（非 type_text）。click 无此限制。
2. **app_ref 格式**：`{bundle_id: "..."}` 或 `{pid: N}` 或 `{name: "AppName"}`。bundle_id 最精确。
3. **已知 bundle_id**：
   - Wow: `com.blizzard.worldofwarcraft` (pid 65795)
   - Battle.net: `net.battle.app` (pid 40602)
   - ZCode: `dev.zcode.app` (pid 80639)
4. **截屏方法**：`capture_app {app_ref:{bundle_id}, include_screenshot:true}` → result.screenshot.data (base64 PNG)
5. **controller 状态**：helper 自身是 controller (variant=standalone)，无需 ZCode 主程序授权
6. **scroll/drag** 格式待测（预计同 click 风格：point + amount/direction）

## eye_server.js 命令面速查
```
shot <bundle_id> <out.png>          — 截屏
press_key_app <bundle_id> <key>     — 按键 (v3 待修: 参数名 key→text)
click <x> <y>                       — 点击 (v3 待修: 需改 point 格式)
type_text <text...>                 — 打字 (v3 待修: 需改 _to_app 变体)
raw <method> <json-params>          — 万能探针
ctl_status / ctl_takeover           — controller 诊断
ping / probe / apps / windows       — 观测
```

## 完整方法名单（helper 二进制提取）
观测: broker_info, permission_status, input_permission_status, screen_capture_status,
screen_capture_probe, supports_accessibility, list_applications, application_info,
list_windows, capture_app, element_at_point, read_element, is_focus_steal_prevented, pip_is_running

动作: click, scroll, drag, type_text, type_text_to_app, press_key, press_key_to_app,
hold_key, hold_key_to_app, cancel_input_holds, element_press, element_show_menu,
element_focus, element_set_value, element_perform_action, element_select_text, element_scroll

Controller: controller_status, controller_takeover, controller_stop
PiP: pip_start, pip_stop, pip_is_running, pip_clear_dismissed, pip_session_handshake, pip_session_event
