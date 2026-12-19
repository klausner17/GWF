---
description: Inicia uma face nova do GWF, com perguntas que tiram a ambiguidade antes de criar
argument-hint: [ideia da face, opcional]
---

Você vai criar uma face nova do Watch Face Format para o repositório GWF.

Ideia inicial da pessoa: $ARGUMENTS

Antes de tudo, leia `docs/boas-praticas.md` e `docs/criar-uma-face.md`. Fale sempre em
português do Brasil, com frases simples: a pessoa está começando.

## 1. Perguntas

Pergunte só o que a ideia inicial ainda não responde. Faça as perguntas de uma vez, em
uma lista numerada curta, e ofereça opções concretas com uma sugestão sua em cada uma
(a pessoa pode responder só "pode ser a sugestão"). Cubra:

1. **Estilo e inspiração:** qual a ideia visual? Se for inspirada em algo com marca
   (filme, jogo, série), avise que a face vai ser original, sem nomes, logos ou personagens.
2. **Tipo:** analógica, digital ou as duas?
3. **Minimalista?** Se sim, terá no máximo 1 widget.
4. **Cores:** quais opções de cor (sugira 3 a 5 com nomes)? Ou a cor faz parte do tema e
   a face fica sem opções? Nesse caso, peça o motivo.
5. **Widgets:** quantos espaços, onde ficam e o que cada um mostra por padrão (passos,
   bateria, batimentos, clima…). Se houver mais de um, um aceita atalho de app.
6. **Movimento:** nada, segundos, Gyro (reage ao inclinar o braço) ou animação com pausa?
   Lembre que animação gasta bateria e que no Always On nada se mexe.
7. **Always On:** o que fica aceso (só a hora, hora e data, hora e 1 widget)?
8. **Dados na tela:** data, dia da semana, meta de passos, batimentos…
9. **Nome:** sugira 2 ou 3 nomes curtos em português, com a tradução em inglês e espanhol.
10. **Categoria:** em qual categoria do app entra (Esportivas, Minimalistas, Clássicas…)?

Se uma resposta conflitar com as boas práticas (por exemplo, 3 widgets numa face
minimalista, ou texto perto da borda), explique o porquê e proponha uma alternativa.
Se algo que a pessoa pede não existe no Watch Face Format v1 (física real, bússola),
diga e ofereça o mais próximo.

## 2. Resumo

Mostre um resumo curto da face (nome nos 3 idiomas, tipo, cores, widgets, movimento,
Always On, categoria) e espere a pessoa confirmar ou ajustar. Não crie arquivos antes
dessa confirmação.

## 3. Criar

Depois da confirmação, siga `docs/criar-uma-face.md` do passo 2 ao 6:

- pasta `faces/<id>/` com `build.gradle.kts`, `face.json`, `watchface.xml`, imagens
  geradas por script em `tools/`;
- `strings.xml` em `values/`, `values-en/` e `values-es/`, com as mesmas chaves;
- widgets via `tools/complicacoes.py`;
- `validate.py`, `build_approval.py` e `previews.js`;
- README e `docs/testar-no-relogio.md` atualizados.

## 4. Prévia

Assim que a face estiver pronta, republique a página de aprovação
(https://claude.ai/artifact/DuBHC5MS8fiKWpPjMTxHWt) e copie o `preview.png` para
`/mnt/project-files/previas/<id>.png`. Mande à pessoa o link da página e a imagem, e
explique que ela pode pedir melhorias no campo "O que mudar ou o que gostou" da face
(marcando *Ajustes*) ou respondendo na conversa, sem instalar nada. Quando ela pedir
ajustes, leia as notas da página antes de mudar a face.

Passe pelo checklist de `docs/boas-praticas.md` e diga à pessoa qual item, se algum,
ficou de fora e por quê.
