// 调试面板 → 页面交互 → WebSocket → 启动器接口 → run 队列/透传 → 页面初始化。
// 保持独立注入文件；调试逻辑和业务回调共享当前闭包，本轮不拆加载入口。
(function () {

  // if (window.__dll_injected__) return;

  // if (window.top !== window.self) {
  //   window.__dll_injected__ = true;
  //   return;
  // }
  window.__battle_show_debug_tools__ = false;
  // window.__battle_mode__ = 'debug'
  window.__dll_injected__ = true;

  window.__battle_mode__ = window.__battle_mode__ || "release"
  window.__g = window.__g || {};
  // 页面加载后连接 WebSocket，异常断开后重试；启动方式由 task 值指定。
  localStorage.removeItem("cef_guide_disabled");
  /*
    调试用：删除缓存后可重新显示引导
    localStorage.removeItem("cef_guide_disabled");

    可用游戏版本选项参考：
    data-js-option="WoW_retail"
    data-js-option="WoW_wow_classic"
    data-js-option="WoW_wow_classic_era"
    data-js-option="WoW_wow_classic_anniversary"
    data-js-option="WoW_wow_classic_titan"
  */

  // Do not return here: old HTML debug panels may already exist, but the rest
  // of this injected script still needs to install guides, websocket logic,
  // and the debug tools watcher.

  const VERSION = '26.1120.01';
  const VERSION_HOTSPOT_ID = "battle-version-hotspot";
  const WEBSOCKET_STATUS_INDICATOR_ID = "battle-websocket-status-indicator";
  const RUN_QUEUE_DEBUG_PANEL_ID = "battle-run-queue-debug-panel";
  const WEBSOCKET_PARAMS_DEBUG_TEXTAREA_ID = "battle-websocket-params-debug-textarea";
  const SETVAL_PARAMS_TEXTAREA_ID = "battle-setval-params-textarea";
  const SETVAL_RESULT_TEXTAREA_ID = "battle-setval-result-textarea";
  const DEBUG_INFO_TABS_ID = "battle-debug-info-tabs";
  const DEBUG_INFO_TABS_CONTENT_ID = "battle-debug-info-tabs-content";
  const HTML_OUTPUT_TEXTAREA_ID = "battle-html-output-textarea";
  const DEBUG_PANEL_TOGGLE_ID = "battle-debug-panel-toggle";
  let battleDebugPanelHidden = false;
  // 临时调试功能：改为 false 即可隐藏“手动/自动进入游戏”提示。
  const SHOW_LAUNCH_SOURCE_TOAST = true;
  const TARGET_OPTION_SELECTOR = 'li[data-js-option="WoW_wow_classic_titan"]';
  const PLAY_BUTTON_SELECTOR = "button.play-btn.play-action.has-options";
  const STACKED_CARD_SELECTOR = ".stacked-play-panel .card-item[data-product-group-id]";
  let runSelectionGame = "";
  let runImplicitGameCard = null;
  let runSelectorGroup = "";
  const WINDOW_CLOSE_SELECTOR = ".window-control.window-close";
  const WOW1_SPAN_SELECTOR = "ul > li > span";
  const GAME_VERSION_SELECTOR = "#product-dropdown-menu .play-selector-button, .stacked-play-panel .play-selector-button-wrapper .anchor > button";
  const PLAY_SELECTOR_HEADING_SELECTOR = ".play-selector-heading.heading, .stacked-play-panel .play-selector-button-wrapper .heading";
  const UPDATE_PROGRESS_SELECTOR = "div.progress-bar-container";
  const BATTLETAG_NICKNAME_SELECTOR = ".battletag .nickname";
  const BATTLETAG_DISCRIMINATOR_SELECTOR = ".battletag .discriminator";
  const PHOENIX_GAMES_SERVICE_ID = 13;
  const PHOENIX_PLAY_GAME_METHOD_ID = 102;

  // WebSocket url can be overridden by setting window.__battle_ws_url__ first.
  const DEFAULT_WEBSOCKET_URL =
    window.__battle_ws_url__ || "ws://localhost:5000/ws";

  const CEF_GUIDE_DISABLED_KEY = "cef_guide_disabled";
  const GUIDE_IDS = ["cef-game-version-guide", "cef-play-button-guide"];

  function installBattleDebugTextareaTools() {
    if (window.__battle_debug_textarea_tools_installed__) return;
    window.__battle_debug_textarea_tools_installed__ = true;

    function positionPlayButtonHandlerTextarea(textarea) {
      if (!textarea) return;
      if (textarea.closest("#" + DEBUG_INFO_TABS_CONTENT_ID)) return;

      const panel = document.getElementById("battle-debug-tools-panel");
      const width = Math.min(400, Math.max(260, window.innerWidth - 20));

      textarea.style.width = width + "px";
      textarea.style.right = "auto";
      textarea.style.bottom = "auto";

      if (!panel) {
        textarea.style.left = "50%";
        textarea.style.top = "calc(50% + 36px)";
        textarea.style.transform = "translateX(-50%)";
        return;
      }

      const panelRect = panel.getBoundingClientRect();
      const left = Math.min(
        Math.max(10, panelRect.left),
        Math.max(10, window.innerWidth - width - 10),
      );
      const top = Math.min(
        panelRect.bottom + 8,
        Math.max(10, window.innerHeight - textarea.offsetHeight - 10),
      );

      textarea.style.left = left + "px";
      textarea.style.top = top + "px";
      textarea.style.transform = "none";
    }

    function ensurePlayButtonHandlerTextarea() {
      const textareaId = "battle-play-handler-source-textarea";
      let textarea = document.getElementById(textareaId);

      if (!isBattleDebugMode()) {
        if (textarea && textarea.parentNode) {
          textarea.parentNode.removeChild(textarea);
        }

        return null;
      }

      if (textarea) {
        registerBattleDebugInfoPanel(textarea, "Phoenix 参数");
        positionPlayButtonHandlerTextarea(textarea);
        return textarea;
      }

      if (!document.body) return null;

      textarea = document.createElement("textarea");
      textarea.id = textareaId;
      textarea.readOnly = false;
      textarea.spellcheck = false;
      textarea.placeholder = "Phoenix launch params will appear here.";

      textarea.style.position = "fixed";
      textarea.style.left = "50%";
      textarea.style.top = "calc(50% + 36px)";
      textarea.style.width = "400px";
      textarea.style.height = "220px";
      textarea.style.zIndex = "2147483647";
      textarea.style.boxSizing = "border-box";
      textarea.style.padding = "12px";
      textarea.style.border = "2px solid #e11d2e";
      textarea.style.borderRadius = "6px";
      textarea.style.background = "rgba(10, 12, 18, 0.96)";
      textarea.style.color = "#f8fafc";
      textarea.style.font = "12px/1.45 Consolas, Monaco, monospace";
      textarea.style.whiteSpace = "pre";
      textarea.style.outline = "none";
      textarea.style.resize = "both";
      textarea.style.boxShadow = "0 12px 40px rgba(0, 0, 0, 0.35)";

      document.body.appendChild(textarea);
      registerBattleDebugInfoPanel(textarea, "Phoenix 参数");
      positionPlayButtonHandlerTextarea(textarea);
      return textarea;
    }

    function buildPhoenixDebugPayload() {
      const params = window.getBattlePlayGameParams
        ? window.getBattlePlayGameParams()
        : null;
      const payload = {
        generatedAt: new Date().toISOString(),
        selector: PLAY_BUTTON_SELECTOR,
        params: params,
      };

      if (params) {
        payload.phxSendRpcArgs = {
          serviceId: PHOENIX_GAMES_SERVICE_ID,
          methodId: PHOENIX_PLAY_GAME_METHOD_ID,
          payload: {
            product_group_id: params.gameId,
            account_id: params.accountId,
            region_id: params.regionId,
            telemetry_source: params.telemetrySource || "",
            game_package_id: params.gamePackageId || "",
          },
        };
      }

      return payload;
    }

    function writePlayButtonHandlerInfoToTextarea() {
      const textarea = ensurePlayButtonHandlerTextarea();
      if (!textarea) return null;

      textarea.value = JSON.stringify(buildPhoenixDebugPayload(), null, 2);
      return textarea;
    }

    window.positionPlayButtonHandlerTextarea = positionPlayButtonHandlerTextarea;
    window.refreshPlayButtonHandlerTextarea = writePlayButtonHandlerInfoToTextarea;
    window.writeBattleDebugTextarea = function (text) {
      const textarea = ensurePlayButtonHandlerTextarea();
      if (!textarea) return null;

      textarea.value = String(text == null ? "" : text);
      textarea.focus();
      textarea.select();
      return textarea;
    };

    function runAfterInitialPageLoaded(callback) {
      if (document.readyState === "complete") {
        setTimeout(callback, 1000);
        return;
      }

      window.addEventListener(
        "load",
        function () {
          setTimeout(callback, 1000);
        },
        { once: true },
      );
    }

    runAfterInitialPageLoaded(writePlayButtonHandlerInfoToTextarea);
  }

  installBattleDebugTextareaTools();
  createVersionHotspot();
  startDebugToolsWatcher();
  installWindowCloseConfirmGuard();

  function isBattleDebugMode() {
    if (window.__battle_show_debug_tools__ === false) return false;
    if (window.__battle_show_debug_tools__ === true) return true;
    return String(window.__battle_mode__ || "").toLowerCase() === "debug";
  }

  function removeBattleDebugInfoTabs() {
    const tabs = document.getElementById(DEBUG_INFO_TABS_ID);
    if (tabs) tabs.remove();
  }

  function positionBattleDebugPanelToggle() {
    const tabs = document.getElementById(DEBUG_INFO_TABS_ID);
    const button = document.getElementById(DEBUG_PANEL_TOGGLE_ID);
    if (!tabs || !button) return;
    const buttonWidth = 78;
    const gap = 6;
    const panelWidth = Math.min(760, Math.max(0, window.innerWidth - buttonWidth - gap - 24));
    const groupLeft = Math.max(12, (window.innerWidth - panelWidth - buttonWidth - gap) / 2);
    tabs.style.left = (groupLeft + buttonWidth + gap) + "px";
    tabs.style.width = panelWidth + "px";
    tabs.style.transform = "none";
    button.style.left = groupLeft + "px";
    button.style.top = tabs.style.top;
    button.style.right = "auto";
    button.style.width = buttonWidth + "px";
    button.style.boxSizing = "border-box";
    button.style.textAlign = "center";
  }

  function syncBattleDebugPanelVisibility() {
    const tabs = document.getElementById(DEBUG_INFO_TABS_ID);
    if (tabs) tabs.style.display = battleDebugPanelHidden ? "none" : "flex";
    const button = document.getElementById(DEBUG_PANEL_TOGGLE_ID);
    if (button) {
      button.textContent = battleDebugPanelHidden ? "显示日志" : "隐藏日志";
      button.setAttribute("aria-expanded", battleDebugPanelHidden ? "false" : "true");
    }
    positionBattleDebugPanelToggle();
  }

  function ensureBattleDebugPanelToggle() {
    let button = document.getElementById(DEBUG_PANEL_TOGGLE_ID);
    if (!button) {
      button = document.createElement("button");
      button.id = DEBUG_PANEL_TOGGLE_ID;
      button.type = "button";
      button.setAttribute("aria-controls", DEBUG_INFO_TABS_ID);
      button.style.cssText = "all: initial; position: fixed; top: 80px; left: 12px; z-index: 2147483647; display: block; padding: 7px 12px; border: 1px solid #5865f2; border-radius: 6px; background: #313338; color: #fff; font: 600 12px/18px Arial, sans-serif; cursor: pointer; pointer-events: auto;";
      button.style.setProperty("-webkit-app-region", "no-drag", "important");
      button.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        battleDebugPanelHidden = !battleDebugPanelHidden;
        syncBattleDebugPanelVisibility();
      });
      (document.documentElement || document.body).appendChild(button);
    }
    syncBattleDebugPanelVisibility();
  }

  function ensureBattleDebugInteractionStyle() {
    const id = "battle-debug-interaction-style";
    if (document.getElementById(id)) return;
    const style = document.createElement("style");
    style.id = id;
    // CEF 原生拖拽区不由 z-index 决定，必须显式排除整个调试交互区域。
    style.textContent = "#" + DEBUG_PANEL_TOGGLE_ID + ", #" + DEBUG_INFO_TABS_ID + ", #" + DEBUG_INFO_TABS_ID + " * { -webkit-app-region: no-drag !important; pointer-events: auto !important; }";
    (document.head || document.documentElement).appendChild(style);
  }

  function registerBattleDebugInfoPanel(element, title) {
    if (!element || !isBattleDebugMode() || !document.body) return null;
    ensureBattleDebugInteractionStyle();

    let tabs = document.getElementById(DEBUG_INFO_TABS_ID);
    if (!tabs) {
      tabs = document.createElement("section");
      tabs.id = DEBUG_INFO_TABS_ID;
      tabs.style.cssText = "all: initial; visibility: visible; opacity: 1; pointer-events: auto; isolation: isolate;";
      tabs.style.position = "fixed";
      tabs.style.left = "50%";
      tabs.style.top = "80px";
      tabs.style.bottom = "12px";
      tabs.style.transform = "translateX(-50%)";
      tabs.style.width = "min(760px, calc(100vw - 24px))";
      tabs.style.maxHeight = "calc(100vh - 92px)";
      tabs.style.display = battleDebugPanelHidden ? "none" : "flex";
      tabs.style.flexDirection = "column";
      tabs.style.zIndex = "2147483647";
      tabs.style.boxSizing = "border-box";
      tabs.style.padding = "8px";
      tabs.style.border = "1px solid rgba(255,255,255,.35)";
      tabs.style.borderRadius = "8px";
      tabs.style.background = "rgba(12,14,20,.96)";
      tabs.style.boxShadow = "0 10px 30px rgba(0,0,0,.45)";
      tabs.style.color = "#fff";
      tabs.style.font = "12px/1.4 Consolas, monospace";

      const tabBar = document.createElement("div");
      tabBar.id = "battle-debug-info-tabs-bar";
      tabBar.style.position = "relative";
      tabBar.style.zIndex = "2";
      tabBar.style.flex = "0 0 auto";
      tabBar.style.display = "flex";
      tabBar.style.flexWrap = "wrap";
      tabBar.style.gap = "6px";
      tabBar.style.paddingBottom = "8px";

      const content = document.createElement("div");
      content.id = DEBUG_INFO_TABS_CONTENT_ID;
      content.style.position = "relative";
      content.style.zIndex = "1";
      content.style.isolation = "isolate";
      content.style.flex = "1";
      content.style.minHeight = "0";
      content.style.overflow = "hidden";

      tabs.appendChild(tabBar);
      tabs.appendChild(content);
      (document.documentElement || document.body).appendChild(tabs);
    }

    const content = document.getElementById(DEBUG_INFO_TABS_CONTENT_ID);
    const tabBar = document.getElementById("battle-debug-info-tabs-bar");
    const panelId = "battle-debug-tab-panel-" + element.id;
    let panel = document.getElementById(panelId);
    if (!panel) {
      panel = document.createElement("div");
      panel.id = panelId;
      panel.dataset.debugTabTitle = title;
      panel.style.position = "absolute";
      panel.style.inset = "0";
      panel.style.display = "none";
      panel.style.minHeight = "0";
      panel.style.overflow = "hidden";
      content.appendChild(panel);

      const tabButton = document.createElement("button");
      tabButton.type = "button";
      tabButton.textContent = title;
      tabButton.dataset.panelId = panelId;
      tabButton.style.padding = "6px 10px";
      tabButton.style.border = "1px solid rgba(255,255,255,.45)";
      tabButton.style.borderRadius = "5px";
      tabButton.style.background = "#303744";
      tabButton.style.color = "#fff";
      tabButton.style.font = "600 12px Arial,sans-serif";
      tabButton.style.cursor = "pointer";
      tabButton.style.pointerEvents = "auto";
      tabButton.style.setProperty("-webkit-app-region", "no-drag", "important");
      tabButton.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        Array.prototype.forEach.call(content.children, function (child) {
          child.style.display = child.id === panelId ? "block" : "none";
        });
        Array.prototype.forEach.call(tabBar.children, function (button) {
          button.style.background = button === tabButton ? "#e11d2e" : "#303744";
          button.setAttribute("aria-selected", button === tabButton ? "true" : "false");
        });
        if (element.id === HTML_OUTPUT_TEXTAREA_ID) {
          try {
            outputBattlePageHtmlToTextarea();
          } catch (err) {
            element.value = "HTML 导出失败:\n" + (err && err.stack ? err.stack : String(err));
            console.error("HTML 导出失败:", err);
          }
        }
      });
      if (element.id === SETVAL_PARAMS_TEXTAREA_ID) {
        tabBar.insertBefore(tabButton, tabBar.firstChild);
        // 仅首次创建日志页时默认选中，后续日志刷新不抢走用户的标签。
        tabButton.click();
      } else {
        tabBar.appendChild(tabButton);
      }

      if (content.children.length === 1) {
        panel.style.display = "block";
        tabButton.style.background = "#e11d2e";
        tabButton.setAttribute("aria-selected", "true");
      }
    }

    if (element.parentNode !== panel) panel.appendChild(element);
    element.style.position = "absolute";
    element.style.left = "0";
    element.style.top = "0";
    element.style.right = "0";
    element.style.bottom = "0";
    element.style.transform = "none";
    element.style.width = "100%";
    element.style.height = "100%";
    element.style.minWidth = "0";
    element.style.minHeight = "0";
    element.style.maxWidth = "100%";
    element.style.maxHeight = "100%";
    element.style.overflow = "auto";
    element.style.boxSizing = "border-box";
    element.style.margin = "0";
    element.style.resize = "none";
    element.style.pointerEvents = "auto";
    return panel;
  }

  function isPageFullyLoaded() {
    return document.readyState !== "loading";
  }

  function ensureBattleHtmlTab() {
    let textarea = document.getElementById(HTML_OUTPUT_TEXTAREA_ID);
    if (!textarea) {
      textarea = document.createElement("textarea");
      textarea.id = HTML_OUTPUT_TEXTAREA_ID;
      textarea.readOnly = true;
      textarea.spellcheck = false;
      textarea.title = "HTML 页面源码";
      textarea.placeholder = "点击 HTML 标签获取当前页面源码";
      textarea.style.cssText = "all: initial; display: block; visibility: visible; opacity: 1; pointer-events: auto; padding: 10px; border: 1px solid #45474e; background: #1e1f22; color: #dbdee1; font: 12px/1.5 Consolas, monospace; white-space: pre;";
    }
    registerBattleDebugInfoPanel(textarea, "HTML");
    return textarea;
  }

  function outputBattlePageHtmlToTextarea() {
    const textarea = ensureBattleHtmlTab();
    // 先克隆并清除所有调试 UI，源码不会再次包含自身的 textarea 内容。
    const clonedDoc = document.documentElement.cloneNode(true);
    [
      "battle-debug-tools-panel", DEBUG_INFO_TABS_ID,
      "battle-play-handler-source-textarea", WEBSOCKET_PARAMS_DEBUG_TEXTAREA_ID,
      "battle-version-hotspot", "battle-ws-toast-container", "battle-ws-toast-style",
      "battle-debug-interaction-style", DEBUG_PANEL_TOGGLE_ID,
      "cef-game-version-guide", "cef-play-button-guide", "cef-html-tools-panel",
      "cef-html-output-textarea", "battle-html-output-panel",
    ].forEach(function (id) {
      const node = clonedDoc.querySelector("#" + id);
      if (node && node.parentNode) node.parentNode.removeChild(node);
    });
    textarea.value = "<!DOCTYPE html>\n" + clonedDoc.outerHTML;
    textarea.focus();
    textarea.setSelectionRange(0, 0);
    textarea.scrollTop = 0;
    textarea.scrollLeft = 0;
    return textarea.value;
  }

  function refreshBattleDebugTools() {
    if (!isPageFullyLoaded()) return false;
    // 清理旧版本工具栏和浮层，只保留统一 TAB 容器。
    ["battle-debug-tools-panel", "battle-html-output-panel", "cef-html-tools-panel", "cef-html-output-textarea"].forEach(function (id) {
      const node = document.getElementById(id);
      if (node) node.remove();
    });
    if (!isBattleDebugMode()) {
      removeBattleDebugInfoTabs();
      const toggle = document.getElementById(DEBUG_PANEL_TOGGLE_ID);
      if (toggle) toggle.remove();
      return false;
    }
    window.outputBattlePageHtmlToTextarea = outputBattlePageHtmlToTextarea;
    ensureDebugInfoTabsInitialized();
    ensureBattleHtmlTab();
    ensureBattleDebugPanelToggle();
    return true;
  }

  function ensureDebugInfoTabsInitialized() {
    if (!isBattleDebugMode()) return;

    if (!document.getElementById(SETVAL_PARAMS_TEXTAREA_ID)) {
      writeSetValParamsToTextarea("");
    }

    if (!document.getElementById(WEBSOCKET_PARAMS_DEBUG_TEXTAREA_ID)) {
      const socket = window.battleWebSocket && window.battleWebSocket.getSocket();
      const currentUrl = socket && socket.url ? socket.url : buildBattleWebSocketUrl();
      recordWebSocketDebug("debug view opened", currentUrl, window.battleWebSocket && window.battleWebSocket.getHandshakeDebug());
    }
    if (!document.getElementById(RUN_QUEUE_DEBUG_PANEL_ID)) {
      updateRunQueueDebugPanel();
    }
    if (!document.getElementById(SETVAL_RESULT_TEXTAREA_ID)) {
      const resultTextarea = createSetValResultTextarea();
      if (resultTextarea) resultTextarea.value = "尚未调用 setVal。";
    }
    if (
      !document.getElementById("battle-play-handler-source-textarea") &&
      window.refreshPlayButtonHandlerTextarea
    ) {
      window.refreshPlayButtonHandlerTextarea();
    }
  }

  function startDebugToolsWatcher() {
    if (window.__battle_debug_tools_watcher_started__) return;
    window.__battle_debug_tools_watcher_started__ = true;
    window.addEventListener("resize", positionBattleDebugPanelToggle);

    window.showBattleDebugTools = function () {
      window.__battle_mode__ = "debug";
      window.__battle_show_debug_tools__ = true;
      return refreshBattleDebugTools();
    };

    window.hideBattleDebugTools = function () {
      window.__battle_mode__ = "release";
      window.__battle_show_debug_tools__ = false;
      return refreshBattleDebugTools();
    };

    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () {
        setTimeout(refreshBattleDebugTools, 0);
      });
    }

    window.addEventListener("load", function () {
      setTimeout(refreshBattleDebugTools, 500);
      setTimeout(refreshBattleDebugTools, 1500);
    });

    if (isPageFullyLoaded()) {
      setTimeout(refreshBattleDebugTools, 500);
    }

    setInterval(function () {
      refreshBattleDebugTools();
    }, 1000);
  }


  function showLaunchSourceToast(source, context) {
    if (!SHOW_LAUNCH_SOURCE_TOAST) return;

    const isManual = source === "manual";
    const isZh = isChineseLauncher();
    const details = context
      ? "\ngame: " + String(context.game || "-") +
        "\nsub: " + String(context.sub || "-")
      : "";

    showBattleToast(
      isZh ? "进入游戏方式" : "Game launch source",
      (isZh
        ? isManual ? "用户手动点击" : "命令自动执行"
        : isManual ? "Manual PLAY click" : "Automatic run command") + details,
      isManual ? "info" : "success",
    );
  }

  function encodeUtf8ToBase64(value) {
    const utf8Bytes = encodeURIComponent(String(value)).replace(
      /%([0-9A-F]{2})/g,
      function (_, hex) {
        return String.fromCharCode(parseInt(hex, 16));
      },
    );

    return btoa(utf8Bytes);
  }

  let latestSetValParamsString = "";
  let latestRunRawMessage = "";

  function writeSetValParamsToTextarea(paramsString) {
    let textarea = document.getElementById(SETVAL_PARAMS_TEXTAREA_ID);

    if (!isBattleDebugMode()) {
      if (textarea) textarea.remove();
      latestSetValParamsString = "";
      latestRunRawMessage = "";
      return;
    }

    latestSetValParamsString = String(paramsString);

    if (!textarea) {
      textarea = document.createElement("textarea");
      textarea.id = SETVAL_PARAMS_TEXTAREA_ID;
      textarea.readOnly = true;
      textarea.title = "run命令日志";
      textarea.placeholder = "run 原始消息、setVal 调用和 runexe 命令将在这里显示";
      textarea.style.position = "fixed";
      textarea.style.right = "12px";
      textarea.style.top = "12px";
      textarea.style.width = "min(520px, 42vw)";
      textarea.style.maxWidth = "calc(100vw - 20px)";
      textarea.style.height = "32vh";
      textarea.style.minHeight = "150px";
      textarea.style.maxHeight = "38vh";
      textarea.style.zIndex = "2147483647";
      textarea.style.boxSizing = "border-box";
      textarea.style.padding = "8px";
      textarea.style.color = "#fff";
      textarea.style.background = "rgba(0, 0, 0, 0.82)";
      textarea.style.border = "1px solid rgba(255, 255, 255, 0.4)";
      textarea.style.borderRadius = "6px";
      textarea.style.font = "12px/1.5 Consolas, monospace";
      textarea.style.resize = "both";

      (document.body || document.documentElement).appendChild(textarea);
    }

    registerBattleDebugInfoPanel(textarea, "run命令日志");

    const actualArgument = latestSetValParamsString;
    let base64Argument = "";

    try {
      base64Argument = encodeUtf8ToBase64(actualArgument);
    } catch (err) {
      base64Argument = "Base64 编码失败: " + String(err);
    }

    textarea.value =
      "最近收到的 run 原始消息:\n" + (latestRunRawMessage || "(尚未收到)") +
      "\n\n参数类型: " + typeof actualArgument +
      "\n\n执行记录（setVal / runexe）:\n" + actualArgument +
      "\n\n字符串的可见转义表示:\n" + JSON.stringify(actualArgument) +
      "\n\n执行记录的 Base64 (UTF-8):\n" + base64Argument;
  }

  function writeRunRawMessageToTextarea(rawMessage) {
    if (isBattleDebugMode()) {
      latestRunRawMessage =
        typeof rawMessage === "string"
          ? rawMessage
          : JSON.stringify(rawMessage);
    }

    writeSetValParamsToTextarea(latestSetValParamsString);
  }

  function createSetValResultTextarea() {
    let textarea = document.getElementById(SETVAL_RESULT_TEXTAREA_ID);

    if (!isBattleDebugMode()) {
      if (textarea) textarea.remove();
      return null;
    }

    if (textarea) {
      registerBattleDebugInfoPanel(textarea, "setVal 回读");
      return textarea;
    }

    textarea = document.createElement("textarea");
    textarea.id = SETVAL_RESULT_TEXTAREA_ID;
    textarea.readOnly = true;
    textarea.title = "window.__g.val（setVal 调用 1 秒后）";
    textarea.style.position = "fixed";
    textarea.style.right = "12px";
    textarea.style.top = "calc(32vh + 24px)";
    textarea.style.width = "min(520px, 42vw)";
    textarea.style.maxWidth = "calc(100vw - 20px)";
    textarea.style.height = "min(190px, 24vh)";
    textarea.style.minHeight = "110px";
    textarea.style.zIndex = "2147483647";
    textarea.style.boxSizing = "border-box";
    textarea.style.padding = "8px";
    textarea.style.color = "#fff";
    textarea.style.background = "rgba(18, 44, 28, 0.9)";
    textarea.style.border = "1px solid rgba(80, 220, 120, 0.7)";
    textarea.style.borderRadius = "6px";
    textarea.style.font = "12px/1.5 Consolas, monospace";
    textarea.style.resize = "both";

    (document.body || document.documentElement).appendChild(textarea);
    registerBattleDebugInfoPanel(textarea, "setVal 回读");
    return textarea;
  }

  function showSetValResultAfterDelay() {
    const textarea = createSetValResultTextarea();
    if (!textarea) return;

    textarea.value = "setVal 已调用，等待 1 秒后读取 window.__g.val...";

    setTimeout(function () {
      const value = window.__g ? window.__g.val : undefined;
      const encodedValue = window.__g ? window.__g.val_encoded : undefined;

      function formatValue(currentValue) {
        if (typeof currentValue === "string") return currentValue;
        if (currentValue === undefined) return "undefined";

        try {
          return JSON.stringify(currentValue, null, 2);
        } catch (err) {
          return String(currentValue);
        }
      }

      textarea.value =
        "setVal 调用 1 秒后的 window.__g.val:\n" + formatValue(value) +
        "\n\nwindow.__g.val_encoded:\n" + formatValue(encodedValue);
    }, 1000);
  }

  function removeSetValDebugTextareasOutsideDebugMode() {
    if (isBattleDebugMode()) return;

    [SETVAL_PARAMS_TEXTAREA_ID, SETVAL_RESULT_TEXTAREA_ID].forEach(function (id) {
      const textarea = document.getElementById(id);
      if (textarea) textarea.remove();
    });
  }

  function callSetValForManualPlayClick() {
    const paramsString = 'setVal("task", "")';
    const isZh = isChineseLauncher();
    let succeeded = false;

    writeSetValParamsToTextarea(paramsString);

    try {
      if (!window.__g || typeof window.__g.setVal !== "function") {
        throw new Error("window.__g.setVal is not available");
      }

      window.__g.setVal("task", "");
      succeeded = true;
      showSetValResultAfterDelay();
    } catch (err) {
      console.warn("手动点击 PLAY 时调用 window.__g.setVal 失败:", err);
    }

    if (isBattleDebugMode()) {
      showBattleToast(
        isZh
          ? succeeded ? "手动 setVal 成功" : "手动 setVal 失败"
          : succeeded ? "Manual setVal called" : "Manual setVal failed",
        paramsString,
        succeeded ? "success" : "error",
      );
    }

    return succeeded;
  }

  function isPlayControlDisabled(button) {
    if (!button) return true;
    if (button.disabled || button.matches(":disabled")) return true;
    if (button.closest('[disabled], [aria-disabled="true"], .disabled, .is-disabled, [inert]')) return true;
    // 新布局使用 blz-button，禁用状态可能同时反映在宿主或开放的 Shadow DOM 内。
    return !!(button.shadowRoot && button.shadowRoot.querySelector('button:disabled, button[aria-disabled="true"]'));
  }

  function handleManualPlayButtonEvent(event) {
    const target = event.target;
    const playButton = target && target.closest ? target.closest(PLAY_BUTTON_SELECTOR + ", .play-selector-modal .play-button.primary") : null;
    if (!playButton) return;
    if (isPlayControlDisabled(playButton)) {
      event.preventDefault();
      event.stopPropagation();
      event.stopImmediatePropagation();
      return;
    }
    if (!event.isTrusted) return;
    callSetValForManualPlayClick();
    showLaunchSourceToast("manual");
  }

  function installManualPlayButtonListener() {
    if (window.__battle_manual_play_listener_installed__) return;
    window.__battle_manual_play_listener_installed__ = true;
    document.addEventListener("click", handleManualPlayButtonEvent, true);
  }

  function getWindowCloseConfirmText() {
    const isZh = isChineseLauncher();

    return isZh
      ? "关闭战网后将停止任务计划任务，确定要关闭？"
      : "Closing Battle.net will stop scheduled tasks. Are you sure you want to close?";
  }

  function closeBattleWindowByPhoenix() {
    if (
      window.phoenix &&
      window.phoenix.browser &&
      typeof window.phoenix.browser.closeWindow === "function"
    ) {
      window.phoenix.browser.closeWindow();
      return true;
    }

    showBattleToast(
      isChineseLauncher() ? "无法关闭" : "Cannot close",
      isChineseLauncher()
        ? "未找到 phoenix.browser.closeWindow 接口"
        : "phoenix.browser.closeWindow is unavailable",
      "error",
    );
    return false;
  }

  function handleWindowCloseClick(event) {
    const target = event.target;
    const closeButton =
      target && target.closest ? target.closest(WINDOW_CLOSE_SELECTOR) : null;

    if (!closeButton) return;

    // 先拦截页面自带的关闭逻辑，确认后再调用 Phoenix 关闭窗口接口。
    event.preventDefault();
    event.stopPropagation();

    if (typeof event.stopImmediatePropagation === "function") {
      event.stopImmediatePropagation();
    }

    if (window.confirm(getWindowCloseConfirmText())) {
      closeBattleWindowByPhoenix();
    }
  }

  function installWindowCloseConfirmGuard() {
    if (window.__battle_window_close_confirm_guard_installed__) return;
    window.__battle_window_close_confirm_guard_installed__ = true;

    document.addEventListener("click", handleWindowCloseClick, true);
  }

  /**
   * 判断当前启动器是否为中文界面。
   * 这里通过游戏版本标题判断，中文环境会显示“游戏版本与账号”。
   */
  function isChineseLauncher() {
    const heading = document.querySelector(PLAY_SELECTOR_HEADING_SELECTOR);
    const text = heading
      ? (heading.textContent || "").replace(/\s+/g, "")
      : "";

    return text.indexOf("游戏版本") !== -1;
  }

  function isElementVisible(el) {
    if (!el) return false;

    const rect = el.getBoundingClientRect();
    const style = window.getComputedStyle(el);

    return (
      rect.width > 0 &&
      rect.height > 0 &&
      style.display !== "none" &&
      style.visibility !== "hidden" &&
      style.opacity !== "0"
    );
  }

  function isPlayButtonVisible() {
    return isElementVisible(getCurrentPlayButton());
  }

  function isUpdateProgressVisible() {
    const card = runImplicitGameCard || (runSelectionGame && getStackedGameCard(runSelectionGame));
    const progressEls = (card || document).querySelectorAll(UPDATE_PROGRESS_SELECTOR);

    for (let i = 0; i < progressEls.length; i++) {
      if (isElementVisible(progressEls[i])) return true;
    }

    return false;
  }

  function notifyUpdateProgressAndStop(context) {
    if (!isUpdateProgressVisible()) return false;

    // const payload = {
    //   cmd: "update_in_progress",
    //   pid: getBattleProcessId(),
    //   task: context && context.task ? String(context.task) : "",
    //   context: {
    //     nick: window.__battle_nick__ || window.battleNick || "",
    //     sub: context && context.sub ? String(context.sub) : "",
    //     game: context && context.game ? String(context.game) : "",
    //   },
    // };

    // battleWebSocket.sendJson(payload);
    showWsToast(
      "update in progress",
      "Update progress is visible. Server was notified; launch stopped.",
      "warning",
      "update in progress",
    );
    console.warn("Update progress is visible. Launch stopped:", context);

    return true;
  }

  function createWebSocketStatusIndicator() {
    if (document.getElementById(WEBSOCKET_STATUS_INDICATOR_ID)) return;

    const indicator = document.createElement("div");
    indicator.id = WEBSOCKET_STATUS_INDICATOR_ID;
    indicator.title = "WebSocket disconnected";
    indicator.setAttribute("aria-label", "WebSocket disconnected");
    indicator.style.position = "fixed";
    indicator.style.left = "48px";
    indicator.style.bottom = "14px";
    indicator.style.width = "12px";
    indicator.style.height = "12px";
    indicator.style.borderRadius = "50%";
    indicator.style.zIndex = "2147483647";
    indicator.style.background = "#e53935";
    indicator.style.border = "2px solid rgba(255, 255, 255, 0.9)";
    indicator.style.boxShadow = "0 1px 5px rgba(0, 0, 0, 0.55)";
    indicator.style.boxSizing = "border-box";
    indicator.style.pointerEvents = "none";

    (document.body || document.documentElement).appendChild(indicator);
  }

  function updateWebSocketStatusIndicator(connected) {
    createWebSocketStatusIndicator();

    const indicator = document.getElementById(WEBSOCKET_STATUS_INDICATOR_ID);
    if (!indicator) return;

    const statusText = connected
      ? "WebSocket connected"
      : "WebSocket disconnected";

    indicator.style.background = connected ? "#22c55e" : "#e53935";
    indicator.title = statusText;
    indicator.setAttribute("aria-label", statusText);
  }

  function createVersionHotspot() {
    createWebSocketStatusIndicator();
    if (document.getElementById(VERSION_HOTSPOT_ID)) return;

    const hotspot = document.createElement("div");
    hotspot.id = VERSION_HOTSPOT_ID;
    hotspot.style.position = "fixed";
    hotspot.style.left = "0";
    hotspot.style.bottom = "0";
    hotspot.style.width = "40px";
    hotspot.style.height = "40px";
    hotspot.style.zIndex = "2147483647";
    hotspot.style.background = "transparent";
    hotspot.style.pointerEvents = "auto";

    hotspot.style.setProperty("-webkit-app-region", "no-drag", "important");
    let versionClickCount = 0;
    let lastVersionClickAt = 0;
    hotspot.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      const now = Date.now();
      versionClickCount = now - lastVersionClickAt <= 2000 ? versionClickCount + 1 : 1;
      lastVersionClickAt = now;
      if (versionClickCount >= 10) {
        versionClickCount = 0;
        battleDebugPanelHidden = false;
        window.showBattleDebugTools();
        showBattleToast("DEBUG", "已开启 debug 模式", "success", "battle-version-toast");
        return;
      }
      showBattleToast(
        "VERSION",
        VERSION,
        "info",
        "battle-version-toast",
      );
    });

    (document.body || document.documentElement).appendChild(hotspot);
  }


  function readBattleTag() {
    const nicknameEl = document.querySelector(BATTLETAG_NICKNAME_SELECTOR);
    const discriminatorEl = document.querySelector(
      BATTLETAG_DISCRIMINATOR_SELECTOR,
    );

    const nickname = nicknameEl ? (nicknameEl.textContent || "").trim() : "";
    const discriminator = discriminatorEl
      ? (discriminatorEl.textContent || "").replace(/\s+/g, "")
      : "";

    if (!nickname || !discriminator) return "";
    return nickname + discriminator;
  }

  function saveBattleTagGlobals() {
    const battleTag = readBattleTag();

    const encodedBattleTag = battleTag ? encodeURIComponent(battleTag) : "";

    window.battleNick = battleTag;
    window.battleNickEncoded = encodedBattleTag;
    window.__battle_nick__ = battleTag;
    window.__battle_nick_encoded__ = encodedBattleTag;

    return battleTag;
  }

  function buildBattleWebSocketUrl() {
    const battleTag = saveBattleTagGlobals();
    const encodedBattleTag = window.battleNickEncoded || "";
    const baseUrl = window.__battle_ws_url__ || DEFAULT_WEBSOCKET_URL;
    const processId = getBattleProcessId();
    const params = [];

    if (battleTag) {
      params.push("nick=" + encodedBattleTag);
    }

    params.push("pid=" + encodeURIComponent(String(processId)));

    if (!params.length) return baseUrl;

    const separator = baseUrl.indexOf("?") === -1 ? "?" : "&";
    return baseUrl + separator + params.join("&");
  }

  const websocketDebugRecords = [];
  function positionWebSocketDebugTextarea(textarea) {
    return registerBattleDebugInfoPanel(textarea, "WebSocket");
  }

  function recordWebSocketDebug(eventName, url, detail) {
    if (!isBattleDebugMode()) return;

    const record = {
      time: new Date().toLocaleTimeString(),
      event: eventName,
      url: url || "",
      reconnectMs: window.battleWebSocket &&
        typeof window.battleWebSocket.getReconnectDelay === "function"
        ? window.battleWebSocket.getReconnectDelay()
        : (window.__battle_ws_reconnect_ms__ || 5000),
    };
    if (url) {
      try {
        const parsedUrl = new URL(url, window.location.href);
        record.parameters = {};
        parsedUrl.searchParams.forEach(function (value, key) {
          record.parameters[key] = value;
        });
      } catch (err) {
        record.parameters = "URL 参数解析失败";
      }
    }
    if (detail) record.detail = typeof detail === "object" ? detail : String(detail);
    websocketDebugRecords.push(record);
    if (websocketDebugRecords.length > 30) websocketDebugRecords.shift();

    if (!document.body) return;
    let textarea = document.getElementById(WEBSOCKET_PARAMS_DEBUG_TEXTAREA_ID);
    if (!textarea) {
      textarea = document.createElement("textarea");
      textarea.id = WEBSOCKET_PARAMS_DEBUG_TEXTAREA_ID;
      textarea.readOnly = true;
      textarea.setAttribute("aria-label", "WebSocket connection debug log");
      textarea.style.zIndex = "2147483646";
      textarea.style.boxSizing = "border-box";
      textarea.style.padding = "8px";
      textarea.style.color = "#d9edf7";
      textarea.style.background = "rgba(12, 20, 30, 0.92)";
      textarea.style.border = "1px solid rgba(120, 190, 230, 0.65)";
      textarea.style.borderRadius = "6px";
      textarea.style.font = "11px/1.4 Consolas, monospace";
      textarea.style.textAlign = "left";
      textarea.style.whiteSpace = "pre";
      textarea.style.overflow = "auto";
      document.body.appendChild(textarea);
    }
    positionWebSocketDebugTextarea(textarea);
    textarea.value = "WEBSOCKET CONNECTION DEBUG\n" + websocketDebugRecords.map(function (item) {
      const labels = { connecting: "正在连接", connected: "连接成功", disconnected: "连接断开", "transport failed": "连接失败", "reconnect scheduled": "安排下次连接", "debug view opened": "打开调试面板" };
      const detail = item.detail;
      const lines = ["[" + item.time + "] " + (labels[item.event] || item.event), "连接地址: " + item.url];
      if (detail && typeof detail === "object") {
        lines.push("通讯方式: " + detail.transport);
        if (detail.query) lines.push("握手原始参数:\n" + JSON.stringify(detail.query, null, 2));
        if (detail.plain) lines.push("实际参与加密的" + (detail.protocol === "dynamic-aes" ? " JSON" : " Query") + "（UTF-8）:\n" + detail.plain);
        if (detail.cipher) lines.push("AES 密文的 Base64（仅握手使用）:\n" + detail.cipher);
        if (detail.encoded) lines.push("URL 编码后的 data:\n" + detail.encoded);
        if (detail.error) lines.push("错误: " + detail.error);
        if (detail.transport === "AES 二进制") lines.push(detail.protocol === "dynamic-aes" ? "过程: 原始参数 + url=/ws + ts → JSON → AES-256-CBC/PKCS#7 → Base64 → 一次URL编码 → 随机32字符路径?data=..." : "过程: 原始参数 → Query编码 → AES → Base64 → URL编码 → 固定路径?data=...");
      } else if (detail) lines.push("说明: " + detail);
      return lines.join("\n") + "\n----------------------------------------";
    }).join("\n");
    textarea.scrollTop = textarea.scrollHeight;
  }

  function removeAllCefGuides() {
    GUIDE_IDS.forEach(function (id) {
      const el = document.getElementById(id);
      if (el) el.remove();
    });
  }

  function isCefGuideDisabled() {
    return localStorage.getItem(CEF_GUIDE_DISABLED_KEY) === "1";
  }

  function disableCefGuideForever() {
    localStorage.setItem(CEF_GUIDE_DISABLED_KEY, "1");
    removeAllCefGuides();
  }

  function ensureBattleToastStyle() {
    if (document.getElementById("battle-ws-toast-style")) return;

    const style = document.createElement("style");
    style.id = "battle-ws-toast-style";
    style.textContent = `
      #battle-ws-toast-container {
        position: fixed;
        top: 20px;
        left: 20px;
        z-index: 1000000;
        display: flex;
        flex-direction: column;
        gap: 10px;
        pointer-events: none;
        font-family: "Segoe UI", Arial, sans-serif;
      }

      .battle-ws-toast {
        width: 340px;
        max-width: calc(100vw - 40px);
        padding: 12px 14px;
        color: #fff;
        background: rgba(24, 27, 36, 0.96);
        border: 1px solid rgba(255, 255, 255, 0.18);
        border-left: 5px solid #4da3ff;
        border-radius: 8px;
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
        box-sizing: border-box;
        opacity: 0;
        transform: translateX(-16px);
        transition: opacity 180ms ease, transform 180ms ease;
        pointer-events: auto;
      }

      .battle-ws-toast.is-visible {
        opacity: 1;
        transform: translateX(0);
      }

      .battle-ws-toast--success {
        border-left-color: #36d576;
      }

      .battle-ws-toast--error {
        border-left-color: #ff3a40;
      }

      .battle-ws-toast--warning {
        border-left-color: #ffb02e;
      }

      .battle-ws-toast-title {
        font-size: 14px;
        line-height: 1.3;
        font-weight: 800;
      }

      .battle-ws-toast-message {
        margin-top: 5px;
        font-size: 12px;
        line-height: 1.45;
        color: rgba(255, 255, 255, 0.86);
        white-space: pre-wrap;
        word-break: break-word;
      }
    `;

    (document.head || document.documentElement).appendChild(style);
  }

  function getBattleToastContainer() {
    if (!document.body) return null;

    let container = document.getElementById("battle-ws-toast-container");
    if (container) return container;

    container = document.createElement("div");
    container.id = "battle-ws-toast-container";
    document.body.appendChild(container);

    return container;
  }

  function showBattleToast(title, message, type, toastId) {
    ensureBattleToastStyle();

    const container = getBattleToastContainer();
    if (!container) return;

    const toast = (toastId && document.getElementById(toastId)) || document.createElement("div");
    if (toastId) toast.id = toastId;
    clearTimeout(toast._battleShowTimer);
    clearTimeout(toast._battleHideTimer);
    clearTimeout(toast._battleRemoveTimer);
    toast.textContent = "";
    toast.className = "battle-ws-toast battle-ws-toast--" + (type || "info");

    const titleEl = document.createElement("div");
    titleEl.className = "battle-ws-toast-title";
    titleEl.textContent = title || "Notification";

    const messageEl = document.createElement("div");
    messageEl.className = "battle-ws-toast-message";
    messageEl.textContent = message || "";

    toast.appendChild(titleEl);
    if (message) toast.appendChild(messageEl);
    container.appendChild(toast);

    toast._battleShowTimer = setTimeout(function () {
      toast.classList.add("is-visible");
    }, 20);

    toast._battleHideTimer = setTimeout(function () {
      toast.classList.remove("is-visible");
      toast._battleRemoveTimer = setTimeout(function () {
        if (toast.parentNode) toast.parentNode.removeChild(toast);
      }, 220);
    }, 6000);
  }

  function isBattleReleaseMode() {
    return (
      window.__battle_release_mode__ === true ||
      window.__battle_mode__ === "release"
    );
  }

  function showWsToast(devTitle, devMessage, type, releaseTitle, releaseMessage) {
    if (isBattleReleaseMode()) {
      showBattleToast(releaseTitle || devTitle, releaseMessage || "", type);
      return;
    }

    showBattleToast(devTitle, devMessage, type);
  }

  /**
   * WebSocket */
  const battleWebSocket = (function () {
    const MODES = ['dynamic-aes', 'fixed-aes'];
    const modeCache = new Map();
    let socket = null;
    let currentUrl = DEFAULT_WEBSOCKET_URL;
    let reconnectTimer = null;
    let reconnectDelayMs = window.__battle_ws_reconnect_ms__ || 5000;
    let manuallyClosed = false;
    let generation = 0;
    let connecting = false;
    let activeMode = null;
    let sendQueue = Promise.resolve();
    let receiveQueue = Promise.resolve();
    let aesKey;
    let lastHandshake = null;
    const encoder = new TextEncoder();
    const iv = encoder.encode("405QaEEQe3Q8hw0c");
    async function key() {
      if (!window.crypto || !window.crypto.subtle) throw new Error("AES WebCrypto is unavailable in this CEF context");
      if (!aesKey) aesKey = window.crypto.subtle.importKey("raw", encoder.encode("79ytLH9C3PAAJ2nIseVYwVLxgI7xRYgA"), { name: "AES-CBC" }, false, ["encrypt", "decrypt"]);
      return aesKey;
    }
    async function encrypt(bytes) { return window.crypto.subtle.encrypt({ name: "AES-CBC", iv: iv }, await key(), bytes); }
    async function decrypt(bytes) { return window.crypto.subtle.decrypt({ name: "AES-CBC", iv: iv }, await key(), bytes); }
    function queryEncode(text) {
      return encodeURIComponent(String(text)).replace(/[!'()*]/g, function (c) { return "%" + c.charCodeAt(0).toString(16).toUpperCase(); });
    }

    const usedPaths = new Set();
    function randomHex() {
      for (let attempt=0;attempt<64;attempt++) {
      const bytes = new Uint8Array(16);
      window.crypto.getRandomValues(bytes);
      const value=Array.prototype.map.call(bytes, function (v) { return v.toString(16).padStart(2, '0'); }).join('');
      if(!usedPaths.has(value)){usedPaths.add(value);return value;}
      }
      throw new Error('Cannot generate an unused WebSocket path; handshake not sent');
    }
    async function handshakeUrl(mode) {
      const target = new URL(currentUrl, window.location.href);
      if (!['ws:', 'wss:'].includes(target.protocol)) throw new Error('WebSocket URL must use ws:// or wss://');
      target.searchParams.delete('rid');
      if (!MODES.includes(mode)) throw new Error('/ws requires AES; plaintext handshake blocked');
      const query = {};
      // 保留业务参数名和值，重复参数不能无声覆盖。
      target.searchParams.forEach(function (value, name) {
        if (Object.prototype.hasOwnProperty.call(query,name)) throw new Error('Duplicate WebSocket query parameter: ' + name);
        query[name] = value;
      });
      if (!Object.prototype.hasOwnProperty.call(query,'nick')) query.nick = '';
      if (!Object.prototype.hasOwnProperty.call(query,'pid')) query.pid = '';
      const timestamp = Math.floor(Date.now()/1000);
      if (mode === 'dynamic-aes') {
        target.pathname = '/' + randomHex();
      } else query.ts = timestamp;
      // 新版GET握手加密JSON；只有旧固定AES版保持原来的Query明文格式。
      const plain = mode === 'dynamic-aes' ? JSON.stringify({path:'/ws',args:query,ts:timestamp}) : Object.keys(query).sort().map(function(name){return queryEncode(name)+'='+queryEncode(query[name]);}).join('&');
      const bytes = new Uint8Array(await encrypt(encoder.encode(plain)));
      let binary = '';bytes.forEach(function(v){binary += String.fromCharCode(v);});
      const cipher = btoa(binary), encoded = queryEncode(cipher);
      target.search = '?data=' + encoded;
      return {transport:'AES 二进制',protocol:mode,dynamicRoute:mode==='dynamic-aes',query:query,plain:plain,cipher:cipher,encoded:encoded,url:target.toString()};
    }
    function isConnected(){return socket && socket.readyState === WebSocket.OPEN;}
    function clearReconnectTimer(){if(reconnectTimer)clearTimeout(reconnectTimer);reconnectTimer=null;}
    function scheduleReconnect(){
      if(manuallyClosed || reconnectTimer || connecting || isConnected())return;
      reconnectTimer=setTimeout(function(){reconnectTimer=null;connect();},reconnectDelayMs);
      recordWebSocketDebug('reconnect scheduled',currentUrl,'cached protocol; '+reconnectDelayMs+' ms');
    }
    function failed(error,context){
      if(context.attempt!==generation || manuallyClosed || context.failed)return;
      context.failed=true;connecting=false;updateWebSocketStatusIndicator(false);
      recordWebSocketDebug('transport failed',context.handshake ? context.handshake.url : currentUrl,Object.assign({},context.handshake||{protocol:context.mode},{error:String(error)}));
      const previous=socket;socket=null;++generation;
      if(previous && previous.readyState!==WebSocket.CLOSED)previous.close();
      // 已建立连接后的普通断线保留版本；只在握手失败时尝试其它兼容版本。
      // 不重发任何已发送的业务消息。
      if(!context.opened && context.index+1<context.modes.length){
        if(context.cacheKey)modeCache.delete(context.cacheKey);
        connect(undefined,context.modes,context.index+1);
      }else scheduleReconnect();
    }
    function connect(url,candidates,index){
      if(isConnected() || connecting)return socket;
      if(url)currentUrl=url;
      manuallyClosed=false;clearReconnectTimer();connecting=true;updateWebSocketStatusIndicator(false);
      const context={attempt:++generation,modes:candidates,index:index||0,opened:false,failed:false,cacheKey:null,handshake:null,mode:null};
      (async function(){
        try{
          if(typeof WebSocket==='undefined')throw new Error('WebSocket is unavailable');
          const configured=new URL(currentUrl,window.location.href);
          context.cacheKey=configured.origin+configured.pathname;
          if(!context.modes){const cached=modeCache.get(context.cacheKey);context.modes=cached?[cached].concat(MODES.filter(function(mode){return mode!==cached;})):MODES.slice();}
          context.mode=context.modes[context.index];
          context.handshake=await handshakeUrl(context.mode);
          if(context.attempt!==generation || manuallyClosed)return;
          lastHandshake=context.handshake;
          recordWebSocketDebug('connecting',context.handshake.url,context.handshake);
          const ws=new WebSocket(context.handshake.url);activeMode=context.mode;socket=ws;ws.binaryType='arraybuffer';
          sendQueue=Promise.resolve();receiveQueue=Promise.resolve();
          ws.addEventListener('open',function(){
            if(context.attempt!==generation)return;
            context.opened=true;connecting=false;activeMode=context.mode;
            modeCache.set(context.cacheKey,context.mode);clearReconnectTimer();updateWebSocketStatusIndicator(true);
            recordWebSocketDebug('connected',context.handshake.url,context.handshake);
          });
          ws.addEventListener('close',function(){
            if(context.attempt!==generation)return;
            recordWebSocketDebug('disconnected',context.handshake.url,context.handshake);
            failed(new Error('WebSocket connection closed'),context);
          });
          ws.addEventListener('error',function(){failed(new Error('WebSocket connection error'),context);});
          ws.addEventListener('message',function(event){
            if(context.attempt!==generation || manuallyClosed)return;
            receiveQueue=receiveQueue.then(async function(){
              if(context.attempt!==generation || manuallyClosed)return;
              let data=event.data;
              // /ws只允许AES二进制密文，明文帧不能交给业务处理。
              if(data instanceof Blob)data=await data.arrayBuffer();
              if(!(data instanceof ArrayBuffer))throw new Error('Encrypted WebSocket requires Binary messages');
              data=new TextDecoder('utf-8',{fatal:true}).decode(await decrypt(data));JSON.parse(data);
              if(context.attempt===generation && !manuallyClosed)handleWebSocketMessage(data);
            }).catch(function(error){recordWebSocketDebug('receive failed',context.handshake.url,String(error));});
          });
        }catch(error){
          // URL本身不合法时也必须明确失败，不能假造其它目标。
          if(!context.modes)context.modes=MODES.slice();
          failed(error,context);
        }
      })();return socket;
    }
    function disconnect(code,reason){
      manuallyClosed=true;++generation;connecting=false;clearReconnectTimer();
      const ws=socket;socket=null;if(ws)ws.close(code||1000,reason||'disconnect');updateWebSocketStatusIndicator(false);
    }
    function sendJson(data){
      if(!isConnected())return false;
      const ws=socket,attempt=generation,mode=activeMode;
      const payload=typeof data==='string'?data:JSON.stringify(data);
      if(!MODES.includes(mode)){recordWebSocketDebug('send failed',currentUrl,'/ws requires AES; plaintext message blocked');return false;}
      sendQueue=sendQueue.then(async function(){
        const bytes=await encrypt(encoder.encode(payload));
        if(attempt!==generation || ws!==socket || ws.readyState!==WebSocket.OPEN)throw new Error('WebSocket changed before encrypted send');
        ws.send(bytes);
      }).catch(function(error){recordWebSocketDebug('send failed',currentUrl,String(error));});return true;
    }
    return {connect:connect,disconnect:disconnect,sendJson:sendJson,isConnected:isConnected,
      setReconnectDelay:function(ms){const value=Number(ms);if(Number.isFinite(value)&&value>0)reconnectDelayMs=value;},
      getReconnectDelay:function(){return reconnectDelayMs;},getSocket:function(){return socket;},getHandshakeDebug:function(){return lastHandshake;}};
  })();

  window.battleWebSocket = battleWebSocket;

  const PD_RESPONSE_TIMEOUT_MS = window.__battle_pd_timeout_ms__ || 10000;
  let pendingPdResponse = null;

  function getBattleProcessId() {
    return window.__g && window.__g.process_id !== undefined
      ? window.__g.process_id
      : "";
  }

  function clearPendingPdResponse() {
    if (!pendingPdResponse) return;

    const pending = pendingPdResponse;
    pendingPdResponse = null;
    clearTimeout(pending.timer);
    pending.resolve(false, null);
  }

  function finishPendingPdResponse(success, message) {
    if (!pendingPdResponse) return false;

    const pending = pendingPdResponse;
    pendingPdResponse = null;
    clearTimeout(pending.timer);
    pending.resolve(success, message);
    return true;
  }

  function handlePdResponse(message) {
    if (!pendingPdResponse || !message || typeof message !== "object") {
      return false;
    }

    const hasPdResult =
      Object.prototype.hasOwnProperty.call(message, "code") ||
      Object.prototype.hasOwnProperty.call(message, "description");

    if (!hasPdResult) return false;

    const success =
      message.code === "" && String(message.description || "").toLowerCase() === "success";

    finishPendingPdResponse(success, message);
    return true;
  }

  function sendPdAndWait(task) {
    clearPendingPdResponse();

    const payload = {
      cmd: "pd",
      pid: getBattleProcessId(),
      task: task,
    };

    return new Promise(function (resolve) {
      pendingPdResponse = {
        resolve: resolve,
        timer: setTimeout(function () {
          finishPendingPdResponse(false, null);
        }, PD_RESPONSE_TIMEOUT_MS),
      };

      if (!battleWebSocket.sendJson(payload)) {
        finishPendingPdResponse(false, null);
      }
    });
  }
  /**
   * 注入引导层样式。
   * 注意：下面 CSS 数值保留原样，只整理缩进，避免影响现有视觉效果。
   */
  function ensureCefGuideStyle() {
    if (document.getElementById("cef-common-guide-style")) return;

    const style = document.createElement("style");
    style.id = "cef-common-guide-style";
    style.textContent = `
    @keyframes cefGuidePulse {
      0% {
        box-shadow: inset 0 0 0 4px #ff3037,
                    0 0 0 0 rgba(255, 48, 55, 0.45),
                    0 0 20px rgba(255, 48, 55, 0.55);
      }
      70% {
        box-shadow: inset 0 0 0 4px #ff3037,
                    0 0 0 12px rgba(255, 48, 55, 0),
                    0 0 26px rgba(255, 48, 55, 0.75);
      }
      100% {
        box-shadow: inset 0 0 0 4px #ff3037,
                    0 0 0 0 rgba(255, 48, 55, 0),
                    0 0 20px rgba(255, 48, 55, 0.55);
      }
    }

    .cef-common-guide {
      position: fixed;
      inset: 0;
      z-index: 999998;
      pointer-events: none;
      font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
    }

    .cef-common-guide .cef-guide-close {
      margin-left: auto;
      padding: 5px 8px;
      color: #fff;
      background: rgba(0, 0, 0, 0.18);
      border: 1px solid rgba(255, 255, 255, 0.55);
      border-radius: 6px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
      pointer-events: auto;
      white-space: nowrap;
    }

    .cef-common-guide .cef-guide-close:hover {
      background: rgba(0, 0, 0, 0.3);
    }

    .cef-common-guide .cef-guide-highlight {
      position: fixed;
      box-sizing: border-box;
      border-radius: 0;
      background: rgba(255, 48, 55, 0.05);
      animation: cefGuidePulse 1.4s ease-out infinite;
    }

    .cef-common-guide .cef-guide-bubble {
      position: fixed;
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 0 18px;
      color: #fff;
      background:
        linear-gradient(180deg, rgba(255, 255, 255, 0.16), transparent 48%),
        linear-gradient(135deg, #ff3a40 0%, #f0222b 58%, #cb1f27 100%);
      border: 1px solid rgba(255, 255, 255, 0.82);
      border-radius: 9px;
      box-shadow: 0 13px 26px rgba(255, 48, 55, 0.22);
      box-sizing: border-box;
      pointer-events: auto;
    }

    .cef-common-guide .cef-guide-bubble::before {
      content: "";
      position: absolute;
      left: -14px;
      top: 50%;
      width: 0;
      height: 0;
      border-top: 8px solid transparent;
      border-bottom: 8px solid transparent;
      border-right: 14px solid #ff3a40;
      transform: translateY(-50%);
      filter: drop-shadow(-1px 0 0 rgba(255, 255, 255, 0.85));
    }

    .cef-common-guide .cef-guide-step {
      width: 28px;
      height: 28px;
      flex: 0 0 auto;
      display: grid;
      place-items: center;
      border-radius: 999px;
      background: #fff;
      color: #e71f29;
      font-size: 17px;
      font-weight: 900;
      line-height: 1;
      box-shadow: 0 5px 14px rgba(0, 0, 0, 0.18);
    }

    .cef-common-guide .cef-guide-text {
      color: #fff;
      font-size: 18px;
      line-height: 1.25;
      font-weight: 800;
      white-space: nowrap;
      text-shadow: 0 1px 0 rgba(0, 0, 0, 0.15);
    }

    .cef-common-guide .cef-guide-text-zh {
      font-size: 18px;
    }

    .cef-common-guide .cef-guide-text-en {
      font-size: 15px;
    }
  `;

    document.head.appendChild(style);
  }

  function stopBubbleClickThrough(bubble) {
    bubble.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
    });
  }

  function createDisableGuideButton() {
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "cef-guide-close";
    closeBtn.textContent = isChineseLauncher() ? "不再显示" : "Don't show";

    closeBtn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      disableCefGuideForever();
    });

    return closeBtn;
  }

  function createGuideText(config) {
    const isZh = isChineseLauncher();
    const text = document.createElement("div");

    text.className = isZh
      ? "cef-guide-text cef-guide-text-zh"
      : "cef-guide-text cef-guide-text-en";
    text.textContent = isZh ? config.zhText : config.enText;

    return text;
  }

  /**
   * 创建单个引导层。
   * config.alignLeftToGuideId 用于让第二个提示框左侧对齐第一个提示框。
   */
  function createCefGuide(config) {
    if (isCefGuideDisabled()) return;

    ensureCefGuideStyle();

    const target = document.querySelector(config.selector);
    if (!target) {
      console.warn("未找到引导目标:", config.selector);
      return;
    }

    const oldGuide = document.getElementById(config.id);
    if (oldGuide) oldGuide.remove();

    const guide = document.createElement("div");
    guide.id = config.id;
    guide.className = "cef-common-guide";

    const highlight = document.createElement("div");
    highlight.className = "cef-guide-highlight";

    const bubble = document.createElement("div");
    bubble.className = "cef-guide-bubble";
    bubble.style.pointerEvents = "auto";
    stopBubbleClickThrough(bubble);

    const step = document.createElement("div");
    step.className = "cef-guide-step";
    step.textContent = String(config.step);

    bubble.appendChild(step);
    bubble.appendChild(createGuideText(config));

    if (config.showDisableButton) {
      bubble.appendChild(createDisableGuideButton());
    }

    guide.appendChild(highlight);
    guide.appendChild(bubble);
    document.body.appendChild(guide);

    function updateGuidePosition() {
      const rect = target.getBoundingClientRect();

      highlight.style.left = rect.left + "px";
      highlight.style.top = rect.top + "px";
      highlight.style.width = rect.width + "px";
      highlight.style.height = rect.height + "px";

      const bubbleWidth = config.bubbleWidth || 300;
      const bubbleHeight = config.bubbleHeight || 74;
      const gap = config.gap == null ? 24 : config.gap;
      const offsetX = config.offsetX || 0;
      const offsetY = config.offsetY || 0;

      let bubbleLeft = rect.right + gap + offsetX;

      // 提示框垂直中心对齐目标组件中心，三角箭头自然对准目标中线。
      let bubbleTop = rect.top + rect.height / 2 - bubbleHeight / 2 + offsetY;

      if (config.alignLeftToGuideId) {
        const refGuide = document.getElementById(config.alignLeftToGuideId);
        const refBubble = refGuide
          ? refGuide.querySelector(".cef-guide-bubble")
          : null;

        if (refBubble) {
          bubbleLeft = refBubble.getBoundingClientRect().left;
        }
      } else if (bubbleLeft + bubbleWidth > window.innerWidth - 8) {
        bubbleLeft = window.innerWidth - bubbleWidth - 8;
      }

      if (bubbleTop < 8) bubbleTop = 8;
      if (bubbleTop + bubbleHeight > window.innerHeight - 8) {
        bubbleTop = window.innerHeight - bubbleHeight - 8;
      }

      bubble.style.left = bubbleLeft + "px";
      bubble.style.top = bubbleTop + "px";
      bubble.style.width = bubbleWidth + "px";
      bubble.style.height = bubbleHeight + "px";
    }

    updateGuidePosition();

    window.addEventListener("resize", updateGuidePosition);
    window.addEventListener("scroll", updateGuidePosition, true);

    target.addEventListener(
      "click",
      function () {
        // 当前需求：点击目标组件后不隐藏引导。
        // 如需恢复点击后隐藏，可在这里 remove guide 并解绑监听。
      },
      { once: true },
    );
  }

  function createGameVersionGuide() {
    if (!isPlayButtonVisible()) {
      removeAllCefGuides();
      return;
    }

    createCefGuide({
      id: "cef-game-version-guide",
      selector: GAME_VERSION_SELECTOR,
      step: 1,
      zhText: "请选择游戏版本",
      enText: "Please select a game version",
      bubbleWidth: 300,
      bubbleHeight: 45,
      gap: 24,
    });
  }

  function createPlayButtonGuide() {
    createCefGuide({
      id: "cef-play-button-guide",
      selector: PLAY_BUTTON_SELECTOR,
      step: 2,
      zhText: "点击这里启动",
      enText: "Click here to launch",
      bubbleWidth: 300,
      bubbleHeight: 50,
      showDisableButton: true,
      gap: 24,
      alignLeftToGuideId: "cef-game-version-guide",
    });
  }

  let cefGuideVisibilityTimer = null;
  let cefGuideVisibleState = false;
  /**
   * 用户切换页面或标签时，启动按钮可能消失。
   * 这里轮询处理：按钮出现则显示引导，按钮消失则隐藏引导。
   */
  function startCefGuideVisibilityWatcher() {
    if (cefGuideVisibilityTimer) return;

    function checkGuideVisibility() {
      if (isCefGuideDisabled()) {
        removeAllCefGuides();
        cefGuideVisibleState = false;
        return;
      }

      const shouldShow = isPlayButtonVisible();

      if (shouldShow && !cefGuideVisibleState) {
        // createGameVersionGuide();
        // createPlayButtonGuide();
        cefGuideVisibleState = true;
        return;
      }

      if (!shouldShow && cefGuideVisibleState) {
        removeAllCefGuides();
        cefGuideVisibleState = false;
      }
    }

    checkGuideVisibility();
    cefGuideVisibilityTimer = setInterval(checkGuideVisibility, 500);
  }

  function simulateClick(el) {
    if (!el) return false;

    el.scrollIntoView({
      block: "center",
      inline: "center",
    });

    const eventOptions = {
      bubbles: true,
      cancelable: true,
      view: window,
    };

    el.dispatchEvent(new MouseEvent("mouseover", eventOptions));
    el.dispatchEvent(new MouseEvent("mousedown", eventOptions));
    el.dispatchEvent(new MouseEvent("mouseup", eventOptions));
    el.dispatchEvent(new MouseEvent("click", eventOptions));
    // alert('点击完成')
    return true;
  }

  function getVisibleStackedCards() {
    return Array.prototype.slice.call(document.querySelectorAll(STACKED_CARD_SELECTOR)).filter(isElementVisible);
  }

  function isStackedPlayLayout() {
    return getVisibleStackedCards().length > 0;
  }

  function getStackedGameCard(game) {
    const cards = getVisibleStackedCards();
    if (!cards.length) return null;
    const name = String(game || "").toLowerCase();
    let group = "";
    if (name === "retail" || name === "wow") group = "WoW";
    else if (name === "wowf" || name === "wow_forever" || name === "wow_forever_beta") group = "WoWF";
    else if (name.indexOf("wow_classic") === 0) group = "WoWC";
    else group = String(game || "");
    return cards.find(function (card) { return card.getAttribute("data-product-group-id") === group; }) || null;
  }

  function getCurrentPlayButton() {
    if(runImplicitGameCard)return runImplicitGameCard.querySelector(PLAY_BUTTON_SELECTOR);
    if (runSelectionGame && isStackedPlayLayout()) {
      const card = getStackedGameCard(runSelectionGame);
      return card ? card.querySelector(PLAY_BUTTON_SELECTOR) : null;
    }
    const buttons = Array.prototype.slice.call(document.querySelectorAll(PLAY_BUTTON_SELECTOR));
    return buttons.find(isElementVisible) || buttons[0] || null;
  }

  function getCardSelectorButton(card) {
    return card && card.querySelector(".play-selector-button-wrapper .anchor > button");
  }

  function normalizeVersionLabel(text) {
    return String(text || "").replace(/[“”"《》\s]/g, "").toLowerCase();
  }

  function getGameVersionAliases(game) {
    const aliases = {
      retail: ["至暗之夜", "midnight", "地心之战", "the war within"],
      wow_classic: ["熊猫人之谜", "mists of pandaria classic", "mists of pandaria"],
      wow_classic_era: ["经典旧世", "旧世经典服务器", "魔兽世界（经典怀旧服）", "classic era"],
      wow_classic_anniversary: ["燃烧的远征周年纪念", "burning crusade classic anniversary"],
      wow_classic_titan: ["泰坦重铸"],
      wowf: ["魔兽世界：无限", "world of warcraft: forever"],
      wow_forever: ["魔兽世界：无限——Beta测试", "world of warcraft: forever beta"],
    };
    const name = String(game || "").toLowerCase();
    const key = name === "wow" ? "retail" : name === "wow_forever_beta" ? "wow_forever" : name;
    const custom = window.__battle_game_labels__ && window.__battle_game_labels__[game];
    return (custom ? (Array.isArray(custom) ? custom : [custom]) : aliases[key] || []).map(normalizeVersionLabel);
  }

  function getCardSelectorModal(card) {
    const group = card.getAttribute("data-product-group-id");
    const product = card.querySelector(".play-selector-button-wrapper .product-name");
    return Array.prototype.slice.call(document.querySelectorAll(".play-selector-modal.current")).find(function (modal) {
      if (!isElementVisible(modal)) return false;
      if (runSelectorGroup) return runSelectorGroup === group;
      const selected = modal.querySelector("button.card[aria-pressed=true] .card-name, button.card--selected .card-name");
      return selected && product && normalizeVersionLabel(selected.textContent) === normalizeVersionLabel(product.textContent);
    }) || null;
  }

  function getCardOptionRoots(card) {
    const roots = [card];
    const button = getCardSelectorButton(card);
    const ids = button && button.getAttribute("aria-controls");
    if (ids) ids.split(/\s+/).forEach(function (id) {
      const menu = document.getElementById(id);
      if (menu) roots.push(menu);
    });
    const modal = getCardSelectorModal(card);
    if (modal) roots.push(modal);
    return roots;
  }

  function selectedStackedVersionMatches(card, game) {
    const product = card.querySelector(".play-selector-button-wrapper .product-name");
    return !!product && getGameVersionAliases(game).indexOf(normalizeVersionLabel(product.textContent)) !== -1;
  }

  async function waitForCardOption(findOption, card, accountOptions) {
    let option = findOption();
    if (option && (!option.closest(".play-selector-modal") || isElementVisible(option))) return option;
    let modal = getCardSelectorModal(card);
    if (!modal) {
      const other = document.querySelector(".play-selector-modal.current");
      if (other && isElementVisible(other)) {
        const close = other.querySelector(".close-btn");
        if (!close) throw new Error("无法关闭其他游戏的版本弹窗");
        simulateClick(close);
        await sleep(200);
        if (isElementVisible(other) && other.isConnected) throw new Error("其他游戏的版本弹窗仍然打开");
      }
      const button = getCardSelectorButton(card);
      if (!button) return null;
      runSelectorGroup = card.getAttribute("data-product-group-id");
      simulateClick(button);
    }
    let accountMenuOpened = false;
    for (let i = 0; i < 20; i++) {
      await sleep(100);
      modal = getCardSelectorModal(card);
      option = findOption();
      if (option && (!option.closest(".play-selector-modal") || isElementVisible(option))) return option;
      if (accountOptions && modal && !accountMenuOpened) {
        const accountButton = modal.querySelector(".account-dropdown .account-button");
        if (accountButton) {
          simulateClick(accountButton);
          accountMenuOpened = true;
        }
      }
    }
    return null;
  }

  async function finishCardSelector(card) {
    const modal = getCardSelectorModal(card);
    if (!modal) { runSelectorGroup = ""; return; }
    const done = modal.querySelector(".modal-dialog-footer blz-button.secondary, .modal-dialog-footer button.secondary");
    if (!done) throw new Error("版本弹窗缺少完成按钮，停止自动启动");
    simulateClick(done);
    for (let i = 0; i < 20; i++) {
      await sleep(100);
      if (!modal.isConnected || !isElementVisible(modal)) {
        runSelectorGroup = "";
        return;
      }
    }
    throw new Error("版本/账号弹窗未关闭，停止自动启动");
  }

  async function prepareRunGameSelection(game) {
    if(!game){
      if(isStackedPlayLayout()){const cards=getVisibleStackedCards();if(cards.length!==1)throw new Error('未指定game且有多个游戏卡片，请指定游戏标识');runImplicitGameCard=cards[0];}
      return;
    }
    if (!isStackedPlayLayout()) return;
    const card = getStackedGameCard(game);
    if (!card) throw new Error("新布局找不到目标游戏卡片: " + game);
    const existingModal = document.querySelector(".play-selector-modal.current");
    if (existingModal && isElementVisible(existingModal) && !getCardSelectorModal(card)) {
      const close = existingModal.querySelector(".close-btn");
      if (!close) throw new Error("无法关闭其他游戏的版本弹窗");
      simulateClick(close);
      await sleep(200);
      if (existingModal.isConnected && isElementVisible(existingModal)) throw new Error("其他游戏的版本弹窗仍然打开");
    }
    if (selectedStackedVersionMatches(card, game) && !getCardSelectorModal(card)) return;
    const option = await waitForCardOption(function () { return findGameOptionLi(game); }, card);
    if (!option) throw new Error("新布局版本菜单没有目标版本: " + game);
    simulateClick(option);
    await finishCardSelector(card);
    await sleep(500);
  }

  function findPlayButtonVueInstance() {
    const playButton = getCurrentPlayButton();
    let node = playButton;

    while (node) {
      if (node.__vue__ && typeof node.__vue__.onPlayBtnClick === "function") {
        return node.__vue__;
      }

      if (node.__vue__ && node.__vue__.$parent) {
        let parent = node.__vue__.$parent;

        while (parent) {
          if (typeof parent.onPlayBtnClick === "function") {
            return parent;
          }

          parent = parent.$parent;
        }
      }

      node = node.parentElement;
    }

    return null;
  }

  // 从 PLAY 按钮所属的 Vue 实例读取启动参数，也允许调用方用 overrides 手动覆盖。
  function getBattlePlayGameParams(overrides) {
    const vueInstance = findPlayButtonVueInstance();
    const params = Object.assign(
      {
        gameId: "",
        accountId: "",
        regionId: "",
        telemetrySource: "",
        gamePackageId: "",
      },
      overrides || {},
    );

    if (vueInstance) {
      params.gameId = params.gameId || vueInstance.gameId || "";
      params.accountId = params.accountId || vueInstance.accountId || "";
      params.regionId = params.regionId || vueInstance.regionId || "";
      params.gamePackageId = params.gamePackageId || vueInstance.gamePackageId || "";
    }

    return params;
  }

  // 首选方式：调用战网页面已经暴露的 phoenix.games.playGame API。
  function launchByPhoenixPlayGame(params) {
    if (
      window.phoenix &&
      window.phoenix.games &&
      typeof window.phoenix.games.playGame === "function"
    ) {
      window.phoenix.games.playGame(
        params.gameId,
        params.accountId,
        params.regionId,
        params.telemetrySource || "",
        params.gamePackageId || "",
      );
      return true;
    }

    return false;
  }

  // 备用方式：直接调用底层 RPC。serviceId/methodId 对应 GamesService.PlayGame。
  function launchByPhoenixRpc(params) {
    if (typeof window.phxSendRpc !== "function") return false;

    window.phxSendRpc({
      serviceId: PHOENIX_GAMES_SERVICE_ID,
      methodId: PHOENIX_PLAY_GAME_METHOD_ID,
      payload: {
        product_group_id: params.gameId,
        account_id: params.accountId,
        region_id: params.regionId,
        telemetry_source: params.telemetrySource || "",
        game_package_id: params.gamePackageId || "",
      },
    });

    return true;
  }

  // 对外统一启动入口：先走 phoenix.games.playGame，失败时再 fallback 到 window.phxSendRpc。
  function playGameByPhoenix(overrides) {
    const params = getBattlePlayGameParams(overrides);

    if (!params.gameId || !params.accountId || !params.regionId) {
      const reason = "Missing phoenix playGame params: " + JSON.stringify(params);
      console.warn(reason);
      return {
        ok: false,
        method: "",
        params: params,
        error: reason,
      };
    }

    try {
      if (launchByPhoenixPlayGame(params)) {
        console.log("phoenix.games.playGame called:", params);
        return {
          ok: true,
          method: "phoenix.games.playGame",
          params: params,
        };
      }

      if (launchByPhoenixRpc(params)) {
        console.log("window.phxSendRpc PlayGame called:", params);
        return {
          ok: true,
          method: "window.phxSendRpc",
          params: params,
        };
      }

      return {
        ok: false,
        method: "",
        params: params,
        error: "phoenix.games.playGame and window.phxSendRpc are unavailable",
      };
    } catch (err) {
      console.error("PlayGame call failed:", err);
      return {
        ok: false,
        method: "",
        params: params,
        error: err && err.stack ? err.stack : String(err),
      };
    }
  }

  window.getBattlePlayGameParams = getBattlePlayGameParams;
  window.playGameByPhoenix = playGameByPhoenix;
  window.battlePlayGame = playGameByPhoenix;

  function sleep(ms) {
    return new Promise(function (resolve) {
      setTimeout(resolve, ms);
    });
  }

  function escapeAttributeValue(value) {
    return String(value).replace(/\\/g, "\\\\").replace(/"/g, '\\"');
  }

  function findGameOptionLi(game) {
    const gameName = (game || "").trim();
    if (!gameName) return null;

    const optionValue = "WoW_" + gameName;
    const selector =
      '[data-js-option="' + escapeAttributeValue(optionValue) + '"], [data-game-code="' + escapeAttributeValue(gameName) + '"]';

    const card = runImplicitGameCard || (runSelectionGame && getStackedGameCard(runSelectionGame));
    if (card) {
      const roots = getCardOptionRoots(card);
      for (let i = 0; i < roots.length; i++) {
        const option = roots[i].querySelector(selector);
        if (option) return option;
      }
      const modal = getCardSelectorModal(card);
      if (modal) {
        const aliases = getGameVersionAliases(game);
        const options = Array.prototype.slice.call(modal.querySelectorAll(".card-grid button.card"));
        return options.find(function (button) {
          const label = button.querySelector(".card-name, .card-art-name");
          return !button.disabled && label && aliases.indexOf(normalizeVersionLabel(label.textContent)) !== -1;
        }) || null;
      }
      return null;
    }
    return document.querySelector(selector);
  }

  function findWow1Li(sub, region) {
    const subText = (sub || "").trim();
    if (!subText) return null;
    const regionText = region == null ? "" : String(region).trim();
    const card = runImplicitGameCard || (runSelectionGame && getStackedGameCard(runSelectionGame));
    const roots = card ? getCardOptionRoots(card) : [document];
    const spans = [];
    roots.forEach(function (root) {
      Array.prototype.forEach.call(root.querySelectorAll("ul > li > span, [role=option], [role=menuitem]"), function (node) { spans.push(node); });
    });
    const candidates = [];

    for (let i = 0; i < spans.length; i++) {
      const span = spans[i];
      const option = span.closest("li, [role=option], [role=menuitem]");
      const ariaLabel = option
        ? (option.getAttribute("aria-label") || "").trim()
        : "";
      const text = (span.textContent || "").replace(/\s+/g, " ").trim();
      const label = card ? (ariaLabel || text).split(" - ")[0].trim() : ariaLabel || text;
      let optionRegion = null;

      if (label === subText) {
        optionRegion = "";
      } else {
        const regionPrefix = subText + " (";
        if (label.indexOf(regionPrefix) === 0 && label.endsWith(")")) {
          optionRegion = label.slice(regionPrefix.length, -1).trim();
        }
      }

      if (optionRegion !== null) {
        const candidate = option || span;
        if (candidates.every(function (item) { return item.option !== candidate; })) {
          candidates.push({ option: candidate, region: optionRegion });
        }
      }
    }

    if (candidates.length === 0) return null;
    if (candidates.length === 1 || !regionText) return candidates[0].option;

    const regionCandidate = candidates.find(function (item) {
      return item.region === regionText;
    });
    return regionCandidate ? regionCandidate.option : null;
  }

  function isPlayButtonEnabled() {
    return !isPlayControlDisabled(getCurrentPlayButton());
  }

  function getPlayButtonDebugState() {
    const playButton = getCurrentPlayButton();
    if (!playButton) return "不存在";
    return isPlayButtonEnabled() ? "可用" : "禁用";
  }

  function formatRunContextForDebug(context) {
    const value = context || {};
    return (
      "task=" + String(value.task || "-") +
      ", game=" + String(value.game || "-") +
      ", sub=" + String(value.sub || "-") +
      ", region=" + String(value.region || "-")
    );
  }

  function createRunQueueDebugPanel() {
    let panel = document.getElementById(RUN_QUEUE_DEBUG_PANEL_ID);

    if (!isBattleDebugMode()) {
      if (panel) panel.remove();
      return null;
    }

    if (panel) {
      registerBattleDebugInfoPanel(panel, "RUN QUEUE");
      return panel;
    }

    panel = document.createElement("pre");
    panel.id = RUN_QUEUE_DEBUG_PANEL_ID;
    panel.style.position = "fixed";
    panel.style.left = "50%";
    panel.style.bottom = "52px";
    panel.style.transform = "translateX(-50%)";
    panel.style.zIndex = "2147483647";
    panel.style.width = "min(460px, calc(42vw - 24px))";
    panel.style.maxWidth = "calc(100vw - 24px)";
    panel.style.maxHeight = "40vh";
    panel.style.overflow = "hidden";
    panel.style.margin = "0";
    panel.style.padding = "8px 10px";
    panel.style.color = "#fff";
    panel.style.background = "rgba(0, 0, 0, 0.82)";
    panel.style.border = "1px solid rgba(255, 255, 255, 0.35)";
    panel.style.borderRadius = "6px";
    panel.style.boxShadow = "0 2px 10px rgba(0, 0, 0, 0.45)";
    panel.style.font = "12px/1.5 Consolas, monospace";
    panel.style.whiteSpace = "pre-wrap";
    panel.style.wordBreak = "break-all";
    panel.style.pointerEvents = "none";

    (document.body || document.documentElement).appendChild(panel);
    registerBattleDebugInfoPanel(panel, "RUN QUEUE");
    return panel;
  }

  function updateRunQueueDebugPanel() {
    const panel = createRunQueueDebugPanel();
    if (!panel) return;

    const lines = [
      "RUN QUEUE DEBUG",
      "累计收到: " + receivedRunCommandCount,
      "正在执行: " + (activeRunContext ? "1" : "0") +
        (activeRunState ? "（" + activeRunState + "）" : ""),
    ];

    if (activeRunContext) {
      lines.push("  " + formatRunContextForDebug(activeRunContext));
    }

    lines.push("待处理: " + queuedRunContexts.length);
    queuedRunContexts.forEach(function (context, index) {
      lines.push("  " + (index + 1) + ". " + formatRunContextForDebug(context));
    });
    lines.push("正常完成: " + completedRunCommandCount);
    lines.push("处理失败: " + failedRunCommandCount);
    lines.push("PLAY按钮: " + getPlayButtonDebugState());
    panel.textContent = lines.join("\n");
  }

  function waitForPlayButtonEnabled() {
    const stableEnabledMs = 300;
    let enabledSince = 0;
    let waitingLogged = false;

    return new Promise(function (resolve) {
      function check() {
        updateRunQueueDebugPanel();

        if (isPlayButtonEnabled()) {
          if (!enabledSince) enabledSince = Date.now();

          if (Date.now() - enabledSince >= stableEnabledMs) {
            resolve();
            return;
          }
        } else {
          enabledSince = 0;

          if (!waitingLogged) {
            console.log("等待 PLAY 按钮解除禁用状态:", PLAY_BUTTON_SELECTOR);
            waitingLogged = true;
          }
        }

        setTimeout(check, 100);
      }

      // 延迟首次检查，让上一个启动操作产生的 Vue 状态更新先完成。
      setTimeout(check, 100);
    });
  }

  let runCommandQueue = Promise.resolve();
  let pendingRunCommandCount = 0;
  let receivedRunCommandCount = 0;
  let completedRunCommandCount = 0;
  let failedRunCommandCount = 0;
  let activeRunContext = null;
  let activeRunState = "";
  const queuedRunContexts = [];

  // Quick-start data is opaque to the server and decoded only here.
  function parseQuickStartPlan(message) {
    const value = Object.prototype.hasOwnProperty.call(message, 'data') ? message.data : (message.context || {}).data;
    let plan = value;
    if (typeof plan === 'string') {
      try { plan = JSON.parse(plan); }
      catch (error) { if (/"(?:subs|accounts)"\s*:/.test(plan)) throw new Error('Invalid quick-start JSON'); return null; }
    }
    if (!plan || typeof plan !== 'object' || (!Object.prototype.hasOwnProperty.call(plan, 'subs') && !Object.prototype.hasOwnProperty.call(plan, 'accounts'))) return null;
    const grouped=Object.prototype.hasOwnProperty.call(plan,'accounts');
    if (Array.isArray(plan)||Object.keys(plan).some(key=>key!==(grouped?'accounts':'subs')&&key!=='interval')||!Number.isInteger(plan.interval)||plan.interval<1||plan.interval>3600)throw new Error('Invalid quick-start plan');
    const validSubs=subs=>Array.isArray(subs)&&subs.length>0&&subs.length<=8&&subs.every(sub=>typeof sub==='string'&&/^WoW[1-8]$/.test(sub))&&new Set(subs).size===subs.length;
    if(!grouped){if(!validSubs(plan.subs))throw new Error('Invalid quick-start subs');return {subs:plan.subs.slice(),interval:plan.interval};}
    if(!Array.isArray(plan.accounts)||!plan.accounts.length||plan.accounts.length>1000)throw new Error('Invalid quick-start accounts');
    const normalize=nick=>nick.trim().toLowerCase(),seen=new Set();
    for(const account of plan.accounts){if(!account||typeof account!=='object'||Object.keys(account).some(key=>key!=='nick'&&key!=='subs')||typeof account.nick!=='string'||!account.nick.trim()||!validSubs(account.subs)||seen.has(normalize(account.nick)))throw new Error('Invalid quick-start account entry');seen.add(normalize(account.nick));}
    const context=message.context||{},nick=message.nick!=null?message.nick:context.nick;
    if(typeof nick!=='string'||!nick.trim())throw new Error('Quick-start recipient nickname is missing');
    const account=plan.accounts.find(entry=>normalize(entry.nick)===normalize(nick));
    return {subs:account?account.subs.slice():[],interval:plan.interval,skip:!account};
  }
  async function runQuickStartPlan(message, plan) {
    if(plan.skip){console.info('Quick-start plan does not include this Battle.net account; skipped');return true;}
    const context = message.context || {};
    for (let index = 0; index < plan.subs.length; index += 1) {
      const sub = plan.subs[index];
      const childContext = Object.assign({}, context, { sub: sub, task: '', data: '' });
      const child = Object.assign({}, message, { context: childContext, sub: sub, task: '', data: '' });
      activeRunState = '快速启动 ' + (index + 1) + '/' + plan.subs.length + ' · ' + sub;
      updateRunQueueDebugPanel();
      runSelectionGame = childContext.game ? String(childContext.game).trim() : '';
      if (!runSelectionGame) throw new Error('Quick start requires context.game; no game version was guessed');
      await prepareRunGameSelection(runSelectionGame);
      await waitForPlayButtonEnabled();
      // Explicitly clear prior role/task data, never pass the batch JSON to Core.
      if (!callSetValForRunCommand(child)) throw new Error('Quick-start parameters could not be cleared');
      if (!await handleRunCommand(childContext)) throw new Error('Quick-start launch failed: ' + sub);
      if (index + 1 < plan.subs.length) {
        activeRunState = '等待 ' + plan.interval + ' 秒 · ' + sub;updateRunQueueDebugPanel();
        await sleep(plan.interval * 1000);
      }
    }
    return true;
  }

  // 队列边界：先快照区域和上下文，再串行执行启动，避免后续消息覆盖当前参数。
  function enqueueRunCommand(message) {
    const messageSnapshot = Object.assign({}, message);
    const contextSnapshot = Object.assign({}, message.context || {});
    if (contextSnapshot.region == null && message.region != null) {
      contextSnapshot.region = message.region;
    }
    const task = Object.prototype.hasOwnProperty.call(messageSnapshot,'task') ? messageSnapshot.task : contextSnapshot.task;
    const data = Object.prototype.hasOwnProperty.call(messageSnapshot,'data') ? messageSnapshot.data : contextSnapshot.data;
    // Direct /run has no role/task payload. Explicitly clear stale launcher parameters.
    if((task==null||task==='')&&(data==null||data==='')){messageSnapshot.task='';messageSnapshot.data='';contextSnapshot.task='';contextSnapshot.data='';}
    const sub=Object.prototype.hasOwnProperty.call(messageSnapshot,'sub')?messageSnapshot.sub:contextSnapshot.sub;
    if(sub==null||typeof sub==='string'&&!sub.trim())contextSnapshot.sub='WoW1';else if(typeof sub==='string')contextSnapshot.sub=sub;
    if(contextSnapshot.game==null&&messageSnapshot.game!=null)contextSnapshot.game=messageSnapshot.game;
    messageSnapshot.context = contextSnapshot;
    receivedRunCommandCount += 1;
    pendingRunCommandCount += 1;
    queuedRunContexts.push(contextSnapshot);
    updateRunQueueDebugPanel();
    console.log("run 命令已加入队列，等待处理:", pendingRunCommandCount);

    runCommandQueue = runCommandQueue
      .then(async function () {
        const queuedIndex = queuedRunContexts.indexOf(contextSnapshot);
        if (queuedIndex !== -1) queuedRunContexts.splice(queuedIndex, 1);

        activeRunContext = contextSnapshot;
        activeRunState = "等待 PLAY 按钮";
        updateRunQueueDebugPanel();

        try {
          const quickPlan = parseQuickStartPlan(messageSnapshot);
          const runExeRequest = quickPlan ? null : getRunExeRequest(messageSnapshot);
          let runSucceeded;

          if (quickPlan) {
            runSucceeded = await runQuickStartPlan(messageSnapshot, quickPlan);
          } else if (runExeRequest) {
            activeRunState = "调用 runexe";
            updateRunQueueDebugPanel();
            runSucceeded = await callRunExeForRunCommand(runExeRequest);
          } else {
            runSelectionGame = contextSnapshot.game ? String(contextSnapshot.game).trim() : "";
            await prepareRunGameSelection(runSelectionGame);
            await waitForPlayButtonEnabled();
            activeRunState = "执行中";
            updateRunQueueDebugPanel();
            // 与启动操作一起串行执行，避免后一条 run 提前覆盖前一条的 setVal 数据。
            if (!callSetValForRunCommand(messageSnapshot)) throw new Error('启动参数写入失败，已取消启动游戏');
            runSucceeded = await handleRunCommand(contextSnapshot);
          }

          if (runSucceeded) {
            completedRunCommandCount += 1;
          } else {
            failedRunCommandCount += 1;
          }
        } catch (err) {
          failedRunCommandCount += 1;
          throw err;
        } finally {
          runSelectorGroup = "";
          runSelectionGame = "";
          runImplicitGameCard = null;
          activeRunContext = null;
          activeRunState = "";
          pendingRunCommandCount -= 1;
          updateRunQueueDebugPanel();
        }
      })
      .catch(function (err) {
        console.warn("run 命令处理失败:", err);
      });

    return runCommandQueue;
  }

  function hasRunAccountControls(card) {
    const playButton = getCurrentPlayButton();
    const scope = card || (playButton && playButton.closest(".play-controls-container, .play-controls")) || document;
    const controls = scope.querySelectorAll('#account-dropdown-menu, [data-test-id="account-select-menu"], .play-selector-dropdown--account, .account-dropdown, .account-name');
    if (Array.prototype.some.call(controls, isElementVisible)) return true;
    if (card) {
      const selector = getCardSelectorButton(card);
      if (selector && /账号|帳號|account/i.test(selector.getAttribute("aria-label") || "")) return true;
      const modal = getCardSelectorModal(card);
      return !!(modal && modal.querySelector(".account-section, .account-dropdown"));
    }
    return false;
  }

  async function handleRunCommand(context) {
    const game = context && context.game ? String(context.game).trim() : "";
    const sub = context && context.sub ? String(context.sub).trim() : "WoW1";
    const region = context && context.region != null
      ? String(context.region).trim()
      : "";
    const task = context && context.task ? String(context.task).trim() : "";
    const targetOption = findGameOptionLi(game);

    if (isStackedPlayLayout()) {
      console.log("新布局游戏版本已确认:", game);
    } else if (targetOption) {
      // alert('点击:WoW_' + game)
      simulateClick(targetOption);
      console.log("Clicked game option:", "WoW_" + game);
    } else {
      console.warn("Game option was not found:", game);
    }

    await sleep(500);

    const card = runImplicitGameCard || (runSelectionGame && getStackedGameCard(runSelectionGame));
    const hasAccountControls = hasRunAccountControls(card);
    const accountName = card && card.querySelector(".play-selector-button-wrapper .account-name");
    const currentAccount = accountName ? accountName.textContent.replace(/\s+/g, " ").trim().split(" - ")[0] : "";
    const accountMatches = !!sub && (region ? currentAccount === sub + " (" + region + ")" : currentAccount === sub || currentAccount.indexOf(sub + " (") === 0);
    const wow1Li = !hasAccountControls ? null : card && !accountMatches
      ? await waitForCardOption(function () { return findWow1Li(sub, region); }, card, true)
      : findWow1Li(sub, region);

    if (!hasAccountControls) {
      console.log("目标游戏没有子账号/地区选择组件，直接使用进入游戏按钮:", game);
    } else if (card && accountMatches) {
      console.log("新布局子账号已选中:", currentAccount);
    } else if (wow1Li) {
      simulateClick(wow1Li);
      if (card) await finishCardSelector(card);
      console.log(
        "Clicked sub option:",
        region ? sub + " (" + region + ")" : sub,
      );
    } else {
      console.warn(
        "Sub option was not found:",
        region ? sub + " (" + region + ")" : sub,
      );
      if (region || card) {
        // 不要在区域选择失败时继续启动，以免误用当前已选中的其它地区账号。
        return false;
      }
    }

    await sleep(500);

    // const pdSuccess = await sendPdAndWait(task);
    // if (!pdSuccess) {
    //   showWsToast("pd failed", "Play button remains locked.", "error", "pd failed");
    //   console.warn("pd command failed. PLAY_BUTTON_SELECTOR will not be clicked.");
    //   return;
    // }

    // showWsToast("pd success", "Play button was released.", "success", "pd success");

    activeRunState = "等待选项切换后的 PLAY 按钮";
    updateRunQueueDebugPanel();
    await waitForPlayButtonEnabled();
    activeRunState = "调用 playGameByPhoenix";
    updateRunQueueDebugPanel();

    const playButton = getCurrentPlayButton();

    if (playButton) {
      if (!hasAccountControls) {
        if (isPlayControlDisabled(playButton)) return false;
        activeRunState = "点击进入游戏";
        updateRunQueueDebugPanel();
        writeSetValParamsToTextarea(latestSetValParamsString + "\n\n无子账号/地区组件，点击进入游戏: " + game);
        playButton.click();
        console.log("已点击进入游戏:", game);
        showLaunchSourceToast("automatic", { game: game });
        return true;
      }
      const launchResult = playGameByPhoenix();

      if (launchResult.ok) {
        showLaunchSourceToast("automatic", {
          game: game,
          sub: sub,
        });
        console.log(
          "已通过 playGameByPhoenix 启动游戏:",
          launchResult.method,
          launchResult.params,
        );
      } else {
        console.warn("playGameByPhoenix 启动失败:", launchResult.error);
      }

      return launchResult.ok;
    } else {
      console.warn("未找到目标按钮:", PLAY_BUTTON_SELECTOR);
      return false;
    }
  }

  /**
   * 常规 run 按字段调用 setVal(key, value)，所有模式使用相同规则。
   * task 优先顶层字段，否则取 context.task；显式空串也传递，以供用户选择启动模式。
   * data 字符串保持原样，对象序列化；缺失或 null 时不调用。
   * 手动 PLAY 调用 setVal("task", "")；runexe 分支跳过这里。
   */
  function callSetValForRunCommand(message) {
    const context = message.context || {};
    let task = Object.prototype.hasOwnProperty.call(message, "task") ? message.task : context.task;
    const runData = getRunDataValue(message);
    // 无任务的角色登录使用inject，避免空task进入手动启动模式。
    if (typeof runData === 'string' && /^char_id=.+$/.test(runData) && (task == null || task === '')) task = 'inject';
    const isZh = isChineseLauncher();
    let paramsString = "";
    let succeeded = false;

    try {
      const calls = [];
      if (task !== undefined && task !== null) {
        calls.push(["task", String(task)]);
      }
      if (runData !== undefined && runData !== null) {
        const dataString = typeof runData === "object"
          ? JSON.stringify(runData)
          : String(runData);
        calls.push(["data", dataString]);
      }
      paramsString = calls.map(function (args) {
        return "setVal(" + JSON.stringify(args[0]) + ", " + JSON.stringify(args[1]) + ")";
      }).join("\n") || "无 task/data，未调用 setVal";
      writeSetValParamsToTextarea(paramsString);

      if (calls.length > 0) {
        if (!window.__g || typeof window.__g.setVal !== "function") {
          throw new Error("window.__g.setVal is not available");
        }
        calls.forEach(function (args) {
          window.__g.setVal(args[0], args[1]);
        });
        showSetValResultAfterDelay();
      }
      succeeded = true;
    } catch (err) {
      console.warn("window.__g.setVal 调用失败:", err);
    }

    if (isBattleDebugMode()) {
      showBattleToast(
        isZh
          ? succeeded ? "setVal 处理成功" : "setVal 调用失败"
          : succeeded ? "setVal processed" : "setVal failed",
        paramsString || "setVal 参数序列化失败",
        succeeded ? "success" : "error",
      );
    }
    return succeeded;
  }

  function getRunDataValue(message) {
    const context=message.context||{};
    const value=Object.prototype.hasOwnProperty.call(message,'data')?message.data:context.data;
    const task=Object.prototype.hasOwnProperty.call(message,'task')?message.task:context.task;
    if(task!=='inject' || value==null)return value;
    // 服务端角色对象在此转成boot已支持的char_id=ID；不执行字符串代码。
    let data=value;
    if(typeof data==='string' && data.trim().startsWith('{')) {
      try { data=JSON.parse(data); }
      catch(error) {
        // 兼容服务端示例的单引号单字段格式，不能用eval或全局替换引号。
        const match=data.match(/^\s*\{\s*'char_id'\s*:\s*'([^'\\\r\n]+)'\s*\}\s*$/);
        if(!match)throw new Error('Invalid inject character data');
        data={char_id:match[1]};
      }
    }
    if(data && typeof data==='object' && Object.prototype.hasOwnProperty.call(data,'char_id')) {
      if(Object.keys(data).length!==1 || typeof data.char_id!=='string' || !data.char_id.trim())throw new Error('Invalid char_id data; launch cancelled');
      return 'char_id='+data.char_id;
    }
    return value;
  }

  function getRunExePath() {
    const runPathValue = window.__g && window.__g.run_path;
    if (runPathValue == null || String(runPathValue).trim() === "") return "";

    const runPath = String(runPathValue).trim();
    let end = runPath.length;
    while (end > 0 && (runPath.charAt(end - 1) === "\\" || runPath.charAt(end - 1) === "/")) {
      end -= 1;
    }

    const normalizedPath = runPath.slice(0, end);
    const separatorIndex = Math.max(
      normalizedPath.lastIndexOf("\\"),
      normalizedPath.lastIndexOf("/"),
    );
    if (separatorIndex === -1) return "";

    const parentDirectory = normalizedPath.slice(0, separatorIndex);
    const separator = normalizedPath.charAt(separatorIndex);
    return parentDirectory + separator + "SIO.Client.exe";
  }

  function getRunExeRequest(message) {
    const context = message.context || {};
    const taskValue = message.task != null && String(message.task).trim() !== ""
      ? message.task
      : context.task;
    const nickValue = message.nick != null && String(message.nick).trim() !== ""
      ? message.nick
      : context.nick;
    const task = taskValue == null ? "" : String(taskValue).trim();
    const nick = nickValue == null ? "" : String(nickValue).trim();
    const isTaskId = task.indexOf("-") !== -1;
    const isBattleNetAccount = nick.indexOf("@") !== -1 && nick.indexOf("#") === -1;

    if (!isTaskId || !isBattleNetAccount) return null;

    const gameValue = context.game != null && String(context.game).trim() !== ""
      ? context.game
      : message.game;

    return {
      exePath: getRunExePath(),
      game: gameValue == null ? "" : String(gameValue),
      task: task,
    };
  }

  async function callRunExeForRunCommand(request) {
    const task = request.task == null ? "" : String(request.task).trim();
    const runArgument =
      '--run-game="' + request.game + '"' +
      (task ? ' --task="' + task + '"' : "");
    const debugEnabled = isBattleDebugMode();
    const quoteArgument = function (value) {
      return "'" + String(value)
        .replace(/\\/g, "\\\\")
        .replace(/'/g, "\\'")
        .replace(/\r/g, "\\r")
        .replace(/\n/g, "\\n")
        .replace(/\t/g, "\\t") + "'";
    };
    const callText = "runexe(" + quoteArgument(request.exePath) + ", " + quoteArgument(runArgument) + ")";
    const paramsText = callText;

    writeSetValParamsToTextarea("runexe 待执行:\n" + callText);

    try {
      if (typeof runexe !== "function") {
        throw new Error("runexe is not available");
      }
      if (!request.exePath) {
        throw new Error("Could not derive SIO.Client.exe from window.__g.run_path");
      }

      console.log("run 命令调用 runexe: " + callText);

      let result = runexe(request.exePath, runArgument);
      if (result && typeof result.then === "function") {
        result = await result;
      }

      const succeeded = result !== false;
      writeSetValParamsToTextarea("runexe " + (succeeded ? "调用成功" : "调用失败") + ":\n" + callText);
      if (debugEnabled) {
        showBattleToast(
          succeeded ? "runexe 调用成功" : "runexe 调用失败",
          paramsText,
          succeeded ? "success" : "error",
        );
      }
      return succeeded;
    } catch (err) {
      const errorText = err && err.stack ? err.stack : String(err);
      console.warn("runexe 调用失败: " + callText, err);
      writeSetValParamsToTextarea("runexe 调用失败:\n" + callText + "\n\n错误详情:\n" + errorText);
      if (debugEnabled) {
        showBattleToast(
          "runexe 调用失败",
          paramsText + "\n\n错误详情:\n" + errorText,
          "error",
        );
      }
      return false;
    }
  }

  // 消息分发入口：事件名和字段由既有协议决定，不在整理过程中归一化。
  function handleWebSocketMessage(rawMessage) {
    let message;


    if (isBattleDebugMode()) {
      showWsToast(
        "rawMessage",
        rawMessage,
        rawMessage,
        rawMessage,
      );
    }
    try {
      message =
        typeof rawMessage === "string" ? JSON.parse(rawMessage) : rawMessage;
    } catch (err) {
      console.warn("Invalid WebSocket message:", rawMessage, err);
      showWsToast("Invalid WebSocket message", String(rawMessage), "error", "invalid message");
      return;
    }

    if (handlePdResponse(message)) {
      showWsToast(
        "pd response received",
        JSON.stringify(message, null, 2),
        message.code === "" ? "success" : "error",
        message.code === "" ? "pd success" : "pd failed",
      );
      return;
    }

    if (message && message.cmd && message.cmd !== "run") {
      showWsToast(
        "WebSocket command received",
        JSON.stringify(message, null, 2),
        "info",
        "cmd: " + message.cmd,
      );
    }

    if (!message || message.cmd !== "run") return;

    writeRunRawMessageToTextarea(rawMessage);
    // 完整消息入队：逐条等待按钮可用、设置对应 data，再切换 game/sub 并启动。
    enqueueRunCommand(message);
  }

  async function runAutoActions() {
    removeSetValDebugTextareasOutsideDebugMode();
    updateRunQueueDebugPanel();
    installManualPlayButtonListener();

    battleWebSocket.connect(buildBattleWebSocketUrl());

    // createGameVersionGuide();
    // createPlayButtonGuide();
    startCefGuideVisibilityWatcher();

    // 以下自动点击逻辑暂时保留为调试代码，当前默认不执行。
    // const targetOption = document.querySelector(TARGET_OPTION_SELECTOR);
    //
    // if (targetOption) {
    //   simulateClick(targetOption);
    //   console.log("已点击:", TARGET_OPTION_SELECTOR);
    // } else {
    //   console.warn("未找到目标元素:", TARGET_OPTION_SELECTOR);
    // }
    //
    // await sleep(500);
    //
    // const wow1Li = findWow1Li();
    //
    // if (wow1Li) {
    //   simulateClick(wow1Li);
    //   console.log("已点击包含 WoW1 的元素:", wow1Li);
    // } else {
    //   console.warn("未找到包含 WoW1 的 ul > li > span");
    // }
    //
    // await sleep(500);
    //
    // const playButton = getCurrentPlayButton();
    //
    // if (playButton) {
    //   // simulateClick(playButton);
    //   console.log("已点击:", PLAY_BUTTON_SELECTOR);
    // } else {
    //   console.warn("未找到目标按钮:", PLAY_BUTTON_SELECTOR);
    // }
  }

  function runAfterPageLoaded(callback) {
    if (document.readyState === "complete") {
      setTimeout(callback, 1000);
    } else {
      window.addEventListener("load", function () {
        setTimeout(callback, 1000);
      });
    }
  }

  function createButton(text, onClick) {
    const btn = document.createElement("button");
    btn.textContent = text;
    btn.style.background = "red";
    btn.style.color = "#fff";
    btn.style.border = "none";
    btn.style.padding = "12px 24px";
    btn.style.fontSize = "16px";
    btn.style.cursor = "pointer";
    btn.style.borderRadius = "6px";
    btn.onclick = onClick;

    return btn;
  }

  runAfterPageLoaded(runAutoActions);
})();
