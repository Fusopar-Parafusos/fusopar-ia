---
name: fusopar-xpp
description: "X++ no D365 F&O da Fusopar no Visual Studio: serviço customizado (action pela API), contratos, privilégio e role, labels FP, VM de desenvolvimento, classe de teste, check-in no TFVC e o caminho DEV → TST → BNT → FUSXP. Use antes de escrever X++ ou guiar check-in, merge, build e release."
---

# X++ na Fusopar

Tudo aqui foi provado no serviço `FPZoneTransfer` (transferência por zona, nov–dez/2026). Para **chamar** o D365 pela aplicação (OData, token, erros), use a skill `fusopar-d365`. Esta cobre o lado de dentro do D365: Visual Studio, VM, TFVC e pipelines.

## Exemplo completo para copiar

Repositório `Fusopar-Parafusos/transferencia-estoque-zona`, branch `feat/servico-xpp`, pasta `d365/FP_LOG001_ZoneTransfer/`. O `README.md` dela tem o contrato JSON e as regras, e `test/FPZoneTransferTest.xpp` é a classe de teste. Leia antes de criar um serviço novo: 4 classes, serviço, grupo, privilégio, role e labels.

## Antes de cada passo

Consulte o conector Microsoft Learn **durante** o trabalho, antes de um passo que ainda não foi provado na VM, e cite a página. Em 27/11/2026 a conferência feita depois achou um erro no guia. Quando o Learn não documenta uma classe do padrão (ex.: `JournalTransData`), leia o fonte na VM:

```powershell
Select-String -Path K:\AosService\PackagesLocalDirectory\ApplicationSuite\Foundation\AxClass\<Classe>.xml -Pattern "<termo>" -Context 3,3
```

Não use `Get-ChildItem -Recurse` na `ApplicationSuite`: são centenas de milhares de arquivos.

## Que tipo de "action"

- **Serviço customizado** (AxService + AxServiceGroup): `POST /api/services/<Grupo>/<Serviço>/<operação>`. Foi o que funcionou.
- **Action OData por extensão de entidade padrão não é suportada** (Microsoft Learn, 27/11/2026). Action OData só em entidade própria.
- O corpo JSON embrulha o parâmetro pelo nome dele no método: `{"_request": {...}}`. Os nomes dos campos são os `DataMember`.

## Padrão da consultoria (30/11/2026, obrigatório)

