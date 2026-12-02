"""
Geracao das saidas do Radar RNF:
  - relatorio.md                  -> relatorio legivel (metricas do backlog + sugestoes)
  - sugestoes_para_revisao.csv    -> planilha para o humano aceitar/rejeitar cada sugestao
  - resultado.json                -> tudo em formato de maquina
"""

import csv
import json
from statistics import mean

from .qualidade import NOMES_CARACTERISTICAS

SIGLAS = {
    "Adequação Funcional": "AF", "Eficiência de Desempenho": "DES", "Compatibilidade": "COM",
    "Usabilidade": "USA", "Confiabilidade": "CON", "Segurança": "SEG",
    "Manutenibilidade": "MAN", "Portabilidade": "POR",
}


def calcular_metricas(resultados: list) -> dict:
    """Metricas do backlog inteiro (o 'termometro' da qualidade dos requisitos)."""
    n = len(resultados)
    linter = [x["linter"] for x in resultados]
    com_ia = [x for x in resultados if x.get("ia") and "erro" not in x["ia"]]
    todos_rnfs = [rnf for x in com_ia for rnf in x["ia"]["rnfs"]]

    cobertura = {}
    for c in NOMES_CARACTERISTICAS:
        historias = sum(1 for x in com_ia if any(r["caracteristica"] == c for r in x["ia"]["rnfs"]))
        cobertura[c] = historias

    return {
        "historias": n,
        "nota_media": round(mean(l["nota"] for l in linter), 1) if n else 0,
        "historias_com_termos_vagos": sum(1 for l in linter if l["termos_vagos"]),
        "historias_sem_criterios": sum(
            1 for l in linter if any("critérios de aceitação" in p for p in l["problemas"])
        ),
        "densidade_termos_vagos": round(sum(len(l["termos_vagos"]) for l in linter) / n, 2) if n else 0,
        "historias_analisadas_pela_ia": len(com_ia),
        "rnfs_sugeridos": len(todos_rnfs),
        "rnfs_com_alerta": sum(1 for r in todos_rnfs if r.get("alertas")),
        "rnfs_descartados": sum(len(x["ia"]["descartados"]) for x in com_ia),
        "cobertura_por_caracteristica": cobertura,
    }


