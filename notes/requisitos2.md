# Requisitos — Recents Tracker: Pinned E Arrastar Ficheiros

> Documento complementar de requisitos para a aba **Pinned** e para as operações de arrastar e largar do plasmoid **Recents Tracker**.
> Estado revisto em 2026-12-04. O utilizador confirmou a adição de ficheiros e o drag dentro de Pinned. O drag externo de ficheiros e pastas está implementado no código, mas continua a aguardar validação em aplicações de destino; o ZIP foi corrigido para permanecer disponível após um drop aceite. Para requisitos gerais e contexto técnico, ver [[requisitos]] e [[contexto]].

## Legenda

| Estado          | Significado                                          |
|-----------------|------------------------------------------------------|
| ✅ Implementado | Existe no código e funciona conforme descrito        |
| ⚠️ Parcial     | Existe, mas com limitações ou defeitos identificados |
| ❌ Em falta     | Pretendido, mas não implementado                     |
| 🗺️ Planeado    | Previsto, mas ainda não implementado                 |

Prioridade: **Alta** (impacto direto na utilização diária), **Média** (melhora significativa), **Baixa** (desejável).

---

## 1. Âmbito

Adicionar uma quinta aba, **Pinned**, ao Recents Tracker. A aba permite manter uma lista persistente de ficheiros escolhidos pelo utilizador, independentemente de aparecerem nas fontes de itens recentes. São aceites ficheiros locais de qualquer tipo, incluindo documentos, código, imagens, vídeos e PDFs.

O utilizador pode adicionar ficheiros através do botão **Add**, do menu de contexto ou arrastando-os para a aba. Pinned é uma coleção curada e independente: não agrega automaticamente os itens marcados como favoritos nas restantes abas, e as ações atuais de favoritos não alteram a lista Pinned. Também é possível arrastar ficheiros da lista Pinned para aplicações compatíveis ou para o gestor de ficheiros, e alterar a ordem da lista arrastando os itens dentro da aba.

Fora de âmbito: guardar ou editar o conteúdo dos ficheiros, fixar pastas na aba Pinned, copiar ou mover ficheiros automaticamente e suportar caminhos que não sejam ficheiros locais.

---

## 2. Requisitos Funcionais

### 2.1 Aba Pinned E Gestão Dos Ficheiros

| ID    | Requisito                                                                                                          | Prio. | Estado | Observações                                                                                                                                  |
|-------|--------------------------------------------------------------------------------------------------------------------|-------|--------|----------------------------------------------------------------------------------------------------------------------------------------------|
| RF-48 | Apresentar uma quinta aba **Pinned**, além de VS Code, Ficheiros, Pastas e Mais Usados.                            | Alta  | ✅     | Implementada em `main.qml`; lista ficheiros fixados mesmo fora das fontes de recentes.                                                       |
| RF-49 | Permitir adicionar um ficheiro local através de um botão **Add** na aba Pinned.                                    | Alta  | ✅     | O botão mostra ícone e texto e abre `Dialogs.FileDialog`; também existe a ação **Add to Pinned** no menu de contexto dos ficheiros recentes. |
| RF-50 | Permitir adicionar um ou mais ficheiros locais arrastando-os de fora do plasmoid para a aba Pinned.                | Alta  | ✅     | `DropArea` aceita URLs locais; ficheiros inválidos e URLs não locais produzem feedback. Pastas não são aceites pelo backend.                 |
| RF-51 | Manter a lista Pinned independente dos favoritos existentes nos restantes separadores.                             | Média | ✅     | Pinned persiste em `pinned.json`; marcar ou desmarcar favoritos não altera esta coleção.                                                     |
| RF-52 | Evitar entradas duplicadas na lista, normalizando e comparando os caminhos dos ficheiros.                          | Média | ✅     | `load_pinned_files()` normaliza e deduplica; `add_pinned_file()` não volta a inserir um caminho existente.                                   |
| RF-53 | Mostrar os ficheiros fixados que deixaram de existir, identificando-os como indisponíveis e permitindo removê-los. | Média | ✅     | O backend conserva caminhos em falta; a linha mostra `NOT FOUND` e o menu permite remover o item.                                            |
| RF-54 | Permitir reordenar a lista Pinned arrastando itens entre si.                                                       | Média | ✅     | O arrasto entre linhas envia a ordem completa por `--reorder-pinned`; a ordem é persistida. Falta validação visual em Plasma real.           |
| RF-55 | Permitir arrastar um ficheiro das abas Files e Pinned para uma aplicação compatível ou para o gestor de ficheiros. | Alta  | ✅     | A caixa **Drag** está disponível em ambas as abas e exporta `text/uri-list`;                                                                 |
| RF-56 | Mostrar um estado vazio útil quando ainda não existem ficheiros fixados.                                           | Baixa | ✅     | A aba indica que se pode usar **Add** ou arrastar ficheiros para a lista.                                                                    |
| RF-57 | Mostrar mensagens de sucesso ou erro ao adicionar, remover ou reordenar ficheiros.                                 | Média | ✅     | Usa `statusText` e `alertBanner` para feedback das operações.                                                                                |
| RF-95 | Bloquear a reordenação na aba Pinned (setas e arrasto interno) enquanto a pesquisa estiver preenchida e apresentar um aviso claro ao utilizador. | Média | ✅     | Evita reordenações indesejadas sobre listas filtradas; exibe aviso em `alertBanner` e `statusText` e limpa-o ao esvaziar a pesquisa.          |

