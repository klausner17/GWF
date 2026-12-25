import org.gradle.api.DefaultTask
import org.gradle.api.GradleException
import org.gradle.api.file.ConfigurableFileCollection
import org.gradle.api.file.DirectoryProperty
import org.gradle.api.provider.ListProperty
import org.gradle.api.provider.Property
import org.gradle.api.tasks.Input
import org.gradle.api.tasks.InputFiles
import org.gradle.api.tasks.Internal
import org.gradle.api.tasks.OutputDirectory
import org.gradle.api.tasks.PathSensitive
import org.gradle.api.tasks.PathSensitivity
import org.gradle.api.tasks.TaskAction
import com.luciad.imageio.webp.CompressionType
import com.luciad.imageio.webp.WebPImageWriterSpi
import com.luciad.imageio.webp.WebPWriteParam
import java.io.File
import javax.imageio.IIOImage
import javax.imageio.ImageIO
import javax.imageio.ImageWriteParam

/**
 * Monta o catálogo que vai dentro do app da loja:
 *  - assets/faces/<face>.apk, <face>_token.txt, <face>.webp (prévia) e <face>.json (nome, descrição
 *    e as categorias escolhidas à mão em "categories")
 *  - assets/faces/<face>_auto.txt: categorias descobertas no watchface.xml (analógica, widgets...)
 *  - assets/faces/catalogo.txt: a ordem das faces, uma por linha
 *  - assets/default_watchface.apk + res/values/wf_token.xml: a face que vem instalada com o app
 */
/**
 * Prévia da lista do app: o preview.png da face vira WebP com perda (qualidade 80).
 * Fica umas 9 vezes menor e não dá para ver diferença. O preview.png da face não muda.
 */
private fun previaEmWebp(png: File, webp: File) {
    val imagem = ImageIO.read(png) ?: throw GradleException("Não consegui ler a prévia $png")
    val escritor = WebPImageWriterSpi().createWriterInstance()
    val parametros = WebPWriteParam(escritor.locale).apply {
        compressionMode = ImageWriteParam.MODE_EXPLICIT
        compressionType = CompressionType.Lossy
        compressionQuality = 0.8f
    }
    try {
        ImageIO.createImageOutputStream(webp).use { saida ->
            escritor.output = saida
            escritor.write(null, IIOImage(imagem, null, null), parametros)
        }
    } finally {
        escritor.dispose()
    }
}

/** A ficha da face, igual no relógio e no celular: prévia, face.json e categorias automáticas. */
private fun copiarFicha(face: String, pasta: File, destino: File) {
    pasta.resolve("src/main/res/drawable-nodpi/preview.png").takeIf { it.exists() }
        ?.let { previaEmWebp(it, File(destino, "$face.webp")) }
    pasta.resolve("face.json").takeIf { it.exists() }?.copyTo(File(destino, "$face.json"))
    val xml = pasta.resolve("src/main/res/raw/watchface.xml").takeIf { it.exists() }?.readText().orEmpty()
    val auto = CATEGORIAS_AUTOMATICAS.filter { (marca, _) -> marca in xml }.map { it.second }.distinct()
    File(destino, "${face}_auto.txt").writeText(auto.joinToString("\n", postfix = "\n"))
}

/** Categorias que toda face ganha sozinha, conforme o que aparece no watchface.xml dela. */
private val CATEGORIAS_AUTOMATICAS = listOf(
    "<AnalogClock" to "Analógicas",
    "<DigitalClock" to "Digitais",
    "<ComplicationSlot" to "Com widgets",
    "<ColorConfiguration" to "Troca de cor",
    "<Gyro" to "Mexem com o pulso",
    "HEART_RATE" to "Batimentos",
)

abstract class MontarCatalogo : DefaultTask() {
    @get:Input
    abstract val faces: ListProperty<String>

    @get:Input
    abstract val faceInicial: Property<String>

    /** Pasta faces/ do repositório (prévias e face.json). */
    @get:Internal
    abstract val pastaFaces: DirectoryProperty

    /** Tudo o que é lido: APKs validados, tokens, prévias e face.json. */
    @get:InputFiles
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val entradas: ConfigurableFileCollection

    @get:OutputDirectory
    abstract val assets: DirectoryProperty

    @get:OutputDirectory
    abstract val res: DirectoryProperty

    @TaskAction
    fun montar() {
        val lista = faces.get()
        val inicial = faceInicial.get()
        if (inicial !in lista) throw GradleException("gwf.faceInicial=$inicial não existe em faces/")

        val raiz = assets.get().asFile.apply { deleteRecursively(); mkdirs() }
        val destino = File(raiz, "faces").apply { mkdirs() }
        for (face in lista) {
            val pasta = pastaFaces.get().asFile.resolve(face)
            val loja = pasta.resolve("build/loja")
            loja.resolve("$face.apk").copyTo(File(destino, "$face.apk"))
            loja.resolve("${face}_token.txt").copyTo(File(destino, "${face}_token.txt"))
            copiarFicha(face, pasta, destino)
        }
        File(destino, "catalogo.txt").writeText(lista.joinToString("\n", postfix = "\n"))

        // A face inicial é instalada pelo próprio sistema quando o app é instalado.
        File(destino, "$inicial.apk").copyTo(File(raiz, "default_watchface.apk"))
        val token = File(destino, "${inicial}_token.txt").readText().trim()
        val valores = res.get().asFile.apply { deleteRecursively() }.resolve("values").apply { mkdirs() }
        File(valores, "wf_token.xml").writeText(
            """
            |<?xml version="1.0" encoding="utf-8"?>
            |<resources>
            |    <string name="default_wf_token" translatable="false">$token</string>
            |</resources>
            |""".trimMargin()
        )
    }
}

/**
 * O catálogo do app do celular: só as fichas (prévia, nome, categorias). Os APKs das faces
 * ficam no app do relógio, então aqui não precisa compilar nem validar nenhuma face.
 */
abstract class MontarCatalogoCelular : DefaultTask() {
    @get:Input
    abstract val faces: ListProperty<String>

    /** Pasta faces/ do repositório (prévias e face.json). */
    @get:Internal
    abstract val pastaFaces: DirectoryProperty

    @get:InputFiles
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val entradas: ConfigurableFileCollection

    @get:OutputDirectory
    abstract val assets: DirectoryProperty

    @TaskAction
    fun montar() {
        val raiz = assets.get().asFile.apply { deleteRecursively() }
        val destino = File(raiz, "faces").apply { mkdirs() }
        for (face in faces.get()) copiarFicha(face, pastaFaces.get().asFile.resolve(face), destino)
        File(destino, "catalogo.txt").writeText(faces.get().joinToString("\n", postfix = "\n"))
    }
}
