# Checklist de validação técnica e entrega

## Validação técnica (executar após qualquer mudança visual)

1. Lint, typecheck, testes e build do projeto (o que existir). Painéis HTML estáticos: no mínimo, parse do JS de
   cada página (`node --check` nos `<script>` extraídos).
2. Abrir a tela no navegador e conferir o console: **zero erro novo** de JS.
3. **Três temas** — Claro, Escuro e Fusopar: nada com cor fixa destoando, texto legível sobre `--destaque`, logo com
   contraste, tema aplicado **sem piscar** ao recarregar.
4. Checklist do padrão ([fusopar-design-system.md §13](fusopar-design-system.md#13-checklist-de-revisão-de-uma-tela-padrão-8)):
   menu lateral, título + ações na mesma linha, uma ação principal, botões com cara de botão, tabela zebrada com linha
   clicável, sem Recentes/Fixados, seletor de tema em Configurações.
5. Responsividade: 1440, 1024, **820 e 390 px sem rolagem horizontal da página**; menu recolhido (72 px); ações que
   quebram de linha sem sumir.
6. Teclado: Tab/Shift+Tab/Enter/Esc em menu, Configurações (setas no seletor de tema), tabela (Enter abre a linha) e
   modais (foco preso e devolvido).
7. Modais: overlay, Esc, foco, rolagem do fundo bloqueada, não fecha ao arrastar seleção para fora.
8. Tabelas: carregando, vazio, ordenação, filtros, paginação/rolagem.
9. Formulários: validações e bindings originais intactos; erros dentro do formulário.
10. Modo TV (se a tela tiver): 1920×1080 e zoom 75/100/125/150 % sem nada cortado nem página rolando; sem piscar na
    releitura de dados.
11. `prefers-reduced-motion`: troca de tema seca, sem animação de gráfico.
12. Nenhuma regra de negócio ou integração alterada (sem regressão funcional).

Se não existir comando para alguma etapa no projeto, diga isso claramente no relatório final em vez de pular.

## Entrega ao finalizar

De forma objetiva:

- Resumo do que foi alterado e por quê (decisões de layout importantes).
- Arquivos criados e modificados.
- Validações executadas e resultado (incluindo os três temas e as larguras testadas).
- O que **não** foi validado (ex.: login real, TV física) e pontos que dependem de decisão externa.
- Como visualizar a tela.
