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
python3 tools/build_approval.py  # copia a face para approval/faces/ (usado pelas prévias)
node tools/previews.js           # gera preview.png e preview_ambient.png
```

Olhe o `preview.png` e o `preview_ambient.png` e confira a face normal, o Always On e o
contraste. Para conferir as outras cores, troque o `defaultValue` da `ColorConfiguration`
por um momento, rode `previews.js` de novo e volte o valor.

### Face animada: prévia animada

Se a face se mexe (ponteiro de segundos, Gyro, animação com pausa), uma imagem parada não
mostra o principal. Gere também uma prévia animada:

```sh
node tools/previa_animada.js <id>          # 6 s a 10 quadros por segundo
node tools/previa_animada.js <id> 10 12    # 10 s a 12 quadros por segundo
```

O script anda o relógio a partir de 10:08:32 e inclina o braço para os dois lados (Gyro).
Sai em `approval/faces/<id>/preview.gif` (fica fora do git). Abra o GIF e confira se a
animação está suave, com pausa, e sem nada sobreposto. Para uma animação com pausa longa,
aumente os segundos até o ciclo inteiro caber no vídeo.

## 5. Mande a prévia (obrigatório)

Toda face criada ou alterada é entregue com a prévia na própria conversa, para a pessoa
ver e pedir melhorias sem instalar nada no relógio:

1. Copie o `preview.png` da face para `/mnt/project-files/previas/<id>.png`. Se a face é
   animada, copie também o `preview.gif` para `/mnt/project-files/previas/<id>.gif`.
2. Na mensagem, anexe essas imagens e diga como pedir melhorias: é só responder na
   conversa.

Faça isso antes do merge: a prévia vem primeiro, o APK depois.

## 6. Publique

1. Liste a face no `README.md` e em [testar-no-relogio.md](testar-no-relogio.md).
2. Passe pelo [checklist antes do merge](boas-praticas.md#checklist-antes-do-merge).
3. Abra o PR. Com o CI verde (ele valida o XML e gera o APK), pode mesclar na `main`.
4. O APK fica em
   `https://github.com/klausner17/GWF/releases/latest/download/<id>-debug.apk`, e a face
   entra sozinha no app GWF Faces.
