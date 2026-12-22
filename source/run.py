from pathlib import Path
import os,json,subprocess,hashlib,re
from progress import prepare,backup
def find_proton(steam, override=None):
    """Respect a manual pin. Otherwise prefer a tested build, then installed alternatives."""
    def usable(path):
        return path.is_file() and os.access(path, os.X_OK)

    if override:
        path = Path(override).expanduser()
        if not path.is_absolute() or not usable(path):
            raise SystemExit(f'VALVE_PROTON must point to an executable using an absolute path: {path}')
        return path

    tools = steam / 'compatibilitytools.d'
    common = steam / 'steamapps/common'
    for version in ('11-19', '11-12'):
        path = tools / f'GE-Proton{version}' / 'proton'
        if usable(path):
            return path
    versions = []
    for path in tools.glob('GE-Proton*/proton'):
        match = re.fullmatch(r'GE-Proton(\d+)-(\d+)', path.parent.name)
        if match and usable(path):
            major, revision = map(int, match.groups())
            versions.append((major == 11, major, revision, path))
    if versions:
        return max(versions)[-1]
    for name in ('Proton 11.0', 'Proton - Experimental', 'Proton 10.0'):
        path = common / name / 'proton'
        if usable(path):
            return path
    raise SystemExit('No supported Proton found. Set VALVE_PROTON to the full path of an installed Proton executable.')


r=Path(__file__).resolve().parents[1]
if hashlib.sha256((r/'game/launcher.exe').read_bytes()).hexdigest()!='f3cfe44a82b16d935d8e6dc46c83cb9893483c2b6018d65e4ed911063061d70e':raise SystemExit('Unsupported launcher.exe revision')
manifest=json.loads((r/'docs/hd-build.json').read_text())
if hashlib.sha256((r/'game/valve-ally.exe').read_bytes()).hexdigest()!=manifest['sha256']:raise SystemExit('HD build mismatch')
proton=find_proton(Path.home()/'.local/share/Steam', os.environ.get('VALVE_PROTON'))
prepare()
for n in ['logs','compatdata']:(r/n).mkdir(exist_ok=True)
env=os.environ.copy();env.update(json.loads((r/'source/runtime-env.json').read_text()))
env.update(STEAM_COMPAT_CLIENT_INSTALL_PATH=str(Path.home()/'.local/share/Steam'),STEAM_COMPAT_DATA_PATH=str(r/'compatdata'),PROTON_LOG='0',WINEDEBUG='-all',WAL_LOG='Z:'+str(r/'logs/payload.log').replace('/',chr(92)))
profile=(r/'dependencias/valve-limit-r.yaml').read_text()
match=re.search(r'^  WAL_PATCHES: "([^"]+)"',profile,re.M)
if not match:raise SystemExit('Missing upstream standalone profile')
env['WAL_PATCHES']=match.group(1)
env['DXVK_LOG_PATH']=str(r/'logs');env['PROTON_LOG_DIR']=str(r/'logs')
env.pop('LD_PRELOAD',None);env.pop('DXVK_HUD',None)
with (r/'logs/controls.log').open('a') as log:
 helper=subprocess.Popen(['python3',str(r/'source/controls.py')],env=env,stdout=log,stderr=subprocess.STDOUT)
 try:
  with (r/'logs/session.log').open('a') as out:
   print(f'Valve Limit R Proton {proton}', file=out, flush=True)
   result=subprocess.run([str(proton),'waitforexitandrun',str(r/'dependencias/wal-loader.exe'),str(r/'dependencias/wal_typex.dll'),str(r/'game/valve-ally.exe')],cwd=r/'game',env=env,stdout=out,stderr=subprocess.STDOUT)
 finally:
  helper.terminate();helper.wait(timeout=8);backup()
raise SystemExit(result.returncode)
