# Ferramentas de vistoria (Pleno)

| Arquivo | O que faz |
|---|---|
| `ferramentas/login.js` | Login no portal (Playwright/Chromium) e captura do token da API. Chamado sozinho pelo `pleno.py` em 401. |
| `ferramentas/pleno.py` | Cliente da API: token, relogin automático, retry, cache da lista de termos. |
| `ferramentas/preparar.py <vis>` | Lê a vistoria, separa itens pendentes por cômodo, classifica padrão/atenção, baixa miniaturas e monta painéis. Somente leitura. |
| `ferramentas/zoom.py <vis> <idx> n:k ...` | Foto original em grade 2x2 (até 4 por imagem), com recorte opcional `n:k@x0,y0,x1,y1`. |
| `ferramentas/gravar.py <vis> <res.json>` | Grava um cômodo (detalhes, campos que faltam, notas, itens novos) e confere relendo do sistema. `--simular` não grava. Ajustes pedidos pelo Eduardo (com `--sobrescrever`): `"nota_trocar"` edita a nota que o item já tem; `"limpar": ["Avarias"]` esvazia um campo. |
| `ferramentas/checa_regras.py <vis> <res.json> [--novo] [--sem-energia] [--sem-sujeira]` | Trava rodada antes do `gravar.py` quando o Eduardo pede regras especiais (imóvel novo: Estado "Novo"/"Pintura nova"; sem energia: "não testado"; imóvel que vai ser limpo: nada de sujeira em Avarias e notas). Saída 3 = agente corrige o JSON. |
| `ferramentas/status.py <vis>` | Situação por cômodo direto do sistema; `--detalhe` lista os valores. |
| `ferramentas/sem_energia.py <vis> [--simular]` | Imóvel sem energia avisado depois do preenchimento: troca **só** o Funcionamento dos itens elétricos já preenchidos para "não testado" (gravar.py `--sobrescrever`, um JSON por cômodo só com esse campo). Precisa do ok do Eduardo. |
| `ferramentas/reparar_opcoes.py <vis> --data AAAA-MM-DD` | Regrava (mesmos valores) campos gravados sem a lista de opções, para o app voltar a mostrar as opções. |
| `ferramentas/workflow_preencher.js` | Workflow: um cômodo por vez, leve + forte em paralelo, reavaliação dos suspeitos. |
| `padrao/regras_agente.md` | Regras e vocabulário curtos para os agentes. |
| `padrao/classes_itens.json` | Itens "padrão" (modelo leve). O resto é "atenção". |
| `padrao/tipos_itens.json` | Catálogo nome → código dos tipos de item (para criar itens novos). |

`trabalho/` (ignorado pelo git) guarda token, painéis, fotos e logs (`trabalho/<vis>/gravacao.jsonl`).

## Rotas da API (mesmas do site; testadas em 09/10/2026)
Endereço base: `https://api-vistorias.sistemaspleno.com/` desde 19/11/2026 (antes `https://api.sistemaspleno.com/api/vistoria/`; as rotas
abaixo não mudaram). O `login.js` captura o token no endereço que o site estiver usando e grava esse endereço em `trabalho/api_base.txt`.
| Ação | Rota |
|---|---|
| Ler vistoria completa | `GET vistoria/{vis}/show` |
| Ler um item | `GET ambienteItem/{id}/show` |
| Termos aceitos (todos) | `GET tipoDetalheDescricao` |
| Opções de um campo para um tipo de item (como o site) | `GET tipoDetalheDescricao?tip_det_codigo=&modelo=false&preferir_com_grupo=true&tip_amb_ite_codigo=` (a antiga `tipoDetalheRelacao` saiu na atualização de out/2026) |
| Tipos de item de um tipo de cômodo | `GET tipoAmbienteItem?tip_amb_codigo=&tip_vis_codigo=` |
| Gravar valor de um campo | `PUT detalheDescricao/{det_des_codigo}/update` com o corpo do site (capturado em 22/10/2026): `{det_des_codigo, amb_ite_codigo, cha_codigo:"", med_codigo:"", det_des_ordem, det_des_mod_padrao, tip_det_codigo, tipo_detalhe, tipos_detalhes_descricoes:[valores atuais], startOpen:"", tip_det_des_codigo_array:[códigos marcados], descricoes:[LISTA COMPLETA de opções {tip_det_des_codigo, tip_det_descricao}], path:"ambientes.N.itens", tipoValue:<tip_amb_ite_codigo>, tipoLabel:"tip_amb_ite_codigo"}` — sem `descricoes` o app do telefone fica sem opções. Montado por `pleno.corpo_detalhe`. |
| Criar campo que falta no item | `POST detalheDescricao/store` (mesmo corpo, `det_des_codigo` vazio) e em seguida o PUT acima |
| Criar item | `POST ambienteItem/storeMultiple` `[{amb_ite_quantidade, amb_codigo, tip_ite_codigo, tip_est_codigo:null, tip_vis_codigo}]` |
| Criar campos do item novo (já com valores) | `POST detalheDescricao/storeMultiple` `[{...corpo do site..., uniqId}]` e depois o PUT de cada campo marcado |
| Vídeos | `videos[].path` (mp4) em itens e cômodos; quadros e som extraídos com ffmpeg pelo `preparar.py` |
| Nota de item / de cômodo | `POST nota/store` `{amb_ite_codigo | amb_codigo, not_descricao:"<p>texto</p>", not_ordem}` |
| Editar texto de nota (só com ok; achado no código do site em 17/12/2026) | `PUT nota/{not_codigo}/update` `{not_descricao:"<p>texto</p>"}` (`gravar.py`, `"nota_trocar"`) |
| Esvaziar campo (só com ok) | o mesmo `PUT detalheDescricao/{id}/update` com `tip_det_des_codigo_array: []` e a lista completa em `descricoes` (`gravar.py`, `"limpar"`) |
| Apagar item (só com ok) | `DELETE ambienteItem/{id}/destroy` |
| Dados gerais da vistoria (só com ok) | `PUT vistoria/{vis}/update` com só os campos a mudar (ex.: `vis_observacoes`) |
| Inconformidade (só com ok) | `POST inconformidade/store` |

