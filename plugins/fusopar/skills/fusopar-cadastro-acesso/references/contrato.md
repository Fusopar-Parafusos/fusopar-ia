# Contrato do cadastro de acesso — referência

Implementação de referência: `C:\dev\painel-cotacoes` (Flask + Postgres + JS puro). Leia o código real antes de portar; os nomes abaixo são os de lá.

## Mapa do código de referência

| Responsabilidade | Onde (painel-cotacoes) |
|---|---|
| Identidade via Graph + normalização do domínio | `auth.py`: `obter_perfil`, `normalizar_email` |
| Tradução login → principal (ponto único) | `auth.py`: `exigir_usuario` → `controle_acesso.email_principal_do_login` |
| Perguntas de autorização (telas, papel, admin) | `auth.py`: `abas_do_usuario`, `tem_aba`, `eh_admin` |
| Decorators de rota + 403 marcado | `auth.py`: `requires_aba`, `requires_qualquer_aba`, `resposta_sem_acesso`, `HEADER_SEM_ACESSO` |
| Cadastro: tabela, validação, cache, anti-lockout, conflitos | `controle_acesso.py`: `salvar`, `excluir`, `aplicar_em_lote_por_campos`, `_conferir_conflito_de_login`, `_contar_administradores` |
| Catálogo de telas e pacote por papel | `d365/mappings.py`: `ABAS`, `abas_padrao` |
| Rotas de administração + D365 + auditoria | `routes/admin_api.py`: `buscar_trabalhador`, `salvar_acesso`, `_registrar_auditoria` |
| Porteiro do blueprint + `/me` isento | `routes/api.py`: `_exigir_login`, `auth_me` |
| E-mail → matrícula no D365 | `d365/odata.py`: `resolve_personnel_number` (EssWorkers) |
| Front: revalidar no 403 marcado | `static/js/auth.js` (interceptor), `templates/base.html` (`FUSO_REVALIDAR_ACESSO`, `#sem-acesso-overlay`) |
| Tela de cadastro | `templates/admin_acesso.html`, `static/js/admin_acesso.js` |
| Testes | `tests/test_admin_access.py`, `test_email_login.py`, `test_acesso_revogado.py`, `test_controle_acesso_cache.py` |

## Modelo de dados mínimo

| Campo | Obrigatório | Regra |
|---|---|---|
| `email` | sim, único | normalizado; no modo Dynamics é o principal (`AadUserPrincipalName`) |
| `email_login` | só modo Dynamics | NULL quando igual ao principal; único entre os preenchidos |
| `nome` | não | texto digitado ou vindo do D365; corte de tamanho |
| `personnel_number` | só modo Dynamics | metadado, nunca chave de autorização |
| `papel` | sim | valor de um catálogo fixo; só pré-marca telas |
| `telas` (abas) | sim | conjunto ⊆ catálogo do servidor; vazio = não abre nada |
| `criado_em`, `atualizado_em`, `atualizado_por` | sim | `atualizado_por` = e-mail principal de quem gravou |
| dimensões próprias do painel | não | colunas extras, cada uma com validação e default-deny |

## Contrato da API (nomes adaptáveis à stack)

| Método | Endpoint | Quem | Faz |
|---|---|---|---|
| GET | `/api/auth/me` | qualquer logado | perfil + `telas` + `is_admin` + `email_login` (se houver); isento de checagem por tela; sem cache HTTP |
| GET | `/api/admin/acesso` | admin | lista de cadastros + catálogo de telas + pacote por papel |
| GET | `/api/admin/trabalhador-busca?q=` | admin | e-mail (normalizado; login → principal) ou matrícula → dados do D365 + `ja_cadastrado`; auditado |
| POST | `/api/admin/acesso` | admin | cria ou atualiza (upsert por `email`); 400 com o motivo; 503 se o D365 estiver fora e o cadastro for novo |
| DELETE | `/api/admin/acesso/<email>` | admin | exclui; recusa o último admin |

O admin é quem tem a **própria tela de cadastro** no conjunto de telas, não um campo separado. O papel "administrador geral" sempre a recebe, no servidor.

## Fluxo de uma requisição

```text
Authorization: Bearer <token Graph>
↓ Graph /me → mail || userPrincipalName → normalizar
↓ (modo Dynamics) é email_login de alguém? → troca pelo principal, guarda o original
↓ cadastro[principal] (cache curto) → telas
↓ rota exige tela X? não tem → 403 + X-Fuso-Sem-Acesso: 1 + log (email, tela, telas)
↓ front recebe 403 marcado → GET /me → re-renderiza menu ou overlay "sem acesso"
```

## Fluxo de cadastro (modo Dynamics)

```text
Admin digita nome/matrícula/e-mail
↓ busca: normaliza → se for login de alguém, abre o principal
↓ D365 EssWorkers (AadUserPrincipalName eq '<email>', comparação sem caixa)
   ├─ achou → preenche nome + matrícula
   ├─ não achou e é novo → 404 "o principal tem que ser o do Dynamics; o outro vai em E-mail de login"
   └─ D365 fora e é novo → 503; já cadastrado → abre sem o D365
↓ salvar: formato → (novo ou login diferente) confere principal no D365 → módulo do cadastro
   valida catálogo, normaliza, confere conflito login×principal nos dois sentidos,
   anti-lockout na mesma transação → grava → limpa cache → auditoria
```
