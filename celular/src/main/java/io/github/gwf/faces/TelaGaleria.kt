package io.github.gwf.faces

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import io.github.gwf.faces.celular.R
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Escuro sempre, com o laranja do ícone: as faces aparecem melhor no preto. */
@Composable
fun TemaGwf(conteudo: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = Color(0xFFFF9A52),
            onPrimary = Color(0xFF331400),
            secondaryContainer = Color(0xFF4A2A14),
            onSecondaryContainer = Color(0xFFFFDCC6),
            background = Color(0xFF101014),
            surface = Color(0xFF101014),
            surfaceContainer = Color(0xFF1C1C22),
            surfaceContainerLow = Color(0xFF18181D),
            surfaceContainerHigh = Color(0xFF26262D)
        ),
        content = conteudo
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TelaGaleria(
    estado: EstadoGaleria,
    catalogo: Catalogo,
    aoUsar: (Face) -> Unit,
    aoProcurar: () -> Unit
) {
    var categoria by rememberSaveable { mutableStateOf<String?>(null) }
    var aberta by rememberSaveable { mutableStateOf<String?>(null) }
    val faces = categoria?.let { c -> estado.faces.filter { c in it.categorias } } ?: estado.faces

    Scaffold(topBar = { TopAppBar(title = { Text(stringResource(R.string.app_name)) }) }) { bordas ->
        LazyVerticalGrid(
            columns = GridCells.Adaptive(104.dp),
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(
                start = 16.dp,
                end = 16.dp,
                top = bordas.calculateTopPadding(),
                bottom = bordas.calculateBottomPadding() + 16.dp
            ),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            item(span = { GridItemSpan(maxLineSpan) }) {
                CartaoRelogio(estado, catalogo, aoProcurar)
            }
            item(span = { GridItemSpan(maxLineSpan) }) {
                LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    item {
                        FilterChip(
                            selected = categoria == null,
                            onClick = { categoria = null },
                            label = { Text(stringResource(R.string.todas)) }
                        )
                    }
                    items(estado.categorias) { nome ->
                        FilterChip(
                            selected = categoria == nome,
                            onClick = { categoria = nome },
                            label = { Text(nome) }
                        )
                    }
                }
            }
            items(faces, key = { it.id }) { face ->
                ItemFace(face, noRelogio = face.id == estado.noRelogio, catalogo) { aberta = face.id }
            }
        }
    }

    estado.faces.firstOrNull { it.id == aberta }?.let { face ->
        ModalBottomSheet(
            onDismissRequest = { aberta = null },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
        ) {
            FichaFace(face, estado, catalogo, aoUsar = { aoUsar(face) }, aoProcurar)
        }
    }
}

/** O que está acontecendo com o relógio: conectado, em uso, ou o que falta. */
@Composable
private fun CartaoRelogio(estado: EstadoGaleria, catalogo: Catalogo, aoProcurar: () -> Unit) {
    val atual = estado.faces.firstOrNull { it.id == estado.noRelogio }
    Surface(
        shape = RoundedCornerShape(20.dp),
        color = MaterialTheme.colorScheme.surfaceContainer,
        modifier = Modifier.fillMaxWidth()
    ) {
        Row(
            Modifier.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            if (estado.relogio == Relogio.PROCURANDO) {
                CircularProgressIndicator(Modifier.size(24.dp), strokeWidth = 3.dp)
            } else if (estado.relogio == Relogio.CONECTADO && atual != null) {
                Previa(atual.id, catalogo, Modifier.size(56.dp))
            }
            Column(Modifier.weight(1f)) {
                Text(
                    text = when {
                        estado.relogio == Relogio.CONECTADO && atual != null -> stringResource(
                            if (estado.ativa) R.string.em_uso_agora else R.string.instalada_agora,
                            atual.nome
                        )
                        else -> stringResource(textoDoRelogio(estado.relogio))
                    },
                    style = MaterialTheme.typography.bodyLarge
                )
                if (estado.relogio.precisaTentar()) {
                    TextButton(onClick = aoProcurar, contentPadding = PaddingValues(0.dp)) {
                        Text(stringResource(R.string.tentar_de_novo))
                    }
                }
            }
        }
    }
}

