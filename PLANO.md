# Indicium360 | Plano único de plataforma e produtos

Base financeira d9c82fb • 20/12/2026 • Homologação bloqueada

A plataforma sustenta produtos independentes. Toda saída financeira deve ser rastreável por tenant, empresa, período, conta, versões de balancete e plano, regra, versão da fórmula e norma aplicável. Correções após fechamento produzem nova versão vinculada à anterior. O repositório público admite apenas dados sintéticos. Manter as evidências reais em ambiente controlado e registrar referências autorizadas.

## Sequência e decisão

As letras identificam etapas de execução. G, E, D e T1–T6 identificam capacidades horizontais. Cada camada posterior terá PR próprio sobre a base financeira após a aceitação das dependências. O [registro de entregas](gestao/entregas.json) é a fonte de estado e o [catálogo](gestao/arquitetura.json) especifica motores, contratos, dependências principais e aceite. A árvore de diretórios delimita responsabilidades futuras.

| Etapa | Entregas | Dependência e decisão |
|---|---|---|
| H · fase 0 | H01–H07 | [Higiene e inventário](docs/etapa-A.md). Preservar origem e bloquear regressões antes de executar código novo |
| A · governança | A01–A03 | G define controles transversais e protótipo de decisão local. A03 exige revisão independente |
| B · fase 1 | B01–B05 | Identidade T1, G persistente, D e T3 básico. Comprovar continuidade mínima e restaurar ambiente antes dos produtos |
| C · fase 2 | C01–C07 | FINSys e INDSys com prontidão CPC 51, dados sintéticos e homologação conjunta |
| D · fase 3 | D01–D02 | ControlSys aplica o catálogo de G para cada cliente com execução e aceite segregados |
| E · fase 4 | E01–E10 | Expansões por demanda. Cada produto exige aceite do núcleo, decisão de escopo e homologação própria |
| F · fase 5 | F01–F07 | Escala com múltiplos serviços e equipes. Revisar dependências de implantação por decisão formal antes da adoção |

O roteiro F pressupõe o ciclo de decisões sobre as expansões. Se parte do portfólio não for autorizada, replanejar as dependências por PR em vez de marcar desenvolvimento inexistente como concluído. Serviços básicos necessários aos produtos entram em B e C. A fase F amplia sua operação.

## Capacidades compartilhadas

| Área | Contrato mínimo e evolução |
|---|---|
| G | COSO orienta riscos, segregação e evidências. COBIT orienta decisão, métricas e mudança. RiskRegister liga risco, controle, dono, revisão e exceção. O catálogo comum abastece ControlSys sem compartilhar dados entre clientes |
| E | Design System com componentes, tokens, acessibilidade WCAG 2.1 AA e testes por canal. BFF adapta a resposta web ou móvel. Micro-frontends dependem de autonomia de equipes |
| D | MDM define IDs, dicionários, vigência e contratos. Domínios respondem pelos dados e publicam versões compatíveis. Análises horizontal e vertical são serviços compartilhados expostos por INDSys |
| T1 | SSO, MFA, IAM/CIAM, OIDC, OAuth 2.0, RBAC e ABAC com negação padrão. Avaliar tokens curtos e renovação rotativa, cofre e segredos dinâmicos, criptografia em trânsito e repouso, WAF, DDoS e bots. Em múltiplos serviços exigir mTLS e avaliar identidade de carga SPIFFE/SPIRE |
| T2 | Gateway aplica limites, roteamento, escopo e cache isolado. Com eventos, testar outbox, idempotência, indisponibilidade, fila de falhas e replay. Avaliar service mesh ou Saga só quando houver necessidade distribuída |
| T3 | Correlacionar logs sem PII, métricas e traces com OpenTelemetry. Definir janela, SLI, SLO e orçamento de erro por jornada. Esgotamento prioriza estabilidade. Simular falhas com timeout, retries limitados a operações seguras e circuit breaker |
| T4 | Dados como produto com responsável por domínio, contrato, qualidade, catálogo e linhagem. Separar ingestão bruta de transformação ELT testada e versionada. Avaliar lakehouse e Data Mesh por volume, autonomia, privacidade e custo |
| T5 | CI/CD, verificações de código, dependências e imagens, IaC, GitOps e reversão. IDP oferece modelos pré-aprovados de serviço, pipeline e produto de dados. FinOps atribui computação, rede, armazenamento e consultas por produto, alerta ociosidade e orçamento |
| T6 | Aprovar RPO e RTO por serviço e testar restauração de dados, versões, regras e trilhas em ambiente isolado. Medir tempo e perdas antes da liberação |

