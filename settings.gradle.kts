pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        // Usado só pelo validador oficial do Watch Face Push.
        maven {
            url = uri("https://jitpack.io")
            content { includeGroup("com.github.xgouchet") }
        }
    }
}

rootProject.name = "GWF"

// App da loja: junta todas as faces num só aplicativo (pasta app/).
include(":app")
// O mesmo app para o celular: escolhe a face e manda para o relógio.
include(":celular")

// Cada pasta em faces/ é uma face (um APK).
file("faces").listFiles()
    ?.filter { File(it, "build.gradle.kts").exists() }
    ?.sortedBy { it.name }
    ?.forEach { dir ->
        include(":${dir.name}")
        project(":${dir.name}").projectDir = dir
    }
