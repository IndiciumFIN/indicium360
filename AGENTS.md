# Regras para agentes de IA neste repositório

Leia antes de qualquer alteração. O controle é verificado pelo CI e pela revisão humana, não por esta página.

1. **Uma atividade por PR.** Escolha uma atividade de [gestao/atividades.json](gestao/atividades.json) em estado EM_CURSO, ou em PENDENTE sem dependência aberta. Cite no corpo do PR: `Atividade: A-EXX-XX`.
2. **Só o escopo.** Altere apenas arquivos listados em `escopo` da atividade, mais `gestao/atividades.json`.
3. **Marque a declaração de IA** no template do PR. Com ela marcada, o CI recusa concluir atividade de executor HUMANO e recusa alterar gates, ensaios, g2_casos, riscos, peso_pct e critérios.
4. **Nunca registre resultado de ensaio.** PASSOU, FALHOU e BLOQUEADO só entram por quem executou o ensaio no Excel real. Não invente hash, executor, versão ou evidência.
5. **Não aprove.** Aprovação de gate e aceite de atividade são humanos, com revisor diferente do executor.
6. **Conclusão exige evidência** no formato `arquivo:`, `pr:`, `run:` ou `registro:`, e as dependências concluídas.
7. **Antes de abrir o PR**, rode `python3 -B tools/atividades.py validar` e `python3 -B tests/atividades.py`.
8. Dúvida sobre escopo, critério ou decisão que cabe a pessoa: pare e pergunte no PR. Não amplie o escopo para fazer a atividade caber.

## Proposta de transição — autorização do proprietário

DRAFT — vinculada às issues #5 e #6. A autorização expressa do proprietário para preparar esta mudança não constitui aprovação independente, aceite de gate ou evidência de teste. A implantação exige revisão dos validadores e homologação. O register versionado deverá preservar baseline, versões, hashes, destinos, resultados e evidências. A alteração de escopo e a criação de atividades devem ser formalizadas pelo proprietário antes da integração. Nenhuma regra vigente é revogada por esta proposta.
