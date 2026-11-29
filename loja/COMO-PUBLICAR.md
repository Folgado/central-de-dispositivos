# Publicar na Microsoft Store

A versão da Store é o mesmo programa, empacotado como `.exe` + MSIX. O código continua livre no GitHub; na Store a pessoa paga pela instalação com um clique e pelas atualizações automáticas.

## 1. Conta (uma vez)

1. Entre em <https://partner.microsoft.com/dashboard> com uma conta Microsoft e cadastre-se como desenvolvedor **pessoa física** (confira a taxa na hora; para pessoa física o cadastro tem sido gratuito).
2. Em **Configurações da conta › Perfil de pagamento e fiscal**, preencha a conta para receber e os dados fiscais (obrigatório para app pago).

## 2. Reservar o nome e pegar a identidade

1. **Aplicativos e jogos › Novo produto › Aplicativo MSIX ou PWA** → reserve "Central de Dispositivos" (ou outro nome livre).
2. Em **Gerenciamento do produto › Identidade do produto**, copie para `loja/identidade.json`:
   - `Package/Identity/Name` → `Name`
   - `Package/Identity/Publisher` → `Publisher` (começa com `CN=`)
   - `Package/Properties/PublisherDisplayName` → `PublisherDisplayName`

## 3. Gerar o pacote

```powershell
python -m pip install pyinstaller      # uma vez
python loja\gerar.py
```

Sai `dist\CentralDeDispositivos.msix`. Não precisa assinar: a Store assina o pacote.
A cada versão nova, aumente `VERSAO` em `central/__init__.py` (a Store recusa número repetido).

## 4. Enviar

Em **Envios › Iniciar envio**:

| Seção | O que colocar |
|---|---|
| Preço e disponibilidade | Preço (ex.: o menor valor da tabela); opcional: avaliação gratuita de 7 dias |
| Propriedades | Categoria **Utilitários e ferramentas**; política de privacidade: link para `PRIVACIDADE.md` no GitHub (o repositório precisa estar público) |
| Classificação etária | Questionário: sem conteúdo sensível, sem compras dentro do app, sem troca de dados |
| Pacotes | Envie o `.msix` |
| Listagem (pt-BR) | Descrição, recursos e **capturas de tela** (pelo menos 1; tire das páginas Início, Som e Rotinas) |
| Opções de envio › Notas para a certificação | Explique as capacidades restritas (abaixo) |

### Capacidades restritas (a Microsoft pergunta o porquê)

- **runFullTrust**: aplicativo de desktop (Python/tkinter) que usa APIs de áudio, energia da tela e dispositivos do Windows.
- **allowElevation**: só quando a pessoa clica em "Reabrir como administrador" na página Controles, para trocar o Jogador 1 ou desabilitar um dispositivo (pnputil). Nada é elevado sem a pessoa pedir.

A certificação costuma levar de alguns dias a uma semana.

## Diferenças da versão da Store

- Atualiza pela Store (o botão "Atualizar programa" some).
- "Iniciar com o Windows" fica em Configurações do Windows › Aplicativos › Inicialização; ao iniciar logo após o logon, o app abre na bandeja.
- Os dados ficam em `%LOCALAPPDATA%\Packages\<pacote>\LocalCache\Local\CentralDeDispositivos` (o Windows redireciona); "Abrir a pasta de dados" abre o lugar certo.
