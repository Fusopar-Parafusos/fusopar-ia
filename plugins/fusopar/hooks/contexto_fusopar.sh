#!/usr/bin/env bash
# Lembrete do plugin fusopar no início da sessão. Só fala em repositório suportefusopar/ ou Fusopar-Parafusos/;
# fora disso não imprime nada. Nunca falha a sessão.
set -u

url=$(git remote get-url origin 2>/dev/null) || exit 0
url=${url%/}
shopt -s nocasematch
[[ $url =~ [:/](suportefusopar|fusopar-parafusos)/([^/]+)$ ]] || exit 0
shopt -u nocasematch
# Nome canônico do dono, qualquer que seja a caixa do remoto.
[[ ${BASH_REMATCH[1],,} == suportefusopar ]] && dono=suportefusopar || dono=Fusopar-Parafusos
repo=${BASH_REMATCH[2]%.git}
raiz=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0

cat <<TEXTO
Projeto Fusopar ($dono/$repo). Lembrete do plugin fusopar:
- O CLAUDE.md deste projeto vence as regras do plugin.
- Antes de criar login, cadastro de acesso, cliente do D365, tela ou deploy, veja se uma skill fusopar-* já resolve: fusopar-login, fusopar-cadastro-acesso, fusopar-d365, fusopar-design-system, fusopar-deploy-setup.
- "Isso já existe?", "essa porta está livre?", "quem cuida de X?": fusopar-mapa-projetos.
- Cabeçalhos de segurança, CSP, nginx do domínio ou parecer de auditoria de segurança: fusopar-seguranca-web.
- Produção não se edita: trabalhe no clone local, branch e PR.
- Nunca leia nem copie valores de .env, tokens ou chaves.
TEXTO

if [[ ! -f "$raiz/CLAUDE.md" && ! -f "$raiz/.claude/CLAUDE.md" ]]; then
  echo "- Este repositório não tem CLAUDE.md: ofereça a skill fusopar-novo-projeto (só ofereça; não execute sem a pessoa pedir)."
else
  echo "- Para ver o que falta na base do projeto (testes isolados, travas, versão no ar), ofereça a skill fusopar-base-projeto no modo conferir (só ofereça)."
fi
exit 0
