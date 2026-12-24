package io.github.gwf.faces

import android.app.Application
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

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
    private val espaco = EspacoDoRelogio.de(app)

    private val _estado = MutableStateFlow(EstadoLoja())
    val estado: StateFlow<EstadoLoja> = _estado

    init {
        // Acompanha também as trocas pedidas pelo celular com o app aberto.
        viewModelScope.launch {
            espaco.instalada.collect { atual -> _estado.update { it.copy(instalada = atual) } }
        }
        viewModelScope.launch {
            try {
                val faces = withContext(Dispatchers.IO) { catalogo.carregar() }
                _estado.update { it.copy(faces = faces, categorias = catalogo.categorias(faces)) }
                atualizarSeTiverVersaoNova(espaco.atualizar())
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
        viewModelScope.launch { runCatching { espaco.atualizar() } }
    }

    /** Coloca a face no relógio (veja [EspacoDoRelogio.usar]). */
    fun usar(face: Face, podeAtivar: Boolean) {
        if (_estado.value.instalando != null) return
        viewModelScope.launch {
            _estado.update { it.copy(instalando = face.id, erro = null) }
            try {
                espaco.usar(face, podeAtivar)
            } catch (e: Exception) {
                erro(e, face.id)
            } finally {
                _estado.update { it.copy(instalando = null) }
            }
        }
    }

    /** Se o app foi atualizado e trouxe uma versão nova da face instalada, atualiza no relógio. */
    private suspend fun atualizarSeTiverVersaoNova(atual: Instalada?) {
        val face = _estado.value.faces.firstOrNull { it.pacote == atual?.pacote } ?: return
        espaco.usar(face, podeAtivar = false)
    }

    private fun erro(e: Exception, faceId: String? = null) {
        Log.e("GwfFaces", "Falha no Watch Face Push", e)
        val motivo = e.message ?: e.javaClass.simpleName
        _estado.update { it.copy(erro = Erro(faceId, app().getString(R.string.erro, motivo))) }
    }

    private fun app() = getApplication<Application>()
}
