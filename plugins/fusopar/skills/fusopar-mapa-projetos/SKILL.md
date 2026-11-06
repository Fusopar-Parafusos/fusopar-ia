---
name: fusopar-mapa-projetos
description: Usar para saber o que já existe no parque de projetos da Fusopar na VM da TI antes de criar ou mexer em algo. Gatilhos "isso já existe?", "qual porta está livre?", "que prefixo usar no nginx?", "quem cuida de X?", "quem já integra com Y?", "qual projeto usa o banco Z?", "projeto novo", "onde roda o painel tal", "qual repositório é o do site tal". Traz uma ficha por projeto (finalidade, repositório, execução, banco, fontes, autenticação, testes, autores) e a tabela de portas e prefixos. É um retrato de 06/11/2026, não o estado ao vivo.
---

# Mapa dos projetos da Fusopar

## Para que serve

A VM da TI hospeda cerca de 18 projetos (sites, painéis, integrações) que se parecem muito e reinventam as mesmas peças. Antes de começar um projeto novo, ou de mexer em um existente, esta skill responde:

- Isso já existe? Quem já faz algo parecido?
- Quem integra com o D365, a réplica `fusopar_bi`, o Graph, o TOTVS RM ou a Sefaz?
- Qual porta e qual prefixo de nginx estão em uso?
- Qual repositório, branch, banco e forma de execução tem cada projeto?

## Aviso: é um retrato de 06/11/2026

Os dados foram extraídos da VM em 06/11/2026, só por leitura. **Portas, prefixos, branches e commits mudam.** Antes de usar uma porta ou um prefixo, confira na VM, só com leitura:

- portas em escuta: `ss -ltn`;
- serviços: `systemctl list-units --type=service` (e `pm2 list`, `crontab -l` para o que roda fora do systemd);
- rotas: a configuração do nginx (vhost único da intelligence e os snippets de `engenharia_*`).

Se a conferência divergir do mapa, vale a VM; depois atualize o mapa.

## Como usar

1. **Procurar algo existente:** abra [references/projetos.md](references/projetos.md) e procure pelo assunto, setor, banco ou integração. Cada ficha diz o que o projeto faz, onde roda, o que lê e grava e como autentica.
2. **Escolher porta ou prefixo:** abra [references/portas-e-prefixos.md](references/portas-e-prefixos.md), veja a tabela pasta, porta, prefixo e a lista de portas ocupadas; escolha uma livre e **confirme na VM** como acima.
3. **Quem cuida:** os autores principais estão em cada ficha, por nome. A conta compartilhada `suportefusopar` aparece em todos os repositórios e não identifica uma pessoa.
4. **Integração com D365:** o mapa diz quem lê e quem grava; os detalhes técnicos estão na skill `fusopar-d365`.

Padrões do parque: um repositório com duas pastas (produção e dev), produção não se edita, nginx com um vhost único e uma rota por projeto (barra final no `proxy_pass` remove o prefixo; sem barra, mantém).

## Como atualizar o mapa

Abra um PR no repositório `fusopar-ia` (branch `feat/` ou `fix/`) alterando os dois arquivos de `references/` e a data do retrato neste arquivo. No PR, diga a data da conferência na VM e o que mudou (projeto novo, porta, prefixo, branch, banco). Siga a regra de versão do CLAUDE.md do `fusopar-ia` (versão nova no `plugin.json` e entrada no `CHANGELOG.md`), senão a atualização não chega a quem já instalou. Nunca ponha IP, host, domínio, e-mail, segredo ou chave: o teste do repositório reprova.

## Referências

| Arquivo | Conteúdo |
|---|---|
| [projetos.md](references/projetos.md) | Uma ficha por projeto, mais "Também na VM, sem ficha" |
| [portas-e-prefixos.md](references/portas-e-prefixos.md) | Tabela pasta, porta de produção, porta de dev, prefixo, como roda; portas ocupadas em ordem |
