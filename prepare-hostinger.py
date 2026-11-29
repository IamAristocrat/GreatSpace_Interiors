#!/usr/bin/env python3
"""Prepare an approved, clean static release. Never publishes or changes DNS."""
import argparse, pathlib, shutil, re, zipfile, sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
root=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--approved',action='store_true',help='Confirm owner approval of content and publication')
a=p.parse_args()
if not a.approved: sys.exit('STOP: obtain release approval, then use --approved.')
out=root/'hostinger-release'
if out.exists(): shutil.rmtree(out)
out.mkdir()
for folder in ('assets','journal'):
    if (root/folder).is_dir(): shutil.copytree(root/folder,out/folder)
for f in root.iterdir():
    if f.is_file() and f.suffix.lower() in ('.html','.css','.js','.xml','.ico','.webmanifest'):
        shutil.copy2(f,out/f.name)
domain='https://greatspaceinteriors.com'
for f in out.rglob('*.html'):
    s=f.read_text(encoding='utf-8')
    s=re.sub(r'<meta\b[^>]*\bname\s*=\s*["\'](?:robots|googlebot|bingbot)["\'][^>]*\bcontent\s*=\s*["\'][^"\']*(?:noindex|nofollow)[^"\']*["\'][^>]*>', '', s, flags=re.I)
    s=s.replace('https://gs-interior-studio-visual.aristoverse.chatgpt.site',domain)
    if not re.search(r'<link\b[^>]*\brel=["\']canonical["\']',s,re.I):
        path=f.relative_to(out).as_posix()
        url=domain+'/' + ('' if path=='index.html' else path)
        s=s.replace('</head>',f'<link rel="canonical" href="{url}"></head>',1)
    f.write_text(s,encoding='utf-8')
(out/'robots.txt').write_text('User-agent: *\nAllow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\n\nSitemap: '+domain+'/sitemap.xml\n',encoding='utf-8')
class Links(HTMLParser):
    def __init__(self): super().__init__(); self.refs=[]
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ('href','src','poster','data-fallback') and v: self.refs.append(v)
issues=[]
pages=list(out.rglob('*.html'))
for f in pages:
    h=Links()
    s=f.read_text(encoding='utf-8')
    h.feed(s)
    if re.search(r'<meta[^>]+(?:noindex|nofollow)',s,re.I): issues.append(f'{f.relative_to(out)}: staging meta remains')
    for ref in h.refs:
        u=urlsplit(ref)
        if u.scheme or u.netloc or not u.path: continue
        t=(out/unquote(u.path.lstrip('/'))) if u.path.startswith('/') else (f.parent/unquote(u.path))
        if t.is_dir(): t=t/'index.html'
        if not t.exists(): issues.append(f'{f.relative_to(out)} -> {ref}')
if issues:
    print('\n'.join(sorted(set(issues))[:100]));sys.exit('Release failed local-reference checks; correct issues before deployment.')
z=root/'hostinger-release.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as archive:
    for f in out.rglob('*'):
        if f.is_file(): archive.write(f,f.relative_to(out))
print(f'Validated {len(pages)} HTML pages; ZIP: {z}')
