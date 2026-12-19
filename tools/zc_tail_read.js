#!/usr/bin/env node
// 读取 ZCode rollout 尾部，解析最近的回复文本与工具调用
const fs = require('fs');
const path = process.argv[2];
const BYTES = parseInt(process.argv[3] || '2097152', 10);
const st = fs.statSync(path);
const read = Math.min(st.size, BYTES);
const fd = fs.openSync(path, 'r');
const buf = Buffer.alloc(read);
fs.readSync(fd, buf, 0, read, st.size - read);
fs.closeSync(fd);
const lines = buf.toString('utf8').split('\n').filter(x => x.trim());
let n = 0;
for (const line of lines.slice(1)) { // 第一行可能被截断
  let j; try { j = JSON.parse(line); } catch (e) { continue; }
  const t = j.response;
  const when = (j.startedAt || '').slice(11, 19);
  if (t && t.text && String(t.text).trim()) { console.log('[TEXT ' + when + 'Z] ' + String(t.text).slice(0, 900)); n++; }
  if (t && t.toolCalls) { for (const c of (t.toolCalls || [])) { console.log('[TOOL ' + when + 'Z] ' + c.name + ' ' + JSON.stringify(c.input || {}).slice(0, 260)); n++; } }
}
console.log('parsed_tail_records=' + n);
