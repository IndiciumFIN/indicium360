# Matriz normativa e tecnologica de referencia para plataformas digitais

**Versao:** 0.1.0
**Estado:** CANDIDATE / HOLD_SCOPE_CONFIRMATION
**Data da proposta:** 2027-01-02
**Escopo-base proposto:** plataforma web/SaaS corporativa, modular e interoperavel, com APIs publicas e privadas, potencial multi-tenant e recursos opcionais de IA. Essa descricao nao confirma que cada capacidade esteja no escopo aprovado do produto.

Esta matriz organiza referencias e controles candidatos para revisao. Nao declara conformidade, certificacao, vigencia ou obrigatoriedade legal. A presenca de uma referencia nao significa que ela se aplique a todos os modulos. Cada requisito deve ser confirmado contra fonte oficial, edicao, jurisdicao, perfil de aplicabilidade, clausula, controle, teste, evidencia e aprovacao do responsavel.

## 1. Classes e prioridades

As classes descrevem a natureza da referencia; a prioridade descreve a ordem proposta de implantacao. Sao dimensoes independentes.

| Classe | Natureza | Exemplos candidatos |
|---|---|---|
| LEG | Legislacao | LGPD, Marco Civil da Internet |
| REG | Regulamentacao | ANPD e reguladores setoriais, quando aplicaveis |
| NOR | Norma tecnica | ISO, IEC, IEEE, ABNT |
| ESP | Especificacao | JSON Schema, OpenAPI, JSON-LD |
| PRO | Protocolo | HTTP, TLS, OAuth |
| FRA | Framework | COBIT, COSO, NIST CSF |
| VOC | Vocabulario semantico | Schema.org, SKOS, Dublin Core |
| BPR | Boa pratica | OWASP, SOLID, Twelve-Factor App |
| ECO | Requisito de ecossistema | Open Graph, X Cards, Google Search |
| INT | Norma interna | Politicas aprovadas, Design System e convencoes internas |

| Prioridade | Regra de selecao |
|---|---|
| P0 | Requisito legal aplicavel, controle critico ou capacidade indispensavel a operacao segura |
| P1 | Fundacao estrutural de arquitetura, qualidade, interoperabilidade ou governanca |
| P2 | Maturidade, otimizacao e evolucao |
| C | Condicional a setor, jurisdicao, contrato, perfil ou funcionalidade habilitada |

## 2. Capacidades de plataforma propostas

Implementar controles rastreaveis, nao "a norma inteira". Cada controle deve ter dono, criterio de aplicabilidade, regra ou procedimento, teste, evidencia e revisao.

| Capacidade logica | Controles de plataforma candidatos | Prioridade proposta |
|---|---|---|
| Registro normativo e de controles | Autoridade, identificador, edicao, vigencia, clausula, jurisdicao, perfil, aplicabilidade, licenca, dono, controle, teste, evidencia, excecao e historico de revisao | P0 |
| Contratos de dados e APIs | JSON Schema para estrutura de documentos; OpenAPI para APIs HTTP; validacao de compatibilidade e exemplos | P0 |
| Dados semanticos | JSON-LD para representar grafos e Schema.org como vocabulario quando o conteudo real justificar; nao confundir com validacao estrutural JSON Schema | P1 |
| Metadados web e compartilhamento | Para paginas publicas elegiveis, gerar metadados Open Graph, incluindo `og:image`, de fonte canonica. Usar imagem absoluta HTTPS, fallback, MIME e protecao contra dados confidenciais | P0, somente para paginas publicas |
| Imagens sociais | 1200 x 630 px pode ser convencao interna preferencial e testavel; nao registrar essa dimensao como requisito universal do Open Graph | P1 |
| Acessibilidade e design system | Criterios WCAG aplicaveis, testes automatizados e revisao humana, componentes e tokens acessiveis | P0/P1 conforme perfil |
| Seguranca, identidade e privacidade | Acesso minimo, segregacao multi-tenant se habilitada, gestao de vulnerabilidades, protecao de segredos e tratamento de dados conforme aplicabilidade legal | P0 |
| Evidencia, auditoria e proveniencia | Correlacao requisito-controle-regra-teste-execucao-evidencia; hashes, origem, responsavel e retencao definida | P0/P1 |
| DevSecOps e cadeia de fornecimento | Testes, analise estatica/dinamica conforme risco, SBOM e proveniencia verificavel de builds | P0/P1 |
| Continuidade e operacao | Backups testados, objetivos de recuperacao aprovados, observabilidade e resposta a incidentes | P0/P1 |
| IA e agentes | Perfil condicional; inventario, limites, avaliacao de risco, autorizacao de ferramentas, supervisao humana e trilha auditavel antes de ativar capacidades | C |

