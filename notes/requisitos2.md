# Requisitos — Recents Tracker: Pinned e arrastar ficheiros

> Documento complementar de requisitos para a aba **Pinned** e para as operações de arrastar e largar do plasmoid **Recents Tracker**.
> Estado atualizado após a implementação nos commits `43f7479`–`3c821d5` e na implementação atual do arrasto de pastas como ZIP. O utilizador confirmou que adicionar ficheiros e arrastar itens dentro de Pinned funciona. O arrasto externo de ficheiros e pastas está implementado, mas aguarda validação em aplicações de destino. Para os requisitos existentes e contexto técnico, ver [[requisitos]] e [[contexto]].

## Legenda

| Estado | Significado |
|---|---|
| ✅ Implementado | Existe no código e funciona conforme descrito |
| ⚠️ Parcial | Existe, mas com limitações ou defeitos identificados |
| ❌ Em falta | Pretendido, mas não implementado |
| 🗺️ Planeado | Previsto, mas ainda não implementado |

Prioridade: **Alta** (impacto direto na utilização diária), **Média** (melhora significativa), **Baixa** (desejável).

---

## 1. Âmbito

Adicionar uma quinta aba, **Pinned**, ao Recents Tracker. A aba permite manter uma lista persistente de ficheiros escolhidos pelo utilizador, independentemente de aparecerem nas fontes de itens recentes. São aceites ficheiros locais de qualquer tipo, incluindo documentos, código, imagens, vídeos e PDFs.

O utilizador pode adicionar ficheiros através de um botão **+** ou arrastando-os para a aba. Pinned é uma coleção curada e independente: não agrega automaticamente os itens marcados como favoritos nas restantes abas, e as ações atuais de favoritos não alteram a lista Pinned. Também é possível arrastar ficheiros da lista Pinned para aplicações compatíveis ou para o gestor de ficheiros, e alterar a ordem da lista arrastando os itens dentro da aba.

Fora de âmbito: guardar ou editar o conteúdo dos ficheiros, fixar pastas na aba Pinned, copiar ou mover ficheiros automaticamente e suportar caminhos que não sejam ficheiros locais.

---

## 2. Requisitos funcionais

### 2.1 Aba Pinned e gestão dos ficheiros

| ID | Requisito | Prio. | Estado | Observações |
|---|---|---|---|---|
| RF-48 | Apresentar uma quinta aba **Pinned**, além de VS Code, Ficheiros, Pastas e Mais Usados. | Alta | ✅ | Implementada em `main.qml`; lista ficheiros fixados mesmo fora das fontes de recentes. |
| RF-49 | Permitir adicionar um ficheiro local através de um botão **+** na aba Pinned. | Alta | ✅ | `Dialogs.FileDialog` aceita qualquer tipo de ficheiro; também existe a ação **Add to Pinned** no menu de contexto dos ficheiros recentes. |
| RF-50 | Permitir adicionar um ou mais ficheiros locais arrastando-os de fora do plasmoid para a aba Pinned. | Alta | ✅ | `DropArea` aceita URLs locais; ficheiros inválidos e URLs não locais produzem feedback. Pastas não são aceites pelo backend. |
| RF-51 | Manter a lista Pinned independente dos favoritos existentes nos restantes separadores. | Média | ✅ | Pinned persiste em `pinned.json`; marcar ou desmarcar favoritos não altera esta coleção. |
| RF-52 | Evitar entradas duplicadas na lista, normalizando e comparando os caminhos dos ficheiros. | Média | ✅ | `load_pinned_files()` normaliza e deduplica; `add_pinned_file()` não volta a inserir um caminho existente. |
| RF-53 | Mostrar os ficheiros fixados que deixaram de existir, identificando-os como indisponíveis e permitindo removê-los. | Média | ✅ | O backend conserva caminhos em falta; a linha mostra `NOT FOUND` e o menu permite remover o item. |
| RF-54 | Permitir reordenar a lista Pinned arrastando itens entre si. | Média | ✅ | O arrasto entre linhas envia a ordem completa por `--reorder-pinned`; a ordem é persistida. Falta validação visual em Plasma real. |
| RF-55 | Permitir arrastar um ficheiro das abas Files e Pinned para uma aplicação compatível ou para o gestor de ficheiros. | Alta | ⚠️ | A caixa **Drag** exporta `text/uri-list` com ação de cópia e mantém o popup aberto durante o gesto; falta validar Files e aplicações de destino. |
| RF-56 | Mostrar um estado vazio útil quando ainda não existem ficheiros fixados. | Baixa | ✅ | A aba indica que se pode usar **+** ou arrastar ficheiros para a lista. |
| RF-57 | Mostrar mensagens de sucesso ou erro ao adicionar, remover ou reordenar ficheiros. | Média | ✅ | Usa `statusText` e `alertBanner` para feedback das operações. |

### 2.2 Configuração e integração

| ID | Requisito | Prio. | Estado | Observações |
|---|---|---|---|---|
| RF-58 | Permitir mostrar ou ocultar a aba Pinned nas definições de visibilidade das abas. | Baixa | ✅ | `show_pinned_tab` é validado no backend e editável na página de configurações. |
| RF-59 | Incluir os itens Pinned na pesquisa da aba ativa, respeitando a paginação atual. | Média | ✅ | A lista Pinned usa a pesquisa fuzzy e a paginação comuns às restantes abas. |
| RF-60 | Permitir arrastar uma pasta recente como arquivo ZIP para uma aplicação compatível ou para o gestor de ficheiros. | Média | ✅ | **ZIP & Drag** prepara o arquivo durante o gesto, inclui a pasta de topo e ignora conteúdo oculto, diretórios comuns de dependências/ficheiros gerados e ligações simbólicas. O ZIP aceite pelo destino mantém-se disponível por 24 horas para abrir, extrair ou criar uma ligação; gestos cancelados são limpos imediatamente. Arquivos expirados são removidos no início da próxima exportação. Falta validação em destinos externos. |

