// GWF Faces: um só app para a Play Store com todas as faces de faces/.
// Cada face entra como um APK separado dentro do app e é instalada no relógio
// pela API Watch Face Push (Wear OS 6 ou mais novo).
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.compose.compiler)
}

val pacoteLoja = providers.gradleProperty("gwf.pacoteApp").get()

// Toda pasta em faces/ com build.gradle.kts entra no app, sem precisar listar aqui.
val todasAsFaces = rootProject.file("faces").listFiles()
    .orEmpty()
    .filter { File(it, "build.gradle.kts").exists() }
    .map { it.name }
    .sorted()

// Chave de upload da Play Store: vem de variáveis de ambiente (segredos do GitHub),
// nunca do repositório. Sem elas, o build de release sai sem assinatura.
val chaveUpload = providers.environmentVariable("GWF_UPLOAD_KEYSTORE").orNull
    ?.let { rootProject.file(it) }
    ?.takeIf { it.exists() }

android {
    namespace = "io.github.gwf.faces"
    compileSdk = 36

    defaultConfig {
        applicationId = pacoteLoja
        // A API Watch Face Push só existe a partir do Wear OS 6 (API 36).
        minSdk = 36
        targetSdk = 36
        // Cada build do GitHub Actions ganha um número maior, como a Play Store exige.
        // O app do celular (celular/) tem o mesmo pacote e usa o número sem o milhão: na loja,
        // dois APKs do mesmo pacote não podem ter o mesmo versionCode.
        val numeroDoBuild = providers.environmentVariable("GITHUB_RUN_NUMBER").orNull?.toInt() ?: 1
        versionCode = 1_000_000 + numeroDoBuild
        versionName = "1.0.$numeroDoBuild"
    }

    signingConfigs {
        // Chave de debug fixa do app. Precisa ser diferente da chave das faces
        // (keystore/debug.keystore), regra do Watch Face Push.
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

    // Protocolo da conversa com o app do celular, igual nos dois lados.
    sourceSets.getByName("main").kotlin.directories.add("../comum/src/main/java")

    androidResources {
        // Os APKs das faces vão dentro do app como estão, sem compressão extra.
        noCompress += "apk"
    }
}

dependencies {
    implementation(platform(libs.compose.bom))
    implementation(libs.compose.ui)
    implementation(libs.wear.compose.material3)
    implementation(libs.wear.compose.foundation)
    implementation(libs.wear.compose.navigation)
    implementation(libs.activity.compose)
    implementation(libs.lifecycle.viewmodel.compose)
    implementation(libs.lifecycle.runtime.compose)
    implementation(libs.watchface.push)
    implementation(libs.play.services.wearable)
}

// Junta as faces (APK "loja" validado + token + prévia + nome) dentro dos assets do app.
val montarCatalogo = tasks.register<MontarCatalogo>("montarCatalogo") {
    description = "Coloca todas as faces de faces/ dentro do app GWF Faces."
    faces.set(todasAsFaces)
    faceInicial.set(providers.gradleProperty("gwf.faceInicial"))
    pastaFaces.set(rootProject.layout.projectDirectory.dir("faces"))
    for (face in todasAsFaces) {
        dependsOn(":$face:prepararLoja")
        entradas.from(rootProject.file("faces/$face/build/loja"))
        entradas.from(rootProject.file("faces/$face/face.json"))
        entradas.from(rootProject.file("faces/$face/src/main/res/drawable-nodpi/preview.png"))
        entradas.from(rootProject.file("faces/$face/src/main/res/raw/watchface.xml"))
    }
    assets.set(layout.buildDirectory.dir("generated/catalogo/assets"))
    res.set(layout.buildDirectory.dir("generated/catalogo/res"))
}

androidComponents {
    onVariants { variant ->
        variant.sources.assets?.addGeneratedSourceDirectory(montarCatalogo, MontarCatalogo::assets)
        variant.sources.res?.addGeneratedSourceDirectory(montarCatalogo, MontarCatalogo::res)
    }
}