`JD-Schema` foi interpretado como possivel referencia a JSON Schema e/ou JSON-LD; nao e tratado como nome de especificacao separado. JSON Schema valida estrutura e restricoes de documentos JSON. JSON-LD expressa dados vinculados. Schema.org define um vocabulario. Os tres podem se complementar, mas nao sao intercambiaveis.

## 3. Cruzamento candidato com as camadas horizontais

Este cruzamento e uma proposta de revisao baseada nos nomes e escopos registrados. Nao altera os vinculos oficiais, owners ou estados dos registros.

| Camada | Dominio registrado | Referencias candidatas para avaliacao |
|---|---|---|
| H01 | Governanca | ISO 37000, ISO/IEC 38500, COBIT 2019, COSO, ISO 9001, ISO 37301 |
| H02 | Arquitetura | ISO/IEC/IEEE 42010, TOGAF, ArchiMate, OMG UML |
| H03 | Metamodelagem | OMG MOF, ISO/IEC 19763, UML, BPMN, DMN, OCL, ISO/IEC 11179, RDF/RDFS/OWL, SHACL |
| H04 | Dados e metadados | ISO/IEC 11179, ISO 8000, ISO/IEC 25012/25024, ISO 8601, RFC 3339, JSON Schema |
| H05 | Seguranca e IAM | ISO/IEC 27001/27002/27005, OWASP ASVS, OAuth 2.0, OpenID Connect, WebAuthn; LGPD conforme dados e jurisdicao |
| H06 | Integracao | OpenAPI, AsyncAPI, RFC 9110, JSON Schema, CloudEvents; GraphQL/gRPC apenas se usados |
| H07 | Motor de execucao | ISO/IEC/IEEE 12207/29148, ISO/IEC/IEEE 29119, NIST SSDF; regras internas para execucao deterministica |
| H08 | DevSecOps | NIST SP 800-218, SLSA, SPDX/CycloneDX, in-toto, Sigstore; ferramentas conforme arquitetura |
| H09 | Qualidade | ISO/IEC 25010/25019/25023/25040, ISO/IEC/IEEE 29119, WCAG para superficies de usuario |
| H10 | Observabilidade | OpenTelemetry, W3C Trace Context, RFC 5424, SRE/SLI/SLO como praticas operacionais |
| H11 | Design System | WCAG 2.2, WAI-ARIA, ARIA APG, ISO 9241, CSS e Design Tokens |
| H12 | Gestao documental | ISO 15489, ISO 23081, ISO 30301, PDF/A quando houver preservacao de PDF, LGPD conforme dados |
| H13 | Normativos | ISO 37301, ISO 19011 e fontes oficiais do catalogo; inventario interno, licencas, vigencia e aplicabilidade |
| H14 | Auditoria e certificacao | ISO 19011, ISO/IEC 27037, W3C PROV-O e controles internos de independencia e evidencias |
| H15 | Continuidade | ISO 22301, ISO/IEC 27031, NIST SP 800-34; RPO/RTO devem ser definidos por analise aprovada |
| H16 | Releases | ISO 10007, ISO/IEC/IEEE 828, Semantic Versioning, SLSA e politica interna de retirada |

## 4. Cruzamento candidato com as entregas verticais

