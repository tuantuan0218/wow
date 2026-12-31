import fs from "node:fs";
const a = fs.readFileSync("E:/dsh-desktop/resources/app.asar.new2");
const b = fs.readFileSync("E:/dsh-desktop/resources/app.asar"); // current on-disk (still original, locked)
console.log("size:", a.length, b.length, a.length===b.length);
// total diffs vs pristine backup
const pristine = fs.readFileSync("E:/dsh-desktop/resources/app.asar.bak-20270101-symfor");
let d=0; for(let i=0;i<a.length;i++) if(a[i]!==pristine[i]) d++;
console.log("diff bytes vs pristine:", d, "(expected ~34+~50)");
