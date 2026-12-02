"""
Radar RNF — encontra requisitos nao funcionais implicitos em historias de usuario.

Uso:
    python radar.py exemplos/backlog_clinica.csv
    python radar.py exemplos/backlog_clinica.csv --sem-ia          (so a parte sem IA)
    python radar.py meu_backlog.csv --contexto "App de delivery" --saida resultados/

O CSV de entrada precisa ter as colunas: id;historia;criterios  (separadas por ';').
"""

import argparse
import csv
import os
import sys
import time

from radar_rnf.linter import analisar_historia
from radar_rnf.relatorio import calcular_metricas, salvar_saidas

CONTEXTO_PADRAO = (
    "Sistema web e mobile de agendamento da clínica-escola de uma universidade, "
    "usado por pacientes da comunidade, estudantes estagiários e professores supervisores."
)


def ler_backlog(caminho: str) -> list:
    with open(caminho, encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f, delimiter=";")
        historias = [linha for linha in leitor if (linha.get("historia") or "").strip()]
    if not historias:
        sys.exit("Nenhuma história encontrada. O CSV precisa das colunas id;historia;criterios")
    return historias


def main():
    p = argparse.ArgumentParser(description="Radar RNF")
    p.add_argument("backlog", help="arquivo CSV com as histórias")
    p.add_argument("--contexto", default=CONTEXTO_PADRAO, help="descrição curta do sistema")
    p.add_argument("--saida", default="saida", help="pasta onde salvar os resultados")
    p.add_argument("--sem-ia", action="store_true", help="roda só o linter, sem chamar a IA")
    args = p.parse_args()

    historias = ler_backlog(args.backlog)
    print(f"Radar RNF: {len(historias)} histórias lidas de {args.backlog}\n")

    analisador = None
    if not args.sem_ia:
        from radar_rnf.ia import AnalisadorIA
        analisador = AnalisadorIA()
        print(f"IA ativada (modelo: {analisador.modelo})\n")

    resultados = []
    for h in historias:
        lin = analisar_historia(h["id"], h["historia"], h.get("criterios", ""))
        item = {"linter": lin.como_dict()}
        print(f"[{lin.id}] linter: nota {lin.nota}/100, {len(lin.problemas)} problema(s)")
        if analisador:
            item["ia"] = analisador.analisar(lin, args.contexto)
            if "erro" in item["ia"]:
                print(f"       IA: erro — {item['ia']['erro'][:120]}")
            else:
                n_al = sum(1 for r in item["ia"]["rnfs"] if r["alertas"])
                print(f"       IA: {len(item['ia']['rnfs'])} RNF sugerido(s), {n_al} com alerta")
            time.sleep(1)  # respeita o limite de requisicoes do plano gratuito
        resultados.append(item)

    metricas = calcular_metricas(resultados)
    salvar_saidas(resultados, metricas, args.contexto,
                  analisador.modelo if analisador else None, args.saida)
    print(f"\nPronto! Veja {os.path.join(args.saida, 'relatorio.md')}")
    print(f"Nota média do backlog: {metricas['nota_media']}/100")
    if analisador:
        print(f"RNF sugeridos: {metricas['rnfs_sugeridos']} "
              f"({metricas['rnfs_com_alerta']} com alerta, {metricas['rnfs_descartados']} descartados)")
        print("Próximo passo: preencha a coluna 'decisao' em sugestoes_para_revisao.csv "
              "e rode: python avaliar.py " + os.path.join(args.saida, "sugestoes_para_revisao.csv"))


if __name__ == "__main__":
    main()
