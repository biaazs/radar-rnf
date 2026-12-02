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

CRASES = "`" * 3  # tres crases, como a IA as vezes devolve

RESPOSTA_FALSA = CRASES + """json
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
""" + CRASES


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
