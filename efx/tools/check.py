"""Run from the project root using Python 3.12 on Linux."""
import hashlib,json,sys,time,subprocess,tempfile,zipfile,shutil
from pathlib import Path
from catalog import ROOT, read, require

def run(*args):
    start=time.monotonic()
    subprocess.run(args,cwd=ROOT,check=True,timeout=120)
    print(json.dumps({'stage':args[1:3],'ms':round(1000*(time.monotonic()-start)),'ok':True}),flush=True)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check():
    from jsonschema.validators import validator_for
    schema=read('products/python/finance_python_command.schema.json')
    validator=validator_for(schema)
    validator.check_schema(schema)
    validate=validator(schema)
    for item in read('products/python/finance_python_core_catalog.v1.0.0.json')['items']:
        validate.validate(item)
    run(sys.executable,'-B','gestao/validar.py')
    run(sys.executable,'-B','tools/build.py')
    dist=ROOT/'dist'
    page=dist/'index.html'
    first=sha(page)
    run(sys.executable,'-B','tools/build.py')
    require(sha(page)==first,'Build is not deterministic')
    run('node','tests/search.cjs','dist/search.json')
    run('node','tests/dom.cjs')
    run('node','tests/matrix.cjs')
    run(sys.executable,'-B','tools/bench.py')
    run(sys.executable,'-B','tools/package_preview.py')
    run(sys.executable,'-B','tests/integrity.py')
    run(sys.executable,'-B','tests/python_examples.py')
    run(sys.executable,'-B','tests/python_projections.py')
    run(sys.executable,'-B','tests/review.py')
    if '--browser' in sys.argv:
        run(sys.executable,'-B','tests/browser.py')
    with tempfile.TemporaryDirectory() as d:
        snapshot=Path(d)/'candidate.zip'
        with zipfile.ZipFile(snapshot,'w',zipfile.ZIP_DEFLATED) as z:
            z.write(page,'index.html')
        with zipfile.ZipFile(snapshot) as z:
            recovered=Path(z.extract('index.html',d))
        require(sha(recovered)==first,'Restore failure')
    print('PASS · offline restore',first,'· desktop release not authorized')

if __name__=='__main__':
    check()