Medidores são salvos pelo botão "Salvar" da tela (`PUT vistoria/{vis}/update` com o formulário inteiro): **não automatizado**.
Códigos de campo: Material 1, Pintura 2, Cor 3, Funcionamento 4, Marca 5, Estado 6, Avarias 7.

## Lições do sistema (juntadas em 03/11/2026 das conversas de cada vistoria)
- Item novo de tipo **sem ligação com o tipo de cômodo**: o `ambienteItem/storeMultiple` responde erro mas às vezes cria o item
  (ex.: decoração, Maquina Lava e Seca na área de serviço, Rodapés/Guarda corpo/Chuveiro na área externa, Área Técnica). O `gravar.py`
  confere `tipoAmbienteItem` antes e, se mesmo assim der erro, localiza o item criado em vez de criar outro.
- Recusas vistas em out/2026 (Quarto sem Cabeceira/Criado mudo, Sala sem banquetas, Área de serviço sem Maquina Lava e Seca) já não
  valem: em 03/11/2026 todos os tipos de cômodo aceitam os 109 tipos de item. O `gravar.py` confere a lista ao vivo antes de criar.
  O que não puder ser item vai na nota do cômodo.
- Cômodos integrados (sala/cozinha/sacada): o agente tende a criar de novo objetos do cômodo vizinho (ex.: cortina) — conferir.
- Nunca apagar itens vazios ou repetidos que sobraram: o Eduardo ajusta manualmente (ou dá o ok para apagar).
- "Pintura nova" / "Pintura usada" não existem no campo Pintura (que só tem tipos de tinta: Acrílico, Esmalte...): são opções do
  campo **Estado** de Parede, Teto, Porta e Rodapés. Quando o Eduardo disser que a pintura é nova, grave Estado "Pintura nova" e marque
  as avarias normalmente (226).
- Baixar a vistoria no app mostra só as opções marcadas, mesmo sem nenhum preenchimento nosso (teste com a 214 em 27/10/2026): é do app.
- Arquivo do agente leve (`res_<idx>_padrao.json`): o `gravar.py` recusa item que não é da classe padrão e itens novos (na 238 um
  leve gravou por engano no Elevador, item de atenção, e o forte já não pôde corrigir sem ok).
- Vários agentes criando itens ao mesmo tempo: o registro `novos_itens.json` é gravado com trava (sem ela um agente podia apagar o
  registro do outro, e o item sairia duplicado quando o outro rodasse de novo).
- Pedido especial do Eduardo (imóvel novo, sem energia...): escreva as regras num `trabalho/<vis>/regras_<vis>.md` curto, que os
  agentes leem na rodada 1, e ponha `checa_regras.py` no comando de gravação deles. Na 240 a trava pegou agentes leves gravando
  "funcionando" em tomada/interruptor. Parede toda revestida (porcelanato, sem pintura) fica "Novo", não "Pintura nova".
- "Acrílico" (termo da lista de Pintura) é aceito pelo `gravar.py` no Material: na 240 uma banheira saiu "Acrílico" e outra "plástico".
- Imóvel sem energia avisado **depois** do preenchimento (248): `sem_energia.py <vis>` troca só o Funcionamento dos elétricos
  já gravados (rode antes com `--simular`); para os agentes que ainda vão gravar, `regras_<vis>.md` + `checa_regras.py --sem-energia`.
