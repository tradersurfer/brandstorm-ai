package co.jecigroup.namesift.content

import co.jecigroup.namesift.library.RuledOut
import co.jecigroup.namesift.library.RuledOutName
import co.jecigroup.namesift.library.SavedCheck
import co.jecigroup.namesift.results.Verdict

/** Where a search result goes when it's tapped. */
sealed interface Target {
    data class Saved(val id: String) : Target
    data class RuledOutName(val name: String) : Target
    data class GuidePage(val slug: String) : Target
    data class Help(val question: String) : Target
    data class ClassRow(val query: String) : Target
    data class StateRow(val query: String) : Target
    data object Industries : Target
    data class Screen(val route: String) : Target
}

data class Hit(val group: String, val title: String, val detail: String, val target: Target)

/** Search over the app's own content and the names on this device. Nothing typed leaves the phone. */
class Search(private val content: Content) {
    private data class Entry(val hit: Hit, val words: String = "", val body: String = "", val weight: Double = 1.0)

    private val screens = listOf(
        Entry(Hit("Pages", "Check a name", "Run a name through every source", Target.Screen("check")), "start new"),
        Entry(Hit("Pages", "Your library", "Checks you saved", Target.Screen("library")), "saved projects"),
        Entry(Hit("Pages", "Ruled out names", "Names that came back Hold or Reject", Target.Screen("ruledout")), "rejected reject hold"),
        Entry(Hit("Pages", "Plans and prices", "Free, Starter, Pro and the Full report", Target.Screen("plans")), "cost price pay upgrade starter pro limit"),
        Entry(Hit("Pages", "Account", "Your plan, log in and restore a purchase", Target.Screen("account")), "sign in login email restore"),
        Entry(Hit("Pages", "Settings", "Your industry, states, text size and saved data", Target.Screen("settings")), "text size vibration delete data"),
        Entry(Hit("Pages", "Industries and classes", "What each trademark class covers", Target.Screen("industries")), "nice goods services"),
        Entry(Hit("Pages", "State registries", "The official search for every state", Target.Screen("states")), "secretary of state llc sos"),
        Entry(Hit("Pages", "Naming guides", "Short reads on picking a name", Target.Screen("guides")), "learn articles tips"),
        Entry(Hit("Pages", "Sample report", "A full report on a made-up name", Target.Screen("sample")), "example demo"),
        Entry(Hit("Pages", "Help", "Quick answers and support", Target.Screen("help")), "faq questions support contact"),
    )

    private val index: List<Entry> = screens +
        content.guides.map { g -> Entry(Hit("Guides", g.title, g.summary, Target.GuidePage(g.slug)), body = g.blocks.joinToString(" ") { it.text + " " + it.items.joinToString(" ") }, weight = 1.1) } +
        content.help.flatMap { it.items }.map { Entry(Hit("Answers", it.q, it.a, Target.Help(it.q)), weight = 0.9) } +
        content.industries.map { Entry(Hit("Industries and classes", it.name, it.examples, Target.Industries)) } +
        content.classes.map { Entry(Hit("Industries and classes", "Class ${it.number}: ${it.name}", it.covers, Target.ClassRow("class ${it.number}")), weight = 0.95) } +
        content.states.map { Entry(Hit("States", it.name, (if (it.live) "We check it for you. " else "Official search link. ") + it.portal, Target.StateRow(it.name)), words = it.code) }

    val starters: List<Hit> = screens.filter { (it.hit.target as Target.Screen).route in setOf("industries", "states", "guides", "sample", "plans", "help") }.map { it.hit }

    fun mine(saved: List<SavedCheck>, ruledOut: List<RuledOutName>): List<Hit> {
        val have = saved.map { RuledOut.norm(it.name) }.toSet()
        return saved.map { Hit(MINE, it.name, word(it.verdict) + " · saved in your Library", Target.Saved(it.id)) } +
            ruledOut.filter { it.key !in have }.map { Hit(MINE, it.name, it.word + " · on your Ruled out list", Target.RuledOutName(it.name)) }
    }

    /** Groups in best-first order, six results each at most. Every word has to match something. */
    fun find(query: String, mine: List<Hit>): List<Pair<String, List<Hit>>> {
        val words = query.lowercase().split(Regex("[^a-z0-9.$]+")).filter { it.isNotEmpty() }
        if (words.isEmpty()) return emptyList()
        val ranked = (mine.map { Entry(it, weight = 2.0) } + index)
            .mapNotNull { e -> score(e, words).takeIf { it > 0 }?.let { it to e.hit } }
            .sortedByDescending { it.first }.map { it.second }
        return ranked.groupBy { it.group }.map { (g, hits) -> g to hits.take(6) }
    }

    private fun score(e: Entry, words: List<String>): Double {
        val t = " " + e.hit.title.lowercase().replace(Regex("[^a-z0-9.$]+"), " ")
        val k = " " + e.words.lowercase()
        val s = " " + e.hit.detail.lowercase()
        val b = " " + e.body.lowercase()
        var n = 0
        for (w in words) {
            n += when {
                " $w" in t -> 10
                " $w" in k -> 7
                w.length > 2 && w in t -> 5
                " $w" in s -> 4
                w.length > 2 && " $w" in b -> 2
                else -> return 0.0
            }
        }
        return n * e.weight
    }

    companion object {
        const val MINE = "Your names"
        fun word(verdict: String) = when (Verdict.of(verdict)) {
            Verdict.CLEAR -> "Preliminary pass"
            Verdict.CAUTION -> "Hold"
            Verdict.CONFLICT -> "Reject"
        }
    }
}
