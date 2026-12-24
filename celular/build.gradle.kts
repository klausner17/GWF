// GWF Faces para celular: mostra todas as faces e manda a escolhida para o relógio.
// Quem instala a face é o app do relógio (app/); este só leva as prévias.
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.compose.compiler)
}

// Toda pasta em faces/ com build.gradle.kts entra no app, igual ao app do relógio.
val todasAsFaces = rootProject.file("faces").listFiles()
    .orEmpty()
    .filter { File(it, "build.gradle.kts").exists() }
    .map { it.name }
    .sorted()

val chaveUpload = providers.environmentVariable("GWF_UPLOAD_KEYSTORE").orNull
    ?.let { rootProject.file(it) }
    ?.takeIf { it.exists() }

android {
    namespace = "io.github.gwf.faces.celular"
    compileSdk = 36

    defaultConfig {
        // Mesmo pacote e mesma chave do app do relógio: sem isso o Android não deixa os
        // dois conversarem.
        applicationId = providers.gradleProperty("gwf.pacoteApp").get()
        minSdk = 26
        targetSdk = 36
        versionCode = providers.environmentVariable("GITHUB_RUN_NUMBER").orNull?.toInt() ?: 1
        versionName = "1.0.$versionCode"
    }

    signingConfigs {
        getByName("debug") {
            storeFile = rootProject.file("keystore/app-debug.keystore")
            storePassword = "android"
            keyAlias = "appdebug"
            keyPassword = "android"
        }
        if (chaveUpload != null) {
            create("upload") {
                storeFile = chaveUpload
                storePassword = providers.environmentVariable("GWF_UPLOAD_KEYSTORE_PASSWORD").get()
                keyAlias = providers.environmentVariable("GWF_UPLOAD_KEY_ALIAS").get()
                keyPassword = providers.environmentVariable("GWF_UPLOAD_KEY_PASSWORD").get()
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            signingConfig = if (chaveUpload != null) signingConfigs.getByName("upload") else null
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
    }

    // Protocolo da conversa com o relógio, igual nos dois lados.
    sourceSets.getByName("main").kotlin.directories.add("../comum/src/main/java")
}

dependencies {
    implementation(platform(libs.compose.bom))
    implementation(libs.compose.ui)
    implementation(libs.compose.material3)
    implementation(libs.activity.compose)
    implementation(libs.lifecycle.viewmodel.compose)
    implementation(libs.lifecycle.runtime.compose)
    implementation(libs.play.services.wearable)
    implementation(libs.coroutines.play.services)
}

val montarCatalogo = tasks.register<MontarCatalogoCelular>("montarCatalogo") {
    description = "Coloca as prévias e os nomes das faces dentro do app do celular."
    faces.set(todasAsFaces)
    pastaFaces.set(rootProject.layout.projectDirectory.dir("faces"))
    for (face in todasAsFaces) {
        entradas.from(rootProject.file("faces/$face/face.json"))
        entradas.from(rootProject.file("faces/$face/src/main/res/drawable-nodpi/preview.png"))
        entradas.from(rootProject.file("faces/$face/src/main/res/raw/watchface.xml"))
    }
    assets.set(layout.buildDirectory.dir("generated/catalogo/assets"))
}

androidComponents {
    onVariants { variant ->
        variant.sources.assets?.addGeneratedSourceDirectory(montarCatalogo, MontarCatalogoCelular::assets)
    }
}
