import unittest,tempfile,subprocess,os,base64
from pathlib import Path
from selective_plan import propose,verify,stage_additions

class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.git('init','-q');self.git('config','user.email','test@example.invalid');self.git('config','user.name','Test')
        for n,v in {'same':'a','conflict':'old','target':'t','mode':'m'}.items(): (self.p/n).write_text(v)
        self.target=self.commit();(self.p/'conflict').write_text('new');(self.p/'added').write_text('new file');(self.p/'alias').write_text('a');(self.p/'target').unlink();os.chmod(self.p/'mode',0o755);(self.p/'link').symlink_to('same');(self.p/'lfs').write_text('version https://git-lfs.github.com/spec/v1\noid sha256:'+'a'*64+'\nsize 10\n');self.source=self.commit()
    def git(self,*a): return subprocess.check_output(['git','-C',str(self.p),*a]).decode().strip()
    def commit(self): self.git('add','-A');self.git('commit','-qm','fixture');return self.git('rev-parse','HEAD')
    def plan(self): return propose(self.p,self.target,self.source)
    def action(self,n): return next(x['action'] for x in self.plan()['rows'] if base64.b64decode(x['path_b64']).decode()==n)
    def test_same(self): self.assertEqual(self.action('same'),'KEEP_TARGET')
    def test_conflict(self): self.assertEqual(self.action('conflict'),'REVIEW_CONFLICT')
    def test_add(self): self.assertEqual(self.action('added'),'CANDIDATE_ADD')
    def test_alias(self): self.assertEqual(self.action('alias'),'REVIEW_ALIAS')
    def test_target(self): self.assertEqual(self.action('target'),'KEEP_TARGET')
    def test_mode(self): self.assertEqual(self.action('mode'),'REVIEW_MODE')
    def test_link(self): self.assertEqual(self.action('link'),'HOLD_EXTERNAL_OR_LINK')
    def test_lfs(self): self.assertEqual(self.action('lfs'),'HOLD_EXTERNAL_OR_LINK')
    def test_tamper(self):
        p=self.plan();self.assertTrue(verify(self.p,p,self.target,self.source));p['rows'][0]['apply_authorized']=True;self.assertFalse(verify(self.p,p,self.target,self.source))
    def test_stale(self):
        p=self.plan();(self.p/'extra').write_text('x');new=self.commit();self.assertFalse(verify(self.p,p,self.target,new))
    def test_readonly(self):
        before=self.git('status','--porcelain');p=self.plan();self.assertEqual(before,self.git('status','--porcelain'));self.assertFalse(p['apply_authorized']);self.assertTrue(all(not r['deletion_authorized'] for r in p['rows']))

    def test_stage_additions(self):
        before=self.git('rev-parse','HEAD')
        result=stage_additions(self.p,self.plan(),self.target,self.source)
        self.assertEqual(result['additions'],[base64.b64encode(b'added').decode()])
        self.assertEqual(self.git('show',result['tree']+':added'),'new file')
        self.assertEqual(self.git('show',result['tree']+':conflict'),'old')
        self.assertEqual(self.git('rev-parse','HEAD'),before)
        self.assertFalse(result['publication_authorized'])
    def test_stage_tampered_plan(self):
        p=self.plan();p['rows'][0]['action']='CANDIDATE_ADD'
        with self.assertRaisesRegex(ValueError,'INVALID_OR_STALE_PLAN'):
            stage_additions(self.p,p,self.target,self.source)

    def test_multibranch_identical_additions(self):
        from consolidation_ci import consolidate_candidates
        candidate=stage_additions(self.p,self.plan(),self.target,self.source)
        result=consolidate_candidates(self.p,self.target,[dict(candidate,branch='a'),dict(candidate,branch='b')])
        self.assertEqual(result['tree'],candidate['tree'])
        self.assertEqual(result['accepted'][0]['origins'],['a','b'])
        self.assertFalse(result['deletion_authorized'])
    def test_multibranch_conflicting_additions(self):
        from consolidation_ci import consolidate_candidates
        first=stage_additions(self.p,self.plan(),self.target,self.source)
        (self.p/'added').write_text('different')
        other=self.commit()
        second=stage_additions(self.p,propose(self.p,self.target,other),self.target,other)
        result=consolidate_candidates(self.p,self.target,[dict(first,branch='a'),dict(second,branch='b')])
        self.assertEqual(result['tree'],self.git('rev-parse',self.target+'^{tree}'))
        self.assertEqual(result['conflicts'][0]['reason'],'DIVERGENT_ORIGINS')
        self.assertEqual(result['accepted'],[])
    def test_multibranch_reject_undeclared(self):
        from consolidation_ci import consolidate_candidates
        candidate=stage_additions(self.p,self.plan(),self.target,self.source)
        with self.assertRaisesRegex(ValueError,'UNDECLARED_ADDITIONS'):
            consolidate_candidates(self.p,self.target,[dict(candidate,branch='a',additions=[])])

    def test_candidate_tree_identity_reconciliation(self):
        from consolidation_ci import tree_identities
        from disposition import files
        candidate=stage_additions(self.p,self.plan(),self.target,self.source)
        observed=tree_identities(self.p,candidate['tree'])
        expected={(path,row['sha']) for path,row in files(self.p,self.target).items()}
        expected.add(('added',self.git('rev-parse',self.source+':added')))
        self.assertEqual(observed,expected)
        with self.assertRaisesRegex(ValueError,'NOT_COMMIT'):
            files(self.p,candidate['tree'])

    def test_stage_reconciliation_never_inherits_approval(self):
        from consolidation_ci import stage_reconciliation
        stages=['inventory','classification','content_review','pilot_mapping',
                'normative_mapping','contract_validation','technical_completion','human_approval']
        row={'path':'same','blob_sha':'old','stages':{s:'DONE' for s in stages}}
        register={'stages':stages,'artifacts':[row,dict(row,path='duplicate'),dict(row,path='duplicate')]}
        result=stage_reconciliation(register,{('same','old'),('same','new'),('new','new'),('duplicate','old')})
        self.assertEqual(result['identity_counts'],{'EXACT':1,'CHANGED':1,'NEW':1,'DUPLICATE':1})
        self.assertEqual(len(result['stage_counts']),8)
        for item in result['rows']:
            self.assertTrue(all(not s['reuse_authorized'] for s in item['stages'].values()))
        self.assertFalse(result['canonical_mutation'])


    def test_scope_limited_staging(self):
        result=stage_additions(self.p,self.plan(),self.target,self.source,eligible_paths=set())
        self.assertEqual(result['additions'],[])
        self.assertEqual(result['tree'],self.git('rev-parse',self.target+'^{tree}'))
        with self.assertRaisesRegex(ValueError,'INVALID_ADDITION_SCOPE'):
            stage_additions(self.p,self.plan(),self.target,self.source,eligible_paths={'unknown'})

    def test_scope_guard_no_historical_or_other_project_additions(self):
        from consolidation_ci import addition_scope
        row={'branch':'claude/efx-p0','classification':'INCORPORATE','ownership':'EFX_EXCLUSIVE'}
        self.assertEqual(addition_scope(row),'CANDIDATE_ADD_ONLY')
        self.assertEqual(addition_scope(dict(row,classification='ARCHIVE')),'RETAIN_IN_GIT_HISTORY')
        self.assertEqual(addition_scope(dict(row,classification='DUPLICATE')),'HOLD_ALIAS_OR_MODE')
        self.assertEqual(addition_scope(dict(row,ownership='EFX_SHARED')),'HOLD_APPLICABILITY_OR_SHARED_CONTROL')
        self.assertEqual(addition_scope(dict(row,branch='plano/indicium360-recuperacao')),'PRESERVE_OUTSIDE_AUTOMATIC_SCOPE')
        self.assertEqual(addition_scope(dict(row,branch='revert-3-plano/efx-controle-atividades-r7')),'PRESERVE_OUTSIDE_AUTOMATIC_SCOPE')

    def test_ancestor_retirement_with_historical_blobs(self):
        from disposition import build
        from consolidation_ci import retirement_queue
        name='claude/efx-p0'
        branches={'ChuchuBeleza':self.source,name:self.target}
        rows=build(self.p,branches)
        backup={'status':'RESTORED_VISIBLE_BRANCHES','branches':{'refs/heads/'+name:self.target}}
        history=[{'branch':name,'source_only':[]}]
        queue=retirement_queue(self.p,branches,'ChuchuBeleza',rows,backup,history)
        self.assertEqual(queue[0]['priority'],'GIT_RETENTION_PROVEN_REVIEW_FIRST')
        self.assertTrue(queue[0]['git_history_retention_proven'])
        self.assertTrue(queue[0]['pinned_backup_restored'])
        self.assertFalse(queue[0]['deletion_authorized'])
        self.assertFalse(queue[0]['formal_closure'])
        self.assertIn('OPEN_PR_AND_BRANCH_PROTECTION_UNVERIFIED',queue[0]['holds'])

    def test_non_ancestral_plan_prepares_without_applying(self):
        from disposition import build
        from consolidation_ci import retirement_queue, non_ancestral_plan
        self.git('checkout','-q','--detach',self.target)
        (self.p/'only-side').write_text('divergent')
        side=self.commit()
        self.git('checkout','-q',self.source)
        branches={'ChuchuBeleza':self.source,'claude/efx-m02':side,'indicium360':side,'efx':self.source}
        rows=build(self.p,branches)
        plan=non_ancestral_plan(retirement_queue(self.p,branches,'ChuchuBeleza',rows))
        actions={row['branch']:row['action'] for row in plan['rows']}
        self.assertEqual(actions['claude/efx-m02'],'PREPARE_OURS_RETENTION')
        self.assertEqual(actions['indicium360'],'DO_NOT_ABSORB')
        self.assertEqual(actions['efx'],'ALREADY_RETAINED')
        self.assertEqual(plan['prepare_ours_retention'],1)
        self.assertEqual(plan['do_not_absorb'],1)
        self.assertFalse(plan['merge_executed'])
        self.assertFalse(plan['canonical_mutation'])
        self.assertTrue(all(not row['apply_authorized'] and not row['deletion_authorized'] for row in plan['rows']))
        self.assertEqual(self.git('rev-parse','HEAD'),self.source)

    def test_retirement_rejects_unrestored_or_other_project(self):
        from disposition import build
        from consolidation_ci import retirement_queue
        branches={'ChuchuBeleza':self.source,'claude/efx-p0':self.target,'indicium360':self.target}
        rows=build(self.p,branches)
        queue=retirement_queue(self.p,branches,'ChuchuBeleza',rows)
        self.assertEqual(queue[0]['priority'],'HOLD_RECONCILIATION')
        self.assertEqual(queue[1]['priority'],'PRESERVE_SCOPE')
        self.assertTrue(all(not r['deletion_authorized'] for r in queue))

    def test_literal_control_reference_is_reported(self):
        from consolidation_ci import branch_reference_paths
        (self.p/'tools').mkdir()
        (self.p/'tools'/'use.py').write_text('branch = "claude/efx-p0"')
        head=self.commit()
        self.assertEqual(branch_reference_paths(self.p,head,'claude/efx-p0'),['tools/use.py'])
        self.assertEqual(branch_reference_paths(self.p,head,'unknown-branch'),[])
