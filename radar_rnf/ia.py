"""
Parte de INTELIGENCIA ARTIFICIAL do Radar RNF.

A IA (um modelo de linguagem do Google Gemini) recebe:
  - a historia de usuario;
  - os achados do linter (termos vagos, pistas de RNF...);
  - a lista fechada de caracteristicas da ISO/IEC 25010.
E devolve, em JSON:
  - requisitos nao funcionais IMPLICITOS, cada um com criterio MENSURAVEL e cenario Gherkin;
  - ambiguidades com reescrita sugerida;
  - uma versao reescrita da historia.

Depois, a funcao validar_resposta CONFERE o que a IA respondeu (guarda-corpos):
  - a caracteristica precisa existir na ISO/IEC 25010 (senao: descartada);
  - a "evidencia" citada precisa estar escrita de verdade na historia (detecta invencao);
  - o criterio precisa ter numero (senao: nao e mensuravel);
  - o cenario precisa ter Dado / Quando / Entao.
Tudo que falha vira ALERTA para o revisor humano — nada e aceito automaticamente.
"""

import json
import os
import re
import time

from .linter import ResultadoLinter, normalizar
from .qualidade import NOMES_CARACTERISTICAS

MODELO_PADRAO = os.environ.get("RADAR_MODELO", "gemini-flash-latest")

INSTRUCAO_SISTEMA = """Você é um analista de requisitos sênior e especialista em qualidade de software.
Sua tarefa é encontrar REQUISITOS NÃO FUNCIONAIS (RNF) IMPLÍCITOS em histórias de usuário,
isto é, exigências de qualidade que o usuário espera mas não escreveu.

Regras obrigatórias:
1. Classifique cada RNF em EXATAMENTE UMA destas características da ISO/IEC 25010:
   LISTA_CARACTERISTICAS.
2. Todo RNF precisa de um "criterio_mensuravel" com número e unidade
   (ex.: "95% das buscas respondem em até 2 segundos com 200 usuários simultâneos").
3. Todo RNF precisa de um "cenario_gherkin" em português com as palavras Dado, Quando, Então.
4. O campo "evidencia" deve ser um TRECHO COPIADO LITERALMENTE da história que motivou o RNF.
   Se o RNF vier só do domínio (e não de um trecho), escreva exatamente "domínio".
5. Sugira no máximo 4 RNF por história, os mais relevantes. Não invente funcionalidades novas.
6. "confianca" deve ser "alta", "media" ou "baixa".
7. Responda SOMENTE com JSON válido, sem texto fora do JSON.

Formato da resposta:
{
  "rnfs": [
    {"caracteristica": "...", "subcaracteristica": "...", "descricao": "...",
      "criterio_mensuravel": "...", "cenario_gherkin": "Dado ... Quando ... Então ...",
      "evidencia": "...", "confianca": "alta|media|baixa"}
  ],
  "ambiguidades": [{"trecho": "...", "problema": "...", "reescrita_sugerida": "..."}],
  "historia_reescrita": "Como ..., quero ..., para ..."
}"""

# Coloca a lista das 8 caracteristicas no lugar da palavra LISTA_CARACTERISTICAS
INSTRUCAO_SISTEMA = INSTRUCAO_SISTEMA.replace("LISTA_CARACTERISTICAS", ", ".join(NOMES_CARACTERISTICAS))


def montar_prompt(r: ResultadoLinter, contexto_projeto: str) -> str:
    """Junta historia + achados do linter num texto para a IA (abordagem hibrida)."""
    pistas = "; ".join(f"{c}: {', '.join(p)}" for c, p in r.pistas_rnf.items()) or "nenhuma"
    return (
        f"Contexto do sistema: {contexto_projeto}\n\n"
        f"História {r.id}: \"{r.texto}\"\n\n"
        f"Achados do verificador automático (sem IA):\n"
        f"- Termos vagos: {', '.join(r.termos_vagos) or 'nenhum'}\n"
        f"- Pistas de RNF por palavra-chave: {pistas}\n"
        f"- Problemas de forma: {' | '.join(r.problemas) or 'nenhum'}\n\n"
        f"Analise a história e responda no formato JSON pedido."
    )


def extrair_json(texto: str) -> dict:
    """A IA as vezes embrulha o JSON entre tres crases (bloco de codigo). Aqui tiramos isso."""
    texto = texto.strip()
    texto = re.sub(r"^`{3}(?:json)?\s*|\s*`{3}$", "", texto)
    inicio, fim = texto.find("{"), texto.rfind("}")
    if inicio == -1 or fim == -1:
        raise ValueError("A resposta da IA não contém JSON.")
    return json.loads(texto[inicio : fim + 1])


