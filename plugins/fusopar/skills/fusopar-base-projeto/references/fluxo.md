# Fluxo de branch por critério

A Fusopar não tem um fluxo único: cada projeto escolhe um dos dois abaixo pelo critério, e escreve a escolha e o motivo no CLAUDE.md.

## Com homologação

`feat/` ou `fix/` → PR para `develop` → DEV publicado sozinho e conferido pela versão (pilar 9) → PR `develop` → `main` → produção.

Use quando **qualquer** um vale:

- grava no D365 ou em outro sistema de origem;
- é usado por mais de um setor, ou no dia a dia da produção ou da expedição;
- mexe em dado que não se refaz (financeiro, fiscal, cadastro).

Exemplo da casa: Painel-Qualidade.

O DEV que se publica sozinho ainda é montado à mão: nenhuma skill entrega isso hoje (o executor da `fusopar-deploy-setup` publica a `main`). No Painel-Qualidade é um cron na VM que avança o clone de DEV; se copiar, acrescente o que falta nele: rodar os testes antes de reiniciar e conferir o SHA no health (pilar 9).

## Direto

`feat/` ou `fix/` → PR para `main` → produção. O DEV roda no PC de quem desenvolve, com o modo local (pilar 5).

Use nos demais: painel só de leitura, usado por um setor.

Exemplo da casa: a maioria dos repositórios da org (hub-financeiro, Demandas-Compras).

## Nos dois

- PR obrigatório; nada de commit direto na `main`.
- CI verde antes do merge. No plano gratuito do GitHub não há proteção de branch: quem garante é o combinado e, na produção, o executor de deploy que recusa commit sem CI verde (`fusopar-deploy-setup`).
- Produção só com pedido explícito da pessoa na conversa.
- PR com base na branch de destino. PR empilhado em outro PR já deixou mudança fora da `main` (hub-financeiro, site-rh, Captura-XML): depois do merge, confira que chegou.

## Mudou o critério?

O painel passou a gravar no D365, ou outro setor começou a usar: o fluxo muda para "com homologação". Atualize o CLAUDE.md e monte o DEV antes da próxima entrega.
