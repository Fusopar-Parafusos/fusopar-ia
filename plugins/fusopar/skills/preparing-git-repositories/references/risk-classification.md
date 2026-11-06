# Classificação de risco

Três níveis. A decisão final é binária: qualquer bloqueador → `BLOQUEADO PARA ENVIO`.

## Bloqueador

| Categoria | Situação |
|---|---|
| Segredo | senha, token, PAT, chave de API, credencial de nuvem, connection string com senha, header Authorization, URL com credencial, webhook privado, authToken de registry |
| Chave privada | `-----BEGIN ... PRIVATE KEY-----`, `id_rsa`, `*.pem`, `*.key`, `*.pfx`, `*.p12`, `*.jks` |
| Exemplo vazado | valor real (não placeholder) em `.env.example`/`*.sample`/`*.template` |
| Dado confidencial | dump/banco/backup/export de produção, planilha com dado pessoal ou corporativo, log com token/cookie/sessão |
| Tamanho | arquivo ≥ 100 MiB sem solução aprovada |
| Git | conflito não resolvido; merge/rebase/cherry-pick/revert em estado inconsistente |
| Git | remoto à frente/divergente sem decisão do usuário |
| Remoto | URL com credencial embutida; remoto claramente incorreto ou inseguro |
| Histórico | segredo conhecido no histórico, ainda válido ou não tratado |
| LFS | `.gitattributes` com `filter=lfs` sem Git LFS instalado (publicaria ponteiro quebrado) |
| Qualidade | falha em verificação crítica que o próprio projeto trata como obrigatória |
| Processo | publicar sem saber o que será incluído; stage diferente do conjunto aprovado |

## Alerta / ressalva

- Arquivo sensível existente no disco mas efetivamente ignorado (segredo continua
  precisando de rotação, mas não seria publicado).
- Artefato gerado, cache, log, build, arquivo de IDE ou de SO no conjunto a enviar.
- Arquivo entre 10 MiB e 100 MiB (10-50 MiB: revisar; 50-100 MiB: alerta forte).
- `.gitignore` ausente, com regra ampla, com lockfile ignorado ou com negação de
  precedência duvidosa.
- Stage pré-existente com arquivos não relacionados.
- `detached HEAD`, submódulo não inicializado ou com alterações.
- Colisão de maiúsculas/minúsculas, finais de linha inconsistentes.
- Repositório aninhado não declarado como submódulo.
- Symlink apontando para fora da raiz.
- README ausente.
- Testes/lint/build falhando em contexto não crítico (protótipo, script interno).

## Informação

- Sem `LICENSE` em repositório privado.
- Sem CI.
- Documentação incompleta.
- Protótipo sem testes.
- Branch sem upstream antes do primeiro remoto.
- Monorepo detectado (muda o escopo das verificações, não bloqueia).
- Comandos locais não executados por falta de aprovação.
- Recurso do GitHub **não verificado**.

## Tratamento de segredos

1. Nunca imprimir o valor completo, em nenhum canal (terminal, log, diff,
   relatório, mensagem, prompt de subagente).
2. Mostrar: tipo, arquivo, linha aproximada, contexto curto com o valor mascarado.
3. Proibido `gh auth status --show-token` ou equivalente.
4. Mascarar credencial em URL de remoto sempre.
5. Segredo já commitado → repositório bloqueado.
6. Deixar claro: remover o arquivo agora **não** remove o segredo do histórico, e
   `.gitignore` **não** desrastreia arquivo já rastreado.
7. Recomendar rotação/revogação da credencial comprometida como primeira ação.
8. Limpeza de histórico (`git filter-repo`, BFG) somente em fluxo separado, com
   backup do repositório e aprovação explícita da ação exata.
9. Nunca contornar push protection nem secret scanning.
10. Gitleaks/TruffleHog só se já instalados. Oferecer, nunca instalar sozinho.
11. "Parece de teste/fake" não torna um segredo seguro. Só o usuário confirma.
12. Valor claramente template (`<TOKEN>`, `${VAR}`, `changeme`, `xxxx`) é
    informativo, mas ainda deve ser listado.

## Ordem de decisão para arquivo sensível

```text
Está rastreado (git ls-files) ou no stage?
  sim -> BLOQUEADOR. Propor git rm --cached + rotação. Checar histórico.
  não -> Está no histórico (git log --all --diff-filter=A -- <path>)?
           sim -> BLOQUEADOR. Rotação obrigatória. Histórico em fluxo separado.
           não -> Seria enviado (não ignorado)?
                    sim -> BLOQUEADOR. Propor regra no .gitignore.
                    não -> ALERTA. Segredo local; recomendar rotação se real.
```

## Tamanho e Git LFS

| Faixa | Nível | Ação |
|---|---|---|
| < 10 MiB | - | nada |
| 10-50 MiB | informação | confirmar necessidade |
| 50-100 MiB | alerta forte | avaliar LFS, release ou armazenamento externo |
| ≥ 100 MiB | bloqueador | GitHub rejeita no Git comum |

- Binário grande e recorrente (assets, modelos): avaliar Git LFS.
- Banco de dados, dump, export: armazenamento apropriado, **não** Git.
- Binário distribuível: GitHub Release, não repositório.
- Nunca instalar Git LFS nem rodar `git lfs migrate` sem aprovação; migração
  reescreve histórico e exige fluxo separado.

## Remotos

- Sempre exibir URL mascarada.
- Credencial na URL → bloqueador + rotação.
- `http://` sem TLS (fora de localhost) → alerta.
- Host/owner que não corresponde ao que o usuário declarou → bloqueador até
  confirmação.
- Alteração de remoto é **comando separado**, com aprovação explícita. Nunca
  trocar `origin` silenciosamente nem apagar remoto.

## Quando NÃO declarar "apto"

- `git status` limpo não é evidência de prontidão.
- Não auditou o histórico e há suspeita de segredo.
- Não sabe listar o conjunto exato de arquivos que seriam enviados.
- Verificação crítica conhecida está falhando.
- Existe bloqueador com "vou resolver depois".
