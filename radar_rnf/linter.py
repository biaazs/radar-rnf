"""
Linter de historias de usuario — a parte DETERMINISTICA (sem IA) do Radar RNF.

Por que ter uma parte sem IA?
  - Regras fixas sao 100% repetiveis: a mesma historia sempre gera o mesmo resultado.
  - Elas dao "contexto" para a IA (o prompt recebe os achados do linter).
  - Se a IA falhar ou estiver indisponivel, a ferramenta ainda entrega algo util.

O que o linter verifica em cada historia:
  1. Formato "Como <papel>, quero <acao>, para <beneficio>"  (Engenharia de Requisitos)
  2. Termos vagos / ambiguos ("rapido", "facil", "seguro"...)  (requisito nao verificavel)
  3. Se a historia parece juntar mais de uma acao               (criterio "Small" do INVEST)
  4. Se tem criterios de aceitacao                              (criterio "Testable" do INVEST)
  5. Pistas de requisitos nao funcionais escondidos             (ISO/IEC 25010)
E calcula uma nota de 0 a 100.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from .qualidade import CARACTERISTICAS

# Palavras que deixam um requisito impossivel de testar objetivamente.
TERMOS_VAGOS = [
    "rapido", "rapidamente", "facil", "facilmente", "simples", "intuitivo", "amigavel",
    "seguro", "eficiente", "adequado", "adequadamente", "moderno", "robusto", "flexivel",
    "otimizado", "melhor", "bom", "boa", "agradavel", "varios", "varias", "alguns",
    "algumas", "muitos", "muitas", "etc", "e/ou", "sempre que possivel", "rapida",
    "pratico", "pratica", "facilidade", "confiavel", "intuitiva", "segura", "adequada",
    "moderna", "robusta", "otimizada", "eficaz", "leve", "bonito", "bonita",
]

# Quanto cada problema tira da nota (de 100).
PENALIDADES = {
    "formato": 25,
    "sem_beneficio": 15,
    "termo_vago": 10,       # por termo, com teto
    "termo_vago_teto": 30,
    "composta": 15,
    "sem_criterios": 20,
}


def normalizar(texto: str) -> str:
    """Deixa tudo minusculo e sem acentos, para comparar palavras com seguranca."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().strip()


def contem_termo(texto_normalizado: str, termo: str) -> bool:
    """Procura o termo como palavra inteira (evita achar 'app' dentro de 'appointment')."""
    padrao = r"(?<![\w/])" + re.escape(termo) + r"(?![\w/])"
    return re.search(padrao, texto_normalizado) is not None


FORMATO = re.compile(
    r"^como\s+(?P<papel>.+?),?\s+(?:eu\s+)?(?:quero|gostaria de|preciso)\s+"
    r"(?P<acao>.+?)"
    r"(?:,?\s+para\s+(?:que\s+)?(?P<beneficio>.+))?$",
    re.IGNORECASE | re.DOTALL,
)


@dataclass
class ResultadoLinter:
    id: str
    texto: str
    papel: str = ""
    acao: str = ""
    beneficio: str = ""
    problemas: list = field(default_factory=list)
    termos_vagos: list = field(default_factory=list)
    pistas_rnf: dict = field(default_factory=dict)   # caracteristica -> [pistas achadas]
    nota: int = 100

    def como_dict(self) -> dict:
        return self.__dict__.copy()


def analisar_historia(id_historia: str, texto: str, criterios: str = "") -> ResultadoLinter:
    r = ResultadoLinter(id=id_historia, texto=texto.strip())
    t = normalizar(texto)
    nota = 100

    # 1) Formato padrao da historia de usuario
    m = FORMATO.match(t)
    if not m:
        r.problemas.append("Fora do formato 'Como <papel>, quero <ação>, para <benefício>'.")
        nota -= PENALIDADES["formato"]
        r.acao = t
    else:
        r.papel = (m.group("papel") or "").strip()
        r.acao = (m.group("acao") or "").strip()
        r.beneficio = (m.group("beneficio") or "").strip()
        if not r.beneficio:
            r.problemas.append("Sem benefício explícito ('para ...'): difícil priorizar (INVEST: Valuable).")
            nota -= PENALIDADES["sem_beneficio"]

    # 2) Termos vagos
    r.termos_vagos = [termo for termo in TERMOS_VAGOS if contem_termo(t, termo)]
    if r.termos_vagos:
        r.problemas.append(
            "Termos vagos, não verificáveis: " + ", ".join(r.termos_vagos) + "."
        )
        nota -= min(PENALIDADES["termo_vago"] * len(r.termos_vagos), PENALIDADES["termo_vago_teto"])

    # 3) Historia composta (mais de uma acao ligada por " e ")
    acoes = re.split(r"\s+e\s+(?=\w+r\b|\w+ar\b|\w+er\b|\w+ir\b)", r.acao)
    if len(acoes) > 1:
        r.problemas.append(
            f"Parece juntar {len(acoes)} ações numa história só (INVEST: Small) — considere dividir."
        )
        nota -= PENALIDADES["composta"]

    # 4) Criterios de aceitacao
    if not (criterios or "").strip():
        r.problemas.append("Sem critérios de aceitação (INVEST: Testable).")
        nota -= PENALIDADES["sem_criterios"]

    # 5) Pistas de RNF escondidos (ISO/IEC 25010)
    for caracteristica, pistas in CARACTERISTICAS.items():
        achadas = [p for p in pistas if contem_termo(t, p)]
        if achadas:
            r.pistas_rnf[caracteristica] = achadas

    r.nota = max(nota, 0)
    return r