- Limite de uso de 5 h: com ~20 agentes fortes em paralelo ele estourou duas vezes na 238. O que já foi gravado fica no sistema; depois
  do reinício retome cada agente com SendMessage (continua com o contexto) e confira os `res_*.json` com `gravar.py --simular`
  (tudo "pulado" = já gravado).

## Histórico
- 189 (One Tower 3701, saída): comparativo entrada × saída com planilha; finalizada pela equipe.
- 190 (Brava Garden 1303 A, saída): 132 itens preenchidos e conferidos (processo antigo, ~2,2 M tokens novos e ~209 M relidos em cache);
  usada como piloto do processo novo nos itens que vieram sem campos; opções regravadas com a lista completa em 22/10.
- 191 (Riviera Concept 1901, saída): 8 cômodos, 138 itens; lavabo criado do zero (14 itens); 3 itens sem foto só com nota.
- 192 (Alameda Jardins 2004): 12 cômodos, 175 itens, 11 sem foto (só nota). Pendências com ok do Eduardo: 2 itens vazios na Sala,
  Janela duplicada na Área de serviço (ele ajusta manualmente).
- 193 (Brava Breeze 702, entrada): 153 itens.
- 194 (Marinas Residence 3301, entrada): 15 cômodos, 267 itens (37 novos, inclusive Área Técnica e lavabo sem itens); 7 sem foto só com nota.
- 195 (Porto Primavera 101, saída, 14/10): 12 cômodos, 182 itens; ficaram 3 itens vazios repetidos (41918, 41919, 41920) e a nota de
  cômodo 1432 dizendo que não foi possível cadastrar: apagar só com ok.
- 196 (Ed San Martin 921, entrada): 63 itens, 0 erros.
- 205 (Ed Roma 803, entrada): 138 itens e 5 novos; tomada e porta papel do banheiro 6 (sem fotos) e colchão do quarto 8 (coberto) só com nota.
- 209 (Ed. Amanda Carolina 103, 21/10): 112 de 113 itens, 9 criados na Área externa e na Área de serviço; a tomada do corredor não
  aparece em nenhuma foto. (Depois foi baixada e reenviada pelo app, o que recria os campos e apaga o rastro das gravações.)
- 210 (Casa Rua Mata Atlântica 5243, entrada): 93 itens (17 criados: Escada, Depósito e Área externa vieram sem itens); ~1,4 M tokens.
- 212 (Ed La Salle 201, entrada, 26/10): 11 cômodos, 185 itens, 182 preenchidos, 3 sem foto só com nota.
- 214 (Império das Ondas 2402, saída, 27/10): 213 itens; lavabo criado do zero (17 itens), 3 novos (persiana, 2 duchas higiênicas).
- 219 (Ed Paris 1101 Bloco B, entrada, 28–29/10): 171 itens, 7 novos (4 na garagem, que veio sem itens), 848 gravações sem erro;
  2 colchões cobertos pela roupa de cama só com nota. Nesta data o portal trocou o botão de login para "Entrar".
- 223 (Porto Rotterdam 601, entrada, 04/11): 13 cômodos, 207 itens (6 criados na Área Técnica, que veio sem itens), 206 preenchidos,
  0 erros; tomada do banheiro 5 sem foto só com nota. O Material de Parede no site só lista Alvenaria, alvenaria com azulejos,
  drywall, gesso e Madeira; para papel de parede existe o termo "Papel de parede" (agora no vocabulário dos agentes).
- 224 (Res Maria Regina Vanzo 1701, entrada, 05/11): 14 cômodos, 260 itens, 258 preenchidos, 1220 gravações sem erro; 9 criados
  (8 na Área Técnica, que veio sem itens, e um prendedor de porta no quarto 13); tomada do quarto 5 e saboneteira do banheiro 6 sem
  foto, só com nota. Bidê (sem tipo no sistema) descrito na nota do vaso nos banheiros 12 e 14; tapete de sisal gravado como "tecido".
- 225 (Residencial Dona Anna 1101, 05/11): 9 cômodos, 152 itens (a Sala já veio preenchida, menos a decoração), 149 preenchidos,
  612 gravações sem erro; 2 criados (criado-mudo no quarto 8, porta shampoo de mármore no banheiro 9). Interruptor e armário aéreo
  da área de serviço e espelho do quarto 6 sem foto, só com nota. Janelas brancas contra a luz tinham saído "preta"/"cinza":
  trocadas para "Branca" com ok do Eduardo (a da cozinha é preta de verdade; a da sacada é cortina de vidro prata).
- 226 (Kitnet, entrada, 10/11): 3 cômodos, 48 itens, 47 preenchidos, 0 erros; Parede e Teto da Sala e da Cozinha com Estado
  "Pintura nova" a pedido do Eduardo. Persiana da Sala sem foto, só com nota. Marca Tivah do ar da Sala não existe na lista do sistema.
