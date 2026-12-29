package co.jecigroup.namesift.library

import co.jecigroup.namesift.content.Industry

enum class SavedOrder(val label: String) { NEW("Newest first"), OLD("Oldest first"), AZ("A to Z") }
enum class RuledOutOrder(val label: String) { NEW("Newest first"), AZ("A to Z"), MOST("Checked most") }

/** Find, filter and order for the two lists. The website does the same in library.js and rejected.js. */
object Filters {
    fun saved(items: List<SavedCheck>, find: String = "", verdict: String = "", order: SavedOrder = SavedOrder.NEW): List<SavedCheck> {
        val q = find.trim()
        val kept = items.filter { (verdict.isEmpty() || it.verdict == verdict) && (q.isEmpty() || it.name.contains(q, ignoreCase = true)) }
        return when (order) {
            SavedOrder.NEW -> kept.sortedByDescending { it.checkedAt ?: "" }
            SavedOrder.OLD -> kept.sortedBy { it.checkedAt ?: "" }
            SavedOrder.AZ -> kept.sortedBy { it.name.lowercase() }
        }
    }

    fun ruledOut(items: List<RuledOutName>, find: String = "", verdict: String = "", industry: Industry? = null, order: RuledOutOrder = RuledOutOrder.NEW): List<RuledOutName> {
        val q = find.trim()
        val kept = items.filter { (verdict.isEmpty() || it.verdict == verdict) && (q.isEmpty() || it.name.contains(q, ignoreCase = true)) && (industry == null || hits(it, industry)) }
        return when (order) {
            RuledOutOrder.NEW -> kept.sortedByDescending { it.checkedAt ?: "" }
            RuledOutOrder.AZ -> kept.sortedBy { it.name.lowercase() }
            RuledOutOrder.MOST -> kept.sortedByDescending { it.times }
        }
    }

    fun hits(e: RuledOutName, i: Industry): Boolean = e.classes.any { it.code in i.classes }
}
