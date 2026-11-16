# -*- coding: utf-8 -*-
FN = r'D:\tdsh\wow\game_addons\PixelBridge\PixelBridge.lua'
lines = open(FN, encoding='utf-8').read().splitlines()
txt = '\n'.join(lines)
retired = ['CASTING', 'CASTLEFT', 'BUFFMISS', 'PWFDUR', 'IFDUR', 'TGTDOT',
           'TGTDEAD', 'TGTHOSTILE', 'RNGMELEE', 'RNGSPELL', 'DOTCD',
           'PWRMAX', 'GCDLEFT', 'FAILCODE', 'FAILSEQ', 'DMGSEQ',
           'KILLSEQ', 'TGTSEQ', 'PBRTGTPAIN']
bad = [k for k in retired if ('id = "' + k + '"') in txt]
print('CELLS 残留检查:', bad if bad else '干净')
for i, l in enumerate(lines):
    if 'SetPoint(' in l and 'UIParent' in l:
        print(i + 1, l.strip())