- Tudo em inglês. Sem acento, inclusive nas labels pt-BR.
- Nenhum método `private`: use `protected`.
- Nenhum texto fixo no código: mensagens e rótulos vêm do arquivo de labels **`FP`** (projeto `FPGeneralObjects`, modelo FUSOPAR; quem cuida é o Mateus). Acrescente linhas nos dois idiomas, nunca substitua o arquivo.
- Elementos com prefixo `FP` no modelo **FUSOPAR** (camada VAR). É o único pacote próprio da Fusopar no TFVC: não crie pacote novo.
- Solution `FP_<setor><nnn>_<WhatItDoes>` em `D365FO_Solutions\`, com a parte final **também em inglês** (ex.: `FP_LOG001_ZoneTransfer`, projeto `FPZoneTransfer`).
- Renomear solution/projeto no TFVC: projeto e `.sln` pelo **Solution Explorer** (o Microsoft Learn manda não mover pelo Source Control Explorer o que um projeto ou solution referencia); só as pastas pelo Source Control Explorer, com a solution fechada.
- Boas práticas que o build cobrou: nada de `return` dentro de `ttsbegin/ttscommit`, sem `SysEntryPoint` (obsoleto), comentário de documentação nos métodos públicos.

## Elementos de um serviço

1. Contratos (`[DataContract]`, `[DataMember('Nome')]`): request, linha, response.
2. Classe do serviço com a operação.
3. `AxService`: **External Name é obrigatório**.
4. `AxServiceGroup`: *Auto Deploy* = Yes.
5. `AxSecurityPrivilege`: entry point do tipo `ServiceOperation`, objeto `<Serviço>.<operação>`, acesso Invoke.
6. `AxSecurityRole` com o privilégio.

Regras de desenho que funcionaram:
- **Idempotência por referência:** gravar `ref:<Reference>|` na descrição, conferir e criar na mesma transação com trava; se já existe, devolver o mesmo documento (`AlreadyExisted = true`) sem criar nem relançar. Validar a referência (só letras, números e hífen) para ela não virar curinga no `like`.
- Erros voltam numa lista `Messages`, nunca como HTTP 500.
- O status final (ex.: `Posted`) é relido do banco, não suposto.
- Nenhuma tentativa automática.

## Diários: criar linhas e lançar

- **Um `JournalTransData` para todas as linhas**, criado antes do laço. O contador de linhas (`lastLineNum`) mora dentro dele: criar um por linha faz todas saírem com `LineNum` 1 e o D365 recusa a 2ª com "O registro já existe" em `InventJournalTrans`. Com uma linha só o erro não aparece, por isso passou em três ambientes antes de quebrar no uso real (04/12/2026).
  ```xpp
  journalTable.insert();
  journalTransData = journalTableData.journalStatic().newJournalTransData(journalTrans, journalTableData);
  while (lineEnumerator.moveNext())
  {
      journalTrans.clear();
      journalTransData.initFromJournalTable();
      // ... campos da linha ...
      journalTransData.create();
  }
  ```
- Número de diário: pela sequência dos parâmetros do módulo (ex.: `NumberSeq::newGetNum(InventParameters::numRefInventJournalId()).num()`), não pelo EDT.
- Lançar com `InventJournalCheckPost::newPostJournal`, `parmThrowCheckFailed(true)` e `parmTransferErrors(false)`: ou lança tudo, ou o diário fica aberto, sem linha movida para outro diário.
- Tempo medido no TST (04/12/2026), já aquecido: 1 linha ~3 s, 3 linhas 4 s, 6 linhas 9 s. Cresce ~1,5 s por linha. Quem chama precisa de timeout que cubra o maior caso.

## VM de desenvolvimento

- Cada dev tem a sua VM. Para quem está aprendendo VM e Visual Studio, dê o passo a passo com um print a cada etapa.
- **Build** compila o modelo FUSOPAR inteiro (~10 min, com ~290 avisos que já existiam). Acompanhe pela janela Output → Build. *Synchronize database on build* = `False` enquanto só mexe em classe; `True` quando muda tabela, privilégio ou role.
- Prove com uma **classe de teste** (Runnable Class) no projeto e tire do projeto (**Remove**, não Delete) antes do check-in. O teste precisa cobrir **várias linhas** (2+), não só uma, e repetir a mesma referência para provar a idempotência. Para pôr de volta no projeto: Application Explorer → a classe → *Add to project*, ou *Add → Existing Item* em `K:\AosService\PackagesLocalDirectory\FUSOPAR\FUSOPAR\AxClass\`.
- Menus que funcionaram: `mi=SysUserInfoPage` (usuários), `mi=SysAADClientTable` (aplicativos do Entra), `mi=LedgerCalendars` (calendários do razão), `mi=InventJournalTableTransfer`. Na dúvida, use a busca do D365 em vez de chutar o nome.

Armadilhas já pagas:
- D365 da VM com 503 ou travado: confira os serviços e o pool AOSService no IIS. Às vezes volta sozinho.
- Lançamento recusado com "O período fiscal para <data> não está aberto": na VM, o período do mês fica "Em espera" no calendário do razão. Abra em `mi=LedgerCalendars`. É da VM, não do código.
- Role nova não aparece no D365: rode *Synchronize with database* no projeto pelo VS e recarregue.
- AOS não sobe com `MetadataReadCrossAssemblyDuplicateException`: o mesmo elemento ficou em dois pacotes (pasta copiada em vez de movida). Apague a duplicata em `K:\AosService\PackagesLocalDirectory` com o IIS parado.
- `NullReferenceException` em "X++ code validation" vem da validação ao salvar, não do build.
- Editar o `.label.txt`: check-out, *Open With → Source Code Editor*. Linha que começa com espaço vira comentário.
- Código preparado fora da VM (no seu PC) chega à VM pela área de transferência da conexão remota: abra o arquivo no PC, copie tudo e cole por cima na classe aberta no VS.

## Testar pela API

- Crie um usuário de integração só com a role nova (ex.: `fptransf`) e ligue o Client ID do app do Entra a ele em `mi=SysAADClientTable`.
- A role do serviço não dá leitura OData (403). O app precisa da role mais os privilégios de leitura de que precisar.
- Depois de cada build ou release, a **1ª chamada é lenta** (58 a 95 s, AOS frio). Aqueça com uma chamada de prova antes de medir ou liberar para o usuário.

## TFVC e pipelines (projeto "D365 Finance and Operations - Implementação")

- Check-in em `$/D365 Finance and Operations - Implementação/Trunk/DEV/Metadata` (e a solution em `Trunk/DEV/Solutions`), **associado a uma task** em Related Work Items.
- Comentário: `BD_<solution> V<n>` no Trunk/DEV, `BT_` no TST e `BNT_` no BNT. Ex.: `BD_FP_LOG001_ZoneTransfer V4`. O número da task não vai no comentário.
- **Pending Changes:** leve só os seus arquivos. Os de outras pessoas (extensões de tabela, labels FP, arquivos em `K:\AosService` que não são seus) vão para **Exclude**, nunca **Undo**: o Undo apaga o trabalho delas na VM. Já apareceram um `AxService\Service1.xml` intruso e a classe de teste. Se o VS avisar que a lista mudou ("One or more of the pending changes no longer exists"), confira e clique em Check In de novo.
- Build DEV e Build TST rodam sozinhos a cada check-in. O Build BNT é disparado à mão. A "Release Package FUSXP" pega o build do **Trunk/BNT** e deixa o FUSXP fora do ar (até ~1h30): combine com a equipe.
- **Caminho até o FUSXP: DEV → TST (provar lá) → BNT → Build BNT → release.** Não pule o TST: o mesmo changeset do DEV vai primeiro para o TST (`BT_`), é provado lá e só depois vai para o BNT (`BNT_`). O TST e o BNT são irmãos, os dois ramificados do DEV (`tf branches`, 03/12/2026): merge do TST para o BNT dá "is not a branch of".
- Merge por subpasta: o workspace mapeia só subpastas do TST e do BNT (`Metadata/FUSOPAR/FUSOPAR` → `C:\TFS\TST\FUSOPAR` ou `C:\TFS\BNT\FUSOPAR`, `Solutions` → `C:\TFS\TST\Solutions` ou `C:\TFS\BNT\Solutions`). A raiz dá "No appropriate mapping exists". Botão direito na subpasta do DEV → Merge → **Selected changesets**, ou `tf merge /recursive /version:C<de>~C<até>` com `/preview` antes. Se só mudou classe, só `Metadata/FUSOPAR/FUSOPAR` entra; `Solutions` só quando o projeto ou a solution mudou.
- Changesets de outras pessoas no meio do seu intervalo (`tf merge /candidate`): leve um changeset por vez (`/version:Cn~Cn`). O Microsoft Learn sugere "All changes up to a specific version", mas aqui isso levaria trabalho alheio. Changeset que só criou itens apagados ou renomeados depois pode ficar de fora. Se o seu código usa labels de outra pessoa ainda não levadas, elas vão junto, com o ok dela.
- O parceiro (Victor) faz code review do changeset antes do merge para o TST. O merge para o BNT e a release ficam com a equipe interna.
- Antes da release, o endpoint dá 404 no FUSXP. Isso é normal: confira de novo depois da release. O Build TST publica o serviço sozinho (`/api/services/<Grupo>` dá 200).

## Onde o serviço de referência está

Trunk/DEV: 7404 (V1), 7408 (V2, padrão da consultoria), 7417 (V3, rename para `FP_LOG001_ZoneTransfer`) e 7423 (V4, correção das linhas). Trunk/TST: 7419 (V3) e 7425 (V4), provado pela API com 3 e 6 placas e com a repetição da mesma referência. Trunk/BNT: V4 em 04/12/2026. Para testar num ambiente, use os scripts `sondar_placas.py` (só leitura) e `provar_transferencia.py` do app de transferência, com `D365_BASE_URL` e `LANCAMENTO_POR_SERVICO=true`.
