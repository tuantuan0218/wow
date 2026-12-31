// 直接复现 purge presets-plugin 的读定义路径，抓真实报错
import { pathToFileURL } from "node:url";
const base = "D:/tdsh/dsh-home-040/profiles/desktop/node_modules/dsh-purge-community/lib/";
const { readPresetDefinition } = await import(pathToFileURL(base + "redteam/preset-composition.js").href);
const dir = "D:/tdsh/dsh-home-040/.agent-presets/unrestricted";
try {
  const def = readPresetDefinition("unrestricted", dir);
  console.log("OK id=", def.id, "plugins=", def.plugins?.length, "keys=", Object.keys(def).join(","));
} catch (e) {
  console.log("ERR:", e && e.message);
  console.log(e && e.stack);
}
