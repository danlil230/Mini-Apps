from pathlib import Path
import json
from urllib.parse import quote
root=Path(__file__).resolve().parents[1]
exts={'.zip','.7z','.rar','.tar','.gz','.tgz','.bz2','.xz','.apk','.xapk','.jar','.iso'}
archives=[]
for p in root.rglob('*'):
    if not p.is_file() or p.is_symlink(): continue
    rel=p.relative_to(root)
    if any(x in {'.git','.github','node_modules','_site'} for x in rel.parts): continue
    if not any(p.name.lower().endswith(e) for e in exts): continue
    ext=next(e[1:] for e in sorted(exts,key=len,reverse=True) if p.name.lower().endswith(e))
    path='/'.join(quote(x) for x in rel.parts)
    archives.append({'name':p.name,'path':rel.as_posix(),'extension':ext,'size':p.stat().st_size,'download_url':'https://raw.githubusercontent.com/danlil230/Mini-Apps/red-edition-preview/'+path})
archives.sort(key=lambda x:x['name'].lower())
(root/'archives.json').write_text(json.dumps({'archives':archives},ensure_ascii=False,indent=2),encoding='utf-8')
(root/'instructions.json').write_text(json.dumps({'markdown':(root/'README.md').read_text(encoding='utf-8')},ensure_ascii=False),encoding='utf-8')
print('Indexed',len(archives),'archive(s)')