# Security policy

## Reporting a vulnerability

Please **don't open a public issue** for security problems. Use GitHub's private reporting instead:
**Security › Report a vulnerability** on this repository. Describe the problem, how to reproduce it and the impact.
You should get a reply within a few days.

## What the program does with elevated rights

Device Hub runs as a normal user. Administrator rights are only used when you explicitly ask, always with the Windows confirmation (UAC):

- **Reopen as administrator** (Controllers page): needed to change the controller order or disable a device (`pnputil`).
- **Keep this Player 1 when Windows starts**: creates the scheduled task `CentralDeDispositivos-Controles`, which runs at sign-in as administrator. To prevent a normal process from changing what runs elevated, the task:
  - runs a copy of the program in `%ProgramFiles%\CentralDeDispositivos` (only administrators can change it);
  - starts Python in isolated mode (`-I`: no user site-packages, no environment variables, no current folder);
  - is only created if the Python folder itself can't be changed by normal users (Python installed for all users).

Turning the option off deletes the task and the copy.

## Other measures

- Windows tools (`pnputil`, `schtasks`, `powershell`) are called by full path, never through `PATH`.
- Commands are passed as argument lists (no shell); values for PowerShell go through environment variables, never pasted into the script.
- Updates only happen when you click: `git pull --ff-only` from this repository, never overwriting local changes.