---

## 3. Requisitos não funcionais

| ID | Categoria | Requisito | Estado | Observações |
|---|---|---|---|---|
| RNF-26 | Persistência | A lista curada e a ordem dos ficheiros Pinned sobrevivem ao fecho do popup, reinício do plasmoid e reinício do Plasma, independentemente dos favoritos existentes. | ✅ | Guardadas em `$XDG_CONFIG_HOME/recents-tracker-widget/pinned.json` (ou `~/.config` quando não definido). |
| RNF-27 | Compatibilidade | As operações de arrastar e largar funcionam em KDE Plasma 6 e Qt Quick. | ⚠️ | Implementadas com `Drag`, `DragHandler` e `DropArea`; falta validar o drag externo de Files em sessão real. |
| RNF-28 | Interoperabilidade | O arrastar para fora disponibiliza URLs locais num formato aceite por aplicações compatíveis. | ⚠️ | Exporta `text/uri-list` com ação de cópia; ainda não foi verificado com aplicações de destino específicas. |
| RNF-29 | Robustez de caminhos | Caminhos com espaços, acentos e caracteres especiais continuam válidos em todas as operações de fixação e arrastar. | ✅ | O backend normaliza caminhos e gera URLs com `Path.as_uri()`; o QML descodifica URLs locais e faz quoting dos argumentos. |
| RNF-30 | Usabilidade | A aba e as ações seguem o idioma e o estilo visual já usados pelo plasmoid. | ✅ | Textos da aba e das ações seguem o idioma inglês e os controlos existentes. |
| RNF-31 | Segurança e temporários | Arquivos ZIP temporários são criados numa cache privada; após uma entrega aceite ficam disponíveis por 24 horas e arquivos expirados são limpos numa exportação posterior. | ✅ | A cache usa permissões `0700`, os arquivos `0600`; ligações simbólicas e conteúdo oculto são ignorados. Arrastos cancelados são limpos imediatamente. |

---

## 4. Lacunas — Estado

| ID | Descrição | Estado atual |
|---|---|---|
| B-18 | Não existia uma aba dedicada para consultar todos os ficheiros fixados. | ✅ **Resolvido** — RF-48. |
| B-19 | Não existia uma ação para escolher qualquer ficheiro diretamente para a lista Pinned. | ✅ **Resolvido** — RF-49. |
| B-20 | A interface não permitia adicionar ficheiros por arrastar para dentro do widget, reordenar os fixados ou arrastá-los para aplicações externas. | ⚠️ **Resolvido no código** — RF-50, RF-54 e RF-55; Pinned foi confirmado pelo utilizador, falta validar Files com destinos externos. |
| B-21 | A configuração não incluía uma opção de visibilidade para a aba Pinned. | ✅ **Resolvido** — RF-58. |

---

## 5. Restrições

- **Plataforma:** Linux com KDE Plasma 6.
- **Tipos de item:** ficheiros locais de qualquer tipo; pastas e URLs remotos não são aceites na lista Pinned.
- **Arrasto de pastas:** pastas recentes podem ser exportadas como ZIP temporário; conteúdo oculto, diretórios comuns gerados/dependências e ligações simbólicas ficam excluídos.
- **Persistência:** guardar caminhos e ordem dos itens, não o conteúdo dos ficheiros.
- **Operações externas:** arrastar um item não deve, por si só, copiar, mover, apagar ou editar o ficheiro.
- **Compatibilidade de destino:** aplicações externas só recebem o item se suportarem o formato de URL local disponibilizado pelo plasmoid.

## 6. Critérios de aceitação

1. A aba Pinned aparece como quinto separador e pode ser ocultada nas definições.
2. O botão **+** permite escolher ficheiros de tipos diferentes e estes continuam listados após reiniciar o Plasma.
3. Arrastar um ou vários ficheiros locais para a aba adiciona-os sem criar duplicados; pastas e URLs não locais não são adicionadas.
4. Marcar ou desmarcar favoritos nos separadores atuais não altera os itens da lista Pinned.
5. Um ficheiro removido do disco continua identificado na lista e pode ser desafixado sem alterar outros ficheiros.
6. Reordenar os itens por arrastar mantém a ordem escolhida após reiniciar o widget.
7. Arrastar um ficheiro Pinned para uma aplicação compatível ou para o gestor de ficheiros disponibiliza o ficheiro e não o move nem o copia automaticamente.
8. A pesquisa, a paginação, o estado vazio e as mensagens de erro funcionam na nova aba.
9. Caminhos com espaços, acentos e caracteres especiais funcionam no seletor, na persistência e em ambos os sentidos do arrastar e largar.
10. Arrastar uma pasta recente disponibiliza um ZIP com a pasta de topo, sem conteúdo oculto, diretórios gerados/dependências ou ligações simbólicas; após uma entrega aceite, o ZIP continua disponível para abrir, extrair ou criar uma ligação durante 24 horas.
