"""Build with JDK 17 and Android SDK 35 on Linux. Fresh test key per build."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os, subprocess, zipfile, secrets, shutil

root = Path(__file__).resolve().parents[1]
src = root / 'android'
sdk = Path(os.environ['ANDROID_HOME'])
tools = sdk / 'build-tools/35.0.0'
jar = sdk / 'platforms/android-35/android.jar'
dest = root / 'dist/android'
dest.mkdir(parents=True, exist_ok=True)
apk = dest / 'E-TABO.apk'
os.environ['ETABO_BUILD_PASS'] = secrets.token_hex(20)
with TemporaryDirectory() as temp:
    def run(*args):
        subprocess.run([str(a) for a in args], cwd=temp, check=True)
    run(tools/'aapt2','compile','--dir',src/'res','-o','res.zip')
    run(tools/'aapt2','link','-I',jar,'--manifest',src/'AndroidManifest.xml','-o','app.zip','res.zip')
    run('javac','-encoding','UTF-8','-source','8','-target','8','-bootclasspath',jar,'-d',temp,src/'MarketActivity.java')
    run(tools/'d8','--min-api','26','--lib',jar,'--output',temp,*Path(temp).rglob('*.class'))
    with zipfile.ZipFile(Path(temp)/'app.zip','a') as f:
        f.write(Path(temp)/'classes.dex','classes.dex',compress_type=zipfile.ZIP_DEFLATED)
    run(tools/'zipalign','-f','4','app.zip','aligned.apk')
    run('keytool','-genkeypair','-alias','demo','-keystore','demo.p12','-storepass:env','ETABO_BUILD_PASS',
        '-dname','CN=E-TABO Test Build','-keyalg','RSA','-keysize','2048','-validity','3650','-noprompt')
    run(tools/'apksigner','sign','--ks','demo.p12','--ks-pass','env:ETABO_BUILD_PASS','--out',apk,'aligned.apk')
    run(tools/'apksigner','verify','--verbose',apk)
    run(tools/'zipalign','-c','4',apk)
    run(tools/'aapt2','dump','badging',apk)
    Path(str(apk)+'.idsig').unlink(missing_ok=True)
shutil.copyfile(src/'INSTALL.txt',dest/'INSTALL.txt')
