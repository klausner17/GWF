# GWF Faces: um app com todas as faces, para a Play Store

O app **GWF Faces** (`app/`) junta todas as faces de `faces/` num só aplicativo para
o relógio. A pessoa instala o app pela Play Store, abre, escolhe uma face na lista e
o app coloca essa face no relógio.

## Como funciona

- Por baixo, o app usa o **Watch Face Push**, a API oficial do Wear OS para apps
  que distribuem várias faces (o "marketplace" de faces).
- Cada face continua sendo um APK separado, mas dentro do app. O build gera, para cada
  face, uma versão com o pacote `io.github.gwf.faces.watchfacepush.<face>`, passa
  pelo validador oficial do Google e guarda o token de validação junto. O relógio
  só aceita a face com esse token.
- **Face nova entra sozinha:** toda pasta em `faces/` com `build.gradle.kts` entra no
  app no próximo build. Não precisa listar em lugar nenhum. O nome e a descrição
  vêm do `face.json`, e a miniatura vem do `preview.png`.
- **Categorias:** a tela inicial mostra a face em uso, "Todas as faces" e as
  categorias. Algumas saem sozinhas do `watchface.xml` (Analógicas, Digitais, Com
  widgets, Troca de cor, Mexem com o pulso, Batimentos). As outras você escolhe no
  `face.json`, em `"categories"`, por exemplo `["Esportivas", "Coloridas"]`. Uma
  categoria nova aparece no menu sozinha.
- A Órbita vem instalada junto com o app (troque em `gradle.properties`,
  `gwf.faceInicial`).
- A cada build do GitHub Actions o número da versão sobe. Quando o app é atualizado
  e a face que está no relógio mudou, o app atualiza essa face ao ser aberto.

## O app do celular

A pasta `celular/` é o **GWF Faces para celular**: uma galeria com todas as faces, em que
a pessoa toca numa face e ela muda no relógio.

- **Precisa dos dois apps.** O do celular só tem as prévias; quem guarda e instala as faces
  é o app do relógio. O celular manda uma mensagem pelo Bluetooth (Wearable Data Layer), o
  relógio troca a face, mesmo com o app fechado, e responde se deu certo.
- **Mesmo pacote e mesma chave.** Os dois usam `gwf.pacoteApp` e são assinados juntos. Se
  um deles for assinado com outra chave, eles param de se enxergar.
- **Faces novas** entram sozinhas nos dois. Se só o celular for atualizado, ele avisa que
  o relógio ainda não tem a face.
- A conversa entre os dois está em `comum/` (`Protocolo.kt`), que entra nos dois apps.

## Limites que vêm do Wear OS

- **Precisa do Wear OS 6** (One UI 8 Watch). No Galaxy Watch, isso chega pela
  atualização do sistema. Em relógios mais antigos o app não aparece na loja.
- **Uma face por vez.** O Wear OS 6 dá a cada app de faces um único espaço no
  relógio. Escolher outra face no app troca a atual. As faces avulsas (`adb install`)
  continuam funcionando ao lado, sem limite.
- **O app só pode ativar a face sozinho uma vez.** Na primeira escolha ele pede a
  permissão e ativa. Se não der (permissão negada ou já usada), a face é instalada e
  a pessoa ativa à mão uma vez: tocar e segurar o mostrador e escolher a face. Daí em
  diante, trocar de face pelo app substitui no mesmo espaço e a nova já entra em uso.

## Assinaturas

| O quê | Chave |
| --- | --- |
| Faces (avulsas e dentro do app) | `keystore/debug.keystore`, a chave fixa de sempre |
| App GWF Faces, para testar | `keystore/app-debug.keystore` |
| App GWF Faces, para a Play Store | sua chave de upload, guardada só nos segredos do GitHub |

O Watch Face Push exige que o app e as faces usem chaves diferentes, por isso o app
tem uma chave própria.

## Testar no relógio antes de publicar

O GitHub Actions gera `gwf-faces-debug.apk` junto com os APKs das faces. Na `main`, o
link fixo é:

https://github.com/klausner17/GWF/releases/latest/download/gwf-faces-debug.apk

Instale como as faces (veja [testar-no-relogio.md](testar-no-relogio.md)):

```sh
adb install gwf-faces-debug.apk
```

O app do celular está em `gwf-faces-celular-debug.apk`, na mesma Release. Baixe pelo navegador
do próprio celular e toque para instalar (o Android pede para permitir a instalação):

https://github.com/klausner17/GWF/releases/latest/download/gwf-faces-celular-debug.apk

## Publicar na Play Store

### 1. Crie a chave de upload (uma vez só)

No seu computador (precisa do Java instalado):

```sh
keytool -genkeypair -v -keystore gwf-upload.jks -alias gwf-upload \
  -keyalg RSA -keysize 2048 -validity 10000
```

Guarde o arquivo `gwf-upload.jks` e as senhas num lugar seguro e **não** coloque no
repositório. Se perder essa chave, dá para pedir uma nova ao suporte do Google Play,
mas demora.

### 2. Coloque a chave nos segredos do GitHub

Em *Settings → Secrets and variables → Actions → New repository secret*, crie:

| Segredo | Valor |
| --- | --- |
| `GWF_UPLOAD_KEYSTORE_BASE64` | o arquivo em base64: `base64 -w0 gwf-upload.jks` (no Mac: `base64 -i gwf-upload.jks`) |
| `GWF_UPLOAD_KEYSTORE_PASSWORD` | a senha do arquivo |
| `GWF_UPLOAD_KEY_ALIAS` | `gwf-upload` |
| `GWF_UPLOAD_KEY_PASSWORD` | a senha da chave |

A partir daí, todo build gera também o pacote da loja, `gwf-faces.aab`, nos
artefatos do GitHub Actions (artefato `gwf-faces-aab`), junto com o do celular,
`gwf-faces-celular.aab`. Os dois vão para o mesmo app no Play Console: o do relógio na faixa
do Wear OS e o do celular na faixa normal.

### 3. Crie o app no Play Console

1. Crie a conta de desenvolvedor em https://play.google.com/console (taxa única).
2. *Criar app*: nome **GWF Faces**, app, gratuito.
3. Em *Configurações avançadas → Formatos*, adicione **Wear OS**.
4. Preencha a ficha da loja: descrição, ícone 512×512, e capturas de tela do relógio
   (pelo menos uma, 384×384 ou maior, quadrada). As prévias em
   `approval/faces/<face>/preview.png` servem de ponto de partida.
5. Preencha *Conteúdo do app*: política de privacidade (o app não coleta dados),
   classificação etária, público-alvo e segurança dos dados (nenhum dado coletado).
6. Envie o `gwf-faces.aab` primeiro num teste interno, instale pelo link de teste e
   confira no relógio. Depois promova para produção.

Na primeira vez a Play Store pergunta sobre a assinatura do app: deixe o Google
gerenciar (*Play App Signing*). A chave do passo 1 vira só a chave de upload.

### Depois de publicado

Para lançar uma face nova: adicione a pasta em `faces/`, faça o merge na `main`, baixe
o `gwf-faces.aab` novo do GitHub Actions e envie no Play Console. Quem tem o app
recebe a atualização com a face nova.

**Não mude** `gwf.pacoteApp` em `gradle.properties` depois de publicar: é a
identidade do app na loja.