**Opções para avaliação.** Keycloak, Auth0, Okta ou Cognito para identidade. Vault ou Secrets Manager para segredos. OPA/Rego para políticas. Kong ou Apigee para gateway. Kafka ou RabbitMQ para eventos. Istio ou Linkerd para malha. Grafana, Datadog ou Dynatrace para telemetria. Airflow, Snowflake e Databricks para orquestração ou dados. Backstage, Kubernetes e Terraform para plataforma. Registrar em decisão de arquitetura o problema, alternativas, interoperabilidade, custo, operação, segurança, saída e teste comparativo antes de contratar.

## Fluxo de referência e limites

1. O gateway valida sessão e contexto. A política restringe a empresa e a operação. O serviço repete a autorização na persistência.
2. Import valida CSV, TXT ou Excel por período e versão. Rejeitar o lote inteiro diante de erro. Verificar plano de cinco níveis, contas analíticas, totalizadores, duplicatas, cargas concorrentes e limite de 36 versões.
3. FINSys concilia BP, DRE, DRA, DMPL, DFC e DVA. INDSys resolve fórmulas por versão. Tratar grupo ausente, saldo zero e denominador indefinido separadamente. Os testes devem incluir as quatro ordens de grupos do [cenário de referência](homologacao/liquidez.json).
4. ControlSys consome políticas comuns e registra execução de controles do cliente. Workflow impede autoaprovação e encaminha desvios. Document Store guarda memória e evidência. Reporting publica somente a versão conciliada e autorizada. Esses quatro serviços de suporte não são produtos.
5. O fechamento vincula decisão e evidências à versão. Em falha, suspender publicação, preservar a trilha e restaurar a última versão aprovada. Sem versão aprovada, manter indisponível.

## Referências e aplicabilidade

O registro normativo deverá identificar emissor, entidade, jurisdição, período, edição, vigência, fonte oficial, regra, aprovador e casos de teste. Estas referências orientam o projeto. A implementação e a certificação exigem evidências próprias.

- FINSys deve manter perfis separados CPC 26 (R1)/IAS 1 e CPC 51/IFRS 18. Para companhias abertas, a [Resolução CVM 237](https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/200/resol237.pdf) estabelece adoção para exercícios iniciados em ou após 01/01/2027. Verificar também a revisão 28 e a Resolução 238. Não aplicar a data indiscriminadamente a outras entidades. Testar períodos iniciados nos dois lados da transição, comparativos, categorias e subtotais da DRE, divulgações aplicáveis e preservação da versão anterior.
- DFC usa CPC 03/IAS 7 e DVA usa CPC 09 conforme aplicabilidade. Validar o fluxo indireto e exigir recebimentos e pagamentos rastreados para o direto. O legado devolve falha no direto e simplifica o resultado líquido. Conferir receita bruta versus líquida, tributos e participações.
- LeaseSys, ImpairSys, DerivaSys e ValuaSys seguem respectivamente CPC 06 (R2)/IFRS 16, CPC 01/IAS 36, CPC 48/IFRS 9 e CPC 46/IFRS 13. ComplySys, FraudSys e ControlSys exigem revisão humana dos casos. DataSys fornece dados licenciados, DashSys concilia KPIs, PlanSys mantém cenários isolados e ESGSys registra metodologia GRI/ISSB quando aplicável.
- Referências de governança propostas incluem COSO, COBIT, ISO 31000, ISO 37001, normas de auditoria interna e LGPD. Associar ISO/IEC 27001:2022 ao SGSI e monitoramento, ISO 9001:2015 à qualidade, ISO 22301 à continuidade e WCAG 2.1 AA à experiência. Confirmar edição e aplicabilidade por controle.

## Operação do plano

Cada PR vincula entrega, escopo, risco, teste, SHA e reversão. Revisar semanalmente bloqueios, defeitos reabertos, custo e cobertura. Atualizar o JSON com responsável efetivo, prazo acordado e evidência. Não estimar conclusão dos produtos pela quantidade de documentos ou diretórios. O CI verifica higiene e consistência. Liberação requer revisão independente por regra, entidade e período.
