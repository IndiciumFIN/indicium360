"""Exercise the compiled page in a temporary browser profile, without a server."""
import subprocess,tempfile,shutil
from pathlib import Path
import hashlib,base64

browser=shutil.which('google-chrome') or shutil.which('chromium')
page=Path('dist/index.html').read_text()
original=page.split('<script>')[1].split('</script>')[0]
def digest(code):
    return base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
assert digest(original) in page
test="""
function ensure(x){if(!x)throw Error("smoke");}
ensure(document.querySelectorAll('article').length===73);
$('query').value='F4';$('query').dispatchEvent(new Event('input'));
ensure(document.querySelectorAll('article').length===2);
$('reset').click();
$('product').value='learning';$('product').dispatchEvent(new Event('change'));
ensure(document.querySelectorAll('article').length===4);
$('product').value='python';$('product').dispatchEvent(new Event('change'));
for(const mode of ['smart','efx','familiar']){
 $('view').value=mode;$('view').dispatchEvent(new Event('change'));
 const cards=[...document.querySelectorAll('article')];
 ensure(cards.length===38);
 ensure(new Set(cards.map(c=>c.dataset.id)).size===38);
 for(const c of cards){
   const item=db.python.find(x=>x.id===c.dataset.id);
   ensure(item && item.views[mode] && c.querySelector('p').textContent===item.views[mode]);
 }
}
ensure(document.documentElement.scrollWidth<=window.innerWidth);
document.body.dataset.efx='passed';
"""
with tempfile.TemporaryDirectory() as d:
    file=Path(d)/'test.html'
    file.write_text(page.replace(digest(original),digest(original+test)).replace(original,original+test))
    for width in (390,768,1440):
        r=subprocess.run([browser,'--headless','--disable-gpu','--no-first-run',
                          f'--user-data-dir={d}/profile',f'--window-size={width},900',
                          '--dump-dom',file.as_uri()],capture_output=True,timeout=40)
        if r.returncode or b'data-efx="passed"' not in r.stdout:
            raise RuntimeError((width,r.stderr[-250:]))
        print('Chrome',width,'PASS')

bench=Path('dist/bench.html').read_text()
src=bench.split('<script>')[1].split('</script>')[0]
assert digest(src) in bench
probe="""
let total=0;
for (const batch of $('batch').options){
 $('batch').value=batch.value;selectBatch();
 total+=$('case').options.length;
}
$('save').click();
if(total===346 && entries.size===0 && $('state').textContent.includes('Preencha'))
 document.body.dataset.matrix='passed';
"""
with tempfile.TemporaryDirectory() as d:
    page=Path(d)/'bench.html'
    page.write_text(bench.replace(digest(src),digest(src+probe)).replace(src,src+probe))
    r=subprocess.run([browser,'--headless','--disable-gpu','--no-first-run',
                      f'--user-data-dir={d}/profile','--dump-dom',page.as_uri()],
                     capture_output=True,timeout=40)
    if r.returncode or b'data-matrix="passed"' not in r.stdout:
        raise RuntimeError(('bench',r.stderr[-250:]))
    print('Chrome 346 desktop cases listed, blank record rejected')
