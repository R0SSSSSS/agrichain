"""Stage only the web app, verified test APK and setup notes for download."""
from pathlib import Path
from shutil import copyfile
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
import json
import os

root=Path(__file__).resolve().parents[1]
os.chdir(root)
out=root/'dist'
site=out/'site'
backup=out/'backup'
site.mkdir(parents=True, exist_ok=True)
backup.mkdir(parents=True, exist_ok=True)
allow=['.env.example','.python-version','.vercelignore','.gitignore','app.py','config.py','icons.py',
       'insights.py','models.py','recommendation.py','smart_insights.py','storage.py',
       'requirements.txt','vercel.json','README.md']
files=[Path(name) for name in allow] + [Path('supabase/setup.sql'), Path('supabase/README.md')]
files.extend(sorted(Path('templates').glob('*.html')))
files.extend(sorted(p for p in Path('public').rglob('*') if p.suffix in {'.css','.js','.svg','.webmanifest','.html','.png'}))
for source in files:
    assert source.is_file() and not source.is_symlink(), source
    target=site/source
    target.parent.mkdir(parents=True, exist_ok=True)
    copyfile(source,target)
for name in ['SECRET_KEY','ADMIN_MASTER_KEY','SUPABASE_DATABASE_URL','SUPABASE_SECRET_KEY','SUPABASE_SERVICE_ROLE_KEY']:
    assert name+'=\n' in (site/'.env.example').read_text()
assert json.loads((site/'vercel.json').read_text())['framework']=='flask'
assert not (site/'.env').exists()
assert 'db.create_all(' not in (site/'app.py').read_text()
apk=out/'android/E-TABO.apk'
with ZipFile(apk) as app:
    assert app.testzip() is None
    assert {'classes.dex','AndroidManifest.xml','resources.arsc'}.issubset(app.namelist())
def pack(folder, label):
    path=backup/label
    with ZipFile(path,'w',ZIP_DEFLATED) as archive:
        for file in sorted(folder.rglob('*')):
            if file.is_file():
                archive.write(file,file.relative_to(folder))
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        assert not any(n.endswith(('.jks','.keystore','.p12','.db','.env')) for n in archive.namelist())
    return path
web=pack(site,'E-TABO-Vercel.zip')
android=pack(out/'android','E-TABO-Android.zip')
copyfile('README.md',backup/'README.md')
(backup/'SHA256SUMS.txt').write_text(''.join(sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in (web,android,apk)))
full=out/'E-TABO-Complete.zip'
with ZipFile(full,'w',ZIP_DEFLATED) as z:
    for p in sorted(backup.iterdir()):
        z.write(p,p.name)
with ZipFile(full) as z:
    assert z.testzip() is None
for f in [web,android,apk,full]:
    print(f.name,f.stat().st_size,sha256(f.read_bytes()).hexdigest())
