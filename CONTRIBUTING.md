# Como contribuir

Obrigado por querer ajudar! Toda contribuição é bem-vinda: correção de bug, suporte a aparelhos novos, tradução, texto mais claro.

## Regras da casa

1. **Só biblioteca padrão do Python** (tkinter, ctypes, json…). Nada de `pip install` — o programa precisa rodar em qualquer PC com Python.
2. **Genérico**: nenhum nome de aparelho, caminho ou conta fixo no código. Detecte em tempo de execução.
3. **Privacidade**: nada de telemetria nem envio de dados. Tudo que for salvo vai para `%LOCALAPPDATA%\CentralDeDispositivos` e não pode conter dados pessoais.
4. **Sempre reversível**: tudo que o programa muda no Windows precisa ter como voltar (ex.: rotinas devolvem o volume original; "Desfazer tudo" nos controles).
5. **Fácil de usar**: textos curtos, em português simples, dizendo o que vai acontecer. Ações que mexem em dispositivos pedem confirmação.

## Rodando para desenvolver

```powershell
git clone https://github.com/Folgado/central-de-dispositivos.git
cd central-de-dispositivos
python central_de_dispositivos.pyw --ignorar-instancia
```

Dica: para testar sem mexer nas suas rotinas de verdade, use uma pasta de dados separada:

```powershell
$env:LOCALAPPDATA = "$env:TEMP\cd-teste"; python central_de_dispositivos.pyw --ignorar-instancia
```

A lógica das rotinas (`central/rotinas.py`) não tem interface e pode ser testada passando datas fixas para `Rotinas.passo(agora)`.

## Estilo

- Nomes em português, como no resto do código.
- Componentes visuais em `central/tema.py` (cores em `COR`, `cartao`, `Destaque`, `JanelaAviso`…). Reaproveite em vez de criar estilos novos.
- Uma página por arquivo em `central/paginas/`, recebendo `(pai, app)`. Métodos opcionais: `ao_mostrar()`, `atualizar_estado()`, `a_cada_segundo()`.

## Enviando

1. Abra uma *issue* descrevendo o problema ou a ideia (diga o seu Windows e o aparelho, se for o caso).
2. Faça um *fork*, crie um branch e mande o *pull request* com uma descrição do que mudou e como testou.

## Forks e apoio

Os canais da página 💜 Apoiar vêm de `apoio.json`. Se você distribuir um fork, troque pelos seus links (ou deixe as `url` vazias).
