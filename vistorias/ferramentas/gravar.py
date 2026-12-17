"""Grava no Pleno o resultado de UM cômodo e confere em seguida.

Uso: python3 gravar.py <vis> <resultado.json> [--simular] [--sobrescrever]

Formato do resultado (um cômodo):
{
  "amb_codigo": 1966,
  "itens": [ {"amb_ite_codigo": 40339, "Material": "madeira", "Cor": "Branca", "Funcionamento": "funcionando",
              "Marca": "", "Estado": "Em bom estado", "Avarias": "riscos, manchas", "nota": "Frase curta."} ],
  "nota_ambiente": "",
  "novos_itens": [ {"tipo": "Vaso sanitário", "qtd": 1, "Material": "louça", "Cor": "Branca", "Funcionamento": "funcionando",
                    "Estado": "Em bom estado", "Avarias": "", "nota": ""} ]
}
Regras:
- Nunca sobrescreve: campo que já tem valor é pulado (a nota só entra se o item não tiver nota);
  --sobrescrever permite substituir. Rodar de novo é seguro: só grava o que ainda está vazio.
- Ajustes pedidos pelo Eduardo (só com --sobrescrever, que precisa do ok dele), por item:
  "nota_trocar": "Texto." -> troca o texto da nota que o item já tem (PUT nota/{not_codigo}/update, como o
  lápis do site; sem nota, cria). Diferente de "nota", que com --sobrescrever ACRESCENTA outra nota.
  "limpar": ["Avarias"] -> esvazia o campo (desmarca tudo, mantendo a lista de opções), ex.: tirar "Gotejamento".
- Termos: precisam existir na lista do sistema (tipoDetalheDescricao). Diferença só de maiúsculas é corrigida
  sozinha; termo inexistente é rejeitado e listado (saída com código 2) para correção.
- Campo que o item não tem (ex.: Tapete sem 'Estado') é criado com detalheDescricao/store.
- Itens novos: ambienteItem/storeMultiple + detalheDescricao/storeMultiple (campos já com valores) + nota.
  Registro em trabalho/<vis>/novos_itens.json evita criar duas vezes se o script rodar de novo; se o sistema
  responder erro mas criar o item mesmo assim, o item criado é localizado e preenchido. Tipo que o sistema não
  aceita no cômodo é recusado antes de criar (ele deixaria um item vazio).
- No fim relê a vistoria e confere cada valor gravado. Log em trabalho/<vis>/gravacao.jsonl.
"""
import fcntl
import html
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pleno  # noqa: E402

TD = {'Material': 1, 'Cor': 3, 'Funcionamento': 4, 'Marca': 5, 'Estado': 6, 'Avarias': 7}
NOME_TD = {v: k for k, v in TD.items()}


def ler_registro(reg_arq):
    return json.loads(reg_arq.read_text()) if reg_arq.exists() and reg_arq.read_text().strip() else {}


def registrar(reg_arq, chave, ite):
    """Acrescenta um item novo ao registro com trava: vários agentes gravam cômodos em paralelo e, sem a trava,
    um sobrescreveria o registro do outro (e o item seria criado de novo quando o outro rodasse outra vez)."""
    with open(reg_arq.parent / '.novos_itens.lock', 'w') as trava:
        fcntl.flock(trava, fcntl.LOCK_EX)
        reg = ler_registro(reg_arq)
        reg[chave] = ite
        tmp = reg_arq.with_suffix('.tmp')
        tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1))
        os.replace(tmp, reg_arq)


