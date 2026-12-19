plugins {
    alias(libs.plugins.android.application)
}

android {
    enableKotlin = false
    namespace = "io.github.gwf.musculacao"
    compileSdk = 33

    defaultConfig {
        applicationId = "io.github.gwf.musculacao"
        minSdk = 33
        targetSdk = 33
        versionCode = 1
        versionName = "0.1.0"
    }

    // Chave de debug fixa (no repositório), para que cada build novo instale por cima do anterior.
    signingConfigs {
        getByName("debug") {
            storeFile = rootProject.file("keystore/debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }

    buildTypes {
        debug {
            isMinifyEnabled = true
        }
        release {
            isMinifyEnabled = true
            // Mantém os recursos: a face é só XML + imagens.
            isShrinkResources = false
            // Troque pela sua chave antes de publicar na Play Store.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