def validar_resposta(dados: dict, r: ResultadoLinter) -> dict:
    """Guarda-corpos: confere a resposta da IA e marca alertas para revisao humana."""
    historia_norm = normalizar(r.texto)
    validos, descartados = [], []

    for rnf in dados.get("rnfs", []) or []:
        alertas = []
        carac = (rnf.get("caracteristica") or "").strip()
        if carac not in NOMES_CARACTERISTICAS:
            # tenta casar ignorando acento/maiusculas antes de descartar
            mapa = {normalizar(n): n for n in NOMES_CARACTERISTICAS}
            if normalizar(carac) in mapa:
                rnf["caracteristica"] = mapa[normalizar(carac)]
            else:
                descartados.append({**rnf, "motivo": f"Característica '{carac}' não existe na ISO/IEC 25010."})
                continue

        evid = (rnf.get("evidencia") or "").strip().strip('"')
        if evid and normalizar(evid) != "dominio" and normalizar(evid) not in historia_norm:
            alertas.append("Evidência citada não aparece na história (possível invenção da IA).")
        if not re.search(r"\d", rnf.get("criterio_mensuravel") or ""):
            alertas.append("Critério sem número: não é mensurável.")
        g = normalizar(rnf.get("cenario_gherkin") or "")
        if not all(palavra in g for palavra in ("dado", "quando", "entao")):
            alertas.append("Cenário Gherkin incompleto (falta Dado/Quando/Então).")
        if (rnf.get("confianca") or "").lower() not in ("alta", "media", "média", "baixa"):
            rnf["confianca"] = "baixa"
            alertas.append("Confiança não informada corretamente.")

        rnf["alertas"] = alertas
        validos.append(rnf)

    return {
        "rnfs": validos,
        "descartados": descartados,
        "ambiguidades": dados.get("ambiguidades", []) or [],
        "historia_reescrita": dados.get("historia_reescrita", ""),
    }


class AnalisadorIA:
    """Conversa com o Gemini. Isolado numa classe para facilitar trocar de provedor."""

    def __init__(self, chave_api: str | None = None, modelo: str = MODELO_PADRAO):
        from google import genai  # importado aqui para o modo --sem-ia nao precisar da biblioteca
        from google.genai import types

        chave = chave_api or os.environ.get("GEMINI_API_KEY")
        if not chave:
            raise RuntimeError(
                "Chave da API não encontrada. Defina a variável GEMINI_API_KEY "
                "(veja o README) ou rode com --sem-ia."
            )
        self.client = genai.Client(api_key=chave)
        self.types = types
        self.modelo = modelo

    def _chamar(self, prompt: str) -> str:
        config = self.types.GenerateContentConfig(
            system_instruction=INSTRUCAO_SISTEMA,
            temperature=0.2,          # baixa: respostas mais estaveis e menos "criativas"
            response_mime_type="application/json",
        )
        resp = self.client.models.generate_content(model=self.modelo, contents=prompt, config=config)
        return resp.text

    def _trocar_modelo_se_preciso(self, erro: Exception) -> bool:
        """Se o nome do modelo nao existir mais, escolhe outro modelo 'flash' disponivel."""
        msg = str(erro).lower()
        if "not found" not in msg and "404" not in msg:
            return False
        for m in self.client.models.list():
            nome = m.name.replace("models/", "")
            if "flash" in nome and "image" not in nome and "tts" not in nome and "live" not in nome:
                print(f"  [aviso] modelo '{self.modelo}' indisponível; usando '{nome}'.")
                self.modelo = nome
                return True
        return False

    def analisar(self, r: ResultadoLinter, contexto_projeto: str, tentativas: int = 3) -> dict:
        prompt = montar_prompt(r, contexto_projeto)
        ultimo_erro = None
        for tentativa in range(1, tentativas + 1):
            try:
                texto = self._chamar(prompt)
                dados = extrair_json(texto)
                return validar_resposta(dados, r)
            except Exception as erro:  # rede, cota, JSON quebrado...
                ultimo_erro = erro
                if self._trocar_modelo_se_preciso(erro):
                    continue
                espera = 5 * tentativa
                print(f"  [aviso] tentativa {tentativa} falhou ({erro.__class__.__name__}); "
                      f"nova tentativa em {espera}s...")
                time.sleep(espera)
        return {"erro": str(ultimo_erro), "rnfs": [], "descartados": [], "ambiguidades": [],
                "historia_reescrita": ""}
