package co.jecigroup.namesift.library

import co.jecigroup.namesift.api.NameSiftJson
import co.jecigroup.namesift.api.str
import co.jecigroup.namesift.storage.KeyValueStore
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

/** One saved check. The full result is kept so it reopens exactly as it came back. */
@Serializable
data class SavedCheck(
    val id: String,
    val result: JsonObject,
    val savedAt: Long,
    val project: String? = null,
) {
    val name: String get() = result.str("name") ?: ""
    val verdict: String get() = result.str("verdict") ?: "caution"
    val checkedAt: String? get() = result.str("checked_at")
}

/** A brand project groups saved checks (Starter up to 2, Pro up to 5). */
@Serializable
data class BrandProject(val id: String, val name: String)

@Serializable
private data class LibraryData(val items: List<SavedCheck> = emptyList(), val projects: List<BrandProject> = emptyList())

/** The Library: saved checks on this device (Starter and Pro). Nothing goes to a server. */
class Library(private val store: KeyValueStore, private val now: () -> Long, private val maxProjects: () -> Int = { MAX_PROJECTS }) {
    private val key = "namesift.library.v1"

    private fun load(): LibraryData = store.get(key)?.let {
        runCatching { NameSiftJson.decodeFromString(LibraryData.serializer(), it) }.getOrNull()
    } ?: LibraryData()

    private fun save(d: LibraryData) = store.put(key, NameSiftJson.encodeToString(LibraryData.serializer(), d))

    val items: List<SavedCheck> get() = load().items
    val projects: List<BrandProject> get() = load().projects

    /** Same name checked at the same time = the same check. */
    fun find(result: JsonObject): SavedCheck? = items.firstOrNull { same(it.result, result) }

    fun save(result: JsonObject, project: String? = null): SavedCheck {
        val d = load()
        val existing = d.items.firstOrNull { same(it.result, result) }
        val item = existing?.copy(project = project ?: existing.project)
            ?: SavedCheck(newId(), result, now(), project)
        val rest = d.items.filterNot { it.id == item.id }
        save(d.copy(items = (listOf(item) + rest).take(MAX_ITEMS)))
        return item
    }

    fun remove(id: String) {
        val d = load()
        save(d.copy(items = d.items.filterNot { it.id == id }))
    }

    fun setProject(id: String, project: String?) {
        val d = load()
        save(d.copy(items = d.items.map { if (it.id == id) it.copy(project = project) else it }))
    }

    fun addProject(name: String): BrandProject? {
        val d = load()
        val clean = name.trim().take(40)
        if (clean.isEmpty() || d.projects.size >= maxProjects()) return null
        val p = BrandProject(newId(), clean)
        save(d.copy(projects = d.projects + p))
        return p
    }

    fun removeProject(id: String) {
        val d = load()
        save(d.copy(projects = d.projects.filterNot { it.id == id }, items = d.items.map { if (it.project == id) it.copy(project = null) else it }))
    }

    /** Deletes every saved check and project on this device. */
    fun clear() = save(LibraryData())

    private var counter = 0
    private fun newId(): String = now().toString(36) + (counter++).toString(36)

    companion object {
        const val MAX_ITEMS = 200
        const val MAX_PROJECTS = 5

        /**
         * The saved check behind a ruled out name: the very same check when it was
         * saved, otherwise the newest saved check of that name. Null when none.
         */
        fun savedFor(e: RuledOutName, items: List<SavedCheck>): SavedCheck? {
            val mine = items.filter { RuledOut.norm(it.name) == e.key }
            return mine.firstOrNull { it.checkedAt == e.checkedAt } ?: mine.maxByOrNull { it.checkedAt ?: "" }
        }

        fun same(a: JsonObject, b: JsonObject) =
            a.str("name")?.lowercase() == b.str("name")?.lowercase() && a.str("checked_at") == b.str("checked_at")
    }
}