- 104 (Platinum Home 304, 11/11): 7 cômodos, 88 itens preenchidos, 0 erros; lavabo criado do zero (13 itens). Na primeira leitura o
  sistema respondeu "Estamos preparando sua vistoria" (vistoria antiga sendo reaberta); tentar de novo segundos depois funcionou.
- 228 (Kitnet 201, entrada, 16/11): 3 cômodos, 51 itens preenchidos, 231 gravações sem erro, nenhum item novo. Registro de água do
  banheiro sem foto própria (avaliado pelas fotos da parede); janelas contra a luz conferidas no zoom (Sala/Cozinha Branca, Banheiro prata).
- 229 (Kitnet 302, entrada, 16/11): 3 cômodos, 45 itens preenchidos, 205 gravações sem erro, nenhum item novo. Organizador de
  plástico transparente do banheiro (Armário aéreo) ficou sem Cor (não há "transparente" na lista; descrito na nota).
- 230 (Lagorne Residence 101, entrada, 16/11): 8 cômodos, 112 itens, 111 preenchidos, 513 gravações sem erro; 2 criados (interfone
  na Sala, máquina de lavar roupa na Área de serviço). Interruptor da cozinha sem foto, só com nota. Marca Chamalux do cooktop não
  existe na lista do sistema; teto de policarbonato da área de serviço gravado como "plástico, alumínio" (não há policarbonato).
  Janelas dos banheiros são basculantes de vidro sem moldura com ferragens pretas (Cor "preta" correta).
- 231 (Uranus 902, entrada, 17/11): 11 cômodos, 124 itens, 115 preenchidos, 549 gravações sem erro; 6 criados (5 na Área Técnica,
  que veio sem itens, e uma torneira de parede na Cozinha). 8 luminárias ausentes (só ponto de luz/bocal no teto): campos vazios, só
  nota. Ralo da área de serviço sem foto, só com nota. Banheira de hidromassagem gravada como "plástico" (não há acrílico na lista).
  Cômodos rodados com o Agent tool (sem Workflow), vários em paralelo, sem conflito de login.
- 232 (Ed Espanha 202, entrada, 18/11): 8 cômodos, 102 itens, 96 preenchidos, 436 gravações sem erro, nenhum item novo. **Imóvel sem
  energia elétrica**: a pedido do Eduardo, tudo o que depende de energia (tomadas, interruptores, luminárias, campainha, interfone,
  quadro de disjuntores, cooktop, coifa, exaustor, chuveiros elétricos) com Funcionamento "não testado" (termo 726; o gravar.py aceita,
  mesmo que a lista do campo mostre só Funcionando/parcialmente/não funcionando). 6 luminárias ausentes (só ponto de luz): campos
  vazios, só nota. Esquadrias pretas de verdade (conferidas no zoom). Rodado com o Agent tool, todos os cômodos em paralelo.
- 233 (Argos 1502, entrada, 19/11): 13 cômodos, 216 itens, 212 preenchidos, 959 gravações sem erro; 10 criados na Área Técnica, que veio
  sem itens (inclusive 4 condensadoras: conferir a quantidade no local). Tomada do banheiro 6 e porta papel dos banheiros 9, 11 e 13 sem
  foto, só com nota. Esquadrias pretas de verdade (conferidas no zoom); interruptor touch de vidro preto na Sala. Rodado com o Agent
  tool, todos os cômodos em paralelo; suspeitos dos leves reavaliados em 3 agentes fortes (3 cômodos cada).
- 234 (Ed Marco Guilhermo 903, entrada, 19/11): 8 cômodos, 139 itens, 135 preenchidos, 657 gravações sem erro; 10 criados (9 na
  Sacada, que veio sem itens, e um porta papel no banheiro 7). Neste dia a API mudou para `api-vistorias.sistemaspleno.com` (login.js e
  pleno.py ajustados). Sem foto, só com nota: interruptor da área de serviço, janela do banheiro 6, persiana do quarto 8; colchão do
  quarto 5 coberto pela colcha. Marca Comfee do ar do quarto 5 não existe na lista. Fissura na parede do banheiro 7 (acima do espelho)
  vista pelo agente leve e confirmada no zoom depois que o forte já tinha gravado a parede: acrescentada com `--sobrescrever` só em
  Avarias (vazio) + nota nova. Janela do quarto 8 em alumínio natural ("Prata"); as outras são brancas.
- 235 (Res Ambar 1402, entrada, 19/11): 10 cômodos, 174 itens, 172 preenchidos, 787 gravações sem erro; 1 criado (rede de proteção
  na Sacada). Tomadas do Corredor e do Banheiro 6 sem foto, só com nota. Porta shampoo do Banheiro 8 avaliado pelas fotos da parede
  do box (a foto do item mostra a caixa acoplada). Nesta data a API mudou para `api-vistorias.sistemaspleno.com` (login corrigido).
