# AGENTS.md

## Projeto
**Plasma Recents** (`Pereira.RecentsTracker`) é um plasmoide para KDE Plasma 6 (QML + backend Python 3 apenas com biblioteca padrão) que agrega ficheiros, pastas e projetos recentes (VS Code/variantes, KDE XBEL, `kactivitymanagerd`), *Most Used* por frecency e uma lista *Pinned* independente, com apontamentos/prazos universais e pré-visualização rápida.

## Versionamento de contexto
Versionado no Git (`AGENTS.md`, `docs/COMMANDS.md`, `docs/STATUS.md`, `docs/ARCHITECTURE.md`). Histórico: não versionado (listado em `.git/info/exclude`: `docs/HISTORY.md` e `docs/history/`). A pasta `notes/` contém apontamentos locais de trabalho e permanece ignorada em `.gitignore`.

## Antes de qualquer tarefa
1. Ler `docs/STATUS.md` para o estado atual e próximos passos.
2. Ler `docs/COMMANDS.md` antes de executar testes, linters, instalação local ou releases.
3. Ler `docs/ARCHITECTURE.md` antes de alterar módulos, persistência XDG ou o contrato CLI JSON entre QML e Python.
4. Consultar `pyproject.toml` e `CONTRIBUTING.md` para regras de lint/estilo, testes e convenções de commits.
5. Ler `docs/HISTORY.md` só se a tarefa pedir contexto histórico; nunca ler `docs/history/` por omissão.

## Regras não negociáveis
- **Python 3 stdlib-only** em `src/contents/scripts/`: nunca adicionar dependências Python externas ao backend.
- **PEP 8 ≤ 79 caracteres** em todo o código Python (`src/contents/scripts/` e `tests/`); validado em `.githooks/pre-push` e CI (`ruff`).
- **Segurança de processos e caminhos**: nunca usar `shell=True`; argumentos sempre em lista (`subprocess.Popen`/`run`); no QML, escapar sempre argumentos com `BackendClient.shQuote()`; nunca incluir caminhos pessoais (ex.: `/home/<user>/`) em `src/` ou `docs/` (verificado por `tests/test_security.py`).
- **Fontes externas só-leitura**: nunca modificar `state.vscdb`, `recently-used.xbel` nem `kactivitymanagerd/resources/database`; ler bases SQLite sempre via `utils/storage.py:safe_sqlite_copy()` (incluindo `-wal`/`-shm`).
- **Persistência atómica**: gravar todos os JSON do widget (`config.json`, `apps.json`, `history.json`, `pinned.json`) via `utils/storage.py:write_json_atomic()`; nunca apagar ficheiros JSON inválidos.
- **UI responsiva (RNF-43)**: ações locais sobre itens (favoritos, pinned, alias, notas/prazos, reordenação) devem atualizar o estado em memória no QML de forma otimista com rollback em erro, sem disparar `refresh(false)` completo.
- **Logging limitado**: manter `RotatingFileHandler` com `backupCount > 0` em `logger.py` e registar eventos repetitivos por refresh em nível `DEBUG` com formatação lazy (`%s`).
- **Conventional Commits**: mensagens em inglês no formato `<type>(<scope>): <summary>` em commits pequenos e focados.
- **Idioma da UI**: interface do widget em inglês consistente (`RNF-24`).
- **Histórico append-only**: `docs/HISTORY.md` é *append-only* e `docs/history/` é imutável (exceto gralhas sem alteração de significado; remoção de dados sensíveis exige autorização explícita).

## Ações que exigem autorização explícita
- Fazer `git commit`, `git push`, criar tags/merges ou publicar releases no GitHub (`gh release`).
- Executar `./installer.sh` ou reiniciar `plasmashell` / instalar pacotes no sistema do utilizador.
- Apagar ficheiros no repositório ou alterar definições de segurança em `pyproject.toml` / `.github/workflows/ci.yml`.
- Remover informação sensível do histórico (`docs/HISTORY.md` ou `docs/history/`).

## Ações pré-autorizadas (reportar na resposta final)
- Rodar `docs/HISTORY.md` acima de 2 000 palavras: copiar entradas antigas para `docs/history/NNNN_AAAA-MM-DD_AAAA-MM-DD.md`, validar o corpo com `diff`/`cmp` antes de remover de `docs/HISTORY.md`, atualizar a tabela de índice e reportar o arquivo criado sem `git add` automático.

## Forma de trabalhar
- Antes de implementar um novo requisito, avaliar explicitamente se pertence a um módulo/componente existente ou se deve ser isolado num ficheiro próprio (evitando inflar `main.qml`, `open_with_app.py` ou bibliotecas JS).
- Resumir as alterações feitas e indicar os ficheiros tocados com ligações clicáveis; mostrar diffs completos apenas se pedido.
- Perguntar quando houver conflito entre documentação e código ou decisões de design em aberto.
- Nunca inventar versões, comandos ou resultados de testes: confirmar sempre no código ou na execução real.

## No fim de cada tarefa
- Executar e reportar o resultado de `.githooks/pre-push` (`pytest`, PEP 8 ≤ 79 chars, `qmllint`) e `/usr/lib/qt6/bin/qmllint` nos ficheiros QML alterados.
- **Se** a tarefa criou/removeu módulos ou alterou o contrato CLI/persistência: propor explicitamente a atualização de `docs/ARCHITECTURE.md`.
- **Se** a tarefa concluiu uma funcionalidade, correção relevante ou release: incluir na resposta final a atualização proposta para `docs/STATUS.md` e perguntar se pode gravar; no mesmo gatilho, acrescentar entrada curta em `docs/HISTORY.md` (via *append*, ligando a `docs/adr/` ou `docs/KNOWN_ISSUES.md` apenas se existirem) e rodar se ultrapassar 2 000 palavras.
