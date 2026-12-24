package io.github.gwf.faces

import org.json.JSONObject

/**
 * A conversa entre o celular e o relógio (Wearable Data Layer). Este arquivo entra nos dois
 * apps, então os dois lados sempre falam a mesma língua.
 *
 *  celular → relógio  [CONSULTAR]  "o que está instalado?"
 *  celular → relógio  [USAR]       "coloque esta face"
 *  relógio → celular  [ESTADO]     a resposta das duas perguntas
 */
object Protocolo {
    /** Capacidade que o app do relógio anuncia (app/src/main/res/values/wear.xml). */
    const val CAPACIDADE = "gwf_faces_relogio"

    const val CONSULTAR = "/gwf/consultar"
    const val USAR = "/gwf/usar"
    const val ESTADO = "/gwf/estado"
}

/** Pedido do celular. [numero] volta na resposta, para o celular saber qual pedido terminou. */
data class Pedido(val numero: Long, val faceId: String? = null) {
    fun bytes(): ByteArray =
        JSONObject().put("numero", numero).put("face", faceId).toString().toByteArray()

    companion object {
        fun ler(bytes: ByteArray): Pedido? = runCatching {
            val json = JSONObject(String(bytes))
            Pedido(json.getLong("numero"), json.texto("face"))
        }.getOrNull()
    }
}

/** O que está no relógio agora e, se algo deu errado, o motivo. */
data class Resposta(
    val numero: Long,
    /** Face que ocupa o espaço do app no relógio (null = nenhuma). */
    val faceId: String?,
    /** true = é o mostrador em uso; false = instalada, falta a pessoa aplicar. */
    val ativa: Boolean,
    /** O relógio não conhece a face pedida: o app de lá é mais antigo que o do celular. */
    val faceDesconhecida: Boolean = false,
    val erro: String? = null
) {
    fun bytes(): ByteArray = JSONObject()
        .put("numero", numero)
        .put("face", faceId)
        .put("ativa", ativa)
        .put("faceDesconhecida", faceDesconhecida)
        .put("erro", erro)
        .toString().toByteArray()

    companion object {
        fun ler(bytes: ByteArray): Resposta? = runCatching {
            val json = JSONObject(String(bytes))
            Resposta(
                numero = json.getLong("numero"),
                faceId = json.texto("face"),
                ativa = json.optBoolean("ativa"),
                faceDesconhecida = json.optBoolean("faceDesconhecida"),
                erro = json.texto("erro")
            )
        }.getOrNull()
    }
}

private fun JSONObject.texto(chave: String): String? =
    if (isNull(chave)) null else getString(chave)
