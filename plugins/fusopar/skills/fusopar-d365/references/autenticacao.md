# Autenticação no D365 F&O

Só nomes de variável e de configuração. Nenhum valor (tenant, client id, segredo, host) entra neste arquivo nem no código versionado.

## Fluxos em uso

| Fluxo | Como pede o token | Quem usa | Observação |
|---|---|---|---|
| Client credentials, endpoint v2.0 | `scope = <resource>/.default` (sem barra antes de `.default`) | 5 sites (site_faturamento, site_automacoes, site_controladoria, site_hubfinanceiro, engenharia_produto: mesmo `auth.py`), painel-cotacoes, kanban, painel_logistica (quando não há usuário/senha), Painel-Qualidade (leitura, via `msal.ConfidentialClientApplication.acquire_token_for_client`) | Roda em produção em todos (sites; painel-cotacoes; kanban; Painel-Qualidade) |
| Client credentials, endpoint v1 | `resource=<base_url>` em vez de `scope` | painel-demandas-compras | Funciona; escolha histórica (painel-demandas-compras) |
| Password grant (ROPC) | usuário e senha de uma conta + client id, endpoint v1 com `resource` | guardiao-nfe (leitura em produção); painel_logistica (se `tools/config.json` tem usuário/senha); BI/pipeline segundo levantamento do Painel-Qualidade | Depende da senha de uma conta de pessoa ou de serviço. Ver em-aberto sobre o dashbord-Azure_Lake |
| Delegado (token do usuário logado) | o navegador pede ao Entra, na hora de salvar, um token para `<resource>/.default` (MSAL.js) e envia ao servidor | Painel-Qualidade (gravação) | Ver seção própria abaixo |

Os três primeiros funcionam contra o mesmo tenant e o mesmo D365; a diferença é histórica (painel-demandas-compras, guardiao-nfe, painel-cotacoes).

## Recomendação para projeto novo

1. **Leitura e gravação de sistema: client credentials v2** (`scope=<resource>/.default`), com app registration confidencial próprio do sistema. Copie o `auth.py` dos sites ou o `d365/auth.py` do painel-cotacoes (ver `quem-e-referencia.md`).
   - Por quê: é o fluxo da maioria, não depende de senha de conta e permite trocar de ambiente trocando só o resource (site_faturamento).
   - App registration por sistema: o limite de throttling do D365 conta por usuário + aplicativo (painel-cotacoes, 2026-10-09); compartilhar a conta soma a carga de todos. "Uma conta por sistema" foi recomendada em 2026-11-04 e adiada (Painel-Qualidade).
2. **Gravação cuja regra depende de quem grava: token delegado do usuário.** Exemplo real: aprovar a ordem de qualidade exige o trabalhador do usuário da sessão; o usuário de serviço sem trabalhador recebe HTTP 500 "Validado por não está especificado" (Painel-Qualidade, 2026-09-29). Com o token do inspetor, "Validado por" e "Modificado por" saem com a pessoa (Painel-Qualidade, 2026-09-30; produção desde 2026-10-16).
3. **Não use ROPC em projeto novo** sem decisão explícita: nenhum projeto registra vantagem dele sobre client credentials.

## Token delegado: como o Painel-Qualidade faz

