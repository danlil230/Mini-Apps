from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
exts={'.zip','.7z','.rar','.tar','.gz','.tgz','.bz2','.xz','.apk','.xapk','.jar','.iso'}
archives=[]
for p in root.rglob('*'):
    if p.is_file() and p.suffix.lower() in exts and not any(x in {'.git','.github','node_modules'} for x in p.parts):
        rel=p.relative_to(root).as_posix(); archives.append({'name':p.name,'path':rel,'extension':p.suffix.lower()[1:],'size':p.stat().st_size,'download_url':rel})
archives.sort(key=lambda x:x['name'].lower())
(root/'archives.json').write_text(json.dumps({'archives':archives},ensure_ascii=False,indent=2),encoding='utf-8')
r=root/'README.md'; md=r.read_text(encoding='utf-8') if r.exists() else '# README.md не найден. Добавьте README.md в корень репозитория.'
(root/'instructions.json').write_text(json.dumps({'markdown':md},ensure_ascii=False),encoding='utf-8')
print(f'Indexed {len(archives)} archives')