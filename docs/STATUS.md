# Estado do projeto — Plasma Recents

Última atualização: 2026-12-26

## Concluído
- **Refatoração arquitetural pós-v1.5.0 (2026-12-26)**:
  - **Backend**: extraído `app_catalog.py` (catálogo unificado de apps/MIMEs), introduzido `BlacklistFilter` com cache LRU, unificado `validate_due_date()` em `utils/storage.py`, eliminada dupla leitura de `apps.json` em `open_path()`, cache em `get_vscode_commands()` e `git_cache` partilhado nas 4 listas de `_collect_recent_payload()`.
  - **Frontend QML/JS**: dividido `itemUtils.js` (878 L) em 4 bibliotecas (`itemUtils.js`, `dateUtils.js`, `searchUtils.js`, `itemStateUtils.js`); extraídos `ItemDragHandle.qml`, `ItemDialogs.qml`, `SearchFilterBar.qml` e `ShortcutController.qml`; removida duplicação `Keys.onPressed`/`Shortcut` em `main.qml` e renomeado `updatePinnedMeta*` → `updateItemNote*`.
  - **Documentação**: criados `AGENTS.md`, `docs/COMMANDS.md` e `docs/STATUS.md`; atualizados `README.md`, `docs/ARCHITECTURE.md`, `docs/payload_example.json` e `CONTRIBUTING.md` para a `v1.5.0`.
- **v1.5.0 (2026-12-23)**: Apontamentos e prazos universais em todas as abas (`history.json`, `--set-note`), faixa clicável com 2 linhas e progressão automática de cores, diálogo com data flexível e botões rápidos, `Ctrl+E`, `has:note`/`has:due` e atualização otimista nas 5 abas.
- **v1.4.1 (2026-12-22)**: Rotação real de logs (`2 MB × 4`), remoção de spam por refresh, atualização otimista em memória (`RNF-43`) e badges neutros por defeito (`RF-115`).
- **Qualidade**: 101 testes `pytest` a passar, CI em `.github/workflows/ci.yml` e `.githooks/pre-push` ativo.

## Em curso
- Validação final e commit das alterações de contexto e refatoração arquitetural (aguarda autorização do utilizador).

## Por começar
- **RF-114**: Dividir as definições do Plasma em separadores dedicados (**General**, **Exclusions**, **Shortcuts**).
- **RF-113 / RF-64**: Atalhos de teclado personalizáveis com deteção de conflitos, reset para defaults e `Delete` em Pinned.
- **RF-116 / RF-119**: Expandir deteção de projetos e abertura pelo IDE de origem para **Antigravity IDE**, **Cursor** e **Windsurf** (Tier 1 `state.vscdb`), e futuramente **Zed** / **JetBrains** (Tier 2).
- **RF-62**: Ocultar itens individuais das listas de recentes com restauro na página **Exclusions**.
- **RF-61 / RF-63**: Seleção múltipla com ações em lote e **Export ZIP…** permanente.
- **Desempenho e UX planeados**: Cache de snapshot por `mtime` (`RNF-44`), debounce ao reabrir popup (`RNF-45`), pesquisa cross-tab (*Found in other tabs*, `RF-118`) e Undo temporário (`RF-121`).

## Bloqueios e problemas conhecidos
- Nenhum bloqueio ativo.

## Próximos passos
1. Fazer commits separados da estrutura de contexto e das 3 ondas de refatoração arquitetural.
2. Implementar **RF-114** (configurações modulares: General, Exclusions, Shortcuts) e **RF-113** (atalhos personalizáveis + `Delete` em Pinned).
3. Implementar **RF-116 + RF-119** (suporte a Antigravity IDE, Cursor e Windsurf com abertura no IDE de origem).
4. Implementar **RF-62** (ocultar itens individuais geridos na nova aba Exclusions).
