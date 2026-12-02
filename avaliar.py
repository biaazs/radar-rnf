"""
Avaliacao da validacao humana.

Depois que uma pessoa preenche a coluna "decisao" (aceito / ajustado / rejeitado) no arquivo
sugestoes_para_revisao.csv, este script mede o quanto a IA acertou:

  taxa de aproveitamento = (aceitos + ajustados) / total revisado

e quebra o resultado por caracteristica, por nivel de confianca e por presenca de alerta.
Isso responde: "em que tipo de RNF a IA e mais confiavel?" e "os alertas ajudam a achar erros?"

Uso:  python avaliar.py saida/sugestoes_para_revisao.csv
"""

import csv
import sys
from collections import defaultdict


def taxa(lista):
    if not lista:
        return "-"
    bons = sum(1 for d in lista if d in ("aceito", "ajustado"))
    return f"{bons}/{len(lista)} ({100 * bons / len(lista):.0f}%)"


def main(caminho):
    with open(caminho, encoding="utf-8-sig") as f:
        linhas = list(csv.reader(f, delimiter=";"))
    cab, dados = linhas[0], linhas[1:]
    i_dec = next(i for i, c in enumerate(cab) if c.startswith("decisao"))
    i_car, i_conf, i_al = cab.index("caracteristica"), cab.index("confianca"), cab.index("alertas")

    revisadas = [l for l in dados if l[i_dec].strip()]
    if not revisadas:
        sys.exit("Nenhuma linha com a coluna 'decisao' preenchida ainda.")
    decisoes = [l[i_dec].strip().lower() for l in revisadas]

    print(f"Sugestões revisadas: {len(revisadas)} de {len(dados)}")
    for d in ("aceito", "ajustado", "rejeitado"):
        print(f"  {d}: {decisoes.count(d)}")
    print(f"\nTaxa de aproveitamento geral: {taxa(decisoes)}\n")

    for titulo, indice in (("característica", i_car), ("confiança", i_conf)):
        grupos = defaultdict(list)
        for l in revisadas:
            grupos[l[indice]].append(l[i_dec].strip().lower())
        print(f"Por {titulo}:")
        for k, v in sorted(grupos.items()):
            print(f"  {k:28s} {taxa(v)}")
        print()

    com = [l[i_dec].strip().lower() for l in revisadas if l[i_al].strip()]
    sem = [l[i_dec].strip().lower() for l in revisadas if not l[i_al].strip()]
    print("Os guarda-corpos ajudam?")
    print(f"  sugestões COM alerta: {taxa(com)}")
    print(f"  sugestões SEM alerta: {taxa(sem)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python avaliar.py caminho/sugestoes_para_revisao.csv")
    main(sys.argv[1])
