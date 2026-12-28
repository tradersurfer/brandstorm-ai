// The Android Gradle plugin sits on the root classpath (so the Kotlin plugin can see it),
// unless -Pnamesift.sharedOnly is set to build only the shared module without Google's Maven.
buildscript {
    repositories {
        if (!project.hasProperty("namesift.sharedOnly")) google()
        mavenCentral()
    }
    dependencies {
        if (!project.hasProperty("namesift.sharedOnly")) {
            classpath("com.android.tools.build:gradle:8.9.3")
        }
    }
}

plugins {
    alias(libs.plugins.kotlin.multiplatform) apply false
    alias(libs.plugins.kotlin.serialization) apply false
    alias(libs.plugins.kotlin.compose) apply false
}
