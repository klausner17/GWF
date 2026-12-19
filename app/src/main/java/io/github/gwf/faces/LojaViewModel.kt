package io.github.gwf.faces

import android.app.Application
import android.os.ParcelFileDescriptor
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import androidx.wear.watchfacepush.WatchFacePushManager
import androidx.wear.watchfacepush.WatchFacePushManagerFactory
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** O que está no espaço de face do app no relógio (o Wear OS 6 dá um espaço por app). */
data class Instalada(val slotId: String, val pacote: String, val versao: Long, val ativa: Boolean)

data class EstadoLoja(
    val carregando: Boolean = true,
    val faces: List<Face> = emptyList(),
    val categorias: List<Pair<String, List<Face>>> = emptyList(),
    val instalada: Instalada? = null,
    /** id da face que está sendo instalada agora. */
    val instalando: String? = null,
    val mensagem: String? = null
)

class LojaViewModel(app: Application) : AndroidViewModel(app) {
    private val catalogo = Catalogo(app)
    private val push: WatchFacePushManager = WatchFacePushManagerFactory.createWatchFacePushManager(app)

    private val _estado = MutableStateFlow(EstadoLoja())
    val estado: StateFlow<EstadoLoja> = _estado

    init {
        viewModelScope.launch {
            try {
                val faces = withContext(Dispatchers.IO) { catalogo.carregar() }
                _estado.update { it.copy(faces = faces, categorias = catalogo.categorias(faces)) }
                atualizarInstalada()
                atualizarSeTiverVersaoNova()
            } catch (e: Exception) {
                erro(e)
            } finally {
                _estado.update { it.copy(carregando = false) }
            }
        }
    }

    /**
     * Coloca a face no relógio. Se outra face do app já ocupa o espaço, ela é trocada.
     * [podeAtivar] diz se o usuário deu a permissão para o app trocar o mostrador sozinho.
     */
    fun usar(face: Face, podeAtivar: Boolean) {
        if (_estado.value.instalando != null) return
        viewModelScope.launch {
            _estado.update { it.copy(instalando = face.id, mensagem = null) }
            try {
                val atual = _estado.value.instalada
                val slotId = when {
                    atual?.pacote == face.pacote -> atual.slotId
                    atual != null -> {
                        push.removeWatchFace(atual.slotId)
                        instalar(face)
                    }
                    else -> instalar(face)
                }
                val texto = if (podeAtivar) {
                    push.setWatchFaceAsActive(slotId)
                    app().getString(R.string.ativada)
                } else {
                    app().getString(R.string.ative_manual, face.nome)
                }
                atualizarInstalada()
                _estado.update { it.copy(mensagem = texto) }
            } catch (e: Exception) {
                erro(e)
                atualizarInstalada()
            } finally {
                _estado.update { it.copy(instalando = null) }
            }
        }
    }

    private suspend fun instalar(face: Face): String {
        val arquivo = withContext(Dispatchers.IO) { catalogo.copiarApk(face.id) }
        return ParcelFileDescriptor.open(arquivo, ParcelFileDescriptor.MODE_READ_ONLY).use { fd ->
            push.addWatchFace(fd, catalogo.token(face.id)).slotId
        }
    }

    /** Se o app foi atualizado e trouxe uma versão nova da face instalada, atualiza no relógio. */
    private suspend fun atualizarSeTiverVersaoNova() {
        val atual = _estado.value.instalada ?: return
        val face = _estado.value.faces.firstOrNull { it.pacote == atual.pacote } ?: return
        if (face.versao <= atual.versao) return
        val arquivo = withContext(Dispatchers.IO) { catalogo.copiarApk(face.id) }
        ParcelFileDescriptor.open(arquivo, ParcelFileDescriptor.MODE_READ_ONLY).use { fd ->
            push.updateWatchFace(atual.slotId, fd, catalogo.token(face.id))
        }
        atualizarInstalada()
    }

    private suspend fun atualizarInstalada() {
        val resposta = push.listWatchFaces()
        val detalhes = resposta.installedWatchFaceDetails.firstOrNull()
        val instalada = detalhes?.let {
            Instalada(
                slotId = it.slotId,
                pacote = it.packageName,
                versao = it.versionCode,
                ativa = push.isWatchFaceActive(it.packageName)
            )
        }
        _estado.update { it.copy(instalada = instalada) }
    }

    private fun erro(e: Exception) {
        Log.e("GwfFaces", "Falha no Watch Face Push", e)
        val motivo = e.message ?: e.javaClass.simpleName
        _estado.update { it.copy(mensagem = app().getString(R.string.erro, motivo)) }
    }

    private fun app() = getApplication<Application>()
}