- 236 (Sala Comercial, saída, 23/11): 1 cômodo, 10 itens preenchidos, 51 gravações sem erro, nenhum item novo. Feita direto, sem
  agentes (cômodo pequeno). Paredes mistas (alvenaria e divisórias modulares) gravadas como "Alvenaria, drywall"; forro modular em
  placas como "gesso"; basculante de vidro sem moldura como "vidro". Ar condicionado Gree (lido no controle e no aparelho).
- 237 (Casa Rua Islândia 220, comercial, 24/11): 21 cômodos, 213 itens, 211 preenchidos, ~1000 gravações sem erro; 11 criados (8 na
  Área Superior, que veio sem itens, e luminárias de emergência nas Salas 1, 2 e 8). Tomada do Corredor e janela do Lavabo (cômodo 10)
  sem foto, só com nota. A lista de Cor da Parede no site tem Amarelo, roxo e vermelha, e a de Material do Piso tem cerâmica, cimento
  bruto, Cimento Queimado e Madeira; os agentes não sabiam e deixaram paredes amarelas/lilás só na nota (vocabulário corrigido).
  Rodado com o Agent tool, todos os cômodos em paralelo (limite de 20 agentes ao mesmo tempo); os suspeitos do leve foram passados
  ao forte do mesmo cômodo, sem agente extra.
- 238 (Vivendas do Atlântico Casa 62A, entrada, 25–26/11): 23 cômodos, 370 itens, 354 preenchidos, 1924 gravações (1 erro 520 do site,
  reparado com `reparar_opcoes.py --itens`); 47 criados (Sacadas 9 e 12, Despensa e Área externa 23 vieram sem itens; fora isso
  fechadura digital, roteador, aparador, poltronas, sofá, corrimão, painéis, prendedores de porta, luminária e quadro do lavabo).
  16 itens sem foto só com nota. Pedido "bem criterioso": os leves mandaram toda dúvida ao forte (60 itens: janelas contra a luz,
  espelhos, persianas, luminárias); cômodos grandes divididos entre 2 ou 3 fortes por grupo de painéis (paredes/pisos × móveis);
  até 3 rodadas de zoom com 12 fotos. Os 4 elevadores e as janelas (alumínio branco) conferidos entre cômodos. Marcas fora da lista:
  ThyssenKrupp (elevadores), Gallant (bicicleta), Bticino (interruptor), Renna (tomada).
- 239 (Edgar Werner 1201, 30/11): 12 cômodos, 199 itens, 193 preenchidos, 917 gravações sem erro; 13 criados (7 na Área Técnica, que
  veio sem itens; cabeceiras nos Quartos 7, 9 e 11, painel amadeirado na Sala, prendedor de porta no Quarto 11, rede de proteção no
  Quarto 9 como "plástico"). Sem foto, só com nota: espelho dos Quartos 9 e 11, saboneteira e porta shampoo dos Banheiros 10 e 12.
  Quantidade 1 no sistema e mais nas fotos (só na nota): criados-mudos do Quarto 7, banquetas da Cozinha (3), colchão e cama do Quarto 9.
  Rodado com o Agent tool (20 agentes ao mesmo tempo); suspeitos do leve passados ao forte do mesmo cômodo com SendMessage.
- 240 (One Tower 3802, entrada, 30/11): 16 cômodos, 234 itens, 233 preenchidos, 1089 gravações sem erro; 13 criados (6 prendedores
  de porta, 2 luminárias, 2 registros, ar do Quarto 13, balcão da Sala, rodapés da Área Gourmet). **Imóvel novo, nunca habitado, e sem
  energia** (pedido do Eduardo): Estado "Novo" em tudo e "Pintura nova" em parede/teto/porta/rodapé pintados; Funcionamento "não
  testado" nos elétricos, como na 232. As fotos mostram tela do interfone acesa e campainha com som no vídeo: avisado ao Eduardo.
  Espelho do Quarto 11 sem foto, só com nota. Parede do Banheiro 6 é toda de porcelanato e ficou "Pintura nova" (regra corrigida
  depois; trocar para "Novo" só com ok). Duas levas de agentes (cômodos 1–10 e 11–16), trava `checa_regras.py` antes de gravar.
- 242 (Condomínio Caledônia Casa 2B09, entrada, 02/12): 17 cômodos (4 áreas externas, piscina, deck com lagoa), 255 itens, 251
  preenchidos, 1300 gravações sem erro; 13 criados (6 na Despensa, que veio sem itens; TV na Sala, adega Philco e bebedouro ×2 na
  Cozinha, banco no Corredor 7, registros nos Banheiros 12 e 14, puff de corda no deck). Sem foto, só com nota: espelho da Cozinha,
  chuveiro do Lavabo, armário do Quarto 10; saboneteira do Banheiro 12 não identificada. Muitos tipos criados no app (Elevador, camera,
  Jardim, Deck, Lagoa, Balanço, Guarda Sol...) preenchidos normalmente. Cor "laranja" existe na lista (móveis de corda). Janela da
  Cozinha gravada "cinza" pelo leve; o forte viu branca no zoom (trocar só com ok). Agent tool: 15 leves + 5 fortes grandes primeiro;
  os outros fortes saíram com as suspeitas do leve já no prompt (sem rodada extra).
