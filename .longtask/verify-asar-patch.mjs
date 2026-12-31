// verify the patched asar: read region again, and compare full file diff count
import fs from "node:fs";
const a = fs.readFileSync("E:/dsh-desktop/resources/app.asar");
const b = fs.readFileSync("E:/dsh-desktop/resources/app.asar.new");
console.log("sizes:", a.length, b.length);
let diffs = [];
for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) diffs.push(i);
console.log("diff bytes:", diffs.length, "at:", diffs.length && diffs[0]);
// read the patched line back
const abs = 61151472 + 107937;
console.log("patched line:", b.subarray(abs, abs + 120).toString("utf8").split("\n")[0]);
