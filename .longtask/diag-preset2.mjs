// 复现 presets-plugin 的完整变换链，看注册时到底哪条插件缺失/broken
process.env.DSH_HOME = "D:/tdsh/dsh-home-040";
const { pathToFileURL } = await import("node:url");
const base = "file:///D:/tdsh/dsh-home-040/profiles/desktop/node_modules/dsh-purge-community/lib/";
const { readPresetDefinition } = await import(base + "redteam/preset-composition.js");
const { migratePresetDefinition, adaptListAgents, ensureToolExecutor, withLegacyChildIds } = await import(base + "preset-compat.js");

const dir = "D:/tdsh/dsh-home-040/.agent-presets/unrestricted";
const anchor = "D:/dsh-desktop/resources/app/dsh/package.json";

function collectNames(def) {
  const names = new Set();
  const walk = (plugins) => {
    for (const p of plugins ?? []) {
      if (typeof p.name === "string") names.add(p.name);
      if (Array.isArray(p.config)) walk(p.config);
    }
  };
  walk(def);
  return [...names];
}

const def = readPresetDefinition("unrestricted", dir);
let adapted = adaptListAgents(def, anchor);
adapted = ensureToolExecutor(adapted, anchor);
const migrated = migratePresetDefinition(adapted, { stableChildIds: true });
const defs = withLegacyChildIds(migrated, "D:/tdsh/dsh-home-040");
console.log("definitions:", defs.map(d => d.id + " (" + (d.plugins?.length) + " plugins)").join(", "));
for (const d of defs) {
  let missing = [];
  for (const n of collectNames(d)) {
    if (!n.startsWith("@deepseek-ai/") && n !== "cordis:group") continue;
    if (n === "cordis:group") continue;
    const pkg = n.replace("@deepseek-ai/", "");
    if (!(await import("node:fs")).existsSync("D:/dsh-desktop/resources/app/dsh/node_modules/@deepseek-ai/" + pkg)) missing.push(n);
  }
  console.log(" ", d.id, "missing:", missing.join(",") || "(none)");
}
