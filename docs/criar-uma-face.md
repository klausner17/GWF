# Criar uma face nova

Passo a passo para criar uma face do GWF. Antes, leia as
[boas práticas](boas-praticas.md): elas dizem *o que* toda face precisa ter. Este guia diz
*como* fazer.

> **Atalho no Claude Code:** digite `/nova-face` (com uma ideia opcional, como
> `/nova-face relógio de areia minimalista`). O Claude faz as perguntas que faltam para
> tirar a ambiguidade, mostra um resumo para você confirmar e cria a face seguindo este
> guia.

## 1. Defina a face antes de desenhar

Responda (o comando `/nova-face` pergunta isto):

| Pergunta | Exemplos |
| --- | --- |
| Ideia e inspiração | "pôr do sol neon", "neobrutalismo", "criatura viva" |
| Analógica ou digital | ponteiros, números, ou os dois |
| Minimalista? | sim = no máximo 1 widget |
| Cores | lista de opções de cor, ou "não, porque foge do tema" |
| Widgets | quantos, onde, e qual o padrão de cada um (passos, bateria, coração…) |
| Movimento | nenhum, segundos, Gyro (inclinar o braço), animação com pausa |
| Always On | o que fica aceso: só a hora? hora e data? |
| Dados | data, passos, bateria, batimentos, meta de passos… |
| Nome | uma palavra nossa, sem marcas, com tradução para inglês e espanhol |
| Categoria | Esportivas, Minimalistas, Clássicas… (vai no `face.json`) |

## 2. Crie a pasta

O id da face é o nome em minúsculas, sem acento (`mare`, `codigo`).

```sh
cp -r faces/pulso faces/<id>
```

Depois troque:

- `faces/<id>/build.gradle.kts`: o `namespace` e o `applicationId` para `io.github.gwf.<id>`
  (mantenha o bloco `signingConfigs`).
- `faces/<id>/face.json`: `name`, `style`, `description` e `categories`.
- `faces/<id>/src/main/res/values/strings.xml`: o nome em português e os demais textos.
- Crie `values-en/strings.xml` e `values-es/strings.xml` com as mesmas chaves, traduzidas.
- Não precisa mexer em `settings.gradle.kts`: toda pasta em `faces/` entra sozinha.

## 3. Desenhe

- Imagens: escreva um script em `tools/` (Pillow) ou estenda `tools/gen_assets.py`. Tudo o
  que é imagem deve ser gerado de novo por script.
- Partes que mudam de cor: desenhe em branco/cinza e use `tintColor` com
  `[CONFIGURATION.accent.0]`.
- XML: edite `faces/<id>/src/main/res/raw/watchface.xml`. Cada elemento que some no Always
  On leva `<Variant mode="AMBIENT" target="alpha" value="0"/>`.
- Widgets: adicione a face em `SLOTS` de `tools/complicacoes.py` e rode o script. Depois,
  traduza os nomes dos espaços (`espaco_*`) em `values-en/` e `values-es/`.

Limites do Watch Face Format v1 que já encontramos:

- Não existe `max()` nas expressões: use `clamp()`.
- Não há física (momento, inércia) nem bússola. Gyro dá a inclinação do braço.
- Animação contínua gasta bateria: prefira ciclos com pausa.

## 4. Confira

```sh
python3 tools/validate.py        # XML contra o esquema oficial
python3 tools/build_approval.py  # copia a face para a página de aprovação
node tools/previews.js           # gera preview.png
```

Abra a página de aprovação e confira a face normal, o Always On e todas as cores. Depois
republique os arquivos de `approval/`.

## 5. Mande a prévia (obrigatório)

Toda face criada ou alterada é entregue com uma prévia, para a pessoa pedir melhorias sem
instalar nada no relógio:

1. Republique a [página de aprovação](https://claude.ai/artifact/DuBHC5MS8fiKWpPjMTxHWt)
   com a face (ela desenha o `watchface.xml` real, com modo normal, Always On e as cores).
2. Copie o `preview.png` da face para `/mnt/project-files/previas/<id>.png`.
3. Na resposta, mande o link da página e a imagem anexada, e diga como pedir melhorias:
   escrever no campo **"O que mudar ou o que gostou"** da face na página (marcando
   *Ajustes*), ou responder direto na conversa.
4. Antes de mexer de novo na face, leia as notas da página (coleção `reviews`, documento
   com o id da face) e aplique o que foi pedido.

Faça isso antes do merge: a prévia vem primeiro, o APK depois.

## 6. Publique

1. Liste a face no `README.md` e em [testar-no-relogio.md](testar-no-relogio.md).
2. Passe pelo [checklist antes do merge](boas-praticas.md#checklist-antes-do-merge).
3. Abra o PR. Com o CI verde (ele valida o XML e gera o APK), pode mesclar na `main`.
4. O APK fica em
   `https://github.com/klausner17/GWF/releases/latest/download/<id>-debug.apk`, e a face
   entra sozinha no app GWF Faces.