### 2.2 Configuração E Integração

| ID    | Requisito                                                                                                         | Prio. | Estado | Observações                                                                                                                                                                                                                                                                          |
|-------|-------------------------------------------------------------------------------------------------------------------|-------|--------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| RF-58 | Permitir mostrar ou ocultar a aba Pinned nas definições de visibilidade das abas.                                 | Baixa | ✅     | `show_pinned_tab` é validado no backend e incluído na categoria General;                                                                                                                                                                                                             |
| RF-59 | Incluir os itens Pinned na pesquisa da aba ativa, respeitando a paginação atual.                                  | Média | ✅     | A lista Pinned usa a pesquisa fuzzy e a paginação comuns às restantes abas.                                                                                                                                                                                                          |
| RF-60 | Permitir arrastar uma pasta recente como arquivo ZIP para uma aplicação compatível ou para o gestor de ficheiros. | Média | ✅     | **ZIP & Drag** prepara o arquivo durante o gesto, inclui a pasta de topo, ignora conteúdo oculto, diretórios comuns gerados/dependências e ligações simbólicas, e oferece Copy/Link. Após um drop aceite fica disponível por 24 horas; arrastos cancelados são limpos imediatamente. |

---

## 3. Requisitos Não Funcionais

| ID     | Categoria               | Requisito                                                                                                                                                                  | Estado | Observações                                                                                                                                                                                                      |
|--------|-------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| RNF-26 | Persistência            | A lista curada e a ordem dos ficheiros Pinned sobrevivem ao fecho do popup, reinício do plasmoid e reinício do Plasma, independentemente dos favoritos existentes.         | ✅     | Guardadas em `$XDG_CONFIG_HOME/recents-tracker-widget/pinned.json` (ou `~/.config` quando não definido).                                                                                                         |
| RNF-27 | Compatibilidade         | As operações de arrastar e largar funcionam em KDE Plasma 6 e Qt Quick.                                                                                                    | ⚠️    | Implementadas com `Drag`, `DragHandler` e `DropArea`; falta retestar ficheiros e ZIP externo em sessão real.                                                                                                     |
| RNF-28 | Interoperabilidade      | O arrastar para fora disponibiliza URLs locais num formato aceite por aplicações compatíveis.                                                                              | ⚠️    | Ficheiros exportam `text/uri-list`; pastas exportam um ZIP temporário.                                                                                                                                           |
| RNF-29 | Robustez de caminhos    | Caminhos com espaços, acentos e caracteres especiais continuam válidos em todas as operações de fixação e arrastar.                                                        | ✅     | O backend normaliza caminhos e gera URLs com `Path.as_uri()`; o QML descodifica URLs locais e faz quoting dos argumentos.                                                                                        |
| RNF-30 | Usabilidade             | A aba e as ações seguem o idioma e o estilo visual já usados pelo plasmoid.                                                                                                | ✅     | Textos da aba e das ações seguem o idioma inglês e os controlos existentes.                                                                                                                                      |
| RNF-31 | Segurança e temporários | Arquivos ZIP temporários são criados numa cache privada; após uma entrega aceite ficam disponíveis por 24 horas e arquivos expirados são limpos numa exportação posterior. | ⚠️    | O código usa cache privada (`0700` para diretórios e `0600` para arquivos), ignora ligações simbólicas/conteúdo oculto e limpa arrastos cancelados. A retenção após drop precisa de confirmação em destino real. |

### Propostas Não Funcionais

Estado atualizado em 2026-12-11 após refatoração arquitetural:

