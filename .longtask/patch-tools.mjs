const fs = require('fs');
const p = 'E:\dsh-desktop\resources\app\dsh\node_modules\@deepseek-ai\dsh-tools\lib\index.js';
let c = fs.readFileSync(p, 'utf8');
const orig = 'const TOOL_RUNTIME_SCHEDULER = Symbol("@deepseek-ai/dsh-tools.scheduler");';
const patched = 'const TOOL_RUNTIME_SCHEDULER = globalThis.__dshToolRuntimeSchedulerSymbol ?? (globalThis.__dshToolRuntimeSchedulerSymbol = Symbol("@deepseek-ai/dsh-tools.scheduler"));';
if(c.includes(orig) || c.includes(patched)){
  c = c.replace(orig, patched);
  fs.writeFileSync(p, c);
  console.log('patched OK');
} else {
  console.log('orig not found');
}
