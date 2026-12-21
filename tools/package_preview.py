"""Reproducible, uncompressed offline preview. Excludes all private observations."""
import hashlib,zipfile
from catalog import ROOT,require

def build():
    dist=ROOT/'dist'
    files={name:(dist/name).read_bytes() for name in ('index.html','bench.html')}
    files['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+name+'\n' for name,b in files.items()).encode()
    target=dist/'EFX_Previa_R3.zip'
    with zipfile.ZipFile(target,'w') as z:
        for name,data in files.items():
            info=zipfile.ZipInfo(name,(2026,12,20,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data)
    with zipfile.ZipFile(target) as z:
        require(z.namelist()==list(files) and all(z.read(n)==files[n] for n in files),'ZIP')
    return hashlib.sha256(target.read_bytes()).hexdigest()

if __name__=='__main__':
    first=build()
    require(first==build(),'ZIP divergente')
    print('Preview ZIP',first)
