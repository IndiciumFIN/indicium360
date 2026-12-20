import importlib.util
import unittest
from pathlib import Path
from gestao.validar import validate, read

spec=importlib.util.spec_from_file_location('kernel',Path(__file__).resolve().parents[1]/'platform/governance/policy_kernel.py')
kernel=importlib.util.module_from_spec(spec)
spec.loader.exec_module(kernel)
user=dict(tenant='T',empresa='A',id='R',papel='revisor')
doc=dict(tenant='T',empresa='A',autor='P',estado='ABERTO',versao='1')


class Controle(unittest.TestCase):
    def test_decisoes(self):
        for a,r,acao,motivo in [
            (user,doc,'aprovar','OK'),
            (user,dict(doc,estado='FECHADO'),'consultar','OK'),
            (dict(user,papel='preparador'),doc,'editar','OK'),
            ({},doc,'aprovar','CONTEXTO'),
            (user,dict(doc,empresa='B'),'consultar','ESCOPO'),
            (dict(user,tenant='U'),doc,'aprovar','ESCOPO'),
            (user,dict(doc,autor='R'),'aprovar','SEGREGACAO'),
            (dict(user,papel='preparador'),dict(doc,estado='FECHADO'),'editar','FECHAMENTO'),
            (user,doc,'excluir','PERMISSAO'),
            (dict(user,papel='leitor'),doc,'aprovar','PERMISSAO'),
            (user,dict(doc,versao=' '),'consultar','CONTEXTO')]:
            with self.subTest(acao=acao,motivo=motivo):
                d=kernel.avaliar(a,r,acao)
                self.assertEqual((d['permitido'],d['motivo']),(motivo=='OK',motivo))

    def test_dependencia(self):
        for bad in ('evidencia','depende','estado'):
            itens=read('gestao/entregas.json')
            if bad=='evidencia':
                itens[0]['evidencia']=None
            elif bad=='depende':
                itens[0]['depende']=['F07']
            else:
                itens[0]['estado']='INVALIDO'
            with self.assertRaises(ValueError):
                validate(itens)

    def test_sem_atalhos(self):
        for codigo in ('A01','B01','C01','D01','E01','F01'):
            itens=read('gestao/entregas.json')
            next(t for t in itens if t['id']==codigo)['depende']=[]
            with self.assertRaises(ValueError):
                validate(itens)

    def test_aceite_independente(self):
        itens=read('gestao/entregas.json')
        item=next(t for t in itens if t['id']=='A03')
        item.update(estado='CONCLUIDO',evidencia='ata',executor='A',revisor='A')
        with self.assertRaises(ValueError):
            validate(itens)
