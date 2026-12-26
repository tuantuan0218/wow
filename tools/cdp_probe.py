#!/usr/bin/env python3
# cdp_probe.py — read ZCode page state via CDP (reuse cdp_type transport)
import sys, importlib.util
spec = importlib.util.spec_from_file_location('ct', r'D:\tdsh\wow\tools\cdp_type.py')
ct = importlib.util.module_from_spec(spec)
import types
# avoid running cdp_type main body: read only functions
src = open(r'D:\tdsh\wow\tools\cdp_type.py', encoding='utf-8').read()
src = src.split("s = connect()")[0]
ns = {}
exec(src, ns)
ws_call, connect = ns['ws_call'], ns['connect']

s = connect()
r = ws_call(s, 1, 'Runtime.evaluate', {'expression': 'document.body.innerText.slice(0,1500)', 'returnByValue': True}, timeout=30)
val = r.get('result', {}).get('result', {}).get('value') if r else 'TIMEOUT'
print('BODY:', str(val)[:1200])
# list candidate inputs
r2 = ws_call(s, 2, 'Runtime.evaluate', {'expression': '''JSON.stringify(Array.from(document.querySelectorAll('*')).slice(0,60).map(e=>[e.tagName, e.id, (e.getAttribute('role')||''), (e.getAttribute('contenteditable')||''), (e.className||'').slice(0,30), (e.textContent||'').slice(0,30)]))''', 'returnByValue': True}, timeout=30)
print('INPUTS:', str(r2.get('result', {}).get('result', {}).get('value'))[:600] if r2 else 'TIMEOUT')
s.close()
