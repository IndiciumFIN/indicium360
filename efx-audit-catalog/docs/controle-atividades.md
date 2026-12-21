# Controle de atividades

Fonte única: [gestao/atividades.json](../gestao/atividades.json). Cada atividade cruza **entrega × vertical × camadas** e tem executor (HUMANO, IA ou CI), critério mensurável, escopo de arquivos, dependências e evidência. A única fonte dos pesos é `peso_pct` em [entregas.json](../gestao/entregas.json). As 13 atividades `baseline` incluem três em entregas ainda abertas (E04, E05 e E08) e aguardam ratificação humana no primeiro PR.

## Instalação e revisão

O PR inicial fica restrito aos 11 caminhos de instalação e dispensa o ID, pois a base ainda não contém a matriz. Se a leitura da base falhar, o CI bloqueia. Após a instalação exige-se uma atividade por PR. Renomeações são verificadas como remoção e criação. Não se pode excluir IDs nem atribuir novas exceções baseline. Atividades livres dispensam dependências entre entregas, mantendo as dependências explícitas entre atividades. Referências externas de evidência exigem conferência humana.

A-E05-01 registra a correção da descrição na R6. Seu crédito parcial é 10 ÷ 5 = 2 pontos percentuais. Nenhum ensaio de G2 foi realizado por essa correção. Para entregas concluídas o controle verifica arquivo e, quando indicada, seção Markdown no formato `## E01` correspondente à entrega. A suficiência do conteúdo depende de revisão.

## O que o CI recusa

| Situação | Onde é barrada |
|---|---|
| PR sem a linha `Atividade: A-EXX-XX` | `tools/atividades.py pr` |
| Atividade citada ainda PENDENTE ou BLOQUEADA | `pr` |
| Arquivo alterado fora do `escopo` das atividades citadas | `pr` |
| Atividade alterada no JSON e não citada no PR | `pr` |
| Atividade iniciada ou concluída com dependência aberta (da atividade ou da entrega) | `validar` |
| Conclusão sem evidência no formato `arquivo:`, `pr:`, `run:` ou `registro:`, ou com arquivo inexistente | `validar` |
| Atividade HUMANO concluída sem executor e aprovador, ou com os dois iguais | `validar` |
| Entrega CONCLUIDO em `entregas.json` com atividade aberta | `validar` |
| PR declarado com IA que conclui atividade HUMANO | `pr` |
| PR declarado com IA que altera gates, ensaios, g2_casos, riscos, pesos, critério, executor ou escopo | `pr` |

Gates e resultados de ensaio continuam validados por `gestao/validar.py`. Este controle é uma camada acima.

## Limites que o código não resolve

- A declaração de IA no PR é marcada por quem abre o PR. O CI só pode agir sobre o que está declarado. Por isso as duas travas abaixo são obrigatórias.
- O CI não sabe quem é humano. Quem impede uma IA de aprovar a si mesma é a revisão obrigatória do GitHub.

## Configuração no GitHub (só o proprietário pode fazer)

1. **Settings → Branches → regra para `efx`:**
   - exigir pull request antes de mesclar;
   - exigir 1 aprovação, descartar aprovações antigas após novo commit;
   - exigir revisão dos proprietários do código (CODEOWNERS);
   - exigir os checks `offline` e `atividades`;
   - incluir administradores e bloquear push direto e force-push.
2. **`.github/CODEOWNERS`:** descomentar as linhas e trocar `@USUARIO-OU-EQUIPE` por usuário ou equipe com permissão de escrita. Cubra `gestao/`, `.github/`, `tools/atividades.py`, `tests/atividades.py` e `AGENTS.md`, para que nenhuma regra seja afrouxada sem revisão.
3. **Conta da IA** com permissão de escrita apenas para abrir PR, sem permissão de administrador e fora da lista de proprietários. Assim ela não aprova o próprio PR.
4. **Issues por atividade (opcional):** `python3 -B tools/atividades.py issues` gera uma linha JSON por atividade, sem acessar a rede. Para criar as issues com a CLI do GitHub, rodar por quem tem permissão:

```sh
python3 -B tools/atividades.py issues | while read -r l; do
  gh issue create --title "$(jq -r .title <<<"$l")" --body "$(jq -r .body <<<"$l")" $(jq -r '.labels[]|"--label "+.' <<<"$l")"
done
```

5. **GitHub Projects (opcional):** criar um projeto com as issues e os campos Entrega, Vertical, Executor e Estado. Mover o cartão para "Concluído" só depois do PR mesclado.

## Fluxo de uma atividade

1. A issue da atividade é aberta e o `estado` passa para EM_CURSO num PR pequeno, ou no mesmo PR da atividade.
2. Quem executa abre o PR com `Atividade: A-EXX-XX`, a declaração de IA e a evidência.
3. O CI roda `offline` e `atividades`. O revisor humano aprova.
4. Na mesclagem, `estado` vira CONCLUIDO com `evidencia` e, para HUMANO, `executado_por` e `aprovado_por`.

## Completude

`python3 -B tools/atividades.py progresso` mostra a completude formal por quantidade, a ponderada por entrega concluída e a parcial, que credita atividades concluídas com evidência. Também mostra os ensaios executados em 346 e os gates aprovados. A parcial não substitui a homologação. Execução funcional e gates continuam em 0 até haver ensaio real e aprovação.

## Camada T2

Sem atividades de propósito. Integração e gateway só entram se houver oferta conectada, o que está fora do escopo atual.
