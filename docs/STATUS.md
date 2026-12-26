# Estado do projeto — Plasma Recents

Última atualização: 2026-12-26

## Concluído
- **v1.5.0 (2026-12-23)**: Apontamentos e prazos universais em todas as abas (`history.json`, `--set-note`, retrocompatível com `pinned.json`), faixa clicável no cartão com 2 linhas e progressão automática de cores (`>3d` neutro → `≤3d / Today` âmbar → `Overdue` vermelho), diálogo com data flexível (`20`, `20/12`, `YYYY-MM-DD`) e botões rápidos, atalho `Ctrl+E`, filtros `has:note`/`has:due` e atualização otimista nas 5 abas.
- **v1.4.1 (2026-12-22)**: Rotação real de logs (`2 MB × 4`, ~8 MB teto) + `RECENTS_TRACKER_LOG_LEVEL` e remoção de spam por refresh para `DEBUG`; atualização otimista em memória (`RNF-43`); badges neutros por defeito com opção `colored_badges` (`RF-115`).
- **v1.1.0 – v1.4.0 (2026-12-20)**: `kactivitymanagerd`, deduplicação de symlinks, MIME defaults no *Open With*, `excluded_extensions`, deteção de branch Git sem executar `git`, *Edit in Terminal*, pesquisa estruturada + filtros inline, aliases locais e *Quick Preview* (`Space`).
- **Qualidade**: 98 testes `pytest` a passar, CI em `.github/workflows/ci.yml` (`ruff`, `mypy`, `bandit`, `gitleaks`, Qt 6 `qmllint`, `pytest --cov`) e `.githooks/pre-push` ativo.

## Em curso
- Estruturação dos ficheiros de contexto do repositório (`AGENTS.md`, `docs/COMMANDS.md`, `docs/STATUS.md`, atualização de `docs/ARCHITECTURE.md`).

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
1. Rever e commitar a estrutura de contexto (`AGENTS.md`, `docs/COMMANDS.md`, `docs/STATUS.md`, `docs/ARCHITECTURE.md`).
2. Implementar **RF-114** (configurações modulares: General, Exclusions, Shortcuts) e **RF-113** (atalhos personalizáveis + `Delete` em Pinned).
3. Implementar **RF-116 + RF-119** (suporte a Antigravity IDE, Cursor e Windsurf com abertura no IDE de origem).
4. Implementar **RF-62** (ocultar itens individuais geridos na nova aba Exclusions).
