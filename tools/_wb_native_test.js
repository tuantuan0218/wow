// workerB native gate ground-truth test (runs inside ZCode binary as node)
const ADDON = "/Users/zhaozicheng/.zcode/computer-use/ZCode Computer Use.app/Contents/Resources/ax_native.node";
let native;
try { native = require(ADDON); } catch (e) { console.log("ADDON LOAD FAIL:", e.message); process.exit(3); }
console.log("exports:", JSON.stringify(Object.keys(native)));
const self = process.pid, ppid = process.ppid;
console.log("self:", self, "ppid:", ppid, "execPath:", process.execPath);
function call(fn, ...args) { try { return JSON.stringify(fn(...args)); } catch (e) { return "ERR:" + e.message; } }
console.log("parentProcessPid(self):", call(native.parentProcessPid, self));
console.log("parentProcessPid(1):", call(native.parentProcessPid, 1));
console.log("parentProcessPid(80639):", call(native.parentProcessPid, 80639));
for (const k of Object.keys(native)) {
  if (/respon/i.test(k)) {
    console.log(`${k}(self):`, call(native[k], self));
    console.log(`${k}(1):`, call(native[k], 1));
    console.log(`${k}(80639):`, call(native[k], 80639));
  }
  if (/summar/i.test(k)) {
    console.log(`${k}(self):`, call(native[k], self));
  }
}
const REQ = 'anchor apple generic and certificate leaf[subject.OU] = "8A5X4JJ39T"';
for (const p of [self, ppid, 1, 80639]) {
  console.log(`verify(${p}):`, call(native.verifyProcessCodeSignature, p, REQ));
}
