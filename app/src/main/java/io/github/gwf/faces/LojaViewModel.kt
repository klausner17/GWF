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
    /** Erro da última tentativa e de qual face (null = erro ao abrir o app). */
    val erro: Erro? = null
)

data class Erro(val faceId: String?, val texto: String)

class LojaViewModel(app: Application) : AndroidViewModel(app) {
    private val catalogo = Catalogo(app)
    private val push: WatchFacePushManager = WatchFacePushManagerFactory.createWatchFacePushManager(app)

    private val preferencias = app.getSharedPreferences("gwf", android.content.Context.MODE_PRIVATE)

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

    /** Relê do relógio o que está instalado (ex.: a pessoa aplicou a face à mão e voltou). */
    fun recarregar() {
        if (_estado.value.carregando || _estado.value.instalando != null) return
        viewModelScope.launch { runCatching { atualizarInstalada() } }
    }

    /**
     * Coloca a face no relógio. O Wear OS 6 dá um só espaço por app: se outra face do app
     * já está lá, ela é substituída no mesmo espaço (e, se estava em uso, a nova já entra em uso).
     * [podeAtivar] diz se o usuário deu a permissão para o app trocar o mostrador sozinho.
     */
    fun usar(face: Face, podeAtivar: Boolean) {
        if (_estado.value.instalando != null) return
        viewModelScope.launch {
            _estado.update { it.copy(instalando = face.id, erro = null) }
            try {
                val atual = _estado.value.instalada
                val slotId = when {
                    atual == null -> instalar(face)
                    atual.pacote == face.pacote -> atual.slotId
                    else -> substituir(atual.slotId, face)
                }
                // O estado (em uso ou só instalada) vem do próprio relógio, em atualizarInstalada.
                if (!push.isWatchFaceActive(face.pacote) && podeAtivar) ativarPeloApp(slotId)
                atualizarInstalada()
            } catch (e: Exception) {
                erro(e, face.id)
                runCatching { atualizarInstalada() }
            } finally {
                _estado.update { it.copy(instalando = null) }
            }
        }
    }

    /**
     * O Wear OS só deixa o app ativar a face sozinho UMA vez na vida. Depois disso a pessoa
     * ativa à mão (tocar e segurar o mostrador), e as trocas seguintes mantêm a face em uso.
     */
    private suspend fun ativarPeloApp(slotId: String): Boolean {
        if (preferencias.getBoolean(ATIVACAO_USADA, false)) return false
        preferencias.edit().putBoolean(ATIVACAO_USADA, true).apply()
        return try {
            push.setWatchFaceAsActive(slotId)
            true
        } catch (e: Exception) {
            Log.w("GwfFaces", "O sistema não deixou ativar pelo app", e)
            false
        }
    }

    private suspend fun instalar(face: Face): String {
        val arquivo = withContext(Dispatchers.IO) { catalogo.copiarApk(face.id) }
        return ParcelFileDescriptor.open(arquivo, ParcelFileDescriptor.MODE_READ_ONLY).use { fd ->
            push.addWatchFace(fd, catalogo.token(face.id)).slotId
        }
    }

    /** Troca a face do espaço por outra. Se a antiga estava em uso, a nova fica em uso. */
    private suspend fun substituir(slotId: String, face: Face): String {
        val arquivo = withContext(Dispatchers.IO) { catalogo.copiarApk(face.id) }
        ParcelFileDescriptor.open(arquivo, ParcelFileDescriptor.MODE_READ_ONLY).use { fd ->
            push.updateWatchFace(slotId, fd, catalogo.token(face.id))
        }
        return slotId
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

    private fun erro(e: Exception, faceId: String? = null) {
        Log.e("GwfFaces", "Falha no Watch Face Push", e)
        val motivo = e.message ?: e.javaClass.simpleName
        _estado.update { it.copy(erro = Erro(faceId, app().getString(R.string.erro, motivo))) }
    }

    private fun app() = getApplication<Application>()

    private companion object {
        const val ATIVACAO_USADA = "ativacao_usada"
    }
}
