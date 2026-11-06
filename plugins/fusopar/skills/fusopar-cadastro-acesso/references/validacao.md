# Validação do cadastro de acesso

Rode na suíte de testes do projeto (pytest, `node --test` etc.), com o Graph e o D365 simulados. Depois, teste no ambiente de DEV real. Nada em produção sem pedido explícito.

## Núcleo (todo painel)

- [ ] Sem token → 401; token inválido → 401.
- [ ] Logado sem cadastro → `/me` 200 com telas vazias (o front mostra "sem acesso" + Sair); qualquer outra rota → 403 **com** `X-Fuso-Sem-Acesso`.
- [ ] Nível insuficiente (ex.: só "ver" tentando gravar) → 403 **com** o header.
- [ ] Revogar o acesso de quem está com o painel aberto → próxima chamada recebe 403 marcado → o menu se atualiza sem F5.
- [ ] Logado sem a tela X → 403 marcado + log com e-mail, tela e telas que a pessoa tem.
- [ ] 403 de regra de negócio → **sem** o header.
- [ ] Tela desconhecida no POST → 400. Papel inválido → 400.
- [ ] Remover o último admin (salvar, lote e excluir) → recusado.
- [ ] Gravar e logo em seguida ler → já vale (cache limpo).
- [ ] Cadastro ilegível ou banco fora → ninguém novo entra (erro, não "liberado").
- [ ] Auditoria registra busca, salvar e excluir com o ator.

## Normalização

- [ ] Graph devolve `fulano@fusopar.onmicrosoft.com` (sem `mail`) → reconhecido como `fulano@fusopar.com.br`.
- [ ] Admin digita `Fulano@FUSOPAR.onmicrosoft.com` no formulário → gravado `fulano@fusopar.com.br`.
- [ ] Idem na busca e no e-mail de login.
- [ ] Registros antigos com o domínio do tenant → migrados; colisão na migração → reportada; colisão na carga → só aquela chave negada + erro no log.
- [ ] Outros domínios (gmail, outlook) intactos.

## Só modo Dynamics

- [ ] Entrar com o login → o perfil sai com o principal em `email` e o original em `email_login`.
- [ ] Entrar com o principal → nada muda.
- [ ] Login igual ao principal → gravado vazio.
- [ ] Login que é principal de outro → 400; principal que é login de outro → 400; login repetido → 400.
- [ ] Cadastro novo com principal fora do D365 → 400 com a mensagem do "E-mail de login".
- [ ] Cadastro antigo fora do D365 → continua editável.
- [ ] D365 fora: cadastro novo → 503; edição de existente → OK.
- [ ] Buscar pelo login → abre o cadastro do principal.
- [ ] Credencial do projeto lê `EssWorkers` no DEV (GET real com `$top=1`).
