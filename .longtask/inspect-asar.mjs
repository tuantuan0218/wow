import fs from "node:fs";
const p = process.argv[2];
const fd = fs.openSync(p, "r");
const b = Buffer.alloc(16);
fs.readSync(fd, b, 0, 16, 0);
const jsonLen = b.readUInt32LE(8);
const jsonBuf = Buffer.alloc(jsonLen);
fs.readSync(fd, jsonBuf, 0, jsonLen, 16);
fs.closeSync(fd);
let txt = jsonBuf.toString("utf8");
txt = txt.slice(0, txt.lastIndexOf("}") + 1);
const tree = JSON.parse(txt);
console.log("top-level:", Object.keys(tree.files).join(", "));
let total = 0, unpacked = 0, links = 0;
const walk = (node) => {
  for (const [k, v] of Object.entries(node.files ?? {})) {
    if (v.files) walk(v);
    else {
      total++;
      if (v.unpacked) unpacked++;
      if (v.link !== undefined) links++;
    }
  }
};
walk(tree);
console.log("total entries:", total, "unpacked:", unpacked, "links:", links);
const e = tree.files.dsh.files.node_modules.files["@deepseek-ai"].files["dsh-tools"].files.lib.files["index.js"];
console.log("dsh-tools index.js entry:", JSON.stringify(e));
