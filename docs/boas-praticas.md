# Boas práticas das faces

Regras que toda face do GWF segue. Valem para faces novas e para quando mexemos numa face
que já existe. O passo a passo de como criar uma face está em
[criar-uma-face.md](criar-uma-face.md), e a lista para conferir antes do merge está no fim
deste arquivo.

## 1. Esquemas de cores

Toda face tem opções de cor que a pessoa troca no relógio, em *Personalizar*.

- Use um `ColorConfiguration` com `id="accent"` e de 3 a 6 opções (`ColorOption`).
  Cada opção pode ter mais de uma cor: a cor de destaque e um tom escuro de apoio,
  como em Pulso e Pista.
- No XML, use `[CONFIGURATION.accent.0]` (e `.1`, `.2`…) em vez de cores fixas nas partes
  que mudam de cor.
- Imagens que mudam de cor são desenhadas em branco ou cinza e coloridas com `tintColor`.
- A primeira opção (`defaultValue="0"`) é a cor da prévia e a que mais combina com o tema.
- Todas as opções precisam ter bom contraste com o fundo. Confira cada uma na prévia
  (veja como em [criar-uma-face.md](criar-uma-face.md#4-confira)).
- Os nomes das cores ficam em `strings.xml` (`cor_*`) e são traduzidos (veja a seção 8).

**Exceção:** quando trocar a cor foge do tema. Exemplos: Costa Neon (o pôr do sol é a
face), Tazo e Alien (as cores são do desenho) e Breu (full dark, quase nada aceso). Nesses casos, explique no `face.json`, em `description`, por que
a face não tem cores.

## 2. Espaços para widgets

Toda face tem espaços onde a pessoa escolhe o widget (complicação).

- Faces comuns: 2 espaços (podem ser até 4, se o desenho pedir).
- **Faces minimalistas: no máximo 1 espaço.** O ponto de uma face minimalista é ter pouca
  coisa na tela.
- Os espaços são gerados por `tools/complicacoes.py`: adicione a face em `SLOTS` e rode o
  script. Ele escreve o XML entre `<!-- complicacoes:inicio -->` e
  `<!-- complicacoes:fim -->`.
- Cada espaço aceita vários tipos (`SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE SMALL_IMAGE
  EMPTY`) e tem um provedor padrão útil, como passos ou bateria.
- Deixe o espaço com tamanho suficiente para um número de 4 dígitos com ícone (cerca de
  100 × 80 px numa tela de 450 px).

### Widget de app favorito

Quando a face tem espaço para mais de um widget, um deles aceita `SMALL_IMAGE` para que a
pessoa possa pôr ali o atalho de um app que ela escolhe (o provedor "Atalho de app" do
relógio). Use a forma redonda e deixe o ícone com pelo menos 48 px.

## 3. Always On (modo ambiente)

Toda face tem um modo Always On pensado, não apenas a face normal escurecida.

- Fundo preto puro (`#ff000000`). Esconda fundos, texturas e imagens grandes com
  `<Variant mode="AMBIENT" target="alpha" value="0"/>`.
- Acenda no máximo cerca de 15% dos pixels. Mostre só a hora, e no máximo a data e um
  widget.
- Use contornos ou traços finos e cores apagadas (cinza, ou a cor de destaque com pouco
  brilho).
- Nada se mexe: sem animação, sem segundos, sem Gyro.
- Confira o modo Always On (`preview_ambient.png`) antes do merge.

## 4. Leitura rápida

A pessoa olha o relógio por um segundo. A hora tem que ser lida nesse tempo.

- A hora é o elemento maior e mais forte da face.
- Contraste alto entre a hora e o fundo (pelo menos 4,5:1; texto claro sobre fundo escuro).
- Fundos com muitos detalhes (fotos, texturas, padrões) ficam mais escuros ou desfocados
  atrás da hora.
- Textos de apoio (data, widgets) têm pelo menos 20 px de altura numa tela de 450 px.
- Em faces analógicas, os ponteiros de hora e minuto se diferenciam bem um do outro e das
  marcas.

## 5. Área redonda

O Galaxy Watch é redondo, e os cantos do quadrado de 450 × 450 não aparecem.

- Nada importante fora de um círculo com cerca de 20 px de margem da borda.
- Textos e widgets ficam dentro do círculo central. Perto da borda, só elementos que podem
  ser cortados (arcos, marcas, decoração).
- Desenhe mostradores pensando no círculo, não no quadrado.

## 6. Bateria

Uma face que gasta bateria vai ser trocada, por mais bonita que seja.

- Animações são curtas e com pausa. Exemplo: o Alien pisca a cada 9 s, não o tempo todo.
- Prefira poucas camadas animadas ao mesmo tempo. Evite animar imagens grandes.
- Segundos e Gyro só na face normal, nunca no Always On.
- Fundos escuros gastam menos na tela AMOLED do Galaxy Watch.
- Imagens no tamanho que aparecem na tela (nada de PNG de 2000 px para mostrar em 450).

## 7. Originalidade

As faces são inspiradas em estilos, nunca cópias de marcas.

- Sem nomes, logos, personagens, fontes ou desenhos de marcas, filmes, jogos ou séries.
  "Inspirada em Matrix" pode aparecer na conversa, mas a face se chama Código e não usa
  nada do filme.
- O nome da face é uma palavra nossa, de preferência em português.
- Fontes e imagens são feitas aqui (pelos scripts em `tools/`) ou têm licença livre que
  permite uso comercial.

## 8. Tradução: português, inglês e espanhol

Toda face tem todos os seus textos em **português, inglês e espanhol**.

- `src/main/res/values/strings.xml`: português (o padrão do projeto).
- `src/main/res/values-en/strings.xml`: inglês.
- `src/main/res/values-es/strings.xml`: espanhol.
- Os três arquivos têm exatamente as mesmas chaves: nome da face (`watch_face_name`),
  nome da configuração de cor, nomes das cores (`cor_*`), nomes dos espaços de widget
  (`espaco_*`) e qualquer outro texto.
- Nunca escreva texto direto no `watchface.xml`. Tudo que a pessoa lê vem de
  `@string/…` ou de `displayName="…"` apontando para uma chave.
- Para dias da semana e meses, use as fontes do relógio (`[DAY_OF_WEEK_S]`, `[MONTH_S]`),
  que já saem no idioma do relógio.
- O nome da face pode ficar igual nos três idiomas quando é um nome próprio (Breu, Tazo);
  traduza quando o nome descreve algo (Maré → Tide / Marea), se soar bem.
- `tools/complicacoes.py` escreve os nomes dos espaços só em `values/`. Copie e traduza
  esses nomes nos outros dois arquivos depois de rodar o script.

## 9. Desempenho e arquivos

- Tela de 450 × 450 (`<WatchFace width="450" height="450">`).
- PNGs em `drawable-nodpi/`, sem transparência onde não precisa.
- `preview.png` mostra a face na hora de prévia (`PREVIEW_TIME`, normalmente 10:08:32),
  com a cor padrão.
- Imagens geradas por script ficam reproduzíveis: o script em `tools/` gera tudo de novo.

## Checklist antes do merge

Confira cada item antes de mesclar o PR de uma face nova ou alterada:

- [ ] Tem `ColorConfiguration` com opções de cor, ou o `face.json` explica por que não.
- [ ] Tem espaços de widget (no máximo 1 se for minimalista), gerados por `complicacoes.py`.
- [ ] Se tem mais de um espaço, um aceita atalho de app (`SMALL_IMAGE`).
- [ ] Modo Always On com fundo preto, poucos pixels acesos e nada animado.
- [ ] A hora é legível de relance, em todas as cores.
- [ ] Nada importante perto da borda redonda.
- [ ] Animações leves e com pausa.
- [ ] Nada de nomes, logos ou personagens de marcas.
- [ ] `strings.xml` em `values/`, `values-en/` e `values-es/`, com as mesmas chaves.
- [ ] `python3 tools/validate.py` passa (o CI também roda).
- [ ] `face.json` com nome, estilo, descrição e categorias.
- [ ] `build_approval.py` e `previews.js` rodaram: `preview.png` e `preview_ambient.png`
      conferidos.
- [ ] Face animada (segundos, Gyro, animação): prévia animada gerada com
      `node tools/previa_animada.js <id>` e conferida.
- [ ] Prévia entregue na conversa: `preview.png` (e o `.gif`, se animada) em
      `/mnt/project-files/previas/` e anexados na mensagem.
- [ ] Face listada no `README.md` e em [testar-no-relogio.md](testar-no-relogio.md).