def main():
    vis, arq = sys.argv[1], sys.argv[2]
    simular, sobrescrever = '--simular' in sys.argv, '--sobrescrever' in sys.argv
    res = json.load(open(arq))
    pasta = pleno.pasta_vis(vis)
    log = open(pasta / 'gravacao.jsonl', 'a')
    opc = pleno.opcoes_detalhe()
    opc_low = {}
    for k, v in opc.items():
        opc_low.setdefault(k.lower(), []).append(k)
    def sem_acento(t):
        return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')
    opc_sem = {}
    for k in opc:
        opc_sem.setdefault(sem_acento(k), []).append(k)
    cat = json.load(open(pleno.BASE / 'padrao' / 'tipos_itens.json'))['tipos_item']
    cat_low = {k.lower(): (k, v) for k, v in cat.items()}
    d = pleno.vistoria(vis)
    amb = next((a for a in d['ambientes'] if a['amb_codigo'] == res['amb_codigo']), None)
    if not amb:
        raise SystemExit(f"amb_codigo {res['amb_codigo']} não existe na vistoria {vis}")
    itens = {it['amb_ite_codigo']: it for it in amb['ambientes_itens']}
    amb_pos = [a['amb_codigo'] for a in pleno.ambientes_ordenados(d)].index(amb['amb_codigo'])
    rejeitados, feitos, pulados, erros = [], [], [], []
    esperado = {}  # (amb_ite_codigo, tip_det) -> [termos]
    notas_esperadas = {}  # amb_ite_codigo -> nota (html) que precisa estar no item depois de "nota_trocar"
    # Arquivo do agente leve (res_<idx>_padrao.json): só itens da classe padrão e nada de itens novos.
    # Na 238 um leve gravou por engano num item de atenção (Elevador) e o forte não pôde mais corrigir sem ok.
    so_padrao = None
    m = re.match(r'res_(\d+)_padrao\.json$', os.path.basename(arq))
    if m and (pasta / f'comodo_{m.group(1)}.json').exists():
        tarefa = json.loads((pasta / f'comodo_{m.group(1)}.json').read_text())
        so_padrao = {x['amb_ite_codigo'] for x in tarefa['itens'] if x['classe'] == 'padrao'}
        fora = [e for e in res.get('itens', []) if e['amb_ite_codigo'] not in so_padrao]
        for e in fora:
            rejeitados.append((f"item {e['amb_ite_codigo']}", 'não é item padrão: o agente leve não grava itens de atenção (tire do JSON)'))
        res['itens'] = [e for e in res.get('itens', []) if e['amb_ite_codigo'] in so_padrao]
        if res.get('novos_itens'):
            rejeitados.append(('novos_itens', 'o agente leve não cria itens novos (tire do JSON)'))
            res['novos_itens'] = []

    def op(metodo, rota, corpo, desc):
        if simular:
            feitos.append(('SIMULADO', desc))
            return True, {}
        code, r = pleno.chamar(metodo, rota, corpo)
        ok = code == '200' and isinstance(r, dict) and r.get('success')
        log.write(json.dumps({'ok': ok, 'desc': desc, 'metodo': metodo, 'rota': rota, 'corpo': corpo, 'http': code,
                              'resp': str(r)[:400]}, ensure_ascii=False) + '\n')
        log.flush()
        (feitos if ok else erros).append((code, desc))
        return ok, (r.get('data') if isinstance(r, dict) else r)

    def codigos(valor, onde):
        termos = [t.strip() for t in str(valor).split(',') if t.strip()]
        cods, nomes = [], []
        for t in termos:
            if t in opc:
                nome = t
            elif len(opc_low.get(t.lower(), [])) >= 1:
                nome = opc_low[t.lower()][0]
            elif opc_sem.get(sem_acento(t)):  # "marmore" -> "Mármore"
                nome = opc_sem[sem_acento(t)][0]
            else:
                rejeitados.append((onde, t))
                return None, None
            cods.append(sorted(opc[nome])[0])
            nomes.append(nome)
        return cods, nomes

    def html_nota(t):
        return f'<p>{html.escape(t.strip(), quote=False)}</p>'

    def tem_nota(lista, texto):
        alvo = html_nota(texto)
        return any((n.get('not_descricao') or '').strip() == alvo for n in lista or [])

    # 1) itens existentes
    for e in res.get('itens', []):
        it = itens.get(e['amb_ite_codigo'])
        nome_it = it['tipo_ambiente_item']['tip_amb_ite_descricao'] if it else '?'
        if not it:
            erros.append(('-', f"item {e['amb_ite_codigo']} não pertence a este cômodo"))
            continue
        dets = {dd['tip_det_codigo']: dd for dd in it.get('detalhe_descricao') or []}
        prox = max([dd['det_des_ordem'] for dd in dets.values()] + [-1]) + 1
        for campo, td in TD.items():
            val = (e.get(campo) or '').strip()
            if not val:
                continue
            if td in dets and pleno.valores(dets[td]) and not sobrescrever:
                pulados.append(f'{nome_it} / {campo} (já tinha: {", ".join(pleno.valores(dets[td]))})')
                continue
            cods, nomes = codigos(val, f'{nome_it} / {campo}')
            if cods is None:
                continue
            esperado[(it['amb_ite_codigo'], td)] = nomes
            tipo_it = it['tipo_ambiente_item']['tip_amb_ite_codigo']
            if td in dets:
                dd = dets[td]
                corpo = pleno.corpo_detalhe(dd['det_des_codigo'], it['amb_ite_codigo'], tipo_it, td, campo, dd['det_des_ordem'],
                                            dd.get('relacoes_detalhes_descricoes_tipos'), cods, nomes, amb_pos, dd.get('det_des_mod_padrao'))
                op('PUT', f"detalheDescricao/{dd['det_des_codigo']}/update", corpo, f'{nome_it} / {campo} = {val}')
            else:
                corpo = pleno.corpo_detalhe(None, it['amb_ite_codigo'], tipo_it, td, campo, prox, [], cods, nomes, amb_pos)
                prox += 1
                ok, novo_det = op('POST', 'detalheDescricao/store', corpo, f'{nome_it} / {campo} (campo novo) = {val}')
                if ok and not simular and isinstance(novo_det, dict) and novo_det.get('det_des_codigo'):
                    corpo['det_des_codigo'] = novo_det['det_des_codigo']   # repete como o site: marcar = update com a lista completa
                    op('PUT', f"detalheDescricao/{novo_det['det_des_codigo']}/update", corpo, f'{nome_it} / {campo} (lista de opções)')
        for campo in e.get('limpar') or []:
            td = TD.get(campo)
            if td is None:
                rejeitados.append((f'{nome_it} / limpar', f'campo desconhecido: {campo}'))
            elif not sobrescrever:
                pulados.append(f'{nome_it} / limpar {campo} (precisa de --sobrescrever, com ok do Eduardo)')
            elif (e.get(campo) or '').strip():
                rejeitados.append((f'{nome_it} / limpar', f'{campo} tem valor no JSON e também em "limpar"'))
            elif td in dets and pleno.valores(dets[td]):
                dd = dets[td]
                corpo = pleno.corpo_detalhe(dd['det_des_codigo'], it['amb_ite_codigo'], it['tipo_ambiente_item']['tip_amb_ite_codigo'], td,
                                            campo, dd['det_des_ordem'], dd.get('relacoes_detalhes_descricoes_tipos'), [], [], amb_pos,
                                            dd.get('det_des_mod_padrao'))
                corpo['tipos_detalhes_descricoes'] = []
                op('PUT', f"detalheDescricao/{dd['det_des_codigo']}/update", corpo,
                   f'{nome_it} / {campo} esvaziado (era: {", ".join(pleno.valores(dd))})')
                esperado[(it['amb_ite_codigo'], td)] = []
        trocar = (e.get('nota_trocar') or '').strip()
        if trocar:
            notas_it = sorted(it.get('notas') or [], key=lambda n: (n.get('not_ordem') or 0, n['not_codigo']))
            if not sobrescrever:
                pulados.append(f'{nome_it} nota_trocar (precisa de --sobrescrever, com ok do Eduardo)')
            elif not notas_it:
                op('POST', 'nota/store', {'amb_ite_codigo': it['amb_ite_codigo'], 'not_descricao': html_nota(trocar), 'not_ordem': 1},
                   f'{nome_it} / nota (não tinha)')
                notas_esperadas[it['amb_ite_codigo']] = html_nota(trocar)
            elif (notas_it[0].get('not_descricao') or '').strip() == html_nota(trocar):
                pulados.append(f'{nome_it} nota_trocar (já está com esse texto)')
            else:
                if len(notas_it) > 1:
                    pulados.append(f'{nome_it}: tem {len(notas_it)} notas; trocada só a primeira')
                antes = re.sub(r'<[^>]+>', '', notas_it[0].get('not_descricao') or '').strip()
                op('PUT', f"nota/{notas_it[0]['not_codigo']}/update", {'not_descricao': html_nota(trocar)},
                   f'{nome_it} / nota trocada (era: {antes})')
                notas_esperadas[it['amb_ite_codigo']] = html_nota(trocar)
        nota = (e.get('nota') or '').strip()
        if nota:
            if it.get('notas') and not sobrescrever:
                pulados.append(f'{nome_it} nota (item já tem nota)')
            elif not tem_nota(it.get('notas'), nota):
                op('POST', 'nota/store', {'amb_ite_codigo': it['amb_ite_codigo'], 'not_descricao': html_nota(nota),
                                          'not_ordem': len(it.get('notas') or []) + 1}, f'{nome_it} / nota')
    # 2) nota do cômodo
    na = (res.get('nota_ambiente') or '').strip()
    if na and not tem_nota(amb.get('notas'), na):
        op('POST', 'nota/store', {'amb_codigo': amb['amb_codigo'], 'not_descricao': html_nota(na),
                                  'not_ordem': len(amb.get('notas') or []) + 1}, 'nota do cômodo')
    # 3) itens novos
    reg_arq = pasta / 'novos_itens.json'
    reg = ler_registro(reg_arq)
    aceitos = None  # tipos que o sistema aceita neste tipo de cômodo (outro tipo dá erro e deixa um item vazio criado)
    if res.get('novos_itens'):
        code, r = pleno.chamar('GET', f"tipoAmbienteItem?tip_amb_codigo={amb['tip_amb_codigo']}&tip_vis_codigo={d['tip_vis_codigo']}")
        if code == '200' and isinstance(r, dict) and r.get('success') and r.get('data'):
            aceitos = {x['tip_amb_ite_codigo'] for x in r['data']}
            for x in r['data']:  # o sistema ganha tipos novos com o tempo: reconhece pelo nome da lista ao vivo
                cat_low.setdefault(x['tip_amb_ite_descricao'].strip().lower(), (x['tip_amb_ite_descricao'], x['tip_amb_ite_codigo']))
    vistos = {}
    for e in res.get('novos_itens', []):
        # chave não depende da posição na lista (o agente pode tirar um item recusado e rodar de novo)
        base = f"{amb['amb_codigo']}|{e['tipo']}|{(e.get('nota') or '')[:60]}"
        vistos[base] = vistos.get(base, -1) + 1
        chave = f'{base}|{vistos[base]}'
        if chave in reg:
            pulados.append(f"novo item {e['tipo']} (já criado: {reg[chave]})")
            continue
        tipo = cat_low.get(e['tipo'].strip().lower())
        if not tipo:
            rejeitados.append((f"novo item '{e['tipo']}'", 'tipo inexistente no catálogo (padrao/tipos_itens.json)'))
            continue
        if aceitos is not None and tipo[1] not in aceitos:
            rejeitados.append((f"novo item '{e['tipo']}'", 'tipo não aceito neste cômodo pelo sistema: descreva na nota do item mais próximo ou do cômodo'))
            continue
        campos = {}
        for campo, td in TD.items():
            val = (e.get(campo) or '').strip()
            if val:
                cods, nomes = codigos(val, f"novo {e['tipo']} / {campo}")
                if cods is None:
                    campos = None
                    break
                campos[td] = (cods, nomes, val)
        if campos is None:
            continue
        ok, r = op('POST', 'ambienteItem/storeMultiple', [{'amb_ite_quantidade': int(e.get('qtd') or 1), 'amb_codigo': amb['amb_codigo'],
                   'tip_ite_codigo': tipo[1], 'tip_est_codigo': None, 'tip_vis_codigo': d['tip_vis_codigo']}], f"novo item {tipo[0]}")
        if simular:
            continue
        if not ok:
            # Às vezes o sistema cria o item e mesmo assim responde erro: procura o item criado para preencher
            # e para não criar outro ao rodar de novo.
            a_novo = next(a for a in pleno.vistoria(vis)['ambientes'] if a['amb_codigo'] == amb['amb_codigo'])
            conhecidos = set(itens) | set(ler_registro(reg_arq).values())
            orfaos = [it for it in a_novo['ambientes_itens']
                      if it['amb_ite_codigo'] not in conhecidos and it.get('tip_ite_codigo') == tipo[1]]
            if not orfaos:
                continue
            erros.pop()
            novo = max(orfaos, key=lambda it: it['amb_ite_codigo'])
            feitos.append(('200', f"novo item {tipo[0]} (o sistema deu erro, mas criou o item {novo['amb_ite_codigo']})"))
        else:
            novo = r[0]
        ite = novo['amb_ite_codigo']
        reg[chave] = ite
        registrar(reg_arq, chave, ite)
        info = {t['tip_det_codigo']: t.get('tip_det_nome') for t in (novo.get('tipo_ambiente_item') or {}).get('tipos_detalhes') or []}
        tds = list(info) + [td for td in campos if td not in info]
        linhas = []
        for o, td in enumerate(tds):
            if td == 2 and td not in campos:
                continue  # Pintura fica de fora
            cods, nomes, _ = campos.get(td, ([], [], ''))
            linha = pleno.corpo_detalhe(None, ite, tipo[1], td, info.get(td) or NOME_TD.get(td, str(td)), o, [], cods, nomes, amb_pos)
            linha['uniqId'] = f'n{ite}_{td}'
            linhas.append(linha)
            if td in campos:
                esperado[(ite, td)] = nomes
        ok, criados = op('POST', 'detalheDescricao/storeMultiple', linhas, f'novo item {tipo[0]} / detalhes')
        # como o site: marcar a opção = update com a lista completa de opções do campo
        for c in (criados or []) if ok and isinstance(criados, list) else []:
            linha = next((x for x in linhas if x['uniqId'] == c.get('uniqId') or (x['tip_det_codigo'] == c.get('tip_det_codigo'))), None)
            if linha and linha['tip_det_des_codigo_array'] and c.get('det_des_codigo'):
                corpo = {k: v for k, v in linha.items() if k != 'uniqId'}
                corpo['det_des_codigo'] = c['det_des_codigo']
                op('PUT', f"detalheDescricao/{c['det_des_codigo']}/update", corpo, f"novo item {tipo[0]} / {corpo['tipo_detalhe']} (lista de opções)")
        if (e.get('nota') or '').strip():
            op('POST', 'nota/store', {'amb_ite_codigo': ite, 'not_descricao': html_nota(e['nota']), 'not_ordem': 1}, f'novo item {tipo[0]} / nota')
    # 4) conferência
    divergencias = []
    if not simular and (esperado or notas_esperadas):
        d2 = pleno.vistoria(vis)
        a2 = next(a for a in d2['ambientes'] if a['amb_codigo'] == amb['amb_codigo'])
        atual = {}
        for it in a2['ambientes_itens']:
            for dd in it.get('detalhe_descricao') or []:
                atual[(it['amb_ite_codigo'], dd['tip_det_codigo'])] = sorted(pleno.valores(dd))
        for chave, nomes in esperado.items():
            if atual.get(chave, []) != sorted(nomes):
                divergencias.append((chave, nomes, atual.get(chave)))
        notas2 = {it['amb_ite_codigo']: [(n.get('not_descricao') or '').strip() for n in it.get('notas') or []] for it in a2['ambientes_itens']}
        for ite, alvo in notas_esperadas.items():
            if alvo not in notas2.get(ite, []):
                divergencias.append((ite, 'nota', notas2.get(ite)))
    print(f"Cômodo {amb['tipo_ambiente']['tip_amb_descricao']} (amb {amb['amb_codigo']}): gravações ok {len(feitos)} | erros {len(erros)} | "
          f"pulados {len(pulados)} | termos rejeitados {len(rejeitados)} | divergências na conferência {len(divergencias)}"
          + (' [SIMULAÇÃO]' if simular else ''))
    for x in erros:
        print('  ERRO', x)
    for x in rejeitados:
        print('  REJEITADO', x)
    for x in divergencias:
        print('  DIVERGÊNCIA', x)
    for x in pulados:
        print('  pulado:', x)
    sys.exit(1 if erros or divergencias else (2 if rejeitados else 0))


if __name__ == '__main__':
    main()