- O app de login (SPA/PKCE, sem segredo) precisa da permissão delegada **Dynamics ERP > `Odata.FullAccess`**, consentida (Painel-Qualidade, 2026-09-30).
- No Salvar, o navegador pede o token (MSAL devolve do cache enquanto vale; dura ~1 h e o turno é mais longo, então pedir a cada Salvar) e manda no cabeçalho `X-Dynamics-Token` (ou campo `dynamics_token` sem JS) (Painel-Qualidade).
- O servidor só confere que a conta do token (claims `upn`/`preferred_username`/`unique_name`/`email`) é a da sessão. A assinatura quem confere é o D365, que devolve 401 para token forjado ou vencido (Painel-Qualidade).
- 401/403 no `$batch` com token do usuário vira mensagem clara ("seu usuário do D365 não tem permissão..."; "Nada foi gravado"). A permissão OData da entidade pode faltar no papel da pessoa mesmo que o formulário deixe editar (Painel-Qualidade). Se papéis não-administradores conseguem gravar cada entidade ainda está a confirmar (em-aberto).
- O app registration do D365 (confidencial, com segredo) é separado do app de login; os dois não compartilham token (Painel-Qualidade).
- Bearer/OBO para um consumidor externo existe só como PR não mergeado do Painel-Qualidade (#187, para o `fusopar-mcp`, em espera desde 2026-11-06).

## Cadastros necessários no D365 (por ambiente)

| Cadastro | Onde | Sintoma se faltar |
|---|---|---|
| Client ID em **System administration > Setup > Azure Active Directory applications**, ligado a um usuário D365 | cada ambiente | todo OData responde 401; o app sobe e só a leitura falha (Painel-Qualidade, 2026-09-01). Sandbox copiado de ambiente que já tinha o cadastro herda o registro |
| Client ID em **System administration > Setup > Allowed MCP clients** | cada ambiente (liberar no FUSXP não libera na produção) | 403 "Appid ... is not allowed to access the MCP endpoint" (site_hubfinanceiro; painel_logistica, 2026-09-25) |

- Cada app-only grava como o usuário D365 a que está ligado. Esse usuário pode ser compartilhado entre sistemas: mudar o usuário ou associar trabalhador a ele afeta todos os sistemas que o usam (Painel-Qualidade, 2026-09-25).
- A empresa padrão desse usuário recorta a leitura sem `cross-company` (painel-cotacoes; ver `odata-limites.md`).
- 403 "Please verify that the user is valid": conferir primeiro se o usuário D365 do app está `Enabled` (Painel-Qualidade).
- Um 401 de `curl` anônimo não prova nada (a produção responde 401 igual). Para separar "falhou o token" de "token OK, OData recusou", teste com o próprio cliente da aplicação (Painel-Qualidade, 2026-09-01).

## Nomes de variável em uso

| Projeto | Variáveis |
|---|---|
| 5 sites | `D365_TENANT_ID`, `D365_CLIENT_ID`, `D365_CLIENT_SECRET`, `D365_RESOURCE`, `D365_COMPANY` (padrão `001`); por setor `D365_FATURAMENTO_RESOURCE`, `D365_ENGENHARIA_RESOURCE`, `D365_FINANCEIRO_RESOURCE`, `D365_FINANCEIRO_BLOQUEIOS_RESOURCE` |
| painel-cotacoes | `D365_TENANT_ID`, `D365_CLIENT_ID`, `D365_ENV_URL`, `D365_ENV_URL_VERIFICAR` (removida em 2026-09-14) |
| painel-demandas-compras | `D365_BASE_URL`, `D365_TENANT_ID`, `D365_CLIENT_ID`, `D365_CLIENT_SECRET`; para OPs `D365_OPS_AMBIENTE`, `D365_OPS_SANDBOX_BASE_URL`, `D365_OPS_SANDBOX_TENANT_ID`, `D365_OPS_SANDBOX_CLIENT_ID`, `D365_OPS_SANDBOX_CLIENT_SECRET` |
| kanban | `D365_TENANT_ID`, `D365_CLIENT_ID`, `D365_RESOURCE`, `D365_DATA_AREA`, `D365_SANDBOX_RESOURCE` |
| guardiao-nfe | `D365_TENANT_ID`, `D365_CLIENT_ID`, `D365_USERNAME`, `D365_PASSWORD`, `D365_RESOURCE`, `D365_RECEIPT_RESOURCE` |
| dashbord-Azure_Lake | `D365_TENANT_ID`, `D365_CLIENT_ID`, `D365_CLIENT_SECRET`, `D365_RESOURCE` |
| painel_logistica | `tools/config.json` (`baseUrl`, `clientId`, ...), relido a cada uso |
| Painel-Qualidade | `DYNAMICS_BASE_URL`, `DYNAMICS_COMPANY`, `DYNAMICS_CLIENT_ID`, `DYNAMICS_CLIENT_SECRET`, `ENTRA_TENANT_ID` (tenant do login reaproveitado) |

Sugestão para projeto novo: seguir o prefixo `D365_` dos sites (`D365_TENANT_ID`, `D365_CLIENT_ID`, `D365_CLIENT_SECRET`, `D365_RESOURCE`, `D365_COMPANY`), que é o mais comum.

## Cache de token

| Projeto | Cache |
|---|---|
| Painel-Qualidade | o MSAL cacheia e renova na expiração; sem controle manual |
| 5 sites | memória, um `TokenProvider` por resource, renova 60 s antes, sem lock (`async`, um loop) |
| painel-cotacoes | memória, um token por URL de ambiente, com lock, margem 60 s |
| kanban | dois caches (produção e sandbox) com `threading.Lock` |
| painel-demandas-compras | dois caches (leitura e ambiente das OPs), margem 30 s |
| painel_logistica | por `baseUrl`, margem 120 s |
| guardiao-nfe | 45 min (token dura ~1 h); cache separado para o resource do recibo |

Regra comum: um cache **por resource/ambiente** (o token é emitido para o `scope` daquele ambiente) e renovação com margem antes de expirar.
