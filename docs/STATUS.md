# Estado do projeto — Plasma Recents

Última atualização: 2026-12-30

## Concluído
- **Endurecimento de segurança (2026-12-30)**:
  - Sanitização em memória de imagens remotas no preview Markdown (`utils/preview.py`), restrição do fallback livre em `--app` (`open_with_app.py`), permissões `0700`/`0600` em `utils/storage.py`, leitura limitada + timeout em `utils/copy_path.py`, teto de 20 MB no XBEL, limites superiores em `config_loader.py` e atualização de `SECURITY.md`.
- **Refatoração arquitetural pré-v1.7.0 (2026-12-30)**:
  - Extraído `recents_service.py` de `main.py` (agregação de payload, cache de snapshot com fingerprint diferido em `force_refresh`, sincronização de notas com registo de erros) e adicionados 7 testes unitários em `tests/test_recents_service.py`.
  - Extraído `ItemActionsController.qml` de `main.qml` (ações de backend e rollback otimista) e atualizado `docs/ARCHITECTURE.md`.
- **v1.6.0 (2026-12-26)** — desempenho, fiabilidade e pesquisa cross-tab:
  - **RF-69 / RNF-06**: arquivamento automático de JSON corrompido (`*.corrupt.<YYYYMMDD-HHMMSS>.json`) antes de sobrescrever em `utils/storage.py` + avisos no `alertBanner`.
  - **RNF-44 + RNF-45**: cache de snapshot em disco indexado por `mtime`/tamanho/inode (`utils/snapshot_cache.py`, TTL 5 min) e debounce de 5 s ao reabrir o popup em `main.qml`.
  - **RF-118**: pesquisa cross-tab (*"Found in other tabs"*) com `findMatchesInOtherTabs()` em `searchUtils.js` e `CrossTabMatchesBar.qml`.
  - **Tooltips com atalhos** nos botões de ação de `RecentItemDelegate.qml` (`RF-73` hover-only descartado por preferência de UX).
- **Refatoração arquitetural pós-v1.5.0 (2026-12-26)**:
  - **Backend**: extraído `app_catalog.py` (catálogo unificado de apps/MIMEs), introduzido `BlacklistFilter` com cache LRU, unificado `validate_due_date()` em `utils/storage.py`, eliminada dupla leitura de `apps.json` em `open_path()`, cache em `get_vscode_commands()` e `git_cache` partilhado nas 4 listas de `_collect_recent_payload()`.
  - **Frontend QML/JS**: dividido `itemUtils.js` (878 L) em 4 bibliotecas (`itemUtils.js`, `dateUtils.js`, `searchUtils.js`, `itemStateUtils.js`); extraídos `ItemDragHandle.qml`, `ItemDialogs.qml`, `SearchFilterBar.qml` e `ShortcutController.qml`; removida duplicação `Keys.onPressed`/`Shortcut` em `main.qml` e renomeado `updatePinnedMeta*` → `updateItemNote*`.
  - **Documentação**: criados `AGENTS.md`, `docs/COMMANDS.md` e `docs/STATUS.md`; atualizados `README.md`, `docs/ARCHITECTURE.md`, `docs/payload_example.json` e `CONTRIBUTING.md` para a `v1.5.0`.
- **v1.5.0 (2026-12-23)**: Apontamentos e prazos universais em todas as abas (`history.json`, `--set-note`), faixa clicável com 2 linhas e progressão automática de cores, diálogo com data flexível e botões rápidos, `Ctrl+E`, `has:note`/`has:due` e atualização otimista nas 5 abas.
- **v1.4.1 (2026-12-22)**: Rotação real de logs (`2 MB × 4`), remoção de spam por refresh, atualização otimista em memória (`RNF-43`) e badges neutros por defeito (`RF-115`).
- **Qualidade**: 116 testes `pytest` a passar, CI em `.github/workflows/ci.yml` e `.githooks/pre-push` ativo.

## Em curso
- Nenhuma tarefa em aberto; `main` limpa e sincronizada na `v1.6.0`. Histórico local (`docs/HISTORY.md` / `docs/history/`) configurado fora do Git em `.git/info/exclude`.

## Por começar
- **RF-114**: Dividir as definições do Plasma em separadores dedicados (**General**, **Exclusions**, **Shortcuts**).
- **RF-113 / RF-64**: Atalhos de teclado personalizáveis com deteção de conflitos, reset para defaults e `Delete` em Pinned.
- **RF-116 / RF-119**: Expandir deteção de projetos e abertura pelo IDE de origem para **Antigravity IDE**, **Cursor** e **Windsurf** (Tier 1 `state.vscdb`), e futuramente **Zed** / **JetBrains** (Tier 2).
- **RF-62**: Ocultar itens individuais das listas de recentes com restauro na página **Exclusions**.
- **RF-61 / RF-63**: Seleção múltipla com ações em lote e **Export ZIP…** permanente.
- **UX planeado**: Undo temporário (`RF-121`) e limpeza em lote de itens `NOT FOUND` (`RF-122`).

## Bloqueios e problemas conhecidos
- Nenhum bloqueio ativo.

## Próximos passos
1. Implementar **RF-114** (configurações modulares: General, Exclusions, Shortcuts) e **RF-113 / RF-64** (atalhos personalizáveis + `Delete` em Pinned).
2. Implementar **RF-62** (ocultar itens individuais geridos na nova aba Exclusions).
3. Implementar **RF-116 + RF-119** (suporte a Antigravity IDE, Cursor e Windsurf com identificação e abertura no IDE de origem).