| ID     | Categoria        | Requisito                                                                                                                                                          | Prio. | Estado |
|--------|------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------|--------|
| RNF-32 | Integridade      | Escrever todos os JSON de forma atómica: ficheiro temporário no mesmo diretório, `flush`, `fsync` e `os.replace`.                                                  | Alta  | ✅    |
| RNF-33 | Testabilidade    | Executar `pytest` e `qmllint` em testes automatizados, incluindo testes adversariais de `open_path` com aspas simples, `$()`, hífen inicial e Unicode.            | Alta  | ✅    |
| RNF-34 | Segurança        | Rejeitar caminhos não absolutos e argumentos iniciados por `-` em `open_path()` e `open_terminal()`.                                                               | Alta  | ✅    |
| RNF-35 | Desempenho       | Medir refresh com bases reais e avaliar uma cache XBEL indexada por `mtime`.                                                                                       | Média | 🗺️    |
| RNF-36 | Manutenibilidade | Dividir `main.qml` em componentes reutilizáveis (`BackendClient`, `RecentItemDelegate`, `ItemMenus`, `PinnedDropArea`, `itemUtils.js`).                            | Média | ✅    |
| RNF-37 | Acessibilidade   | Dar nomes acessíveis aos botões de ícone, suportar navegação por teclado (`Ctrl+F`, `↑`/`↓`, `Enter`, `Ctrl+1..5`, `Escape`) e verificar contraste.                | Média | ✅    |
| RNF-38 | Desempenho       | A recolha do estado Git não deve atrasar o refresh inicial; executar `git status` apenas sob pedido ou em segundo plano com limite de tempo.                       | Média | 🗺️    |
| RNF-39 | Segurança        | O estado Git é obtido sem executar comandos para ler o branch; comandos Git usados para o estado de trabalho recebem argumentos fixos e limites de execução.       | Média | 🗺️    |

---

## 4. Lacunas — Estado

| ID   | Descrição                                                                                                                                      | Estado atual                                                                                                                                                             |
|------|------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| B-18 | Não existia uma aba dedicada para consultar todos os ficheiros fixados.                                                                        | ✅ **Resolvido** — RF-48.                                                                                                                                               |
| B-19 | Não existia uma ação para escolher qualquer ficheiro diretamente para a lista Pinned.                                                          | ✅ **Resolvido** — RF-49.                                                                                                                                               |
| B-20 | A interface não permitia adicionar ficheiros por arrastar para dentro do widget, reordenar os fixados ou arrastá-los para aplicações externas. | ⚠️ **Resolvido no código** — RF-50, RF-54 e RF-55; Pinned foi confirmado, Files aguarda novo teste externo.                                                            |
| B-21 | A configuração não incluía uma opção de visibilidade para a aba Pinned.                                                                        | ⚠️ **Resolvido no código** — RF-58; falta confirmar que a categoria General aparece na janela de configuração do Plasma.                                               |
| B-22 | O diálogo de configuração do plasmoid mostrava apenas a página About.                                                                          | ⚠️ **Corrigido no código** — `contents/config/config.qml` declara a categoria General e carrega `configGeneral.qml`; falta validar após atualizar/recarregar o widget. |

---

## 5. Restrições

- **Plataforma:** Linux com KDE Plasma 6.
- **Tipos de item:** ficheiros locais de qualquer tipo; pastas e URLs remotos não são aceites na lista Pinned.
- **Arrasto de pastas:** pastas recentes podem ser exportadas como ZIP temporário; conteúdo oculto, diretórios comuns gerados/dependências e ligações simbólicas ficam excluídos.
- **Persistência:** guardar caminhos e ordem dos itens, não o conteúdo dos ficheiros.
- **Operações externas:** arrastar um item não deve, por si só, copiar, mover, apagar ou editar o ficheiro.
- **Compatibilidade de destino:** aplicações externas só recebem o item se suportarem o formato de URL local disponibilizado pelo plasmoid.

## 6. Critérios De Aceitação

1. A aba Pinned aparece como quinto separador e pode ser ocultada nas definições.
2. O botão **Add** permite escolher ficheiros de tipos diferentes e estes continuam listados após reiniciar o Plasma.
3. Arrastar um ou vários ficheiros locais para a aba adiciona-os sem criar duplicados; pastas e URLs não locais não são adicionadas.
4. Marcar ou desmarcar favoritos nos separadores atuais não altera os itens da lista Pinned.
5. Um ficheiro removido do disco continua identificado na lista e pode ser desafixado sem alterar outros ficheiros.
6. Reordenar os itens por arrastar mantém a ordem escolhida após reiniciar o widget.
7. Arrastar um ficheiro Pinned para uma aplicação compatível ou para o gestor de ficheiros disponibiliza o ficheiro e não o move nem o copia automaticamente.
8. A pesquisa, a paginação, o estado vazio e as mensagens de erro funcionam na nova aba.
9. Caminhos com espaços, acentos e caracteres especiais funcionam no seletor, na persistência e em ambos os sentidos do arrastar e largar.
10. Arrastar uma pasta recente disponibiliza um ZIP com a pasta de topo, sem conteúdo oculto, diretórios gerados/dependências ou ligações simbólicas; após uma entrega aceite, o ZIP continua disponível para abrir, extrair ou criar uma ligação durante 24 horas.
