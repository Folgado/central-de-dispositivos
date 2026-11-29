# 🎛 Device Hub

**Controllers, sound and monitors for Windows — in one simple place.**

*[Leia em português](README.pt-BR.md)*

- 🎮 **Controllers** — see which gamepad is Player 1–4 (press a button and its slot lights up), choose your main controller and disable whatever gets in the way (e.g. a keyboard in "controller mode"). It can re-apply your choice at every sign-in.
- 🔊 **Sound** — pick the default and the calls device (output and microphone) in one click, see each device's level, and send specific apps to different devices (e.g. Discord on the headset, a game on the speakers).
- 🖥 **Monitors** — turn the screens off without turning the PC off: downloads, music and servers keep running.
- ⏰ **Routines** — at set times, mute/lower the sound and/or turn the monitors off; at the end, everything goes back to how it was. A warning shows up first with a countdown (it closes by itself), plus postpone and skip-today buttons.
- Lives in the tray (near the clock) with quick actions, can start with Windows and updates itself from GitHub.
- English and Portuguese (Brazil) built in — switch in ⚙ Settings.

> Windows 10/11 · Python 3.10+ (standard library only) · MIT license

## Install

**Easy way:** download [`Instalar-Central-de-Dispositivos.cmd`](Instalar-Central-de-Dispositivos.cmd) and double-click it. It:

1. checks for Python and Git (and offers to install them with `winget` if missing);
2. downloads the program to `%LOCALAPPDATA%\Programs\CentralDeDispositivos`;
3. creates the shortcuts (desktop + start with Windows) and opens the program.

**Manual:**

```powershell
git clone https://github.com/Folgado/central-de-dispositivos.git
cd central-de-dispositivos
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Or just run it, without shortcuts: `pythonw central_de_dispositivos.pyw`.

### Update

Click **⟳ Update program** (bottom left). It runs `git pull` and restarts. A yellow bar shows up when there is a new version.

## Use

| Page | What you can do |
|---|---|
| 🏠 Home | Summary: current sound output and microphone, Player 1, monitors and the next routine. Quick actions: silence everything / turn the monitors off for a while. |
| 🎮 Controllers | Gaming devices with friendly names. **★ Make Player 1**, **Disable**, **Re-enable**, **Undo everything**. Changing the order needs administrator rights ("Reopen as administrator" button). |
| 🔊 Sound | **Output**, **Input** and **Apps** tabs. Per-app choices are saved and re-applied when the app opens. |
| 🖥 Monitors | Turn off now (back when someone moves) or for a while (turns off again if someone moves and stops). |
| ⏰ Routines | Several routines, each with times, weekdays or a single date, a sound effect (mute or X% volume) and/or a monitors effect (force, or respect whoever is using the PC), and a warning N minutes before. |
| ⚙ Settings | Language, start with Windows, close to the tray, update checks, data folder. |

Command-line options: `--minimizado` (starts in the tray), `--aplicar-controles` (no window: re-applies the saved Player 1; used by the sign-in task).

## Privacy

- Nothing is sent to the internet. The only connection is a `git fetch` of this repository to check for new versions (can be turned off).
- Data stays in `%LOCALAPPDATA%\CentralDeDispositivos` (routines, per-app sound choices, favorite controller). No passwords, accounts or personal data are stored. See [PRIVACY.md](PRIVACY.md).

## Security

- The program never elevates by itself. Only "Reopen as administrator" (Controllers page) and "Keep this Player 1 when Windows starts" ask Windows for administrator rights, and both show the Windows confirmation.
- The sign-in task runs as administrator, so it runs a copy of the program in `Program Files` (only administrators can change it) with Python in isolated mode. It requires Python installed for all users.
- Found a vulnerability? See [SECURITY.md](SECURITY.md).

## How it works (for contributors)

```
central_de_dispositivos.pyw   entry point (no console)
central/
  app.py          window, navigation, tray, loops, routine effects
  rotinas.py      decides when to activate/warn/end (no UI; testable)
  idioma.py       languages (English default, Portuguese built in, others via JSON)
  tema.py         colors and shared visual components
  dados.py        config.json and import from the author's older tools
  sistema.py      single instance, shortcuts, DPI
  bandeja.py      tray icon (Shell_NotifyIcon via ctypes)
  atualizador.py  git fetch/pull
  controles/      detection (PowerShell + XInput) and actions (pnputil, schtasks)
  som/            Core Audio via COM/ctypes (default device, volume, meters, per app)
  monitores/      turn the screen off/on and track its state
  paginas/        one page per menu item
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Support

Device Hub is free. If it makes your day easier, see the **💜 Support the project** page inside the program — and a ⭐ on the repository already helps a lot.
