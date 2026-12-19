package io.github.gwf.faces

import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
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
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.wear.compose.foundation.lazy.TransformingLazyColumn
import androidx.wear.compose.foundation.lazy.items
import androidx.wear.compose.foundation.lazy.rememberTransformingLazyColumnState
import androidx.wear.compose.material3.AppScaffold
import androidx.wear.compose.material3.Button
import androidx.wear.compose.material3.ButtonDefaults
import androidx.wear.compose.material3.ListHeader
import androidx.wear.compose.material3.MaterialTheme
import androidx.wear.compose.material3.ScreenScaffold
import androidx.wear.compose.material3.Text

private const val PERMISSAO_ATIVAR = "com.google.wear.permission.SET_PUSHED_WATCH_FACE_AS_ACTIVE"

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                AppScaffold {
                    TelaLoja()
                }
            }
        }
    }
}

@Composable
fun TelaLoja(viewModel: LojaViewModel = viewModel()) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()
    val context = LocalContext.current
    var aguardandoPermissao by remember { mutableStateOf<Face?>(null) }

    // Na primeira face escolhida, pede a permissão para trocar o mostrador sozinho.
    // Se a pessoa negar, a face é instalada do mesmo jeito e ela ativa à mão.
    val pedirPermissao = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { concedida ->
        aguardandoPermissao?.let { viewModel.usar(it, concedida) }
        aguardandoPermissao = null
    }

    fun escolher(face: Face) {
        val temPermissao = ContextCompat.checkSelfPermission(context, PERMISSAO_ATIVAR) ==
            PackageManager.PERMISSION_GRANTED
        if (temPermissao) {
            viewModel.usar(face, podeAtivar = true)
        } else {
            aguardandoPermissao = face
            pedirPermissao.launch(PERMISSAO_ATIVAR)
        }
    }

    val lista = rememberTransformingLazyColumnState()
    ScreenScaffold(scrollState = lista) { espaco ->
        TransformingLazyColumn(state = lista, contentPadding = espaco) {
            item {
                ListHeader { Text(stringResource(R.string.app_name)) }
            }
            item {
                Text(
                    text = estado.mensagem ?: stringResource(
                        if (estado.carregando) R.string.carregando else R.string.dica
                    ),
                    style = MaterialTheme.typography.bodySmall,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)
                )
            }
            items(estado.faces, key = { it.id }) { face ->
                BotaoFace(
                    face = face,
                    instalada = estado.instalada,
                    instalando = estado.instalando == face.id,
                    habilitado = estado.instalando == null && !estado.carregando,
                    aoTocar = { escolher(face) }
                )
            }
        }
    }
}

@Composable
private fun BotaoFace(
    face: Face,
    instalada: Instalada?,
    instalando: Boolean,
    habilitado: Boolean,
    aoTocar: () -> Unit
) {
    val noRelogio = instalada?.pacote == face.pacote
    val emUso = instalada != null && noRelogio && instalada.ativa
    val status = when {
        instalando -> stringResource(R.string.instalando)
        emUso -> stringResource(R.string.em_uso)
        noRelogio -> stringResource(R.string.no_relogio)
        else -> stringResource(R.string.toque_para_usar)
    }
    Button(
        onClick = aoTocar,
        enabled = habilitado,
        modifier = Modifier.fillMaxWidth(),
        colors = if (emUso) ButtonDefaults.buttonColors() else ButtonDefaults.filledTonalButtonColors(),
        icon = {
            Box(Modifier.size(36.dp).clip(CircleShape)) {
                face.previa?.let {
                    Image(
                        bitmap = it,
                        contentDescription = null,
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.size(36.dp)
                    )
                }
            }
        },
        label = { Text(face.nome) },
        secondaryLabel = { Text(status) }
    )
}
