package io.github.gwf.faces

import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LifecycleResumeEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.wear.compose.foundation.lazy.TransformingLazyColumn
import androidx.wear.compose.foundation.lazy.TransformingLazyColumnScope
import androidx.wear.compose.foundation.lazy.items
import androidx.wear.compose.foundation.lazy.rememberTransformingLazyColumnState
import androidx.wear.compose.material3.AppScaffold
import androidx.wear.compose.material3.Button
import androidx.wear.compose.material3.ButtonDefaults
import androidx.wear.compose.material3.ListHeader
import androidx.wear.compose.material3.MaterialTheme
import androidx.wear.compose.material3.ScreenScaffold
import androidx.wear.compose.material3.Text
import androidx.wear.compose.navigation.SwipeDismissableNavHost
import androidx.wear.compose.navigation.composable
import androidx.wear.compose.navigation.rememberSwipeDismissableNavController

internal const val PERMISSAO_ATIVAR = "com.google.wear.permission.SET_PUSHED_WATCH_FACE_AS_ACTIVE"

/** Categoria especial com todas as faces. */
private const val TODAS = -1

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                AppScaffold {
                    AppLoja()
                }
            }
        }
    }
}

/**
 * Telas do app: início (em uso, todas e categorias) › lista de uma categoria › detalhe da face.
 * Deslizar para a direita volta uma tela.
 */
@Composable
fun AppLoja(viewModel: LojaViewModel = viewModel()) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val nav = rememberSwipeDismissableNavController()
    var aguardandoPermissao by remember { mutableStateOf<Face?>(null) }

    // Na primeira face escolhida, pede a permissão para trocar o mostrador sozinho.
    // Se a pessoa negar, a face é instalada do mesmo jeito e ela ativa à mão.
    val pedirPermissao = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { concedida ->
        aguardandoPermissao?.let { viewModel.usar(it, concedida) }
        aguardandoPermissao = null
    }

    fun usar(face: Face) {
        val temPermissao = ContextCompat.checkSelfPermission(context, PERMISSAO_ATIVAR) ==
            PackageManager.PERMISSION_GRANTED
        if (temPermissao) {
            viewModel.usar(face, podeAtivar = true)
        } else {
            aguardandoPermissao = face
            pedirPermissao.launch(PERMISSAO_ATIVAR)
        }
    }

    // Ao voltar para o app, confere de novo qual face está em uso.
    LifecycleResumeEffect(Unit) {
        viewModel.recarregar()
        onPauseOrDispose { }
    }

    val abrirFace: (Face) -> Unit = { nav.navigate("face/${it.id}") }

    SwipeDismissableNavHost(navController = nav, startDestination = "inicio") {
        composable("inicio") {
            TelaInicio(
                estado = estado,
                aoAbrirFace = abrirFace,
                aoAbrirCategoria = { indice -> nav.navigate("categoria/$indice") }
            )
        }
        composable("categoria/{indice}") { entrada ->
            val indice = entrada.arguments?.getString("indice")?.toIntOrNull() ?: TODAS
            val (titulo, faces) = estado.categorias.getOrNull(indice)
                ?: (stringResource(R.string.todas_as_faces) to estado.faces)
            TelaCategoria(titulo, faces, estado, aoAbrirFace = abrirFace)
        }
        composable("face/{id}") { entrada ->
            val face = estado.faces.firstOrNull { it.id == entrada.arguments?.getString("id") }
            if (face != null) TelaFace(face, estado, aoUsar = { usar(face) })
        }
    }
}

@Composable
private fun TelaInicio(
    estado: EstadoLoja,
    aoAbrirFace: (Face) -> Unit,
    aoAbrirCategoria: (Int) -> Unit
) {
    val emUso = estado.faces.firstOrNull { it.pacote == estado.instalada?.pacote }
    Lista {
        item { ListHeader { Text(stringResource(R.string.app_name)) } }
        item {
            Texto(
                estado.erro?.takeIf { it.faceId == null }?.texto ?: stringResource(
                    if (estado.carregando) R.string.carregando else R.string.dica
                )
            )
        }
        if (emUso != null) {
            item {
                Button(
                    onClick = { aoAbrirFace(emUso) },
                    modifier = Modifier.fillMaxWidth(),
                    icon = { Previa(emUso.previa, 36.dp) },
                    label = { Text(emUso.nome) },
                    secondaryLabel = { Text(stringResource(statusDe(emUso, estado))) }
                )
            }
        }
        item {
            BotaoCategoria(
                nome = stringResource(R.string.todas_as_faces),
                faces = estado.faces,
                aoTocar = { aoAbrirCategoria(TODAS) }
            )
        }
        if (estado.categorias.isNotEmpty()) {
            item { ListHeader { Text(stringResource(R.string.categorias)) } }
        }
        estado.categorias.forEachIndexed { indice, (nome, faces) ->
            item(key = "cat-$nome") {
                BotaoCategoria(nome = nome, faces = faces, aoTocar = { aoAbrirCategoria(indice) })
            }
        }
    }
}

