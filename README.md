# 🎛 Central de Dispositivos

Controles, som e monitores do Windows num lugar só — simples de usar, sem instalar nada além do Python.

- 🎮 **Controles** — veja qual controle é o Jogador 1–4 (aperte um botão e a posição acende), escolha o controle principal e desabilite o que atrapalha (ex.: teclado em "modo controle"). Pode reaplicar sua escolha a cada logon.
- 🔊 **Som** — escolha o aparelho padrão e o de chamadas (saída e microfone) com um clique, veja o nível de cada um e mande aplicativos específicos para aparelhos diferentes (ex.: Discord no headset, jogo nas caixas).
- 🖥 **Monitores** — desligue as telas sem desligar o PC: downloads, músicas e servidores continuam rodando.
- ⏰ **Rotinas** — num horário, silencie/abaixe o som e/ou desligue os monitores; no fim, tudo volta como estava. Aviso antes com contagem regressiva (fecha sozinho), adiar e pular o dia.
- Fica na bandeja (perto do relógio) com atalhos rápidos, inicia com o Windows se você quiser e se atualiza sozinho pelo GitHub.

> Windows 10/11 · Python 3.10+ (só biblioteca padrão) · Licença MIT

## Instalar

**Jeito fácil:** baixe [`Instalar-Central-de-Dispositivos.cmd`](Instalar-Central-de-Dispositivos.cmd) e dê dois cliques. Ele:

1. confere o Python e o Git (e oferece instalar pelo `winget` se faltarem);
2. baixa o programa para `%LOCALAPPDATA%\Programs\CentralDeDispositivos`;
3. cria os atalhos (área de trabalho + iniciar com o Windows) e abre o programa.

**Manual:**

```powershell
git clone https://github.com/Folgado/central-de-dispositivos.git
cd central-de-dispositivos
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Ou só rodar, sem atalhos: `pythonw central_de_dispositivos.pyw`.

### Atualizar

Clique em **⟳ Atualizar programa** (canto inferior esquerdo). Ele faz `git pull` e reinicia. Uma faixa amarela aparece quando há versão nova.

## Usar

| Página | O que dá para fazer |
|---|---|
| 🏠 Início | Resumo: som e microfone atuais, Jogador 1, monitores e próxima rotina. Ações rápidas: silenciar tudo / desligar monitores por um tempo. |
| 🎮 Controles | Lista de dispositivos de jogo com nomes fáceis. **★ Tornar Jogador 1**, **Desabilitar**, **Reabilitar**, **Desfazer tudo**. Mudar a ordem exige administrador (botão "Reabrir como administrador"). |
| 🔊 Som | Abas **Saída**, **Entrada** e **Aplicativos**. Escolhas por aplicativo ficam salvas e são reaplicadas quando o app abre. |
| 🖥 Monitores | Desligar agora (volta ao mexer) ou por um tempo (desliga de novo se alguém mexer e largar). |
| ⏰ Rotinas | Várias rotinas, cada uma com horário, dias da semana ou data única, efeito no som (mudo ou volume X%) e/ou nos monitores (forçar ou respeitar quem está usando), aviso N minutos antes. |
| ⚙ Configurações | Iniciar com o Windows, fechar para a bandeja, procurar atualizações, abrir a pasta de dados. |

Opções de linha de comando: `--minimizado` (abre na bandeja), `--aplicar-controles` (sem janela: reaplica o Jogador 1 salvo; usado pela tarefa de logon).

## Privacidade

- Nada é enviado para a internet. A única conexão é o `git fetch` do próprio repositório, para saber se há versão nova (dá para desligar).
- Os dados ficam em `%LOCALAPPDATA%\CentralDeDispositivos` (rotinas, escolhas de som por aplicativo, controle preferido). Nenhuma senha, conta ou dado pessoal é guardado.
- Se você usava os programas antigos (Prioridade de Controles, Gerenciador de Áudio, Desligar Monitores), as rotinas e escolhas deles são importadas na primeira vez.

## Como funciona (para quem quer contribuir)

```
central_de_dispositivos.pyw   entrada (sem console)
central/
  app.py          janela, navegação, bandeja, laços, efeitos das rotinas
  rotinas.py      decide quando ativar/avisar/encerrar (sem interface; testável)
  tema.py         cores e componentes visuais padronizados
  dados.py        config.json e importação dos programas antigos
  sistema.py      instância única, atalhos, DPI
  bandeja.py      ícone da bandeja (Shell_NotifyIcon via ctypes)
  atualizador.py  git fetch/pull
  controles/      detecção (PowerShell + XInput) e ações (pnputil, schtasks)
  som/            Core Audio via COM/ctypes (padrão, volume, medidores, por app)
  monitores/      desligar/religar a tela e saber o estado dela
  paginas/        uma página por item do menu
apoio.json        canais de apoio mostrados em 💜 Apoiar (troque no seu fork)
```

Veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Apoie

A Central de Dispositivos é gratuita. Se ela facilita o seu dia, veja a página **💜 Apoiar** dentro do programa — e uma ⭐ no repositório já ajuda muito.

---

### English summary

**Device Hub** for Windows: pick which gamepad is Player 1, set default/communication audio devices and per-app audio routing, turn monitors off without sleeping the PC, and schedule routines (mute/lower volume and/or monitors off) with a countdown warning. Pure Python standard library (tkinter + ctypes), no telemetry, data stored locally in `%LOCALAPPDATA%\CentralDeDispositivos`. MIT licensed. The UI is in Brazilian Portuguese; translations are welcome.
