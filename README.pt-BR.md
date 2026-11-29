# 🎛 Central de Dispositivos

**Controles, som e monitores do Windows num lugar só — simples de usar.**

*[Read in English](README.md)*

- 🎮 **Controles** — veja qual controle é o Jogador 1–4 (aperte um botão e a posição acende), escolha o controle principal e desabilite o que atrapalha (ex.: teclado em "modo controle"). Pode reaplicar sua escolha a cada logon.
- 🔊 **Som** — escolha o aparelho padrão e o de chamadas (saída e microfone) com um clique, veja o nível de cada um e mande aplicativos específicos para aparelhos diferentes (ex.: Discord no headset, jogo nas caixas).
- 🖥 **Monitores** — desligue as telas sem desligar o PC: downloads, músicas e servidores continuam rodando.
- ⏰ **Rotinas** — num horário, silencie/abaixe o som e/ou desligue os monitores; no fim, tudo volta como estava. Aviso antes com contagem regressiva (fecha sozinho), adiar e pular o dia.
- Fica na bandeja (perto do relógio) com atalhos rápidos, inicia com o Windows se você quiser e se atualiza sozinho pelo GitHub.
- Inglês e português (Brasil) — troque em ⚙ Configurações › Idioma.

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

Ou só rodar, sem atalhos: `pythonw central_de_dispositivos.pyw`. O programa abre em inglês; para português, vá em ⚙ Settings › Language › Português (Brasil).

### Atualizar

Clique em **⟳ Atualizar programa** (canto inferior esquerdo). Ele faz `git pull` e reinicia. Uma faixa amarela aparece quando há versão nova.

## Usar

| Página | O que dá para fazer |
|---|---|
| 🏠 Início | Resumo: som e microfone atuais, Jogador 1, monitores e próxima rotina. Ações rápidas: silenciar tudo / desligar monitores por um tempo. |
| 🎮 Controles | Dispositivos de jogo com nomes fáceis. **★ Tornar Jogador 1**, **Desabilitar**, **Reabilitar**, **Desfazer tudo**. Mudar a ordem exige administrador (botão "Reabrir como administrador"). |
| 🔊 Som | Abas **Saída**, **Entrada** e **Aplicativos**. Escolhas por aplicativo ficam salvas e são reaplicadas quando o app abre. |
| 🖥 Monitores | Desligar agora (volta ao mexer) ou por um tempo (desliga de novo se alguém mexer e largar). |
| ⏰ Rotinas | Várias rotinas, cada uma com horário, dias da semana ou data única, efeito no som (mudo ou volume X%) e/ou nos monitores (forçar ou respeitar quem está usando), aviso N minutos antes. |
| ⚙ Configurações | Idioma, iniciar com o Windows, fechar para a bandeja, procurar atualizações, pasta de dados. |

## Privacidade

- Nada é enviado para a internet. A única conexão é o `git fetch` deste repositório, para saber se há versão nova (dá para desligar).
- Os dados ficam em `%LOCALAPPDATA%\CentralDeDispositivos`. Nenhuma senha, conta ou dado pessoal é guardado. Veja [PRIVACIDADE.md](PRIVACIDADE.md).

## Segurança

- O programa nunca se eleva sozinho. Só "Reabrir como administrador" (página Controles) e "Manter este Jogador 1 ao iniciar o Windows" pedem permissão de administrador, sempre com a confirmação do Windows.
- A tarefa de logon roda como administrador, então ela usa uma cópia do programa em `Arquivos de Programas` (só administradores alteram) com o Python em modo isolado. Exige o Python instalado para todos os usuários.
- Achou uma vulnerabilidade? Veja [SECURITY.md](SECURITY.md).

## Apoie

A Central de Dispositivos é gratuita. Se ela facilita o seu dia, veja a página **💜 Apoiar o projeto** dentro do programa — e uma ⭐ no repositório já ajuda muito.
