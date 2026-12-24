package io.github.gwf.faces

import android.content.Context
import android.graphics.BitmapFactory
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import java.io.File
import java.io.IOException
import org.json.JSONObject

/** Uma face que vem dentro do app. */
data class Face(
    val id: String,
    val nome: String,
    val descricao: String,
    /** Ex.: "Digital, full dark". */
    val estilo: String,
    /** Categorias à mão (face.json "categories") + as automáticas do build. */
    val categorias: List<String>,
    val pacote: String,
    val versao: Long,
    val previa: ImageBitmap?
)

/**
 * Lê as faces que o build colocou em assets/faces/ (veja MontarCatalogo no buildSrc).
 * Uma face nova em faces/ do repositório aparece aqui sozinha no próximo build.
 */
class Catalogo(private val context: Context) {
    private val assets = context.assets

    fun carregar(): List<Face> = ids().mapNotNull { id -> carregarFace(id) }

    /** Uma face só, ou null se este app não tem essa face. */
    fun face(id: String): Face? = if (id in ids()) carregarFace(id) else null

    private fun ids(): List<String> =
        assets.open("faces/catalogo.txt").bufferedReader().readLines()
            .map { it.trim() }
            .filter { it.isNotEmpty() }

    private fun carregarFace(id: String): Face? {
        val apk = copiarApk(id)
        val info = context.packageManager.getPackageArchiveInfo(apk.absolutePath, 0) ?: return null
        val json = runCatching {
            JSONObject(assets.open("faces/$id.json").bufferedReader().readText())
        }.getOrNull()
        val previa = runCatching {
            assets.open("faces/$id.webp").use { entrada ->
                val opcoes = BitmapFactory.Options().apply { inSampleSize = 2 }
                BitmapFactory.decodeStream(entrada, null, opcoes)?.asImageBitmap()
            }
        }.getOrNull()
        val manuais = json?.optJSONArray("categories")?.let { lista ->
            (0 until lista.length()).map { lista.getString(it) }
        }.orEmpty()
        val automaticas = runCatching {
            assets.open("faces/${id}_auto.txt").bufferedReader().readLines()
        }.getOrDefault(emptyList())
        return Face(
            id = id,
            nome = json?.optString("name")?.takeIf { it.isNotBlank() } ?: id,
            descricao = json?.optString("description").orEmpty(),
            estilo = json?.optString("style").orEmpty(),
            categorias = (manuais + automaticas).map { it.trim() }.filter { it.isNotEmpty() }.distinct(),
            pacote = info.packageName,
            versao = info.longVersionCode,
            previa = previa
        )
    }

    /**
     * O APK da face, copiado para o cache (o sistema lê de um arquivo). Copia para um arquivo
     * temporário e só então troca o nome: a tela e o pedido do celular podem copiar juntos.
     */
    fun copiarApk(id: String): File {
        val destino = File(context.cacheDir, "faces/$id.apk")
        destino.parentFile?.mkdirs()
        val temporario = File.createTempFile(id, ".tmp", destino.parentFile)
        assets.open("faces/$id.apk").use { entrada ->
            temporario.outputStream().use { saida -> entrada.copyTo(saida) }
        }
        if (!temporario.renameTo(destino)) throw IOException("Não consegui preparar a face $id")
        return destino
    }

    /** Categorias na ordem do menu: primeiro as conhecidas, depois as novas em ordem alfabética. */
    fun categorias(faces: List<Face>): List<Pair<String, List<Face>>> {
        val todas = faces.flatMap { it.categorias }.distinct()
        val ordem = ORDEM.filter { it in todas } + (todas - ORDEM.toSet()).sorted()
        return ordem.map { nome -> nome to faces.filter { nome in it.categorias } }
    }

    fun token(id: String): String =
        assets.open("faces/${id}_token.txt").bufferedReader().readText().trim()

    companion object {
        private val ORDEM = listOf(
            "Analógicas", "Digitais", "Minimalistas", "Clássicas", "Esportivas", "Escuras",
            "Coloridas", "Divertidas", "Mexem com o pulso", "Com widgets", "Troca de cor", "Batimentos"
        )
    }
}
