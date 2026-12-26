package co.jecigroup.namesift.storage

/**
 * Small text store on the device. Android backs it with SharedPreferences,
 * iOS with UserDefaults. Everything NameSift keeps (Library, Ruled out,
 * plan, quota cookie) is saved through this, on the device only.
 */
interface KeyValueStore {
    fun get(key: String): String?
    fun put(key: String, value: String?)
}

/** For tests and previews. */
class MemoryStore(private val map: MutableMap<String, String> = mutableMapOf()) : KeyValueStore {
    override fun get(key: String): String? = map[key]
    override fun put(key: String, value: String?) {
        if (value == null) map.remove(key) else map[key] = value
    }
}
