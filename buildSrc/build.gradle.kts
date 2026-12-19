// Código de build compartilhado: tarefas que preparam as faces para o app da loja.
plugins {
    `kotlin-dsl`
}

repositories {
    google()
    mavenCentral()
    // O validador oficial do Watch Face Push usa uma biblioteca que só existe no JitPack.
    maven {
        url = uri("https://jitpack.io")
        content { includeGroup("com.github.xgouchet") }
    }
}

dependencies {
    implementation("com.google.android.wearable.watchface.validator:validator-push:1.0.0-alpha09")
}
