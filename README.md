# Radar RNF

**Detector de requisitos não funcionais implícitos em histórias de usuário, com IA e validação humana.**

Trabalho Prático Integrador — Fundamentos de Engenharia de Software (PUC Minas, 2026/2)
Autora: Beatriz Azevedo dos Santos

---

## O que a ferramenta faz

Histórias de usuário costumam descrever *o que* o sistema faz, mas esquecem *quão bem* ele precisa fazer: segurança de dados, tempo de resposta, acessibilidade, disponibilidade... Esses **requisitos não funcionais (RNF) implícitos** só aparecem tarde, na homologação ou em produção, quando corrigir custa caro.

O Radar RNF recebe um backlog (arquivo CSV) e, para cada história:

1. **Linter (sem IA):** verifica o formato *Como / quero / para*, termos vagos ("rápido", "fácil", "seguro"), histórias compostas, falta de critérios de aceitação e pistas de RNF por palavra-chave. Dá uma nota de 0 a 100.
2. **IA (Gemini):** recebe a história + os achados do linter e propõe RNF implícitos, cada um classificado numa característica da **ISO/IEC 25010**, com **critério mensurável** e **cenário de teste em Gherkin** (Dado/Quando/Então).
3. **Guarda-corpos:** o código confere a resposta da IA: descarta características inexistentes e marca alertas quando a evidência citada não está na história, o critério não tem número ou o cenário está incompleto.
4. **Relatório + validação humana:** gera métricas do backlog, uma matriz de cobertura (história × característica de qualidade) e uma planilha onde uma pessoa aceita, ajusta ou rejeita cada sugestão. O script `avaliar.py` mede a taxa de aproveitamento das sugestões da IA.

## Estrutura

| Arquivo | O que faz |
|---|---|
| `radar.py` | Programa principal |
| `avaliar.py` | Mede a validação humana |
| `radar_rnf/qualidade.py` | Características da ISO/IEC 25010 + palavras-pista |
| `radar_rnf/linter.py` | Verificações sem IA |
| `radar_rnf/ia.py` | Prompt, chamada ao Gemini e guarda-corpos |
| `radar_rnf/relatorio.py` | Métricas, matriz e arquivos de saída |
| `exemplos/backlog_clinica.csv` | Backlog de exemplo (clínica-escola) |
| `tests/test_radar.py` | Testes automatizados (pytest) |
| `demo_colab.ipynb` | Demonstração pronta para o Google Colab |

## Como verificar o funcionamento

### Opção 1 — Google Colab (mais fácil, nada para instalar)

Abra https://colab.research.google.com/github/biaazs/radar-rnf/blob/main/demo_colab.ipynb e rode as células de cima para baixo.

### Opção 2 — No computador

Requer Python 3.10 ou mais novo. No terminal, dentro da pasta do projeto:

    pip install -r requirements.txt
    python -m pytest -v
    python radar.py exemplos/backlog_clinica.csv --sem-ia

O segundo comando roda os testes. O terceiro roda só o linter e não precisa de chave.

Para rodar com IA, crie uma chave gratuita em https://aistudio.google.com/apikey e depois:

    export GEMINI_API_KEY="sua-chave"
    python radar.py exemplos/backlog_clinica.csv

No Windows (PowerShell), troque a primeira linha por: `$env:GEMINI_API_KEY="sua-chave"`

Os resultados ficam na pasta `saida/`:

- `relatorio.md` — relatório completo
- `sugestoes_para_revisao.csv` — preencha a coluna `decisao` com aceito / ajustado / rejeitado
- `resultado.json` — dados brutos

Depois da revisão, rode: `python avaliar.py saida/sugestoes_para_revisao.csv`

### Usar com outro backlog

Crie um CSV separado por `;` com as colunas `id;historia;criterios` e rode:

    python radar.py meu_backlog.csv --contexto "Descrição curta do sistema"

O modelo de IA pode ser trocado com a variável `RADAR_MODELO` (padrão: `gemini-flash-latest`; se o nome não existir, a ferramenta escolhe outro modelo *flash* disponível).

## Implementado × planejado

| Recurso | Situação |
|---|---|
| Linter, IA, guarda-corpos, relatório, matriz, planilha de revisão, `avaliar.py`, testes | **Implementado** |
| Interface web, integração com Jira/Trello, aprender com as decisões humanas anteriores | Planejado (não implementado) |

## Limitações

A IA pode sugerir RNF irrelevantes, números de critério sem base real ou deixar de ver requisitos importantes. Por isso **nenhuma sugestão é aceita automaticamente**: os números propostos são pontos de partida para conversar com o cliente, não metas definitivas.
