# Portas e prefixos de nginx (retrato de 06/11/2026)

Aviso: retrato de 06/11/2026. Antes de usar uma porta ou prefixo, confira na VM só com leitura: `ss -ltn`, `systemctl list-units --type=service`, `pm2 list` e a configuração do nginx. Todas as rotas ficam em um vhost único da intelligence, mais os snippets de `engenharia_*`. Regra do nginx: `proxy_pass` com barra final remove o prefixo; sem barra, mantém (engenharia_aplicacao exige o prefixo intacto).

## Pasta, porta, prefixo, como roda

| Pasta | Porta prod | Porta dev | Prefixo nginx | Como roda |
|---|---|---|---|---|
| cafedirecao | 8010 | sem dev | /cafedirecao/ | systemd `cafedirecao` |
| dashbord-Azure_Lake | 8765 | sem dev | /monitor-entidades/ | cron `@reboot` + watchdog |
| engenharia_aplicacao | 3001 | 3002 | /engenharia_aplicacao/ (dev: /engenharia_aplicacao_dev/) | docker compose (dev: docker/pm2) |
| engenharia_produto | 8036 | 8037 | /engenharia_produto/ (dev: /engenharia_produto_dev/) | systemd `engenharia-produto` e `-dev` |
| faturamentos-mensais | 5001 | 5004 | /faturamentos-mensais/ (+ dev) | cron `@reboot` + watchdog |
| guardiao-nfe | 8767 | 8774 | /captura-xml/ (+ dev); `/api/nfe/`, `/api/cte/`, `/assets/` na raiz do vhost | cron `@reboot` + watchdog (unit do repositório fora da lista) |
| kanban | 8770 | 8777 (dev antigo; a confirmar se ainda em uso) | /kanban/ e /kanban-dev/ | cron watchdog + `start.sh` |
| OrdensQualidade | 8000 | 8001 | /hub-qualidade/ (dev: /hub-qualidade-dev/) | systemd `ordens-qualidade` e `-dev`; dev por cron a cada 2 min |
| painel-cotacoes | 5002 | 5003 | /comercial/ (+ dev) | cron `@reboot` + watchdog, Waitress |
| painel-demandas-compras | API 8775 / front 8776 | API 8768 / front 8769 | /painel-compras/ (dev: /painel-compras-dev/) | cron (scripts de início e watchdogs) |
| painel_logistica | 8090 estático / 8772 refresh | 8092 estático / 8773 refresh | /painel-logistica/ | pm2 `painel-logistica-static` e `-refresh` + cron |
| promocoes-varejo (Caxias) | 8091 | sem dev | /promocoes-varejo/ | cron `@reboot` + watchdog |
| promocoes-varejo-poa | 8093 | sem dev | /promocoes-varejo-poa/ | cron `@reboot` + watchdog |
| queries-michael | não roda | n/a | n/a | só repositório (cron busca tags) |
| site_automacoes | 8030 | 8031 | /hubautomacoes/ (+ dev) | systemd `site-engenharia` (nome legado) e `site-hub-dev` |
| site_controladoria | 8038 | 8039 | /controladoria/ (+ dev) | systemd `site-controladoria` e `-dev` |
| site_faturamento | 8034 | 8035 | /faturamento/ (+ dev) | systemd `site-faturamento` e `-dev` |
| site_hubfinanceiro | 8033 | 8032 | /hubfinanceiro/ (+ dev) | systemd `site-hubfinanceiro` e `-dev` |
| site_rh | 8040 | 8041 | /portalrh/ (dev: /portalrh-dev/) | systemd `site-rh` e `site-rh-dev` + 6 timers |

Atenção: no hubfinanceiro a produção usa 8033 e o dev 8032 (a ordem é a inversa da dos outros sites).

Sem ficha, mas com porta e prefixo na fonte: painel-hub (4001, /painel-hub/), painel_cipa (8780, /cipa/), fusopar-api (8002, sem prefixo citado).

## Portas ocupadas em 06/11/2026

Em ordem numérica, pelo que a fonte traz (não substitui o `ss -ltn`):

- 3001: engenharia_aplicacao (prod)
- 3002: engenharia_aplicacao (dev)
- 4001: painel-hub
- 5001: faturamentos-mensais (prod)
- 5002: painel-cotacoes (prod)
- 5003: painel-cotacoes (dev)
- 5004: faturamentos-mensais (dev)
- 8000: OrdensQualidade (prod)
- 8001: OrdensQualidade (dev)
- 8002: fusopar-api (RAG)
- 8010: cafedirecao
- 8030: site_automacoes (prod)
- 8031: site_automacoes (dev)
- 8032: site_hubfinanceiro (dev)
- 8033: site_hubfinanceiro (prod)
- 8034: site_faturamento (prod)
- 8035: site_faturamento (dev)
- 8036: engenharia_produto (prod)
- 8037: engenharia_produto (dev)
- 8038: site_controladoria (prod)
- 8039: site_controladoria (dev)
- 8040: site_rh (prod)
- 8041: site_rh (dev)
- 8090: painel_logistica (estático, prod)
- 8091: promocoes-varejo (Caxias)
- 8092: painel_logistica (estático, dev)
- 8093: promocoes-varejo-poa
- 8765: dashbord-Azure_Lake (monitor-entidades)
- 8767: guardiao-nfe (prod)
- 8768: painel-demandas-compras (API, dev)
- 8769: painel-demandas-compras (front, dev)
- 8770: kanban (prod)
- 8772: painel_logistica (refresh, prod)
- 8773: painel_logistica (refresh, dev)
- 8774: guardiao-nfe (dev)
- 8775: painel-demandas-compras (API, prod)
- 8776: painel-demandas-compras (front, prod)
- 8777: kanban (dev antigo; a confirmar)
- 8780: painel_cipa

Serviços como n8n, MinIO, Redis e os bancos também escutam portas, que a fonte não lista: a confirmar com `ss -ltn`.
