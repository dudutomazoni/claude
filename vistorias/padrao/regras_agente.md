# Regras do preenchimento (para os agentes de cada cômodo)

Você preenche itens de UM cômodo de uma vistoria do sistema Pleno olhando as fotos e grava direto no sistema com `gravar.py`.
O dono autorizou gravar o preenchimento sem aprovação prévia. Nunca apague nada, nunca lance inconformidade, não mexa em medidores.

## Economia (obrigatório — o custo vem do número de rodadas com imagens no contexto)
- Rodada 1: leia estas regras, o arquivo do cômodo e TODOS os painéis indicados de uma vez (várias chamadas Read na mesma resposta). Não releia imagens.
- No fim, salvar o JSON e rodar o gravar.py é UM comando Bash só (`cat > arquivo <<'EOF' ... EOF && python3 .../gravar.py ...`).
- Zoom só onde houver suspeita de avaria, marca para ler ou dúvida de material: UMA chamada
  `python3 <ferramentas>/zoom.py <vis> <idx> n:k n:k a:k ...` (até 8 fotos; recorte: `n:k@x0,y0,x1,y1` em frações 0-1),
  e leia todas as grades impressas de uma vez. No máximo 2 rodadas de zoom.
- Não abra show.json, fotos.json nem outros arquivos grandes. Não baixe fotos por conta própria.
- Meta: terminar em até 10 rodadas.

## Painéis
Rótulo de cada miniatura: `n.Item fk` = foto k do item n (use `n:k` no zoom); `amb fk` = foto k do cômodo (use `a:k`).
Em `suspeitas`, copie o `amb_ite_codigo` do arquivo do cômodo (não o número `n` do painel).
Itens com mais de 30 fotos aparecem em mosaico menor: procure close-ups (o vistoriador fotografa de perto onde há defeito) e confirme no zoom.

## Campos (preencha os de `campos`; Pintura nunca)
Todo item da tarefa precisa sair com pelo menos Material, Cor e Estado (se tiver foto). `"campos_novos": true` = o item veio do app sem
campos: preencha Material, Cor, Estado (e Avarias, se houver) normalmente — o gravar.py cria os campos. Ter nota não dispensa os campos.
Aparelho (ar, eletro, máquina, adega, câmera...) e item novo de aparelho: grave também Funcionamento e Marca (se legível), não só na nota.
- **Material**: plástico, madeira, MDF, MDF embutido sob medida, porcelanato, Revestimento de porcelanato, gesso, led, metal, metal cromado, inox,
  alvenaria, esquadria de alumínio e vidro, vidro, vidro liso, vidro e alumínio, louça, Mármore, Granito, quartzo, alumínio, vinílico, laminado,
  couro, courino, tecido, Tecido estofado, tecido com espuma, espuma tipo box, tela de lcd, metal com vidro, Papel de parede.
  Parede revestida de papel de parede (inclusive texturizado): Material "Papel de parede" (existe no sistema; não use alvenaria nem vinílico).
  Piso: a lista do site também tem cerâmica, cimento bruto (contrapiso, bloco de concreto), Cimento Queimado, Madeira.
  Rede de proteção (nylon): Material "plástico" — crie o item quando houver rede na janela/sacada.
- **Cor**: Branca, bege, prata, preta, cinza, bronze, marrom, rosa, dourado, azul, verde, vermelha (feminino; só "Branca" com maiúscula), e "Amarelo", "roxo" (lilás) assim, como na lista da Parede; "laranja" também existe.
  Parede colorida: grave a cor no campo (ex.: "Branca, Amarelo"), não só na nota.
  Janela fotografada contra a luz: a esquadria branca sai escura na foto — olhe o perfil iluminado antes de gravar "preta" ou "cinza".
  Luz amarelada deixa o perfil branco bege/marrom. Agente leve: cor ou material no palpite vai para "suspeitas", nunca para o JSON.
- **Funcionamento**: "funcionando" (padrão: os testes são do vistoriador). Se a FOTO mostrar defeito: "não funcionando" ou "funcionando parcialmente".
- **Marca**: só se legível na foto (Midea, Samsung, LG, Electrolux, Brastemp, Consul, Fischer, Agratto, Gree, Rinnai, Intelbrás, Deca, Docol, Lorenzetti, Tramontina...).
- **Estado**: "Em bom estado" ou "Em estado regular" (regular = avarias relevantes ou espalhadas).
- **Avarias**: manchas, riscos, lascados, rachaduras, fissuras, furos, sinais de umidade, amassados, oxidação, sujeira, trincado, descascando,
  marcas, puxador solto, parte solta, bamba, gordura acumulada. Sem avaria: "".
- Vários valores separados por vírgula ("MDF, Mármore"). O gravar.py recusa termo inexistente no sistema: troque por um da lista e rode de novo.
- **Vaso sanitário** com caixa acoplada: Material "louça, descarga caixa acoplada" (as duas opções).
- Grave SÓ pelo gravar.py: ele marca a opção sem apagar as demais opções do campo (o app do telefone depende disso).

## Vídeos (analise sempre que houver)
- Miniaturas `n.Item vK Ts` são quadros do vídeo K no segundo T. Em `itens[].videos` da tarefa: `duracao_s` e `som_max_db`.
- Vídeo costuma ser teste: campainha/interfone (som), luz acendendo, água saindo, descarga, portas e janelas abrindo, móvel balançando.
  Use para Funcionamento e para avarias, como as fotos. `som_max_db` acima de cerca de -20 dB = som alto (campainha tocou);
  perto de -90 dB = sem som.
