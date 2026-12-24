package io.github.gwf.faces

import android.content.Context
import android.os.ParcelFileDescriptor
import android.util.Log
import androidx.wear.watchfacepush.WatchFacePushManager
import androidx.wear.watchfacepush.WatchFacePushManagerFactory
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/** O que está no espaço de face do app no relógio (o Wear OS 6 dá um espaço por app). */
data class Instalada(val slotId: String, val pacote: String, val versao: Long, val ativa: Boolean)

/**
 * O único lugar que mexe no Watch Face Push. A tela do relógio (LojaViewModel) e os pedidos
 * do celular (OuvinteDoCelular) passam por aqui, um de cada vez.
 */
class EspacoDoRelogio private constructor(private val context: Context) {
    private val catalogo = Catalogo(context)
    private val push: WatchFacePushManager = WatchFacePushManagerFactory.createWatchFacePushManager(context)
    private val preferencias = context.getSharedPreferences("gwf", Context.MODE_PRIVATE)
    private val fila = Mutex()

    private val _instalada = MutableStateFlow<Instalada?>(null)
    val instalada: StateFlow<Instalada?> = _instalada

    /** Relê do relógio o que está instalado. */
    suspend fun atualizar(): Instalada? = fila.withLock { ler() }

    /**
     * Coloca a face no relógio. Se outra face do app já está lá, ela é substituída no mesmo
     * espaço (e, se estava em uso, a nova já entra em uso).
     * [podeAtivar] diz se a pessoa deu a permissão para o app trocar o mostrador sozinho.
     */
    suspend fun usar(face: Face, podeAtivar: Boolean): Instalada = fila.withLock {
        try {
            val atual = ler()
            val slotId = when {
                atual == null -> comApk(face) { apk, token -> push.addWatchFace(apk, token).slotId }
                atual.pacote == face.pacote && atual.versao >= face.versao -> atual.slotId
                else -> {
                    comApk(face) { apk, token -> push.updateWatchFace(atual.slotId, apk, token) }
                    atual.slotId
                }
            }
            // "Em uso" vale o que era antes da troca: logo depois de updateWatchFace o sistema
            // ainda pode responder que a face nova não está ativa.
            val ativa = atual?.ativa == true || (podeAtivar && ativarPeloApp(slotId))
            Instalada(slotId, face.pacote, face.versao, ativa).also { _instalada.value = it }
        } catch (e: Exception) {
            runCatching { ler() }
            throw e
        }
    }

    private suspend fun ler(): Instalada? {
        val instalada = push.listWatchFaces().installedWatchFaceDetails.firstOrNull()?.let {
            Instalada(
                slotId = it.slotId,
                pacote = it.packageName,
                versao = it.versionCode,
                ativa = push.isWatchFaceActive(it.packageName)
            )
        }
        _instalada.value = instalada
        return instalada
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

    private suspend fun <T> comApk(face: Face, acao: suspend (ParcelFileDescriptor, String) -> T): T {
        val arquivo = withContext(Dispatchers.IO) { catalogo.copiarApk(face.id) }
        return ParcelFileDescriptor.open(arquivo, ParcelFileDescriptor.MODE_READ_ONLY).use { apk ->
            acao(apk, catalogo.token(face.id))
        }
    }

    companion object {
        private const val ATIVACAO_USADA = "ativacao_usada"

        @Volatile
        private var unico: EspacoDoRelogio? = null

        fun de(context: Context): EspacoDoRelogio = unico ?: synchronized(this) {
            unico ?: EspacoDoRelogio(context.applicationContext).also { unico = it }
        }
    }
}
