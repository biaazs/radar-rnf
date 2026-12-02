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

INSTRUCAO_SISTEMA = f"""Você é um analista de requisitos sênior e especialista em qualidade de software.
Sua tarefa é encontrar REQUISITOS NÃO FUNCIONAIS (RNF) IMPLÍCITOS em histórias de usuário,
isto é, exigências de qualidade que o usuário espera mas não escreveu.

Regras obrigatórias:
1. Classifique cada RNF em EXATAMENTE UMA destas características da ISO/IEC 25010:
   {",
