# -*- coding: utf-8 -*-
# Lua 块平衡粗检：剥离注释与字符串后，统计块开启/闭合是否配平
import sys, re

def strip_lua(text):
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '-' and i + 1 < n and text[i+1] == '-':
            # 长注释 --[[ ]]
            if text[i:i+4] == '--[[':
                j = text.find(']]', i + 4)
                i = n if j == -1 else j + 2
                out.append(' ')
            else:
                j = text.find('\n', i)
                i = n if j == -1 else j
        elif c in '"\'':
            q = c; j = i + 1
            while j < n:
                if text[j] == '\\': j += 2; continue
                if text[j] == q: break
                j += 1
            i = j + 1
            out.append('""')
        elif c == '[' and i + 1 < n and text[i+1] == '[':
            j = text.find(']]', i + 2)
            i = n if j == -1 else j + 2
            out.append('""')
        else:
            out.append(c); i += 1
    return ''.join(out)

path = sys.argv[1]
text = strip_lua(open(path, encoding='utf-8', errors='replace').read())
openers = len(re.findall(r'\bfunction\b', text)) \
        + len(re.findall(r'\bif\b', text)) \
        + len(re.findall(r'\bfor\b', text)) \
        + len(re.findall(r'\bwhile\b', text)) \
        + len(re.findall(r'\brepeat\b', text))
ends    = len(re.findall(r'\bend\b', text))
untils  = len(re.findall(r'\buntil\b', text))
paren_o = text.count('('); paren_c = text.count(')')
brace_o = text.count('{'); brace_c = text.count('}')
brk_o   = text.count('['); brk_c   = text.count(']')
print(f"openers(function/if/for/while/repeat)={openers}  closers(end/until)={ends + untils}")
print(f"paren {paren_o}/{paren_c}  brace {brace_o}/{brace_c}  bracket {brk_o}/{brk_c}")
ok = (openers == ends + untils) and paren_o == paren_c and brace_o == brace_c and brk_o == brk_c
print("BALANCED" if ok else "UNBALANCED")
