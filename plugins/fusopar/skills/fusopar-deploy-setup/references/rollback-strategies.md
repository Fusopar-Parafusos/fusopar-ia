# Estratégias de rollback por stack

## Princípio

Rollback = **voltar a apontar para algo que já funcionou, inteiro**: código + dependências + build. Não é "reconstruir o passado" (`git reset --hard` + reinstalar), porque reinstalar pode falhar, puxar outra versão de dependência indireta ou demorar fora da janela.

| Pergunta do Gate 0 | Por que importa |
|---|---|
| O deploy instala dependências? | se sim, `git reset` não volta o venv/node_modules (falha real do piloto) |
| Há build (Vite, Next, bundle)? | o artefato antigo precisa existir para voltar |
| Há migrations? São compatíveis com a versão anterior? | define se o rollback é automático ou manual |
| Há dados no diretório do código? | precisam ir para `shared/` antes de adotar releases |
| Quanto tempo leva troca + restart + healthcheck? | entra no `SWITCH_BUDGET_MIN` da janela |

## Por stack

| Stack | Release contém | Troca | Rollback automático | Cuidados |
|---|---|---|---|---|
| Python (Flask/FastAPI, waitress/gunicorn/uvicorn) | código + `.venv` próprio (criado na release) | symlink `current` + `systemctl restart` | symlink para a anterior + restart | venv tem caminho absoluto: criar **dentro** da release final, não mover; mesma versão de Python da produção; `pip install` com lockfile/hashes quando houver |
| Node API | código + `node_modules` (`npm ci`) | idem | idem | `npm ci` exige lockfile; Node da versão fixada |
| Next.js | `.next/` + `node_modules` + `public/` | idem | idem | build com variáveis de **produção** em tempo de build: elas ficam embutidas no bundle; não buildar no CI com config errada |
| React/Vite estático | `dist/` | symlink do diretório servido pelo nginx; sem restart | symlink anterior | `VITE_*` são públicas: nada de segredo; cache do navegador (hash nos nomes) |
| Híbrido (API + front) | os dois na mesma release | uma troca só | uma troca só | contrato front↔API muda junto; se publicados separados, API precisa aceitar o front antigo |
| Docker Compose | imagem com tag = SHA | `IMAGE_TAG=<sha> docker compose up -d` | mesma chamada com a tag anterior | imagens antigas não podem ser podadas; `latest` proibido; volumes são dados |

## Banco de dados e migrations

Regra: **o executor nunca desfaz migration.** Downgrade automático pode apagar dados escritos pela versão nova.

Padrão *expand / contract*:

```text
Release N   : expand  — só ADICIONA (coluna nullable, tabela nova, índice CONCURRENTLY)
              código N funciona com o schema antigo e o novo
Release N+1 : código passa a usar o novo
Release N+2 : contract — remove o que ficou velho (só quando N já não é alvo de rollback)
```

| Situação | Estado se a versão nova falhar |
|---|---|
| sem migration | `ROLLED_BACK` |
| migration *expand* declarada compatível (o PR diz e a revisão confirmou) | `ROLLED_BACK` (o schema novo fica, o código antigo convive) |
| migration destrutiva ou incompatível | **não** entra pelo deploy automático: janela manual, backup verificado, plano escrito; falha → `MANUAL_INTERVENTION_REQUIRED` |

Backup de banco antes de migration: ferramenta do banco (`pg_dump` do schema afetado, snapshot), testado com restauração em ambiente que não é produção. Restauração é decisão humana.

## Dados persistentes fora do Git

`data/`, uploads, SQLite, logs, planilhas: mover para `/srv/<app>/shared/` (symlink ou caminho em config) **antes** de adotar releases — senão cada release nasce sem eles. Esta mudança é estrutural: plano próprio no Gate 1, backup, janela.

## Quando releases não são viáveis ainda

Projeto legado que só roda "na pasta": aceitar temporariamente o modelo `git` na pasta, mas com:
- backup do venv/node_modules antes de reinstalar (`cp -a` ou `venv` novo em pasta paralela e troca por rename);
- rollback que restaura **também** as dependências;
- marcar no relatório como risco aceito, com data para migrar para releases.

## Validação do rollback (Gate 3, obrigatório)

Simular em pasta descartável: release N funcional → N+1 com healthcheck quebrado → observar `ROLLED_BACK` e o `/health` devolvendo a versão N. Sem essa evidência o rollback é `NOT_VERIFIED`, e o relatório diz isso.