@Composable
private fun ItemFace(face: Face, noRelogio: Boolean, catalogo: Catalogo, aoTocar: () -> Unit) {
    Column(
        Modifier.clip(RoundedCornerShape(16.dp)).clickable(onClick = aoTocar).padding(4.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        val contorno = if (noRelogio) {
            Modifier.border(3.dp, MaterialTheme.colorScheme.primary, CircleShape).padding(5.dp)
        } else {
            Modifier
        }
        Previa(face.id, catalogo, Modifier.fillMaxWidth().aspectRatio(1f).then(contorno))
        Text(
            face.nome,
            style = MaterialTheme.typography.labelLarge,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        if (noRelogio) {
            Text(
                stringResource(R.string.no_relogio),
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.primary
            )
        }
    }
}

/** A folha que sobe ao tocar numa face: prévia grande, descrição e o botão de usar. */
@Composable
fun FichaFace(
    face: Face,
    estado: EstadoGaleria,
    catalogo: Catalogo,
    aoUsar: () -> Unit,
    aoProcurar: () -> Unit
) {
    val noRelogio = estado.relogio == Relogio.CONECTADO && estado.noRelogio == face.id
    val trocando = estado.trocando == face.id
    Column(
        Modifier
            .fillMaxWidth()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 24.dp)
            .padding(bottom = 32.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Previa(face.id, catalogo, Modifier.size(220.dp))
        Text(face.nome, style = MaterialTheme.typography.headlineSmall)
        if (face.estilo.isNotBlank()) {
            Text(
                face.estilo,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.primary,
                textAlign = TextAlign.Center
            )
        }
        Button(
            onClick = aoUsar,
            enabled = estado.trocando == null && !noRelogio && estado.relogio == Relogio.CONECTADO,
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(
                stringResource(
                    when {
                        trocando -> R.string.trocando
                        noRelogio && estado.ativa -> R.string.em_uso
                        noRelogio -> R.string.ja_no_relogio
                        else -> R.string.usar_no_relogio
                    }
                )
            )
        }
        val falha = estado.falha?.takeIf { it.first == face.id }?.second
        when {
            trocando -> Unit
            estado.relogio != Relogio.CONECTADO -> {
                Aviso(stringResource(textoDoRelogio(estado.relogio)))
                if (estado.relogio.precisaTentar()) {
                    TextButton(onClick = aoProcurar) { Text(stringResource(R.string.tentar_de_novo)) }
                }
            }
            falha != null -> Aviso(
                when (falha) {
                    Falha.SemResposta -> stringResource(R.string.sem_resposta)
                    Falha.FaceDesconhecida -> stringResource(R.string.face_desconhecida)
                    is Falha.Erro -> stringResource(R.string.erro, falha.motivo)
                }
            )
            noRelogio && !estado.ativa -> Aviso(stringResource(R.string.como_aplicar, face.nome))
        }
        if (face.descricao.isNotBlank()) {
            Text(
                face.descricao,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    }
}

@Composable
private fun Aviso(texto: String) {
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = MaterialTheme.colorScheme.secondaryContainer,
        modifier = Modifier.fillMaxWidth()
    ) {
        Text(texto, Modifier.padding(12.dp), style = MaterialTheme.typography.bodyMedium)
    }
}

private fun Relogio.precisaTentar() =
    this != Relogio.CONECTADO && this != Relogio.PROCURANDO

private fun textoDoRelogio(relogio: Relogio): Int = when (relogio) {
    Relogio.PROCURANDO -> R.string.procurando
    Relogio.SEM_RELOGIO -> R.string.sem_relogio
    Relogio.SEM_APP -> R.string.sem_app
    Relogio.SEM_RESPOSTA -> R.string.sem_resposta
    Relogio.CONECTADO -> R.string.relogio_conectado
}

/** Miniatura redonda. Abre a imagem fora da thread da tela, só quando aparece. */
@Composable
private fun Previa(id: String, catalogo: Catalogo, modifier: Modifier) {
    val imagem by produceState(catalogo.previaPronta(id), id) {
        value = withContext(Dispatchers.IO) { catalogo.previa(id) }
    }
    Box(modifier.clip(CircleShape).background(MaterialTheme.colorScheme.surfaceContainerHigh)) {
        imagem?.let {
            Image(it, contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
        }
    }
}
