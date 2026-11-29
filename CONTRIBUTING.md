# Contributing

Thanks for wanting to help! Every contribution is welcome: bug fixes, support for new devices, translations, clearer texts.

## House rules

1. **Python standard library only** (tkinter, ctypes, json…). No `pip install` — the program must run on any PC with Python.
2. **Generic**: no device names, paths or accounts hard-coded. Detect at runtime.
3. **Privacy**: no telemetry and no data leaving the PC. Anything saved goes to `%LOCALAPPDATA%\CentralDeDispositivos` and must not contain personal data.
4. **Always reversible**: anything the program changes in Windows must be undoable (e.g. routines restore the original volume; "Undo everything" for controllers).
5. **Easy to use**: short, plain texts saying what will happen. Actions that change devices ask for confirmation.
6. **Security**: never run commands through the shell, never build commands from strings, call Windows tools by full path, and never elevate without a Windows confirmation.

## Texts and translations

Every user-facing text goes through `t()` from `central/idioma.py`, with English first and Portuguese second:

```python
t("Routine “{name}” saved.", "Rotina “{name}” salva.", name=r["nome"])
```

To add a language, create `central/idiomas/<code>.json` with `"_name"` (shown in Settings) and one entry per English text:

```json
{"_name": "Español", "Home": "Inicio", "Routine “{name}” saved.": "Rutina “{name}” guardada."}
```

Missing entries fall back to English.

## Running for development

```powershell
git clone https://github.com/Folgado/central-de-dispositivos.git
cd central-de-dispositivos
python central_de_dispositivos.pyw --ignorar-instancia
```

Tip: to test without touching your real routines, use a separate data folder:

```powershell
$env:LOCALAPPDATA = "$env:TEMP\dh-test"; python central_de_dispositivos.pyw --ignorar-instancia
```

The routine logic (`central/rotinas.py`) has no UI and can be tested by passing fixed dates to `Rotinas.passo(agora)`.

## Style

- Identifiers are in Portuguese, like the rest of the code (e.g. `rotina` = routine, `som` = sound, `monitores` = monitors, `controles` = controllers).
- Visual components live in `central/tema.py` (colors in `COR`, `cartao`, `Destaque`, `JanelaAviso`…). Reuse them instead of new styles.
- One page per file in `central/paginas/`, receiving `(pai, app)`. Optional methods: `ao_mostrar()`, `atualizar_estado()`, `a_cada_segundo()`.

## Sending

1. Open an *issue* describing the problem or idea (mention your Windows version and the device, if relevant).
2. Fork, create a branch and open a *pull request* describing what changed and how you tested it.
