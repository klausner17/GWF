package io.github.gwf.faces

import android.content.pm.PackageManager
import android.util.Log
import com.google.android.gms.tasks.Tasks
import com.google.android.gms.wearable.MessageEvent
import com.google.android.gms.wearable.Wearable
import com.google.android.gms.wearable.WearableListenerService
import kotlinx.coroutines.runBlocking

/**
 * Atende o app GWF Faces do celular, mesmo com o app do relógio fechado. O sistema só entrega
 * mensagens do mesmo pacote com a mesma assinatura, então só o nosso app consegue pedir.
 */
class OuvinteDoCelular : WearableListenerService() {

    // Roda fora da thread principal; o serviço fica vivo até este método terminar.
    override fun onMessageReceived(evento: MessageEvent) {
        val pedido = Pedido.ler(evento.data) ?: return
        val resposta = when (evento.path) {
            Protocolo.CONSULTAR -> responder(pedido) { null }
            Protocolo.USAR -> responder(pedido, ::usar)
            else -> return
        }
        try {
            Tasks.await(
                Wearable.getMessageClient(this)
                    .sendMessage(evento.sourceNodeId, Protocolo.ESTADO, resposta.bytes())
            )
        } catch (e: Exception) {
            Log.w("GwfFaces", "Não consegui responder ao celular", e)
        }
    }

    /** Faz a [acao], que devolve o resultado ou null para "só leia o estado". */
    private fun responder(pedido: Pedido, acao: suspend (Pedido) -> Resposta?): Resposta = runBlocking {
        try {
            acao(pedido) ?: estado(pedido, EspacoDoRelogio.de(this@OuvinteDoCelular).atualizar())
        } catch (e: Exception) {
            Log.e("GwfFaces", "Falha no pedido do celular", e)
            estado(pedido, EspacoDoRelogio.de(this@OuvinteDoCelular).instalada.value)
                .copy(erro = e.message ?: e.javaClass.simpleName)
        }
    }

    private suspend fun usar(pedido: Pedido): Resposta {
        val espaco = EspacoDoRelogio.de(this)
        val face = pedido.faceId?.let { Catalogo(this).face(it) }
            ?: return estado(pedido, espaco.atualizar()).copy(faceDesconhecida = true)
        val podeAtivar = checkSelfPermission(PERMISSAO_ATIVAR) == PackageManager.PERMISSION_GRANTED
        return estado(pedido, espaco.usar(face, podeAtivar))
    }

    private fun estado(pedido: Pedido, instalada: Instalada?) = Resposta(
        numero = pedido.numero,
        // O pacote da face é <app>.watchfacepush.<id>.
        faceId = instalada?.pacote?.substringAfterLast('.'),
        ativa = instalada?.ativa == true
    )
}