| Camada | Escopo registrado | Referencias candidatas para avaliacao |
|---|---|---|
| E01 | Cadastro e matriz bilingue | ISO/IEC 11179, ISO 639, BCP 47, JSON Schema |
| E02 | Exclusao de inativos e regressao | ISO/IEC/IEEE 29119; regras de compilacao e testes negativos internos |
| E03 | Idiomas, perfis, variantes e contexto Excel | BCP 47, ISO 639, Unicode/CLDR, ISO 8601 e formatos Office aplicaveis |
| E04 | Conflitos e pareceres | ISO 19011, ISO 15489, W3C PROV-O e politica interna de revisao independente |
| E05 | 54 casos G2 | ISO/IEC/IEEE 29119 e ISO/IEC 25023; contrato e evidencias dos casos |
| E06 | 146 casos G3 | ISO/IEC/IEEE 29119 e ISO/IEC 25023; contrato e evidencias dos casos |
| E07 | 146 casos G4 | ISO/IEC/IEEE 29119 e ISO/IEC 25023; contrato e evidencias dos casos |
| E08 | Interface e acessibilidade | WCAG 2.2, WAI-ARIA, ARIA APG, HTML e CSS |
| E09 | CSP, hashes, build e restauracao | W3C CSP/SRI, NIST SSDF, SLSA e SPDX; controles conforme pipeline adotado |
| E10 | Liberacao e retirada | ISO 10007, ISO/IEC/IEEE 828, Semantic Versioning e procedimentos internos de rollback |
| E11 | Quatro exercicios, direitos e validacao | ISO 15489, ISO/IEC 27037 e licencas aplicaveis |
| E12 | 38 exemplos, direitos e validacao | ISO 15489, ISO/IEC 27037 e licencas aplicaveis |

Os E05-E07 exigem validacao dos totais e resultados reais; mencionar uma norma de testes nao substitui execucao dos casos. E11/E12 exigem confirmar licencas e direitos sobre cada fonte antes de publicacao.

## 5. Perfis condicionais

As referencias abaixo nao entram no baseline global sem decisao de aplicabilidade:

| Perfil | Candidatos para avaliacao |
|---|---|
| Financeiro e pagamentos | BACEN/CMN/CVM, Open Finance Brasil, ISO 20022, PCI DSS, PCI SSF, EMVCo |
| Saude e farmaceutico | ANVISA, HL7 FHIR, DICOM, SNOMED CT, LOINC, TISS, RNDS, GxP, GAMP 5 |
| Governo | ePING, eMAG, e-ARQ Brasil, LAI e normas de governo digital |
| Comercio eletronico | CDC, Schema.org Product e requisitos de pagamento aplicaveis |
| Industria e IoT | IEC 62443, OPC UA, ISA-95, ISO 23247 |
| Geoespacial | OGC API, WMS/WFS e ISO 191xx |
| IA e agentes | ISO/IEC 42001/23894, NIST AI RMF, OWASP para LLM/agentes e EU AI Act conforme jurisdicao |
| Operacao internacional | GDPR, DORA, NIS2 e legislacao local, conforme servicos, clientes e jurisdicoes |

Cada perfil precisa de owner, criterio de ativacao, jurisdicao, obrigacoes aplicaveis e evidencia propria. Esta lista nao e uma declaracao de que qualquer perfil esteja habilitado.

## 6. Referencias web, SEO e conteudo estruturado

| Referencia | Uso candidato | Limite de afirmacao |
|---|---|---|
| Open Graph Protocol | `og:title`, `og:type`, `og:image` e `og:url` em paginas publicas compartilhaveis | Propriedades e interoperabilidade devem ser conferidas na especificacao oficial antes de fechar o requisito |
| JSON Schema 2020-12 | Validacao estrutural de payloads, registros e contratos | A pagina oficial consultada identifica 2020-12 como versao corrente; isso nao confirma aplicabilidade a cada registro |
| JSON-LD 1.1 | Serializacao de dados vinculados para paginas e entidades publicas aplicaveis | Nao substitui JSON Schema nem prova conformidade sem validacao semantica |
| Schema.org | Vocabulário de tipos e propriedades coerentes com o conteudo publicado | Usar somente tipos que descrevam o conteudo real; elegibilidade a resultados enriquecidos e separada |
| Google Search Central | Boas praticas de descoberta, indexacao e dados estruturados | Requisito de ecossistema, nao norma legal nem garantia de indexacao |
| X Cards | Cartoes sociais quando o canal for suportado | Condicional ao canal e sujeito a validacao da plataforma |

