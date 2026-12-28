package co.jecigroup.namesift.library

import co.jecigroup.namesift.api.NameSiftJson
import co.jecigroup.namesift.api.arr
import co.jecigroup.namesift.api.bool
import co.jecigroup.namesift.api.int
import co.jecigroup.namesift.api.obj
import co.jecigroup.namesift.api.asStr
import co.jecigroup.namesift.api.has
import co.jecigroup.namesift.api.str
import co.jecigroup.namesift.storage.KeyValueStore
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

@Serializable
data class ClassHit(val code: String, val state: String, val exact: Int = 0, val similar: Int = 0)

/** A name a check marked Reject or Hold, with why, kept so a check isn't spent on it twice. */
@Serializable
data class RuledOutName(
    val key: String,
    val name: String,
    val verdict: String,
    val reasons: List<String> = emptyList(),
    val classes: List<ClassHit> = emptyList(),
    val partial: Boolean = false,
    val checkedAt: String? = null,
    val times: Int = 1,
) {
    val word: String get() = WORD[verdict] ?: verdict

    companion object {
        val WORD = mapOf("conflict" to "Reject", "caution" to "Hold")
    }
}

enum class RuledOutChange { ADDED, UPDATED, CLEARED }

/**
 * Ruled out names, on this device only. Everyone gets the record and the
 * "you checked this already" note. Free keeps the last 10; Starter and Pro keep 200.
 */
class RuledOut(private val store: KeyValueStore, private val paid: () -> Boolean) {
    private val key = "namesift.ruledout.v1"

    val cap: Int get() = if (paid()) PAID_MAX else FREE_MAX

    val items: List<RuledOutName> get() = load().take(cap)

    private fun load(): List<RuledOutName> = store.get(key)?.let {
        runCatching { NameSiftJson.decodeFromString(kotlinx.serialization.builtins.ListSerializer(RuledOutName.serializer()), it) }.getOrNull()
    } ?: emptyList()

    private fun save(list: List<RuledOutName>) =
        store.put(key, NameSiftJson.encodeToString(kotlinx.serialization.builtins.ListSerializer(RuledOutName.serializer()), list.take(cap)))

    fun find(name: String): RuledOutName? = norm(name).takeIf { it.isNotEmpty() }?.let { k -> load().firstOrNull { it.key == k } }

    /** Call after every fresh check. */
    fun record(r: JsonObject): RuledOutChange? {
        val name = r.str("name") ?: return null
        val k = norm(name)
        val list = load().toMutableList()
        val i = list.indexOfFirst { it.key == k }
        val verdict = r.str("verdict")
        if (verdict == "conflict" || verdict == "caution") {
            var e = entryFrom(r)
            if (i != -1) {
                e = e.copy(times = list[i].times + 1)
                list.removeAt(i)
            }
            list.add(0, e)
            save(list)
            return if (i != -1) RuledOutChange.UPDATED else RuledOutChange.ADDED
        }
        if (i != -1) {
            list.removeAt(i)
            save(list)
            return RuledOutChange.CLEARED
        }
        return null
    }

    fun remove(key: String) = save(load().filterNot { it.key == key })
    fun clear() = save(emptyList())

    companion object {
        const val FREE_MAX = 10
        const val PAID_MAX = 200

        /** "My CEO", "myCEO" and "my-ceo" are the same name to a re-check. */
        fun norm(name: String) = name.lowercase().filter { it in 'a'..'z' || it in '0'..'9' }

        fun changeNote(what: RuledOutChange?, name: String): String = when (what) {
            RuledOutChange.ADDED -> "Added $name to your ruled out names on this device, with the reasons."
            RuledOutChange.UPDATED -> "Updated $name in your ruled out names."
            RuledOutChange.CLEARED -> "$name was on your ruled out names. It looks open now, so it came off the list."
            null -> ""
        }

        fun classesOf(r: JsonObject): List<ClassHit> {
            val us = r.obj("uspto")
            val rows = us.arr("classes")
            if (rows.isNotEmpty()) {
                return rows.filter { it.str("state") == "exact" || it.str("state") == "similar" }
                    .map { ClassHit(it.str("code") ?: "", it.str("state") ?: "similar", it.int("exact") ?: 0, it.int("similar") ?: 0) }
            }
            val out = linkedMapOf<String, ClassHit>()
            us.arr("matches").forEach { m ->
                m.arr("class_codes").mapNotNull { it.asStr() }.forEach { code ->
                    val o = out[code] ?: ClassHit(code, "similar")
                    out[code] = if (m.str("kind") == "exact") o.copy(state = "exact", exact = o.exact + 1) else o.copy(similar = o.similar + 1)
                }
            }
            return out.values.sortedBy { it.code }
        }

        fun entryFrom(r: JsonObject): RuledOutName {
            val cov = r.obj("uspto").obj("coverage")
            return RuledOutName(
                key = norm(r.str("name") ?: ""),
                name = r.str("name") ?: "",
                verdict = r.str("verdict") ?: "caution",
                reasons = r.arr("reasons").mapNotNull { it.asStr() }.take(4),
                classes = classesOf(r),
                partial = cov.has("complete") && !cov.bool("complete"),
                checkedAt = r.str("checked_at"),
            )
        }
    }
}