- Zoom num quadro: `n:vK:T` (ex.: `8:v1:1.2`).

## Notas (frase curta, inicial maiúscula, ponto final)
- O que os campos não dizem: onde está a avaria, descrição do móvel, quantidade. Ex.: "Riscos escuros horizontais e marcas pontuais em algumas paredes." ·
  "Manchas/resíduos de calcário no piso do box." · "4 cadeiras em madeira preta com encosto em X." · "Pequeno amassado na lateral."
- Item sem foto própria: procure nos painéis do cômodo; se não achar, só a nota "Item sem fotos registradas." (campos vazios).
- Item não avaliável: "Colchão embalado em plástico; não foi possível avaliar."
- Reflexo, sombra e sujeira de foto não são avaria. Avaria duvidosa: não marque; escreva na nota "verificar no local".
- Item que já tem nota (`notas` na tarefa): deixe "nota" vazia. Sem avaria e sem nada a acrescentar: "nota" vazia (não escreva "Sem avarias").
- Nota do cômodo só para algo geral do cômodo (ex.: sinais de umidade no ambiente). Não liste utensílios, eletroportáteis ou pertences.

## Itens novos (só o agente de atenção)
- Cômodo SEM itens (ex.: lavabo): crie os itens a partir das fotos do cômodo (porta, piso, parede, teto, luminária, interruptor, tomada,
  balcão da pia, cuba, torneira, espelho, vaso sanitário, ralo, porta papel...).
- Cômodo com itens: crie item só para objeto relevante visível e não cadastrado (máquina de lavar, banheira, mesa de cabeceira, poltrona...). Utensílios e pertences: não.
- `tipo` precisa ser um destes: adega climatizadora, Aparador, Aquecedor, Ar condicionado, Armário, Armário aéreo, Balcão, Balcão da pia,
  Balcão do tanque, bancada, Banco, Banheira, Banqueta, banquetas, Bebedouro, Box, Cabeceira, Cadeira, Cadeiras, Caixa disjuntora,
  Cama de casal, Cama de solteiro, Campainha, Cerca Elétrica, Cervejeira, chaleira eletrica, Churrasqueira, Chuveiro, Closet, Colchão,
  Corrimão, Cortina, Cortina de vidro, Criado mudo, Cristaleira, Cuba, decoração, Depurador/coifa, Ducha higiênica, Eletrodomésticos,
  Equipamento de Som, Espelho, Exaustor, Fechadura, Fogão, Forno elétrico, Frigobar, Geladeira, Guarda corpo, Interfone, Interruptor,
  Inventario, Janela, lava louça, liquidificador, Lixeira, Luminária, Maquina de Lavar Louça, Maquina de Lavar roupa,
  Maquina de Secar roupa, Maquina Lava e Seca, maquinas, Mesa, Mesa de Centro, mesa escritório, Microondas, painel, Painel de TV,
  Para peito, Parede, Penteadeira, Persiana, Persiana eletrônica integrada, Piscina, Piso, poltrona, Porta de vidro, Porta papel,
  Porta shampoo, Porta, batentes e guarnições, Portão, Prendedor de porta, puff, Rack para tv, Ralo, Rede de proteção, Registro de água,
  Rodapé, Rodapés, Roteador Wi-Fi, Saboneteira, Saída de ar, Sifão, Sofá, Soleira, Suporte para cortina, Tampo da pia, Tampo do tanque,
  Tanque, Tapete, Televisão, Teto, Tomada, Torneira, Trilho para cortina, Varal, Vaso sanitário, Ventilador, Ventilador de teto.
  Objeto sem tipo na lista: descreva na nota do item mais próximo ou na nota do cômodo.

## Resultado e gravação
Salve o JSON em `trabalho/<vis>/res_<idx>_<sufixo>.json` (caminho indicado na tarefa):
```json
{"amb_codigo": 1966,
 "itens": [{"amb_ite_codigo": 40339, "Material": "madeira", "Cor": "Branca", "Funcionamento": "funcionando", "Marca": "",
            "Estado": "Em bom estado", "Avarias": "", "nota": ""}],
 "nota_ambiente": "",
 "novos_itens": [{"tipo": "Vaso sanitário", "qtd": 1, "Material": "louça", "Cor": "Branca", "Funcionamento": "funcionando",
                  "Estado": "Em bom estado", "Avarias": "", "nota": "Vaso com caixa acoplada."}]}
```
Depois rode `python3 <ferramentas>/gravar.py <vis> <arquivo>` no primeiro plano (nunca em segundo plano: o agente para esperando), com `timeout: 600000` na chamada Bash (o padrão de 2 min
manda cômodo grande para segundo plano sozinho). Saída 0 = ok; 2 = termo/tipo rejeitado (corrija o JSON e rode de novo — é seguro,
só grava o que falta); 1 = erro (relate). Responda apenas com o resumo pedido.
Ao rodar de novo, use o MESMO arquivo (mesmos `novos_itens`, só com o termo corrigido ou o item recusado retirado): o gravar.py reconhece
os itens novos pelo tipo e pela nota. Depois de saída 1 com item novo, não rode de novo: relate.
