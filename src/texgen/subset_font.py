# UI glyph subset of Pretendard Variable (SIL OFL) -> fonts/suite-sans.woff2. Re-run after changing any UI copy.
# usage: python3 src/texgen/subset_font.py <PretendardVariable.woff2 from npm pretendard@1.3.9> (run from repo root)
import sys,subprocess
t=open('src/app.src.js',encoding='utf-8').read()+open('src/shell.html',encoding='utf-8').read()
keep={c for c in t if 0xAC00<=ord(c)<=0xD7A3 or 0x2000<=ord(c)<=0x2BFF or 0xA0<=ord(c)<=0xFF or 0x3300<=ord(c)<=0x33FF or 0xFF00<=ord(c)<=0xFF5E}|{chr(i) for i in range(32,127)}
open('/tmp/suite-glyphs.txt','w',encoding='utf-8').write(''.join(sorted(keep))); print(len(keep),'glyphs')
subprocess.check_call(['pyftsubset',sys.argv[1],'--text-file=/tmp/suite-glyphs.txt','--flavor=woff2','--layout-features=*','--output-file=fonts/suite-sans.woff2'])
