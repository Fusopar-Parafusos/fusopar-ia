---
name: fusopar-d365
description: Usar ao escrever, revisar ou depurar código que lê ou grava no Dynamics 365 F&O (D365) da Fusopar, em qualquer projeto. Gatilhos "integrar com o Dynamics", "chamar o OData", "gravar no D365", "ler da réplica", "fusopar_bi", "criar OV/OP/diário", "criar cotação", "OT planejada", "trocar status de estoque", "action FUS", "DMF", "MCP do D365", "token do Dynamics", "erro do D365", "400/404/429 do D365", "sandbox ou produção". Traz o que já foi medido neste ambiente (autenticação, limites do OData, paginação, réplica, gravação, ambientes) e qual projeto já resolveu cada coisa. Não é para o login Entra ID dos usuários nem para o cadastro de acesso por tela.
---

# D365 F&O na Fusopar

> Consolidado de dois levantamentos (Painel-Qualidade e ~12 projetos da VM, 2026-11-06). Pontos ainda sem confirmação dos donos dos projetos ficam em [references/em-aberto.md](references/em-aberto.md): trate-os como "a confirmar" no seu caso.

## Visão geral

Vários sistemas da TI já integram com o mesmo D365 (empresa `001`, um ambiente de produção, um sandbox FUSXP e ambientes do parceiro). Quase todo problema que um projeto novo vai encontrar já foi encontrado, medido e contornado por outro. Esta skill diz **o que já se sabe** e **onde está a implementação de referência**. Cada fato traz a procedência `(projeto, data)`.

Quando duas fontes divergem, o corpo traz só o consenso e a divergência fica em `em-aberto.md`. **Não escolha um lado sem testar no seu caso**, pelo cliente que a sua aplicação usa.

## Quando usar

- Projeto novo ou existente que vai chamar o OData, uma action, o DMF ou o `/mcp` do D365.
- Decidir entre OData ao vivo e a réplica `fusopar_bi`.
- Interpretar erro do D365 (400, 404 de corpo vazio, 429, 500 com Infolog, 204 que não fez nada).
- Separar sandbox e produção, ou decidir se o Claude pode gravar no D365 naquele projeto.

**Não usar** para: login Entra ID dos usuários do painel; cadastro de acesso por tela (skill `fusopar-cadastro-acesso`).

## Regras de ouro

1. **Procure quem já resolveu antes de escrever cliente novo.** Tabela em [quem-e-referencia.md](references/quem-e-referencia.md). Copiar o cliente maduro evita refazer retry, paginação e teto de URL.
2. **Busca parcial no servidor não é garantida.** `contains()`, `startswith()`, `endswith()`, `tolower()` dão 400 em todas as entidades testadas (vários projetos). O curinga `eq '*x*'` funcionou em algumas entidades e não foi testado em outras: teste a sua (ver em-aberto).
3. **Enum no `$filter` vai qualificado:** `Campo eq Microsoft.Dynamics.DataEntities.<Enum>'Valor'`. `eq 'Valor'` dá 400 (Painel-Qualidade; guardiao-nfe, 2026-10-26).
4. **A URL tem teto, e ele chega antes do que parece.** O IIS responde 404 de corpo vazio, igual a "ambiente fora do ar". O limite citado é 2048 caracteres na query codificada, mas 45 cláusulas `or` com ~1.900 caracteres já deram 404 (painel-cotacoes, 2026-08-31). Mantenha o filtro em até ~1.700 caracteres codificados e meça antes de enviar; condição de data vai no **começo** do filtro (site_hubfinanceiro, 2026-11-03). O teto exato está em aberto (em-aberto A6/A7).
5. **Paginação = seguir `@odata.nextLink`**, com `$orderby` estável e chave de desempate quando juntar lotes (painel-cotacoes, 2026-09-17). Sem `$orderby`, linhas repetem ou somem entre páginas.
6. **204 ou 200 não prova que gravou.** Action e PATCH respondem igual para "fez", "já estava" e "não fez nada". Releia e mostre **o que o D365 devolveu**, nunca o que foi enviado (painel-cotacoes; Painel-Qualidade).
7. **Escrita não idempotente vai uma vez, sem retry.** Timeout ou 5xx não é falha: releia antes de decidir (painel-cotacoes; site_hubfinanceiro; Painel-Qualidade). Retry automático só em leitura (inclusive 429, respeitando `Retry-After`). Em escrita, repetir só depois de uma recusa definitiva com status (sub-resposta do `$batch` ou corpo de erro) e de reler que nada foi gravado.
8. **`$batch` responde 200 mesmo com operação recusada dentro.** Inspecione cada sub-resposta. O changeset é atômico e a **ordem das operações importa**: uma regra do D365 pode disparar no meio e recusar as seguintes (kanban; Painel-Qualidade, 2026-10-16).
9. **O `$metadata` não diz o que é gravável.** Campo sem anotação de somente leitura respondeu 403 "update not allowed"; só o PATCH real decide (Painel-Qualidade, 2026-09-22; engenharia_produto).
10. **O MCP do Claude (D365-ERP-MCP) não prova viabilidade.** Ele aceita `LIKE` e mostra campos (`CreatedBy`, `ModifiedBy`, `RecId`) que o OData não tem; `api_find_actions` vazio não prova ausência. A prova é o `$metadata` e uma chamada pelo cliente da aplicação (Painel-Qualidade, 2026-09-15).
11. **Lista vazia ou "No resources were found when selecting for update"?** Confira `cross-company=true` e a empresa padrão do usuário de serviço (painel-cotacoes, 2026-09-19).
12. **Réplica `fusopar_bi` não é o OData:** `dataAreaId` é `'1'`, enum chega como número em texto, colunas PascalCase exigem aspas, e o frescor varia. Confira `max(sinkmodifiedon)` antes de confiar. Ela é cópia da **produção**, inclusive para o dev (dashbord-Azure_Lake; Painel-Qualidade).
13. **Sandbox primeiro, com trava no código.** Ambiente que não é produção deve recusar host de produção para escrita (painel_logistica, painel-demandas-compras, kanban, site_hubfinanceiro). Só o log de boot não basta.
14. **Quando a regra do D365 depende de quem grava, grave com o token do usuário.** Usuário de serviço sem trabalhador faz o D365 recusar aprovação ("Validado por não está especificado") (Painel-Qualidade, 2026-09-29).
15. **Falha técnica nunca vira resultado de negócio.** Erro de integração não aparece como reprovação; varredura que falhou não é "ausência" de registro (Painel-Qualidade).

