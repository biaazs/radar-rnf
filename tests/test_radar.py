"""
Testes automatizados do Radar RNF (rode com:  python -m pytest -v).

Eles testam as partes deterministicas e os guarda-corpos da IA usando uma
resposta FALSA da IA (escrita a mao), para nao depender de internet nem de chave.
"""

from radar_rnf.ia import extrair_json, validar_resposta
from radar_rnf.linter import analisar_historia

# ---------- Linter ----------

def test_historia_bem_escrita_tem_nota_maxima():
    r = analisar_historia(
        "T1",
        "Como paciente, quero cancelar minha consulta, para liberar o horário.",
        "Só até 12 horas antes.",
    )
    assert r.nota == 100
    assert r.papel == "paciente"
    assert r.problemas == []


def test_detecta_termo_vago_e_falta_de_criterios():
    r = analisar_historia("T2", "Como paciente, quero agendar de forma rápida, para ganhar tempo.")
    assert "rapida" in r.termos_vagos
    assert any("critérios de aceitação" in p for p in r.problemas)
    assert r.nota < 100


def test_detecta_historia_fora_do_formato():
    r = analisar_historia("T3", "Quero que o sistema seja seguro.", "x")
    assert any("formato" in p for p in r.problemas)
    assert "seguro" in r.termos_vagos


def test_detecta_historia_composta():
    r = analisar_historia(
        "T4", "Como estagiário, quero acessar o prontuário e registrar a evolução, para acompanhar.", "x"
    )
    assert any("Small" in p for p in r.problemas)


def test_pistas_de_rnf_por_caracteristica():
    r = analisar_historia("T5", "Como estagiário, quero ver o prontuário pelo celular, para atender.", "x")
    assert "Segurança" in r.pistas_rnf
    assert "Portabilidade" in r.pistas_rnf


def test_palavra_inteira_nao_casa_pedaco():
    # 'app' nao deve ser achado dentro de 'apple'
    r = analisar_historia("T6", "Como fã, quero comprar uma apple, para comer.", "x")
    assert "Portabilidade" not in r.pistas_rnf

# ---------- Guarda-corpos da IA ----------

RESPOSTA_FALSA = """```json
{
  "rnfs": [
    {"caracteristica": "Segurança", "subcaracteristica": "Confidencialidade",
     "descricao": "Só estagiários vinculados ao paciente acessam o prontuário.",
     "criterio_mensuravel": "100% dos acessos negados para usuários não vinculados",
     "cenario_gherkin": "Dado um estagiário não vinculado Quando abrir o prontuário Então o acesso é negado",
     "evidencia": "acessar o prontuário", "confianca": "alta"},
    {"caracteristica": "Desempenho Mágico", "descricao": "inventado",
     "criterio_mensuravel": "1", "cenario_gherkin": "Dado Quando Então", "evidencia": "x", "confianca": "alta"},
    {"caracteristica": "usabilidade", "descricao": "Tela clara",
     "criterio_mensuravel": "tela agradável",
     "cenario_gherkin": "Quando abrir a tela",
     "evidencia": "texto que não está na história", "confianca": "talvez"}
  ],
  "ambiguidades": [],
  "historia_reescrita": "Como estagiário, quero acessar o prontuário, para acompanhar o tratamento."
}
````"""


def test_extrai_json_mesmo_com_crases():
    dados = extrair_json(RESPOSTA_FALSA)
    assert len(dados["rnfs"]) == 3


def test_guarda_corpos():
    r = analisar_historia(
        "T7", "Como estagiário, quero acessar o prontuário do paciente, para acompanhar o tratamento.", "x"
    )
    v = validar_resposta(extrair_json(RESPOSTA_FALSA), r)

    # caracteristica inexistente e descartada
    assert len(v["descartados"]) == 1
    # sugestao boa passa sem alertas
    assert v["rnfs"][0]["alertas"] == []
    # 'usabilidade' minusculo e corrigido para o nome oficial
    ruim = v["rnfs"][1]
    assert ruim["caracteristica"] == "Usabilidade"
    textos = " ".join(ruim["alertas"])
    assert "Evidência" in textos          # evidencia inventada
    assert "mensurável" in textos         # criterio sem numero
    assert "Gherkin" in textos            # cenario incompleto
    assert ruim["confianca"] == "baixa"   # confianca invalida rebaixada
````

**Arquivo 10 — nome:** `README.md`

Este é o texto que aparece na página inicial do repositório.

````markdown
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

```
radar.py                  -> programa principal
avaliar.py                -> mede a validação humana
radar_rnf/qualidade.py    -> características da ISO/IEC 25010 + palavras-pista
radar_rnf/linter.py       -> verificações sem IA
radar_rnf/ia.py           -> prompt, chamada ao Gemini e guarda-corpos
radar_rnf/relatorio.py    -> métricas, matriz e arquivos de saída
exemplos/backlog_clinica.csv -> backlog de exemplo (clínica-escola)
tests/test_radar.py       -> testes automatizados (pytest)
demo_colab.ipynb          -> demonstração pronta para o Google Colab
```

## Como verificar o funcionamento

### Opção 1 — Google Colab (mais fácil, nada para instalar)