- 244 (Infinity Coast 5402, saída, 02/12): 13 cômodos, 229 itens, 228 preenchidos, ~1070 gravações sem erro; 15 criados (10 na Área
  Técnica, que veio sem itens, inclusive 4 condensadoras Electrolux; duchas higiênicas nos Banheiros 10 e 13, torneira gourmet na Sala,
  lixeira embutida na Cozinha, rede de proteção na Área de serviço). Porta papel do Lavabo 5 sem foto, só com nota. Água empoçada no
  gabinete do Banheiro 8, sob o sifão (possível vazamento). Janelas contra a luz conferidas no zoom: todas brancas. Agent tool: 12 leves
  + 8 fortes (Sala dividida em 3 por grupo de painéis), depois 7 fortes com as suspeitas do leve no prompt; suspeitas dos cômodos já
  em andamento passadas ao forte do mesmo cômodo com SendMessage. Nessa mensagem não proíba itens novos: o forte viu a rede de
  proteção e só a criou num segundo pedido.
- 245 (Camboriú Boulevard 1305, entrada, 04/12): 9 cômodos, 113 itens preenchidos, 502 gravações sem erro; 5 criados (saída de ar
  na Cozinha; registro e sifão nos Banheiros 7 e 9). Apartamento vazio; nota na Área de serviço, a pedido do Eduardo: sem tubulação para secadora. Esquadrias pretas de verdade (janelas dos quartos e banheiros,
  porta da sacada, guarda-corpo, box), conferidas no zoom. Dois ralos em cada banheiro (grelha branca fora do box e ralo oculto preto
  dentro), anotado na nota. Portas ainda com filme plástico. Agent tool: 9 leves + 9 fortes; 7 suspeitas do leve passadas ao forte do
  mesmo cômodo com SendMessage. O leve do Banheiro 7 mandou o código errado da janela (o forte percebeu) e o forte do Banheiro 9 rodou
  o gravar.py em segundo plano e parou esperando: regras dos agentes ajustadas.
- 246 (Torres da Brava 2904 Torre Sirena, entrada, 04/12): 11 cômodos, 164 itens preenchidos, ~760 gravações sem erro; 7 criados
  (6 na Área Técnica, que veio sem itens, sem condensadora nas fotos, só a tubulação; rodapés na Área de serviço). **Apartamento novo
  e mobiliado** (pedido do Eduardo): Estado "Novo" em tudo e "Pintura nova" em todas as paredes e tetos (`regras_246.md` +
  `checa_regras.py --novo`). Esquadrias de alumínio bronze (marrom bem escuro) no apartamento todo, conferidas no zoom; janelas dos
  Quartos 7 e 9, do Banheiro 10 e a persiana do Quarto 7 saíram "preta" (trocar só com ok). Persianas sem foto própria avaliadas
  pela caixa sobre a janela. Agent tool: 11 fortes + 10 leves. **Lições:** (1) `SendMessage` para um agente que está rodando um
  comando joga esse comando para segundo plano, e o agente para esperando (provável causa do caso da 245); mande as suspeitas de
  preferência a fortes que já terminaram (eles retomam com o contexto). (2) O Bash corta em 2 min: o gravar.py da Cozinha
  (82 gravações) foi para segundo plano sozinho; regra dos agentes agora pede `timeout: 600000`. (3) Anote o agentId de cada
  cômodo ao lançar: aqui 3 suspeitas foram para o forte de outro cômodo (deu certo porque a mensagem tinha códigos e caminhos completos).
- 247 (Ed Ilha do Coral 109, entrada, 04/12): 7 cômodos, 103 itens preenchidos, 508 gravações sem erro; 4 criados (refletor, torneira
  e ralo na Área externa; registro no Banheiro). Interruptor da Cozinha sem foto própria, achado na foto do balcão da pia. Marca
  Telemaster do interfone não existe na lista. Vidro da janela do Banheiro trincado. Armários da Cozinha em MDF amadeirado bem claro
  (branco-acinzentado) gravados "Branca", com nota. Agent tool: 6 leves + 8 fortes (Sala em 2: estrutura × móveis); 4 suspeitas do
  leve passadas por SendMessage ao forte do mesmo cômodo ainda rodando: no Banheiro o gravar.py foi para segundo plano (lição 1 da
  246), e o agente continuou sozinho quando a gravação terminou.
