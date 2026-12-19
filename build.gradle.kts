import com.android.build.api.artifact.SingleArtifact
import com.android.build.api.dsl.ApplicationExtension
import com.android.build.api.variant.ApplicationAndroidComponentsExtension

plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.compose.compiler) apply false
}

// Pacote do app da loja (app/). As faces dentro dele precisam do pacote
// <app>.watchfacepush.<face>, senão o relógio recusa a instalação.
val pacoteLoja = providers.gradleProperty("gwf.pacoteApp").get()
// O validador oficial do Watch Face Push (carregado à parte, veja ValidarFaceParaLoja).
val validador by configurations.creating {
    isCanBeConsumed = false
    attributes {
        attribute(Usage.USAGE_ATTRIBUTE, objects.named(Usage.JAVA_RUNTIME))
        attribute(Category.CATEGORY_ATTRIBUTE, objects.named(Category.LIBRARY))
        attribute(LibraryElements.LIBRARY_ELEMENTS_ATTRIBUTE, objects.named(LibraryElements.JAR))
        attribute(TargetJvmEnvironment.TARGET_JVM_ENVIRONMENT_ATTRIBUTE, objects.named(TargetJvmEnvironment.STANDARD_JVM))
        attribute(Bundling.BUNDLING_ATTRIBUTE, objects.named(Bundling.EXTERNAL))
    }
}
dependencies {
    validador("com.google.android.wearable.watchface.validator:validator-push:1.0.0-alpha09")
}

val filaDoValidador = gradle.sharedServices.registerIfAbsent("filaDoValidador", FilaDoValidador::class) {
    maxParallelUsages.set(1)
}

val numeroDoBuild = providers.environmentVariable("GITHUB_RUN_NUMBER").orNull?.toInt() ?: 1

// Toda face em faces/ ganha duas versões, sem mexer no build.gradle.kts dela:
//  - avulsa: o APK de sempre (io.github.gwf.<face>), para instalar sozinho com adb;
//  - loja:   io.github.gwf.faces.watchfacepush.<face>, que vai dentro do app GWF Faces.
subprojects {
    if (projectDir.parentFile.name != "faces") return@subprojects
    val nomeDaFace = name
    pluginManager.withPlugin("com.android.application") {
        extensions.configure<ApplicationExtension> {
            flavorDimensions += "distribuicao"
            productFlavors {
                create("avulsa") {
                    dimension = "distribuicao"
                    isDefault = true
                }
                create("loja") {
                    dimension = "distribuicao"
                    applicationId = "$pacoteLoja.watchfacepush.$nomeDaFace"
                    // Número do build do GitHub Actions: o app percebe que a face mudou
                    // e atualiza a que está no relógio.
                    versionCode = numeroDoBuild
                }
            }
        }
        extensions.configure<ApplicationAndroidComponentsExtension> {
            onVariants(selector().withName("lojaRelease")) { variant ->
                tasks.register<ValidarFaceParaLoja>("prepararLoja") {
                    description = "Gera o APK da face para o app da loja e o token de validação."
                    pastaDoApk.set(variant.artifacts.get(SingleArtifact.APK))
                    pacoteDoApp.set(pacoteLoja)
                    face.set(nomeDaFace)
                    this.validador.from(rootProject.configurations.getByName("validador"))
                    usesService(filaDoValidador)
                    saida.set(layout.buildDirectory.dir("loja"))
                }
            }
        }
    }
}
