package io.github.gwf.faces

import android.app.Application
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.google.android.gms.wearable.CapabilityClient
import com.google.android.gms.wearable.MessageClient
import com.google.android.gms.wearable.Wearable
import java.util.concurrent.ConcurrentHashMap
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull

enum class Relogio { PROCURANDO, SEM_RELOGIO, SEM_APP, SEM_RESPOSTA, CONECTADO }

/** Por que a última troca não deu certo. */
sealed interface Falha {
    data object SemResposta : Falha
    data object FaceDesconhecida : Falha
    data class Erro(val motivo: String) : Falha
}

data class EstadoGaleria(
    val faces: List<Face> = emptyList(),
    val categorias: List<String> = emptyList(),
    val relogio: Relogio = Relogio.PROCURANDO,
    /** Face que está no relógio, e se é o mostrador em uso. */
    val noRelogio: String? = null,
    val ativa: Boolean = false,
    /** Face que está sendo trocada agora. */
    val trocando: String? = null,
    /** Falha da última troca e de qual face. */
    val falha: Pair<String, Falha>? = null
)

class GaleriaViewModel(app: Application) : AndroidViewModel(app) {
    val catalogo = Catalogo(app)

    private val mensagens = Wearable.getMessageClient(app)
    private val capacidades = Wearable.getCapabilityClient(app)
    private val nos = Wearable.getNodeClient(app)

    private val _estado = MutableStateFlow(EstadoGaleria())
    val estado: StateFlow<EstadoGaleria> = _estado

    /** Pedidos esperando resposta do relógio, pelo número. */
    private val esperando = ConcurrentHashMap<Long, CompletableDeferred<Resposta>>()
    private var procura: Job? = null

    private val ouvinte = MessageClient.OnMessageReceivedListener { evento ->
        if (evento.path == Protocolo.ESTADO) {
            Resposta.ler(evento.data)?.let { esperando.remove(it.numero)?.complete(it) }
        }
    }

    init {
        mensagens.addListener(ouvinte)
        viewModelScope.launch {
            val faces = withContext(Dispatchers.IO) { catalogo.carregar() }
            _estado.update { it.copy(faces = faces, categorias = Catalogo.categorias(faces)) }
        }
    }

    override fun onCleared() {
        mensagens.removeListener(ouvinte)
    }

    /** Procura o relógio e pergunta o que está instalado nele. */
    fun procurar() {
        if (procura?.isActive == true || _estado.value.trocando != null) return
        procura = viewModelScope.launch {
            // Se já estava conectado, confere em silêncio, sem piscar "Procurando".
            if (_estado.value.relogio != Relogio.CONECTADO) {
                _estado.update { it.copy(relogio = Relogio.PROCURANDO) }
            }
            val no = acharRelogio() ?: return@launch
            val resposta = pedir(no, Protocolo.CONSULTAR, faceId = null, ESPERA_CONSULTA)
            // Uma troca começou enquanto esperava: a resposta dela é mais nova que esta.
            if (_estado.value.trocando != null) return@launch
            if (resposta == null) {
                _estado.update { it.copy(relogio = Relogio.SEM_RESPOSTA) }
            } else {
                anotar(resposta)
            }
        }
    }

    /** Pede para o relógio colocar a face. */
    fun usar(face: Face) {
        if (_estado.value.trocando != null) return
        _estado.update { it.copy(trocando = face.id, falha = null) }
        viewModelScope.launch {
            try {
                val no = acharRelogio() ?: return@launch
                val resposta = pedir(no, Protocolo.USAR, face.id, ESPERA_TROCA)
                if (resposta != null) anotar(resposta)
                val falha = when {
                    resposta == null -> Falha.SemResposta
                    resposta.faceDesconhecida -> Falha.FaceDesconhecida
                    resposta.erro != null -> Falha.Erro(resposta.erro)
                    else -> null
                }
                _estado.update { it.copy(falha = falha?.let { f -> face.id to f }) }
            } finally {
                _estado.update { it.copy(trocando = null) }
            }
        }
    }

    private fun anotar(resposta: Resposta) = _estado.update {
        it.copy(relogio = Relogio.CONECTADO, noRelogio = resposta.faceId, ativa = resposta.ativa)
    }

    /** O relógio com o nosso app, ou null (e o estado já diz o que falta). */
    private suspend fun acharRelogio(): String? {
        val situacao = try {
            val comApp = capacidades
                .getCapability(Protocolo.CAPACIDADE, CapabilityClient.FILTER_REACHABLE)
                .await().nodes
            val melhor = comApp.firstOrNull { it.isNearby } ?: comApp.firstOrNull()
            if (melhor != null) return melhor.id
            if (nos.connectedNodes.await().isEmpty()) Relogio.SEM_RELOGIO else Relogio.SEM_APP
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            // Celular sem relógio pareado: o Google Play Services nem oferece esta API.
            Log.w("GwfFaces", "Sem acesso ao relógio", e)
            Relogio.SEM_RELOGIO
        }
        _estado.update { it.copy(relogio = situacao, noRelogio = null, ativa = false) }
        return null
    }

    /** Manda o pedido e espera a resposta. Null = o relógio não respondeu a tempo. */
    private suspend fun pedir(no: String, caminho: String, faceId: String?, espera: Long): Resposta? {
        val pedido = Pedido(System.nanoTime(), faceId)
        val resposta = CompletableDeferred<Resposta>()
        esperando[pedido.numero] = resposta
        return try {
            withTimeoutOrNull(espera) {
                mensagens.sendMessage(no, caminho, pedido.bytes()).await()
                resposta.await()
            }
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Log.w("GwfFaces", "Mensagem não chegou ao relógio", e)
            null
        } finally {
            esperando.remove(pedido.numero)
        }
    }

    private companion object {
        const val ESPERA_CONSULTA = 15_000L
        // Instalar uma face no relógio pode levar alguns segundos.
        const val ESPERA_TROCA = 60_000L
    }
}
