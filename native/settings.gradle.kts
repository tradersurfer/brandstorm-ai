// Google's Maven holds the Android tools; skip it for a shared-only build.
val sharedOnly = providers.gradleProperty("namesift.sharedOnly").isPresent

pluginManagement {
    val sharedOnly = providers.gradleProperty("namesift.sharedOnly").isPresent
    repositories {
        if (!sharedOnly) google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        if (!sharedOnly) google()
        mavenCentral()
    }
}

rootProject.name = "namesift"

include(":shared")
// The Android app needs the Android SDK. Leave it out with -Pnamesift.sharedOnly
// to build and test the shared logic on any machine with a JDK.
if (!sharedOnly) {
    include(":androidApp")
}
