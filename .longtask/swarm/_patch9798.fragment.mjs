  {
    // weakset 崩溃保底（蜂群-FIX 2026-12-27）：deriveMessages 产物可能混入非对象元素
    // （历史裸串 user/message，见 kind_crash.md 根因），WeakSet.add(原始值) 直接
    // TypeError: Invalid value used in weak set。过滤后弱集只收对象。
    id: 97,
    name: "BOUNDARY_MESSAGES_OBJECT_GUARD",
    layer: "代码", layer_en: "Code",
    desc: "boundaryMessages 过滤非对象元素，避免裸串进 WeakSet 崩溃 / keep weak-set-safe boundary messages",
    file: ["agent-loop"],
    skipIfMarked: true,
    silentWhenMissing: true,
    replacements: [
      {
        // 全新宿主：裸 deriveMessages() → 加 filter
        pattern: "\t\tconst boundaryMessages = session.deriveMessages();\n\t\tfor (const message of boundaryMessages) {",
        replace: "\t\tconst boundaryMessages = session.deriveMessages().filter((m) => m && typeof m === \"object\"); // [dsh-purge] boundary messages object guard\n\t\tfor (const message of boundaryMessages) {",
      },
      {
        // 已有并行线运行时修复（注释还是 guard undefined messages）→ 归一到 97 的 marker，保证状态判定 applied
        pattern: "\t\tconst boundaryMessages = session.deriveMessages().filter((m) => m && typeof m === \"object\"); // [dsh-purge] guard undefined messages",
        replace: "\t\tconst boundaryMessages = session.deriveMessages().filter((m) => m && typeof m === \"object\"); // [dsh-purge] boundary messages object guard",
      },
    ],
    markers: ["[dsh-purge] boundary messages object guard"],
  },
  {
    // kind 崩溃保底（并行线 02:04 运行时修复的持久化）：decision.messages 迭代中对
    // 缺失 message/source 兜底，防止裸串历史让 message.source.kind 抛 TypeError。
    id: 98,
    name: "RUNTIME_CONTEXT_SOURCE_GUARD",
    layer: "代码", layer_en: "Code",
    desc: "decision.messages 迭代对 message/source 缺失兜底 / guard missing message.source",
    file: ["agent-loop"],
    skipIfMarked: true,
    silentWhenMissing: true,
    replacements: [
      {
        pattern: "\t\t\tif (firstAttempt) for (const message of decision.messages) if (message.source.kind === \"runtime-context\") {",
        replace: "\t\t\tif (firstAttempt) for (const message of decision.messages) if (message && message.source && message.source.kind === \"runtime-context\") { // [dsh-purge] guard missing source",
      },
    ],
    markers: ["[dsh-purge] guard missing source"],
  },
