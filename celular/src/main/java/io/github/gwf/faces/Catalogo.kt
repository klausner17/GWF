package io.github.gwf.faces

import android.content.Context
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import org.json.JSONObject

/** Uma face da galeria. O APK dela mora no app do relógio; aqui só a ficha. */
data class Face(
    val id: String,
    val nome: String,
    val descricao: String,
    val estilo: String,
    val categorias: List<String>
)

/** Lê as fichas que o build colocou em assets/faces/ (veja MontarCatalogoCelular no buildSrc). */
class Catalogo(context: Context) {
    private val assets = context.assets

    /** Prévias já abertas. São umas 800 KB cada na memória, então guarda só as últimas. */
    private val previas = LruCache<String, ImageBitmap>(30)

    fun carregar(): List<Face> = linhas("faces/catalogo.txt").map { id ->
        val json = runCatching {
            JSONObject(assets.open("faces/$id.json").bufferedReader().use { it.readText() })
        }.getOrDefault(JSONObject())
        val manuais = json.optJSONArray("categories")?.let { lista ->
            (0 until lista.length()).map { lista.getString(it) }
        }.orEmpty()
        val automaticas = runCatching { linhas("faces/${id}_auto.txt") }.getOrDefault(emptyList())
        Face(
            id = id,
            nome = json.optString("name").ifBlank { id },
            descricao = json.optString("description"),
            estilo = json.optString("style"),
            categorias = (manuais + automaticas).distinct()
        )
    }

    fun previaPronta(id: String): ImageBitmap? = previas.get(id)

    fun previa(id: String): ImageBitmap? = previas.get(id) ?: runCatching {
        assets.open("faces/$id.webp").use { BitmapFactory.decodeStream(it) }?.asImageBitmap()
    }.getOrNull()?.also { previas.put(id, it) }

    private fun linhas(arquivo: String): List<String> =
        assets.open(arquivo).bufferedReader().useLines { linhas ->
            linhas.map { it.trim() }.filter { it.isNotEmpty() }.toList()
        }

    companion object {
        private val ORDEM = listOf(
            "Analógicas", "Digitais", "Minimalistas", "Clássicas", "Esportivas", "Escuras",
            "Coloridas", "Divertidas", "Mexem com o pulso", "Com widgets", "Troca de cor", "Batimentos"
        )

        /** Categorias na ordem do app do relógio; as novas vão para o fim, em ordem alfabética. */
        fun categorias(faces: List<Face>): List<String> {
            val todas = faces.flatMap { it.categorias }.distinct()
            return ORDEM.filter { it in todas } + (todas - ORDEM.toSet()).sorted()
        }
    }
}
