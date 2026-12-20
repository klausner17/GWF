// Código de build compartilhado: tarefas que preparam as faces para o app da loja.
plugins {
    `kotlin-dsl`
}

repositories {
    google()
    mavenCentral()
    maven {
        url = uri("https://jitpack.io")
        content { includeGroup("com.github.xgouchet") }
    }
}

dependencies {
    // Só para compilar. Na hora de rodar, o validador é carregado à parte
    // (configuração "validador" no build.gradle.kts da raiz), porque as dependências
    // dele brigam com as do Android Gradle Plugin.
    compileOnly("com.google.android.wearable.watchface.validator:validator-push:1.0.0-alpha09")

    // Converte as prévias das faces para WebP dentro do app GWF Faces (bem menores que PNG).
    implementation("com.github.usefulness:webp-imageio:0.11.0")
}
