#!/usr/bin/env python3
"""Conferidor de regras especiais pedidas pelo Eduardo para uma vistoria, rodado ANTES do gravar.py.
Uso: python3 checa_regras.py <vis> <res.json> [--novo] [--sem-energia]
  --novo         imóvel novo, nunca habitado (240): Estado "Novo" em tudo; Parede, Teto, Porta e Rodapés "Pintura nova"
                 se pintados (mesmo em parte) ou "Novo" se sem pintura nenhuma (parede toda de porcelanato).
  --sem-energia  imóvel sem energia (232, 240): Funcionamento "não testado" (termo 726) em tudo o que depende de energia.
Saída 0 = ok; 3 = corrija o JSON (as mensagens dizem o quê) e rode o mesmo comando de novo.
Comando dos agentes: cat > ARQ <<'EOF' ... EOF && python3 checa_regras.py <vis> ARQ --novo --sem-energia && python3 gravar.py <vis> ARQ"""
import json, sys
import pleno

PINTAVEIS = {'parede', 'teto', 'porta, batentes e guarnições', 'rodapés', 'rodapé', 'porta'}
ELETRICOS = {'aquecedor', 'ar condicionado', 'caixa disjuntora', 'campainha', 'fogão', 'interfone', 'interruptor',
             'luminária', 'tomada', 'exaustor', 'depurador/coifa', 'forno elétrico', 'microondas', 'geladeira', 'frigobar',
             'adega climatizadora', 'cervejeira', 'lava louça', 'maquina de lavar louça', 'maquina de lavar roupa',
             'maquina de secar roupa', 'maquina lava e seca', 'persiana eletrônica integrada', 'televisão',
             'equipamento de som', 'ventilador', 'ventilador de teto', 'roteador wi-fi', 'bebedouro', 'cerca elétrica',
             'eletrodomésticos', 'chaleira eletrica', 'liquidificador'}


def main():
    vis, arq = sys.argv[1], sys.argv[2]
    novo, sem_energia = '--novo' in sys.argv, '--sem-energia' in sys.argv
    res = json.load(open(arq))
    nomes = {}
    for p in pleno.pasta_vis(vis).glob('comodo_*.json'):
        c = json.loads(p.read_text())
        if c['amb_codigo'] == res.get('amb_codigo'):
            nomes = {it['amb_ite_codigo']: it['item'] for it in c['itens']}
    erros = []

    def confere(rot, nome, e):
        n = (nome or '').strip().lower()
        est = [t.strip() for t in str(e.get('Estado') or '').split(',') if t.strip()]
        if novo and est:
            if n in PINTAVEIS and est not in (['Pintura nova'], ['Novo']):
                erros.append(f'{rot}: Estado deve ser "Pintura nova" (se pintado) ou "Novo" (veio {e.get("Estado")!r})')
            elif n not in PINTAVEIS and est != ['Novo']:
                erros.append(f'{rot}: imóvel novo, Estado deve ser "Novo" (veio {e.get("Estado")!r})')
        fun = e.get('Funcionamento')
        if sem_energia and n in ELETRICOS and fun and fun != 'não testado':
            erros.append(f'{rot}: imóvel sem energia, Funcionamento deve ser "não testado" (veio {fun!r})')

    for e in res.get('itens', []):
        cod = e.get('amb_ite_codigo')
        if cod not in nomes:
            erros.append(f'item {cod}: não está na lista de itens pendentes deste cômodo')
            continue
        confere(f'item {cod} ({nomes[cod]})', nomes[cod], e)
    for e in res.get('novos_itens', []):
        confere(f'novo item {e.get("tipo")}', e.get('tipo'), e)
    if erros:
        print(f'CORRIJA O JSON (regras especiais da vistoria {vis}) e rode o mesmo comando de novo:')
        print('\n'.join('- ' + x for x in erros))
        sys.exit(3)
    print('checa_regras: ok')


if __name__ == '__main__':
    main()