@Composable
private fun TelaCategoria(
    titulo: String,
    faces: List<Face>,
    estado: EstadoLoja,
    aoAbrirFace: (Face) -> Unit
) {
    Lista {
        item { ListHeader { Text(titulo) } }
        items(faces, key = { it.id }) { face ->
            Button(
                onClick = { aoAbrirFace(face) },
                modifier = Modifier.fillMaxWidth(),
                colors = if (statusDe(face, estado) == R.string.em_uso) {
                    ButtonDefaults.buttonColors()
                } else {
                    ButtonDefaults.filledTonalButtonColors()
                },
                icon = { Previa(face.previa, 36.dp) },
                label = { Text(face.nome) },
                secondaryLabel = { Text(face.estilo.ifBlank { stringResource(statusDe(face, estado)) }) }
            )
        }
    }
}

@Composable
private fun TelaFace(face: Face, estado: EstadoLoja, aoUsar: () -> Unit) {
    val status = statusDe(face, estado)
    Lista {
        item {
            Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
                Previa(face.previa, 120.dp)
            }
        }
        item {
            Text(
                face.nome,
                style = MaterialTheme.typography.titleMedium,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth().padding(top = 6.dp)
            )
        }
        if (face.estilo.isNotBlank()) item { Texto(face.estilo) }
        item {
            Button(
                onClick = aoUsar,
                enabled = status == R.string.toque_para_usar && estado.instalando == null && !estado.carregando,
                modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp),
                label = {
                    Text(
                        stringResource(
                            when (status) {
                                R.string.toque_para_usar -> R.string.usar_esta_face
                                R.string.no_relogio -> R.string.ja_instalada
                                else -> status
                            }
                        )
                    )
                }
            )
        }
        // Instalada mas não aplicada: só a pessoa pode aplicar (o Wear OS não deixa o app).
        if (status == R.string.no_relogio) {
            item { Texto(stringResource(R.string.como_aplicar, face.nome)) }
        }
        estado.erro?.takeIf { it.faceId == face.id }?.let { item { Texto(it.texto) } }
        if (face.categorias.isNotEmpty()) {
            item { Texto(face.categorias.joinToString(" · ")) }
        }
    }
}

@Composable
private fun BotaoCategoria(nome: String, faces: List<Face>, aoTocar: () -> Unit) {
    Button(
        onClick = aoTocar,
        modifier = Modifier.fillMaxWidth(),
        colors = ButtonDefaults.filledTonalButtonColors(),
        icon = { Previa(faces.firstOrNull()?.previa, 36.dp) },
        label = { Text(nome) },
        secondaryLabel = { Text(pluralStringResource(R.plurals.n_faces, faces.size, faces.size)) }
    )
}

/** Qual texto de estado mostrar para a face (em uso, no relógio, instalando...). */
private fun statusDe(face: Face, estado: EstadoLoja): Int {
    val instalada = estado.instalada
    return when {
        estado.instalando == face.id -> R.string.instalando
        instalada != null && instalada.pacote == face.pacote && instalada.ativa -> R.string.em_uso
        instalada != null && instalada.pacote == face.pacote -> R.string.no_relogio
        else -> R.string.toque_para_usar
    }
}

@Composable
private fun Lista(conteudo: TransformingLazyColumnScope.() -> Unit) {
    val lista = rememberTransformingLazyColumnState()
    ScreenScaffold(scrollState = lista) { espaco ->
        TransformingLazyColumn(state = lista, contentPadding = espaco, content = conteudo)
    }
}

@Composable
private fun Texto(texto: String) {
    Text(
        text = texto,
        style = MaterialTheme.typography.bodySmall,
        textAlign = TextAlign.Center,
        modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)
    )
}

@Composable
private fun Previa(imagem: ImageBitmap?, tamanho: Dp) {
    Box(
        Modifier.size(tamanho).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceContainer)
    ) {
        if (imagem != null) {
            Image(
                bitmap = imagem,
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.size(tamanho)
            )
        }
    }
}
