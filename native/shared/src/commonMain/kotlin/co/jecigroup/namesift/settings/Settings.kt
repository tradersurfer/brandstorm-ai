package co.jecigroup.namesift.settings

import co.jecigroup.namesift.api.NameSiftJson
import co.jecigroup.namesift.api.Usage
import co.jecigroup.namesift.storage.KeyValueStore
import kotlinx.serialization.Serializable

/** Choices every check and screen reads. Kept on this device only, like everything else. */
@Serializable
data class Settings(
    val industry: String = "",
    val states: List<String> = emptyList(),
    /** Ask the social sites during a check. */
    val social: Boolean = true,
    /** Show why a name failed before a check is spent on it again. */
    val warn: Boolean = true,
    /** Add Hold and Reject names to Ruled out. */
    val keep: Boolean = true,
    val largeText: Boolean = false,
    val haptics: Boolean = true,
)

class SettingsRepo(private val store: KeyValueStore) {
    private val key = "namesift.settings.v1"
    private val usageKey = "namesift.usage.v1"

    var value: Settings = store.get(key)?.let { runCatching { NameSiftJson.decodeFromString(Settings.serializer(), it) }.getOrNull() } ?: Settings()
        private set

    fun update(change: (Settings) -> Settings): Settings {
        val next = change(value).let { it.copy(states = it.states.distinct().take(MAX_STATES)) }
        value = next
        store.put(key, NameSiftJson.encodeToString(Settings.serializer(), next))
        return next
    }

    /** The allowance the server sent with the last check. */
    var usage: Usage?
        get() = store.get(usageKey)?.let { runCatching { NameSiftJson.decodeFromString(Usage.serializer(), it) }.getOrNull() }
        set(u) = store.put(usageKey, u?.let { NameSiftJson.encodeToString(Usage.serializer(), it) })

    companion object {
        const val MAX_STATES = 8

        /** "3 of 20 checks used this month", or null when it isn't known for this month ("2026-12"). */
        fun usageLine(u: Usage?, month: String): String? {
            val limit = u?.limit ?: return null
            return if (u.month == month) "${minOf(u.used, limit)} of $limit checks used this month" else null
        }
    }
}