def gerar_markdown(resultados: list, metricas: dict, contexto: str, modelo: str | None) -> str:
    L = []
    L.append("# Relatório do Radar RNF\n")
    L.append(f"**Sistema analisado:** {contexto}  ")
    L.append(f"**Modelo de IA:** {modelo or 'nenhum (modo --sem-ia)'}\n")
    L.append("> Todas as sugestões da IA são **propostas**. Elas só valem depois de revisadas por uma pessoa "
             "(arquivo `sugestoes_para_revisao.csv`).\n")

    L.append("## 1. Métricas do backlog\n")
    L.append("| Métrica | Valor |\n|---|---|")
    L.append(f"| Histórias analisadas | {metricas['historias']} |")
    L.append(f"| Nota média de qualidade (0–100, linter) | {metricas['nota_media']} |")
    L.append(f"| Histórias com termos vagos | {metricas['historias_com_termos_vagos']} |")
    L.append(f"| Termos vagos por história (densidade) | {metricas['densidade_termos_vagos']} |")
    L.append(f"| Histórias sem critérios de aceitação | {metricas['historias_sem_criterios']} |")
    if modelo:
        L.append(f"| RNF implícitos sugeridos pela IA | {metricas['rnfs_sugeridos']} |")
        L.append(f"| Sugestões com alerta dos guarda-corpos | {metricas['rnfs_com_alerta']} |")
        L.append(f"| Sugestões descartadas automaticamente | {metricas['rnfs_descartados']} |")
    L.append("")

    # Matriz historia x caracteristica
    L.append("## 2. Matriz de cobertura (ISO/IEC 25010)\n")
    L.append("Legenda: **P** = pista encontrada pelo linter · **IA** = RNF sugerido pela IA · "
             "**P+IA** = ambos\n")
    cab = "| História | Nota | " + " | ".join(SIGLAS[c] for c in NOMES_CARACTERISTICAS) + " |"
    L.append(cab)
    L.append("|" + "---|" * (len(NOMES_CARACTERISTICAS) + 2))
    for x in resultados:
        lin = x["linter"]
        ia_caracs = {r["caracteristica"] for r in (x.get("ia") or {}).get("rnfs", [])}
        celulas = []
        for c in NOMES_CARACTERISTICAS:
            p, i = c in lin["pistas_rnf"], c in ia_caracs
            celulas.append("P+IA" if p and i else "P" if p else "IA" if i else "·")
        L.append(f"| {lin['id']} | {lin['nota']} | " + " | ".join(celulas) + " |")
    L.append("\nSiglas: " + ", ".join(f"{v} = {k}" for k, v in SIGLAS.items()) + "\n")
    if modelo:
        vazias = [c for c, v in metricas["cobertura_por_caracteristica"].items() if v == 0]
        if vazias:
            L.append("**Características sem nenhum RNF no backlog:** " + ", ".join(vazias) +
                     ". Vale confirmar com o cliente se elas realmente não importam.\n")

    # Detalhe por historia
    L.append("## 3. Análise por história\n")
    for x in resultados:
        lin = x["linter"]
        L.append(f"### {lin['id']} — nota {lin['nota']}/100\n")
        L.append(f"> {lin['texto']}\n")
        if lin["problemas"]:
            L.append("**Problemas encontrados pelo linter (sem IA):**\n")
            L.extend(f"- {p}" for p in lin["problemas"])
            L.append("")
        ia = x.get("ia")
        if not ia:
            continue
        if "erro" in ia:
            L.append(f"*A IA não respondeu para esta história: {ia['erro']}*\n")
            continue
        if ia["historia_reescrita"]:
            L.append(f"**Reescrita sugerida pela IA:** {ia['historia_reescrita']}\n")
        if ia["ambiguidades"]:
            L.append("**Ambiguidades (IA):**\n")
            for a in ia["ambiguidades"]:
                L.append(f"- \"{a.get('trecho','')}\": {a.get('problema','')} → "
                         f"*{a.get('reescrita_sugerida','')}*")
            L.append("")
        if ia["rnfs"]:
            L.append("**Requisitos não funcionais implícitos (IA):**\n")
            for k, r in enumerate(ia["rnfs"], 1):
                L.append(f"{k}. **[{r['caracteristica']} / {r.get('subcaracteristica','')}]** "
                         f"{r.get('descricao','')} — confiança *{r.get('confianca','')}*")
                L.append(f"   - Critério mensurável: {r.get('criterio_mensuravel','')}")
                L.append(f"   - Cenário de teste: `{r.get('cenario_gherkin','')}`")
                L.append(f"   - Evidência na história: \"{r.get('evidencia','')}\"")
                for al in r.get("alertas", []):
                    L.append(f"   - ⚠️ {al}")
            L.append("")
        for d in ia["descartados"]:
            L.append(f"- ❌ Descartado automaticamente: {d.get('descricao','')} ({d['motivo']})")
        L.append("")
    return "\n".join(L)


def salvar_saidas(resultados, metricas, contexto, modelo, pasta):
    import os
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "relatorio.md"), "w", encoding="utf-8") as f:
        f.write(gerar_markdown(resultados, metricas, contexto, modelo))
    with open(os.path.join(pasta, "resultado.json"), "w", encoding="utf-8") as f:
        json.dump({"metricas": metricas, "resultados": resultados}, f, ensure_ascii=False, indent=2)

    # Planilha de validacao humana: uma linha por sugestao, coluna "decisao" vazia
    with open(os.path.join(pasta, "sugestoes_para_revisao.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["historia", "caracteristica", "descricao", "criterio_mensuravel",
                    "confianca", "alertas", "decisao (aceito/ajustado/rejeitado)", "comentario"])
        for x in resultados:
            for r in (x.get("ia") or {}).get("rnfs", []):
                w.writerow([x["linter"]["id"], r["caracteristica"], r.get("descricao", ""),
                            r.get("criterio_mensuravel", ""), r.get("confianca", ""),
                            " | ".join(r.get("alertas", [])), "", ""])