Abra: `https://colab.research.google.com/github/biaazs/radar-rnf/blob/main/demo_colab.ipynb`
e rode as células de cima para baixo.

### Opção 2 — No computador

Requer Python 3.10 ou mais novo.

```bash
pip install -r requirements.txt
python -m pytest -v                                   # testes
python radar.py exemplos/backlog_clinica.csv --sem-ia # só o linter (não precisa de chave)

# com IA: chave gratuita em https://aistudio.google.com/apikey
export GEMINI_API_KEY="sua-chave"        # no Windows (PowerShell): $env:GEMINI_API_KEY="sua-chave"
python radar.py exemplos/backlog_clinica.csv
```

Os resultados ficam na pasta `saida/`:
- `relatorio.md` — relatório completo
- `sugestoes_para_revisao.csv` — preencha a coluna `decisao` com aceito / ajustado / rejeitado
- `resultado.json` — dados brutos

Depois da revisão: `python avaliar.py saida/sugestoes_para_revisao.csv`

### Usar com outro backlog

Crie um CSV separado por `;` com as colunas `id;historia;criterios` e rode:

```bash
python radar.py meu_backlog.csv --contexto "Descrição curta do sistema"
```

O modelo de IA pode ser trocado com a variável `RADAR_MODELO` (padrão: `gemini-flash-latest`; se o nome não existir, a ferramenta escolhe outro modelo *flash* disponível).

## Implementado × planejado

| Recurso | Situação |
|---|---|
| Linter, IA, guarda-corpos, relatório, matriz, planilha de revisão, `avaliar.py`, testes | **Implementado** |
| Interface web, integração com Jira/Trello, aprender com as decisões humanas anteriores | Planejado (não implementado) |

## Limitações

A IA pode sugerir RNF irrelevantes, números de critério sem base real ou deixar de ver requisitos importantes. Por isso **nenhuma sugestão é aceita automaticamente**: os números propostos são pontos de partida para conversar com o cliente, não metas definitivas.
````

**Arquivo 11 — nome:** `demo_colab.ipynb`

Este é o notebook do Colab. O conteúdo parece estranho, cheio de chaves e aspas, mas é normal. Copie tudo do mesmo jeito.

````json
{
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "# Radar RNF — demonstração\n\nFerramenta que encontra **requisitos não funcionais implícitos** em histórias de usuário, usando regras fixas (linter) + IA (Gemini) + validação humana.\n\nRode as células **de cima para baixo** (botão ▶ de cada célula, ou `Ctrl+Enter`)."
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "## 1. Baixar o código do GitHub\n\nO código vem do repositório github.com/biaazs/radar-rnf."
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "!git clone https://github.com/biaazs/radar-rnf.git\n%cd radar-rnf\n!pip install -q -r requirements.txt"
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "## 2. Rodar os testes automatizados\n\nConferem o linter e os guarda-corpos da IA (sem precisar de internet)."
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "!python -m pytest -v"
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "## 3. Entrada: o backlog de exemplo"
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "import pandas as pd\npd.read_csv('exemplos/backlog_clinica.csv', sep=';').fillna('')"
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "## 4. Rodar só a parte sem IA (linter)"
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "!python radar.py exemplos/backlog_clinica.csv --sem-ia --saida saida_sem_ia"
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "## 5. Rodar com IA\n\nPrecisa de uma chave gratuita do Gemini (https://aistudio.google.com/apikey). Ao rodar a célula, cole a chave na caixinha que aparecer e aperte Enter. A chave **não** fica salva no notebook."
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "import os, getpass\nos.environ['GEMINI_API_KEY'] = getpass.getpass('Cole sua chave do Gemini: ')"
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "!python radar.py exemplos/backlog_clinica.csv --saida saida"
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "## 6. Resultado: relatório"
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "from IPython.display import Markdown, display\ndisplay(Markdown(open('saida/relatorio.md', encoding='utf-8').read()))"
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": "## 7. Validação humana\n\nAbra `saida/sugestoes_para_revisao.csv` (menu de arquivos à esquerda → baixar), preencha a coluna `decisao` com **aceito**, **ajustado** ou **rejeitado**, suba o arquivo de volta para a pasta `saida/` e rode:"
  },
  {
   "cell_type": "code",
   "metadata": {},
   "execution_count": null,
   "outputs": [],
   "source": "!python avaliar.py saida/sugestoes_para_revisao.csv"
  }
 ],
 "metadata": {
  "kernelspec": {
   "name": "python3",
   "display_name": "Python 3"
  },
  "language_info": {
   "name": "python"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 5
}
````

## Depois de criar os 11: confira

1. Abra `https://github.com/biaazs/radar-rnf`
2. Você deve ver **3 pastas** (`exemplos`, `radar_rnf`, `tests`) e **5 arquivos** (`README.md`, `avaliar.py`, `demo_colab.ipynb`, `radar.py`, `requirements.txt`).
3. Embaixo da lista, deve aparecer o texto do README, começando por "Radar RNF".

Se estiver assim, o protótipo está publicado, e o link para entregar no Canvas é `https://github.com/biaazs/radar-rnf`. Os links do documento já estão com o seu usuário.

Se quiser, o próximo passo é testar no Colab. Me manda **"pronto"** que eu te guio, também passo a passo.
