import base64, unittest
import test_loss_reconciliation as fixtures
from selective_plan import propose, collisions
from loss_reconciliation import reconcile

def enc(s): return base64.b64encode(s.encode()).decode()
class Correction(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.Tests(); self.f.setUp(); self.addCleanup(self.f.doCleanups)
    def test_collision(self):
        f=self.f; (f.p/'base').unlink(); (f.p/'base').mkdir(); (f.p/'base'/'child').write_text('x'); b=f.commit(); p=propose(f.p,f.a,b)
        self.assertEqual(set(collisions(p)),{enc('base'),enc('base/child')}); self.assertTrue(all(r['action']=='HOLD_PATH_COLLISION' for r in p['rows'] if r['path_b64'] in collisions(p)))
    def test_alternate(self):
        f=self.f; p=propose(f.p,f.a,f.b); (f.p/'new').rename(f.p/'saved'); c=f.commit(); r=reconcile(f.p,p,f.a,f.b,c,destinations={('source',enc('new')):enc('saved')}); self.assertEqual(r['counts']['VERIFIED_ALTERNATE_BYTES'],1); self.assertFalse(r['all_exact']); self.assertFalse(r['deletion_authorized'])
    def test_wrong_bytes(self):
        f=self.f; p=propose(f.p,f.a,f.b); r=reconcile(f.p,p,f.a,f.b,f.b,destinations={('source',enc('new')):enc('base')}); self.assertEqual(r['counts']['DIVERGENT'],1)
    def test_unknown_mapping(self):
        f=self.f; p=propose(f.p,f.a,f.b)
        with self.assertRaises(ValueError): reconcile(f.p,p,f.a,f.b,f.b,destinations={('source',enc('unknown')):enc('base')})
# Avoid unittest discovering the imported fixture twice.
