# Commands — Plasma Recents

## Pré-requisitos
- Linux com KDE Plasma 6 (`kpackagetool6`, `plasmoidviewer`)
- Python 3.12+ (testado em 3.12, 3.13 e 3.14; backend usa apenas biblioteca padrão)
- Clipboard: `wl-copy` (Wayland) ou `xclip` (X11)
- Opcional: `pdftoppm` (`poppler`) para pré-visualização da 1.ª página de PDFs
- Ferramentas de dev/CI: `pytest`, `qmllint` (Qt 6 em `/usr/lib/qt6/bin/qmllint`), `ruff`, `mypy`, `bandit`

---

## Comandos seguros (leitura, testes e lint)

### Quality gate completo (mesmo que corre no `pre-push`)
```bash
bash .githooks/pre-push
```

### Testes unitários e de segurança
```bash
pytest -v
pytest -v --cov=src/contents/scripts --cov-report=term-missing
```

### Lint QML (Qt 6)
```bash
/usr/lib/qt6/bin/qmllint \
  src/contents/ui/main.qml \
  src/contents/ui/configGeneral.qml \
  src/contents/ui/components/*.qml \
  src/contents/config/config.qml
```

### Análise estática Python (conforme `pyproject.toml` e CI)
```bash
ruff check src/contents/scripts tests
mypy src/contents/scripts
bandit -c pyproject.toml -r src/contents/scripts
```

### Depuração da CLI do backend
```bash
python3 src/contents/scripts/main.py
python3 src/contents/scripts/main.py --list-dbs --inspect-dbs
RECENTS_TRACKER_LOG_LEVEL=DEBUG python3 src/contents/scripts/main.py
```

### Pré-visualizar o widget sem instalar globalmente
```bash
plasmoidviewer --applet Pereira.RecentsTracker
```

---

## Comandos com efeitos externos (exigem autorização explícita)

### Ativar hook local de `pre-push` (uma vez após clone)
```bash
git config core.hooksPath .githooks
```

### Instalar ou atualizar o plasmoide no Plasma 6
```bash
./installer.sh
```

### Fluxo de release (após atualizar `src/metadata.json` e `CHANGELOG.md`)
```bash
git tag -a vX.Y.Z -m "Release vX.Y.Z"
git push origin main vX.Y.Z
gh release create vX.Y.Z --title vX.Y.Z --notes-file <ficheiro_notas.md>
```