Metadados e imagens devem ser gerados de um registro central, com controle de cache e de tenant. Paginas privadas, dados pessoais e dados confidenciais nao devem vazar em previews ou imagens. Dimensoes e formatos de OG Image ficam como convencao interna versionada, nao como obrigacao universal do protocolo.

## 7. Fontes oficiais de referencia

As fontes abaixo sao pontos de consulta candidatos; cada entrada normativa ainda precisa de URL exata da edicao, data de consulta, identificacao da clausula e condicoes de licenca.

| Autoridade/plataforma | Fonte a consultar |
|---|---|
| ISO / IEC / IEEE / ABNT | Catalogos oficiais de normas e metadados de edicao |
| OMG / OASIS / ECMA | Especificacoes publicadas e historico de versoes |
| W3C / WHATWG / IETF / IANA | Recomendacoes, living standards, RFCs e registros de protocolo |
| NIST / OWASP / CIS / MITRE | Publicacoes e projetos oficiais de seguranca |
| OpenAPI / AsyncAPI / JSON Schema / JSON-LD / Schema.org / Open Graph | Especificacoes e vocabulários oficiais |
| Google Search Central | Documentacao oficial de Search e dados estruturados |
| ANPD / Planalto / CONARQ / ITI | Legislacao e orientacoes oficiais brasileiras, conforme escopo |
| Fontes internas | Politicas, convencoes, Design System, contratos e decisoes aprovados, com caminho, versao e owner |

## 8. Modelo minimo por requisito normativo

Cada requisito aprovado deve registrar: identificador; autoridade e classificacao; referencia, edicao e clausula; URL/blob e data de consulta; jurisdicao; perfil e justificativa de aplicabilidade; prioridade; controle unico; owner e revisor; automacao ou procedimento humano; teste e resultado; evidencia versionada/hash; licenca; validade; excecoes; e historico de mudancas.

Fluxo proposto:

`fonte oficial -> requisito atomico -> aplicabilidade -> controle -> regra/procedimento -> teste -> evidencia -> parecer -> revisao de vigencia`

Nao somar o mesmo controle varias vezes por atender mais de uma referencia. Controles juridicos, organizacionais e de acessibilidade que exijam avaliacao humana nao podem ser marcados como conformes apenas por teste automatizado.

## 9. Estado da confirmacao do escopo

No snapshot do repositorio usado nesta proposta:

- `registers/normative-matrix.v0.2.0.json` esta como `CANDIDATE_DISCOVERY_ONLY`; os 17 itens de `source_catalog` estao `UNVERIFIED`, `NOT_RETRIEVED` e `NOT_ASSESSED`.
- Os 137 pilotos da matriz mantem aplicabilidade `NOT_ASSESSED` e aprovacao `PENDING`.
- `M01-R11` (normativo externo) e `M01-R12` (padrao interno) estao `PLANNED`; nao possuem artefatos e dependem de aprovacao dos owners.
- `registers/automation-references.json` cataloga grupos AUT, nao plataformas oficiais de referencia normativa.
- O plano mestre mantem 16 camadas H e 12 E como vinculos `CANDIDATE`, sem certificacao ou fechamento formal. A auditoria registra 59 `HOLD_SCOPE_CONFIRMATION`, 12 `HOLD_MAPPING` e 18 `REVIEW_SCOPE`.
- A consulta web desta rodada confirmou a pagina da especificacao JSON Schema e a versao 2020-12; as demais fontes externas nao foram recuperadas nesta sessao. Nenhuma aplicabilidade por clausula foi confirmada.

**Decisao:** esta matriz organiza candidatos para revisao e nao libera `HOLD_SCOPE_CONFIRMATION`. Para liberar o HOLD, cada relacao H/V deve ter fonte oficial ou interna identificada, requisito/clausula, aplicabilidade justificada, controle e evidencia, revisao independente e aprovacao do owner. Os estados operacionais e de certificacao dos registros permanecem inalterados.
