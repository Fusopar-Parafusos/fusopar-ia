# Formato obrigatorio do relatorio

## Revisao: <repo> / <branch, PR, commit, intervalo ou stash autorizado>
- Modo: PRE-MERGE / RETROSPECTIVO / SEM DIFF
- Base comparada: <ref e hash> | Commit avaliado: <hash> | Data e hora:
- Evidencias: comandos de leitura, arquivos e checks consultados.
- Limitacoes: refs desatualizadas, acessos indisponiveis, testes nao executados.
- Parecer pre-merge: NAO APTO PARA MERGE / PENDENTE DE VALIDACAO / APTO PARA REVISAO HUMANA E MERGE; retrospectivo: RISCO CRITICO IDENTIFICADO / PENDENTE DE VALIDACAO POS-DEPLOY / SEM BLOQUEANTE IDENTIFICADO; sem diff: SEM ALTERACAO PARA REVISAR

## Achados (se nao houver, escrever 'Nenhum achado demonstrado')
| ID | Severidade | Confianca | Risco potencial ou falha observada? | Arquivo:linhas | Evidencia, premissa e impacto | Correcao sugerida |
|---|---|---|---|---|---|---|

## Validacao
| Verificacao | PASS / FAIL / NOT RUN / NOT OBSERVABLE | Evidencia |
|---|---|---|

## Riscos residuais e decisao humana
Informar o que depende do responsavel e quais verificacoes faltam para seguir. Nao tratar 'sem achados' como comprovacao de ausencia de bugs. Nao executar merge/deploy.

## Producao e premissa de negocio (quando aplicavel)
- Premissa da mudanca: comprovada / a verificar / contrariada; evidencias e cenarios limites.
- Commit efetivamente implantado: confirmado / nao observavel; fonte e horario.
- Feature flag e endpoint-alvo: habilitado / desabilitado / nao observavel.
- Diferenciar teste de codigo, integracao real e efeito efetivo em producao.
- Registrar testes isolados, como foi garantido o isolamento e status do repositorio apos testar.