- 248 (Ed Rio Grande do Sul, entrada, 09/12): 8 cômodos, 138 itens, 137 preenchidos, 676 gravações sem erro; 3 criados (painel de TV
  amadeirado na Sala, guarda-corpo de vidro e alumínio na Sacada, ar condicionado portátil De'Longhi guardado no gabinete da mesa do
  Quarto 5: conferir se é do imóvel). Interruptor da Área de serviço sem foto, só com nota. **Imóvel sem energia**, avisado pelo Eduardo
  depois que os agentes já tinham gravado: 32 elétricos trocados para "não testado" com o `sem_energia.py` (novo). Tomada da Cozinha
  sem placa, com fios aparentes; soleira do Banheiro 6 trincada; espelho do Banheiro 6 com oxidação na borda; pintura descascando nas
  molduras (boiserie) das paredes da Sala. Banquetas da Cozinha: 2 nas fotos, quantidade 1 no sistema (só na nota). Agent tool: 8 leves
  + 9 fortes (Sala em 2: estrutura × parede/teto); 11 suspeitas dos leves passadas por SendMessage ao forte do mesmo cômodo já parado.
- 249 (Infinity Coast 1902, saída, 09/12): 14 cômodos, 237 itens, 233 preenchidos, 1101 gravações sem erro; 11 criados (6 na Área
  Técnica, que veio sem itens, sem condensadora nem teto nas fotos; cuba, torneira e painel amadeirado no balcão/parede da Sala;
  registros nos Banheiros 12 e 14). Sem foto, só com nota: ralo da Cozinha, janela do Banheiro 6, porta papel dos Banheiros 10 e 12.
  Para trocar só com ok: janela da Despensa gravada "marrom" pelo leve por palpite (o forte viu branca); espelho do Banheiro 6
  "preta"/"Em bom estado" (moldura espelhada, borda de baixo descascada e lascada; Avarias e nota, que estavam vazias, gravadas sem
  `--sobrescrever`). Pontos com aspecto de mofo: persianas da Cozinha e da Área de serviço, voal da Sala, tetos da Área de serviço e
  do Banheiro 12. Interfone também na parede da Cozinha (não criado: já existe na Sala). Agent tool: 13 leves + 17 fortes (Sala em 3:
  estrutura × parede/teto × móveis; Cozinha em 2); 7 suspeitas dos leves, 2 no prompt do forte lançado depois e 5 por SendMessage a
  fortes já parados (todas resolvidas sem rodada extra).
- 250 (Phoenix Tower, mobiliado, 11/12): 13 cômodos, 236 itens, 230 preenchidos, ~1110 gravações sem erro; 19 criados (11 na Área
  Técnica, que veio sem itens: 4 condensadoras com marca LG lida em uma só, aquecedor a gás Rinnai, guarda-corpo, 3 saídas de ar...;
  puff de couro na Sala; prendedores de porta no Quarto 7 e nos Banheiros 6 e 13; registros nos Banheiros 8, 10 e 13; sifão no
  Banheiro 10). O Eduardo confirmou que as bancadas são de mármore: Material do Balcão da pia dos Banheiros 6, 8, 10 e 13
  (agentes tinham gravado quartzo/porcelanato) trocado com `gravar.py --sobrescrever`, só esse campo. Sem foto, só com nota: televisões dos Quartos 7 e 9 (nas fotos o painel aparece sem TV), ducha, saboneteira e porta
  shampoo do Banheiro 10, interruptor do Closet. Janelas contra a luz conferidas no zoom: todas brancas. A observação geral da
  vistoria veio do app com texto de teste ("qweqwe ... 213213123123 ..."): avisado ao Eduardo, não mexido. Agent tool: 12 leves +
  18 fortes (Sala em 3, Cozinha e Quartos 7 e 9 em 2); 1ª leva 12 leves + 8 fortes, 2ª leva 10 fortes com as suspeitas do leve no
  prompt; suspeitas de Sala, Cozinha e Área de serviço por SendMessage aos fortes já parados. **Lição:** o forte de estrutura (sem
  permissão para criar itens) viu um prendedor de porta que o forte de móveis não criou; peça "objetos não cadastrados vistos" no
  resumo dos fortes divididos e crie depois por SendMessage a quem viu.
- 251 (Infinity Coast 5402, entrada, ajustes em 17/12): a pedido do Eduardo, os 4 ares (Sala, Quartos 8, 10 e 12) "Em bom estado"
  com a nota "Split com controle remoto. Limpeza foi realizada." (o do Quarto 12 tinha "Gotejamento": Avarias esvaziado);
  fogão sem os estalos ("Cooktop a gás de 5 bocas."). Cadeiras e sofá da Sala **higienizados**: as manchas grandes eram tecido
  úmido da higienização (bordas irregulares); notas com "Higienização foi realizada"; sofá passou a "Em bom estado" com só o que
  é avaria de verdade (fio solto na costura, pontinhos escuros no braço); cadeiras bege trocaram "manchas" por "riscos" (couro
  das costas). Notas editadas com `nota_trocar` (antes o gravar.py só sabia acrescentar outra nota).
