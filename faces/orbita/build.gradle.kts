plugins {
    alias(libs.plugins.android.application)
}

android {
    enableKotlin = false
    namespace = "io.github.gwf.orbita"
    compileSdk = 33

    defaultConfig {
        applicationId = "io.github.gwf.orbita"
        minSdk = 33
        targetSdk = 33
        versionCode = 1
        versionName = "0.1.0"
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