## Roteiro antes de escrever código

1. **Quem já resolveu?** Leia a linha da capacidade em `quem-e-referencia.md` e abra o arquivo indicado no repositório daquele projeto. Leia também as armadilhas da entidade em `entidades.md`.
2. **Ler ou gravar?** Leitura: siga para o passo 3. Gravação: leia `gravacao.md` inteiro e decida o token (serviço × usuário) com `autenticacao.md`.
3. **Qual caminho?**

   | Precisa de | Caminho | Detalhe |
   |---|---|---|
   | Dado vivo, recorte pequeno, ou o que vai ser gravado em seguida | OData | `odata-limites.md` |
   | Histórico, volume grande, busca por pedaço de texto, campo que o OData não expõe | Réplica `fusopar_bi` | `replica-fusopar-bi.md` |
   | Operação de negócio (confirmar, liberar, processar) | Action publicada (`FUS*`) | `gravacao.md` |
   | Entidade sem OData gravável (ex.: linhas do grupo de teste) | DMF | `gravacao.md` |
   | Ação que só existe num botão de tela | `/mcp` do D365 (formulário) | `gravacao.md` |

   A ordem "OData → DMF → formulário" é síntese dos levantamentos, a confirmar pelos donos (em-aberto).
4. **Ambiente.** Confirme que a entidade, a action ou o `/mcp` existem no ambiente alvo: a existência varia entre produção, FUSXP, TST e os ambientes do parceiro (`ambientes.md`). Desenvolva e grave primeiro no sandbox.
5. **Como provar.** Leitura: compare com a tela do D365 ou com o MCP no mesmo recorte. Gravação: releia pelo OData depois de gravar e registre ambiente, registro e data do teste. Sem releitura não há prova.

## Bloquear o Claude de gravar no D365 (decisão de cada projeto)

O time decidiu: o Claude **não** é bloqueado por padrão. Cada projeto decide. Para bloquear, ponha no `.claude/settings.json` do projeto o mesmo bloco do Painel-Qualidade:

```json
{
  "permissions": {
    "deny": [
      "mcp__D365-ERP-MCP__data_create_entities",
      "mcp__D365-ERP-MCP__data_update_entities",
      "mcp__D365-ERP-MCP__data_delete_entities",
      "mcp__D365-ERP-MCP__api_invoke_action",
      "mcp__D365-ERP-MCP__form_set_control_values",
      "mcp__D365-ERP-MCP__form_click_control",
      "mcp__D365-ERP-MCP__form_save_form"
    ]
  }
}
```

As ferramentas de leitura (`data_find_*`, `data_get_entity_metadata`, `form_open_*`, `form_filter_*` etc.) continuam liberadas. Mesmo sem bloqueio: gravar em produção só com pedido explícito do usuário na conversa.

## Referências

| Arquivo | Conteúdo |
|---|---|
| [autenticacao.md](references/autenticacao.md) | Fluxos de token em uso, qual usar em projeto novo, variáveis, cache, cadastros no D365 |
| [odata-limites.md](references/odata-limites.md) | O que o OData deste ambiente aceita e recusa, paginação, throttling, timeouts |
| [entidades.md](references/entidades.md) | Entidades por assunto, campos-chave, armadilhas, quem lê e quem grava |
| [gravacao.md](references/gravacao.md) | Padrões que funcionam, erros reais, changeset, actions FUS, DMF, `/mcp` |
| [replica-fusopar-bi.md](references/replica-fusopar-bi.md) | O que a réplica tem, frescor medido, quando usar, armadilhas de SQL |
| [ambientes.md](references/ambientes.md) | Produção × sandbox × parceiro, como cada projeto separa, regra recomendada |
| [quem-e-referencia.md](references/quem-e-referencia.md) | Capacidade → projeto → arquivo |
| [em-aberto.md](references/em-aberto.md) | Contradições e hipóteses para os donos dos projetos confirmarem |