- 255 (Brava Valley 1402 Bloco A, entrada, 18/12): 8 cômodos, 147 itens, 145 preenchidos, ~660 gravações sem erro; 6 criados (fechadura
  digital e painel de TV ripado na Sala; janela preta, 2 saídas de ar e rodapés na Cozinha; saída de ar na Sacada). Ralo do Lavabo e
  persiana do Quarto 7 sem foto, só com nota. **Imóvel vai ser limpo** (pedido do Eduardo, que põe isso no resumo): nada de sujeira
  nos itens — `regras_255.md` + `checa_regras.py --sem-sujeira` (novo); conferido no fim com `status.py --detalhe`, nenhuma menção.
  Esquadrias pretas de verdade (conferidas no zoom). Cortina/trilho da Cozinha são os mesmos da Sala (não criados). Geladeira
  marcou 23 °C (Funcionamento vazio, nota para conferir). Agent tool: 8 leves + 10 fortes (Sala e Cozinha em 2: estrutura × móveis);
  suspeitas dos leves e objetos vistos pelos fortes de estrutura passados por SendMessage aos fortes já parados.
- 256 (One Tower 2101, entrada, 21/12): 15 cômodos, 329 itens, 323 preenchidos, ~1610 gravações sem erro; 16 criados (fechadura
  digital, caixas de som no forro e torneira gourmet na Sala; triturador InSinkErator como "Eletrodomésticos" na Cozinha; roteador no
  Corredor; registros nos Banheiros e na Área de serviço; sifões nos Banheiros 9 e 15; prendedores de porta nos Quartos 8, 10 e 12).
  Sem foto, só com nota: tomadas do Lavabo, do Corredor e do Quarto 8; colchões da Dependência e do Quarto 8 cobertos pela roupa de
  cama; churrasqueira da Sala coberta pela capa. Janelas contra a luz conferidas no zoom: todas brancas. Banheira de hidromassagem do
  Banheiro 13 gravada "plástico" (acrílico na nota). Agent tool: 15 leves + 15 fortes (Sala em 4, Cozinha e Quartos 10, 12 e 14 em 2),
  1ª leva 15 leves + 5 fortes de estrutura, os outros fortes com as suspeitas do leve no prompt; objetos vistos pelos fortes de
  estrutura criados por SendMessage aos fortes já parados. Aparelhos que vieram do app sem campos (ar e lava-louça da Cozinha, lava e
  seca, adega, câmera) ficaram sem Funcionamento/Marca: completados no fim; `preparar.py` passou a pedir esses campos para aparelhos.
- 257 (Casa Chácara Flora, 22/12): 23 cômodos (Área Técnica e Pergolado vieram sem itens), 347 itens, 339 preenchidos, ~1500
  gravações sem erro; 40 criados (9 na Área Técnica: filtro/bomba da piscina como "maquinas", bomba de calor, registros, quadro; 4 no
  Pergolado; área gourmet com armário aéreo, cuba, torneira, caixas de som, roteador e prendedores; rodapés com grega e guarda-corpos
  de ferro e de vidro na Sala; porta, prendedor e porta de vidro na Cozinha). **Notas do Eduardo** com nomes de acabamento (piso
  "Porcelanato Acrópole", rack "chateou blanc, fábrica klainer, pedra amazonita", escada "Piso Travertino", cinema "Porcelanato
  líquido", fogão e portão "não funciona"): **nunca apagar nem trocar** (pedido dele no meio do trabalho) — os campos seguiram o que
  ele escreveu (Travertino, "MDF, Mármore", "não funcionando"...) e o que o agente queria dizer a mais entrou como nota NOVA
  (JSON só com "nota", `gravar.py --sobrescrever`, que acrescenta). Pisos iguais ao da Sala (Cozinha, Corredor, Área de serviço)
  ganharam a nota "Porcelanato Acrópole, o mesmo piso da Sala." só depois de comparados lado a lado no zoom com 2 fotos de
  referência (`regras_257.md`); os parecidos (Banheiros 12 e 16) ficaram sem o nome. Sem foto, só com nota: tomadas/interruptor
  da frente, Corredor e Banheiro 8, aquecedor da Área de serviço, TV do Quarto 15, porta papel do Banheiro 16; colchões cobertos.
  Marcas fora da lista (Nautilus, Calixa, Tuboar, Elber, Margirius, Albacete) só na nota. Observação geral com texto de teste: não
  mexida. Agent tool: 21 leves + ~30 fortes (Sala em 3, Área externa dos fundos em 4, Cozinha, frente, Quarto 13 e Sacada 17 em 2).
