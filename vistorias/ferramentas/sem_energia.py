#!/usr/bin/env python3
"""Imóvel sem energia avisado DEPOIS do preenchimento (248): troca só o Funcionamento dos itens elétricos para "não testado".

Uso: python3 sem_energia.py <vis> [--simular]
- Itens elétricos = lista ELETRICOS do checa_regras.py, mais Chuveiro com Material plástico (chuveiro elétrico).
- Só itens já preenchidos (com algum valor) e com Funcionamento diferente de "não testado" (vazio também é preenchido).
  Item sem foto, com campos vazios, fica como está.
- Grava pelo gravar.py --sobrescrever com um JSON por cômodo que só tem o Funcionamento: os outros campos e as notas
  não são tocados. Precisa do ok do Eduardo (sobrescreve campo já preenchido).
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pleno  # noqa: E402
from checa_regras import ELETRICOS  # noqa: E402

FUNC, MAT = 4, 1


def main():
    vis = sys.argv[1]
    simular = '--simular' in sys.argv
    d = pleno.vistoria(vis)
    pasta = pleno.pasta_vis(vis)
    aqui = os.path.dirname(os.path.abspath(__file__))
    total, saida = 0, 0
    for idx, a in enumerate(pleno.ambientes_ordenados(d), 1):
        itens = []
        for it in pleno.itens_ordenados(a):
            nome = it['tipo_ambiente_item']['tip_amb_ite_descricao']
            dets = {dd['tip_det_codigo']: dd for dd in it.get('detalhe_descricao') or []}
            mat = [v.lower() for v in pleno.valores(dets[MAT])] if MAT in dets else []
            n = nome.strip().lower()
            if not (n in ELETRICOS or (n == 'chuveiro' and any('plástico' in v for v in mat))):
                continue
            if not pleno.item_preenchido(it):
                continue
            atual = pleno.valores(dets[FUNC]) if FUNC in dets else []
            if atual == ['não testado']:
                continue
            itens.append({'amb_ite_codigo': it['amb_ite_codigo'], 'Funcionamento': 'não testado'})
            print(f"  {idx}. {a['tipo_ambiente']['tip_amb_descricao']} / {nome} ({it['amb_ite_codigo']}): {', '.join(atual) or '(vazio)'} -> não testado")
        if not itens:
            continue
        total += len(itens)
        arq = pasta / f'sem_energia_{idx}.json'
        arq.write_text(json.dumps({'amb_codigo': a['amb_codigo'], 'itens': itens}, ensure_ascii=False, indent=1))
        cmd = [sys.executable, os.path.join(aqui, 'gravar.py'), str(vis), str(arq), '--sobrescrever'] + (['--simular'] if simular else [])
        r = subprocess.run(cmd, capture_output=True, text=True)
        linhas = [x for x in r.stdout.splitlines() if x.strip()]
        print('     ' + (linhas[-1] if linhas else r.stderr.strip()[-300:]))
        saida = max(saida, r.returncode)
    print(f'Itens elétricos trocados para "não testado": {total}' + (' (simulado)' if simular else ''))
    sys.exit(saida)


if __name__ == '__main__':
    main()
