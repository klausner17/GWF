import com.google.android.wearable.watchface.validator.client.DwfValidatorFactory
import java.io.File
import javax.inject.Inject
import org.gradle.api.DefaultTask
import org.gradle.api.GradleException
import org.gradle.api.file.ConfigurableFileCollection
import org.gradle.api.file.DirectoryProperty
import org.gradle.api.file.RegularFileProperty
import org.gradle.api.provider.Property
import org.gradle.api.tasks.Classpath
import org.gradle.api.tasks.Input
import org.gradle.api.tasks.InputDirectory
import org.gradle.api.tasks.OutputDirectory
import org.gradle.api.tasks.PathSensitive
import org.gradle.api.tasks.PathSensitivity
import org.gradle.api.tasks.TaskAction
import org.gradle.workers.WorkAction
import org.gradle.workers.WorkParameters
import org.gradle.workers.WorkerExecutor

/**
 * Passa o APK "loja" de uma face pelo validador oficial do Watch Face Push e guarda,
 * lado a lado, o APK (<face>.apk) e o token de validação (<face>_token.txt).
 * O relógio só aceita instalar uma face pelo app se ela vier com esse token.
 */
abstract class ValidarFaceParaLoja : DefaultTask() {
    /** Pasta onde o Android Gradle Plugin deixa o APK da variante lojaRelease. */
    @get:InputDirectory
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val pastaDoApk: DirectoryProperty

    /** Pacote do app da loja (io.github.gwf.faces): o token só vale para ele. */
    @get:Input
    abstract val pacoteDoApp: Property<String>

    @get:Input
    abstract val face: Property<String>

    /** O validador e as dependências dele, carregados longe do Android Gradle Plugin. */
    @get:Classpath
    abstract val validador: ConfigurableFileCollection

    @get:OutputDirectory
    abstract val saida: DirectoryProperty

    @get:Inject
    abstract val workers: WorkerExecutor

    @TaskAction
    fun validar() {
        val apk = pastaDoApk.get().asFile.listFiles { f -> f.extension == "apk" }?.singleOrNull()
            ?: throw GradleException("Esperava um único APK em ${pastaDoApk.get().asFile}")
        workers.classLoaderIsolation { classpath.from(validador) }
            .submit(AcaoValidar::class.java) {
                this.apk.set(apk)
                pacote.set(pacoteDoApp)
                nome.set(face)
                pasta.set(saida)
            }
        // Espera terminar aqui, para a fila (FilaDoValidador) valer de verdade.
        workers.await()
    }
}

interface ParametrosValidar : WorkParameters {
    val apk: RegularFileProperty
    val pacote: Property<String>
    val nome: Property<String>
    val pasta: DirectoryProperty
}

abstract class AcaoValidar : WorkAction<ParametrosValidar> {
    override fun execute() {
        val apk = parameters.apk.get().asFile
        val face = parameters.nome.get()
        val resultado = DwfValidatorFactory.create().validate(apk, parameters.pacote.get())
        val falhas = resultado.failures()
        if (falhas.isNotEmpty()) {
            val texto = falhas.joinToString("\n") { "  - ${it.name()}: ${it.failureMessage()}" }
            throw GradleException("A face $face não passou no validador do Watch Face Push:\n$texto")
        }
        val token = resultado.validationToken()
        if (token.isNullOrEmpty()) throw GradleException("O validador não gerou token para $face")

        val pasta = parameters.pasta.get().asFile
        pasta.deleteRecursively()
        pasta.mkdirs()
        apk.copyTo(File(pasta, "$face.apk"))
        File(pasta, "${face}_token.txt").writeText(token)
    }
}

/**
 * Fila de um lugar só: o validador do Google não aguenta rodar duas faces ao mesmo tempo
 * (falha com "Stream closed"), então as faces passam por ele uma de cada vez.
 */
abstract class FilaDoValidador : org.gradle.api.services.BuildService<org.gradle.api.services.BuildServiceParameters.None>
