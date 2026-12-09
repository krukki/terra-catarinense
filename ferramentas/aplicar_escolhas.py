"""aplica o ferramentas/escolhas.json de volta no candidatas.json

a folha de contato (contato.html) devolve uma lista de {seed escolhida arquivo}
q e o q o btn "Baixar escolhas.json" grava. aqui essa lista volta p/ o
candidatas.json q e o arquivo lido pelo baixar_imagens.py

o casamento e feito pelo nome do arquivo e n pelo indice pq o repontuar.py
reordena as candidatas de cada vaga entao um indice anotado ontem pode
apontar p/ outra foto hj. o indice so entra em campo qdo a folha n
trouxe o nome

vaga cuja escolha mudou tem o jpeg de assets/ apagado pq o
baixar_imagens.py pula vaga cujo destino ja existe e s/ apagar a foto nova
nunca seria gravada

uso:
    python ferramentas/aplicar_escolhas.py                     # aplica
    python ferramentas/aplicar_escolhas.py --seco              # so mostra
    python ferramentas/aplicar_escolhas.py ~/Downloads/escolhas.json
"""
import io
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CANDIDATAS = "ferramentas/candidatas.json"
ESCOLHAS = "ferramentas/escolhas.json"


def carregar(caminho):
    if not os.path.exists(caminho):
        raise SystemExit(
            "nao achei %s.\n"
            "Abra ferramentas/contato.html, revise as fotos e clique em\n"
            "\"Baixar escolhas.json\" — depois mova o arquivo para ferramentas/."
            % caminho)
    return json.load(io.open(caminho, encoding="utf-8"))


def indice_da_escolha(vaga, pedido):
    """devolve (indice motivo) p/ o q a folha de contato pediu"""
    arquivo = pedido.get("arquivo")
    if arquivo:
        for i, c in enumerate(vaga["candidatas"]):
            if c["arquivo"] == arquivo:
                return i, None
        return None, "arquivo '%s' nao esta mais entre as candidatas" % arquivo[:45]

    i = pedido.get("escolhida")
    if i is None:
        return None, None
    if not isinstance(i, int) or not (0 <= i < len(vaga["candidatas"])):
        return None, "indice %r fora da lista de %d candidatas" % (i, len(vaga["candidatas"]))
    return i, None


def main():
    seco = "--seco" in sys.argv
    avulsos = [a for a in sys.argv[1:] if not a.startswith("--")]
    escolhas = carregar(os.path.expanduser(avulsos[0]) if avulsos else ESCOLHAS)
    vagas = carregar(CANDIDATAS)

    por_seed = {v["seed"]: v for v in vagas}
    mudadas, iguais, recusadas, erros = [], 0, [], []

    for pedido in escolhas:
        seed = pedido.get("seed")
        vaga = por_seed.get(seed)
        if vaga is None:
            erros.append((seed, "seed nao existe no manifesto"))
            continue

        novo, motivo = indice_da_escolha(vaga, pedido)
        if motivo:
            erros.append((seed, motivo))
            continue

        antigo = vaga.get("escolhida")
        if novo == antigo:
            iguais += 1
            continue

        de = vaga["candidatas"][antigo]["arquivo"] if antigo is not None else "(nenhuma)"
        para = vaga["candidatas"][novo]["arquivo"] if novo is not None else "(recusada)"
        vaga["escolhida"] = novo
        (recusadas if novo is None else mudadas).append((seed, de, para, vaga["destino"]))

    for seed, de, para, destino in mudadas + recusadas:
        print("  %-28s %s\n  %-28s -> %s" % (seed, de[:46], "", para[:46]))
        if os.path.exists(destino) and not seco:
            os.remove(destino)

    print("\n%d escolhas trocadas, %d recusadas, %d sem mudanca, %d com problema"
          % (len(mudadas), len(recusadas), iguais, len(erros)))
    for seed, msg in erros:
        print("   ERRO %-28s %s" % (seed, msg))

    if seco:
        print("\n--seco: nada foi gravado.")
        return
    if not mudadas and not recusadas:
        print("candidatas.json ja estava igual — nada a gravar.")
        return

    shutil.copyfile(CANDIDATAS, CANDIDATAS + ".bak")
    tmp = CANDIDATAS + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        json.dump(vagas, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CANDIDATAS)
    print("gravado em %s (copia do anterior em %s.bak)" % (CANDIDATAS, CANDIDATAS))
    print("agora rode:  python ferramentas/baixar_imagens.py")


if __name__ == "__main__":
    main()
