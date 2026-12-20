"""Decisão local sobre atributos previamente autenticados. Sem persistência ou IAM."""
import json
from pathlib import Path

POLICY = json.loads((Path(__file__).resolve().parents[2]/'00-policies/acesso.json').read_text())


def avaliar(ator, recurso, acao):
    def resultado(motivo):
        return {'permitido': motivo == 'OK', 'motivo': motivo, 'politica': POLICY['versao']}

    if not isinstance(ator, dict) or not isinstance(recurso, dict):
        return resultado('CONTEXTO')
    for obj, campos in [(ator, ('tenant','empresa','id','papel')),
                        (recurso, ('tenant','empresa','autor','estado','versao'))]:
        if any(not isinstance(obj.get(k), str) or not obj[k].strip() for k in campos):
            return resultado('CONTEXTO')
    if any(ator[k] != recurso[k] for k in ('tenant','empresa')):
        return resultado('ESCOPO')
    if not isinstance(acao, str) or ator['papel'] not in POLICY['acoes'].get(acao, []):
        return resultado('PERMISSAO')
    if recurso['estado'] not in ('ABERTO','FECHADO'):
        return resultado('CONTEXTO')
    if recurso['estado']=='FECHADO' and acao!='consultar':
        return resultado('FECHAMENTO')
    if acao=='aprovar' and ator['id']==recurso['autor']:
        return resultado('SEGREGACAO')
    return resultado('OK')
