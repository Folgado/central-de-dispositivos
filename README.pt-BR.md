# 🎛 Central de Dispositivos

**Controles, som e monitores do Windows num lugar só — simples de usar.**

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green) ![Grátis](https://img.shields.io/badge/pre%C3%A7o-gr%C3%A1tis-brightgreen)

*[Read in English](README.md)* · **[Instalar](#instalar)** · **[Tutoriais em português](https://pcsemdordecabeca.blogspot.com)** · **[Apoiar com Pix](#apoie)**

### Resolve problemas como

- O controle errado virou o **Jogador 1** (teclado gamer em "modo controle", volante, adaptador...) e o jogo não responde.
- Quer o **Discord no headset e o jogo na caixa de som**, ou o Spotify num aparelho e o resto em outro.
- Precisa **desligar o monitor sem desligar o PC** para deixar downloads, músicas ou servidores rodando à noite.
- Quer que o PC **abaixe o som ou apague as telas sozinho** num horário, e volte tudo como estava depois.

### O que ele faz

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

## Perguntas frequentes

**É grátis mesmo?** Sim. Sem anúncios, sem versão paga e sem coleta de dados. O projeto vive de apoio voluntário (veja abaixo).

**Por que precisa de Python e Git?** O programa é escrito em Python (só a biblioteca padrão) e se atualiza com `git pull`. O instalador confere os dois e, se faltar algum, oferece instalar pelo `winget`, o instalador oficial de programas do Windows.

**O Windows mostrou um aviso ao abrir o instalador. É seguro?** O aviso aparece para arquivos `.cmd` baixados da internet. Todo o código está aberto neste repositório e pode ser lido antes de rodar.

**Funciona com controle de PS4/PS5, Xbox, 8BitDo...?** Ele lista os dispositivos de jogo que o Windows reconhece. Encontrou um aparelho que não aparece direito? Abra uma [issue](../../issues) dizendo o modelo.

**Mais dúvidas e passo a passo:** veja os [tutoriais em português](https://pcsemdordecabeca.blogspot.com).

## Apoie

A Central de Dispositivos é gratuita. Se ela facilita o seu dia, considere apoiar o desenvolvimento:

- 💠 **Pix** (chave aleatória): `8fdf6d27-f792-4caf-8461-f8955889804c` — a mesma chave aparece na página **💜 Apoiar o projeto**, dentro do programa.
- ⭐ Dê uma estrela no repositório: ajuda outras pessoas a encontrarem o programa.
- 📣 Indique para amigos que jogam, fazem live ou deixam o PC ligado à noite.
