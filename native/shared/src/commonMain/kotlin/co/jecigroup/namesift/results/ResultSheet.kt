package co.jecigroup.namesift.results

import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.api.arr
import co.jecigroup.namesift.api.asStr
import co.jecigroup.namesift.api.bool
import co.jecigroup.namesift.api.has
import co.jecigroup.namesift.api.int
import co.jecigroup.namesift.api.num
import co.jecigroup.namesift.api.obj
import co.jecigroup.namesift.api.str
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

/**
 * Turns one /api/check result into the plain-English results sheet: a verdict
 * in words, five checks, "what this means", "what to do next" and the details
 * for each check. A port of web/results.js, with its trust rules: unknown stays
 * unknown, nothing turns green without a real signal, and a PRELIMINARY PASS is
 * never called a clearance.
 */
enum class CheckState(val mark: String, val word: String) {
    OPEN("✓", "Looks open"),
    LOOK("!", "Take a look"),
    TAKEN("✕", "In use"),
    UNKNOWN("?", "Couldn't check"),
}

enum class Verdict(val code: String, val badge: String, val headline: String) {
    CLEAR("clear", "PRELIMINARY PASS", "Looks open so far"),
    CAUTION("caution", "HOLD", "Worth a closer look"),
    CONFLICT("conflict", "REJECT", "Likely taken");

    companion object {
        fun of(code: String?): Verdict = entries.firstOrNull { it.code == code } ?: CAUTION
    }
}

data class Link(val label: String, val url: String)

/** One line in a list: a bold title, a detail and an optional link. */
data class Row(val title: String, val detail: String, val extra: String? = null, val link: Link? = null, val state: CheckState? = null)

sealed interface Block {
    data class Heading(val text: String) : Block
    data class Text(val text: String) : Block
    /** The short "why this matters" footnote under a check. */
    data class Why(val text: String) : Block
    data class Rows(val rows: List<Row>, val dim: Boolean = false) : Block
    data class Pills(val pills: List<Row>) : Block
    /** All 45 classes: code to "exact" | "similar" | "none" | "unchecked". */
    data class ClassGrid(val cells: List<Pair<Int, String>>) : Block
    data class Links(val links: List<Link>) : Block
}

data class Section(
    val title: String,
    val state: CheckState,
    val summary: String,
    val blocks: List<Block>,
    val notes: List<String>,
    val next: List<String>,
    /** Replaces "Couldn't check" when part of it was checked, or it was turned off. */
    val chip: String? = null,
    /** What to list under "couldn't check automatically". Null means the whole section; empty means leave it out. */
    val uncheckedPart: String? = null,
) {
    val stateWord: String get() = chip ?: state.word

    /** The chip label: "Trademarks", without "(USPTO)". */
    val shortTitle: String get() = title.replace(" (USPTO)", "")
}

data class ResultSheet(
    val name: String,
    val verdict: Verdict,
    val explain: String,
    val checkedAt: String?,
    val durationSeconds: Double?,
    val sections: List<Section>,
    val meaning: List<String>,
    val next: List<String>,
    val disclaimer: String,
)

object Results {

    fun sheet(r: JsonObject): ResultSheet {
        val secs = listOf(trademark(r), domains(r), registries(r), social(r), storesAndWeb(r))
        val verdict = Verdict.of(r.str("verdict"))
        val meaning = secs.flatMap { it.notes }.toMutableList()
        val unknown = secs.filter { it.state == CheckState.UNKNOWN }.map { it.uncheckedPart ?: it.title.lowercase() }.filter { it.isNotEmpty() }
        if (meaning.isEmpty()) meaning += "No live trademark, website or social account turned up for this name in the checks that answered."
        if (unknown.isNotEmpty()) meaning += "Couldn't check automatically: ${unknown.joinToString(", ")}."
        val next = secs.flatMap { it.next }.toMutableList()
        if (verdict == Verdict.CLEAR) next += "If you like it, claim the website address and handles you want before you announce it."
        next += "Search the app stores and the web for the name (links below)."
        next += "Before you file, sign a lease or print anything, have a trademark attorney confirm."
        return ResultSheet(
            name = r.str("name") ?: "",
            verdict = verdict,
            explain = explain(verdict, secs),
            checkedAt = r.str("checked_at"),
            durationSeconds = r.num("duration_seconds"),
            sections = secs,
            meaning = meaning,
            next = next,
            disclaimer = r.str("disclaimer") ?: Copy.DISCLAIMER,
        )
    }

    /**
     * The sentence under the verdict. A pass only says "nothing is using this name"
     * when every check that answered came back open; otherwise it says what still
     * needs a look, so it never contradicts a taken handle further down.
     */
    fun explain(v: Verdict, secs: List<Section>): String = when (v) {
        Verdict.CLEAR -> {
            val flagged = secs.filter { it.state == CheckState.LOOK || it.state == CheckState.TAKEN }
            if (flagged.isEmpty()) {
                "Nothing we could check is using this name. Some checks couldn't answer, so this is a first pass, not a green light."
            } else {
                "No live trademark uses this exact name, but " + flagged.joinToString(" and ") { it.shortTitle.lowercase() } +
                    " need a look below. This is a first pass, not a green light."
            }
        }
        Verdict.CAUTION -> "Something already uses this name or its main word. It may still work for you, but look at the items below first."
        Verdict.CONFLICT -> "A live trademark already uses this exact name. Using it could start a dispute, so most people pick another name."
    }

    private fun handle(r: JsonObject) = (r.str("compact") ?: "").lowercase()

    private fun codes(m: JsonElement): List<String> = m.arr("class_codes").mapNotNull { it.asStr() }

    private fun markRow(m: JsonElement): Row = Row(
        title = m.str("wordmark") ?: "",
        detail = NiceClasses.list(codes(m), 2) + if (m.bool("in_target")) " · your class" else "",
        link = m.str("tsdr_url")?.let { Link("See the record", it) },
    )

    private fun plural(n: Int, one: String, many: String) = if (n == 1) one else many

    // ---------------- Trademarks ----------------

    private fun classGrid(us: JsonObject): List<Block> {
        val rows = us.arr("classes")
        if (rows.isEmpty()) return emptyList()
        val out = mutableListOf<Block>()
        val cov = us.obj("coverage")
        val hit = rows.filter { it.str("state") == "exact" || it.str("state") == "similar" }
        val rest = rows.size - hit.size
        out += Block.Heading("All 45 classes")
        out += Block.ClassGrid(rows.map { (it.str("code")?.toIntOrNull() ?: 0) to (it.str("state") ?: "unchecked") })
        val ex = hit.filter { (it.int("exact") ?: 0) > 0 }.sortedByDescending { it.int("exact") ?: 0 }
        val sim = hit.filter { (it.int("exact") ?: 0) == 0 }.sortedByDescending { it.int("similar") ?: 0 }
        if (ex.isNotEmpty()) {
            out += Block.Heading("Same name in ${ex.size} class${if (ex.size > 1) "es" else ""}")
            out += Block.Rows(ex.take(8).map {
                val s = it.int("similar") ?: 0
                Row(NiceClasses.label(it.str("code") ?: ""), "${it.int("exact")} with this exact name" + if (s > 0) " · $s similar" else "")
            })
            if (ex.size > 8) out += Block.Text("Also the same name in " + ex.drop(8).joinToString(", ") { NiceClasses.label(it.str("code") ?: "") } + ".")
        }
        if (sim.isNotEmpty()) {
            out += Block.Heading("Similar names only, in ${sim.size} class${if (sim.size > 1) "es" else ""}")
            out += Block.Text(sim.take(10).joinToString("; ") { NiceClasses.label(it.str("code") ?: "") + " · " + (it.int("similar") ?: 0) } +
                (if (sim.size > 10) "; and ${sim.size - 10} more" else "") + ".")
        }
        val total = cov.int("total")
        if (cov.bool("complete")) {
            out += Block.Text(
                (if (hit.isNotEmpty()) "No live match in the other $rest classes. " else "No live match in any of the 45 classes. ") +
                    when (total) {
                        null, 0 -> "No live mark contains this name."
                        1 -> "We read the one live mark that contains this name."
                        else -> "We read all $total live marks that contain this name."
                    },
            )
        } else {
            out += Block.Text(
                "USPTO lists $total live marks that contain this name. We read the ${cov.int("read")} closest ones, so the $rest classes " +
                    "without a match above aren't fully checked. Search them on USPTO before you count on them.",
            )
        }
        return out
    }

    fun trademark(r: JsonObject): Section {
        val us = r.obj("uspto")
        val title = "Trademarks (USPTO)"
        val status = us.str("status")
        if (status == "unknown" || status == "error") {
            return Section(
                title, CheckState.UNKNOWN, "The USPTO search didn't answer, so trademarks weren't checked.",
                listOf(Block.Text("Nothing was guessed. Try the check again in a few minutes.")),
                listOf("The trademark search didn't answer, so trademarks are unchecked."), emptyList(),
            )
        }
        val m = us.arr("matches")
        val exact = m.filter { it.str("kind") == "exact" }
        val similar = m.filter { it.str("kind") != "exact" }
        val kws = us.arr("key_words")
        val kwHits = kws.filter { (it.int("count") ?: 0) > 0 }
        val kwUnknown = kws.filter { it.str("status") == "unknown" }
        val cov = us.obj("coverage")
        val partial = cov.has("total") && cov.has("complete") && !cov.bool("complete")
        val counts = us.obj("match_counts")
        val nExact = maxOf(exact.size, counts.int("exact") ?: 0)
        val nSimilar = maxOf(similar.size, counts.int("similar") ?: 0)
        val state = when {
            exact.isNotEmpty() -> CheckState.TAKEN
            similar.isNotEmpty() || kwHits.isNotEmpty() || kwUnknown.isNotEmpty() || partial -> CheckState.LOOK
            else -> CheckState.OPEN
        }
        val summary = when {
            exact.isNotEmpty() -> "$nExact live trademark${plural(nExact, " uses", "s use")} this exact name."
            kwHits.isNotEmpty() -> "No exact match, but its main word is already a trademark."
            similar.isNotEmpty() -> "No exact match. $nSimilar similar name${plural(nSimilar, "", "s")} found."
            partial -> "No exact match in the ${cov.int("read")} closest of ${cov.int("total")} live marks. Not every class was fully read."
            else -> "No live trademark uses this name in any class."
        }
        val blocks = mutableListOf<Block>()
        if (exact.isNotEmpty()) {
            blocks += Block.Heading("Same name")
            blocks += Block.Rows(exact.take(5).map(::markRow))
            if (nExact > 5) blocks += Block.Text("+${nExact - 5} more with this exact name")
        }
        kws.forEach { k ->
            val w = (k.str("word") ?: "").uppercase()
            val count = k.int("count") ?: 0
            when {
                k.str("status") == "unknown" -> {
                    blocks += Block.Heading("The word $w on its own")
                    blocks += Block.Text("That search didn't answer, so it stays unchecked.")
                }
                count == 0 -> {
                    blocks += Block.Heading("The word $w on its own")
                    blocks += Block.Text("No live trademark is just $w.")
                }
                else -> {
                    val marks = k.arr("marks")
                    blocks += Block.Heading("The word $w on its own · $count${if (k.bool("capped")) "+" else ""} live mark${plural(count, "", "s")}")
                    blocks += Block.Text(
                        "Covers ${NiceClasses.list(marks.flatMap(::codes), 4)}. A name built on a word someone already owns can still be challenged, even with extra words added.",
                    )
                    blocks += Block.Rows(marks.take(3).map(::markRow))
                }
            }
        }
        if (similar.isNotEmpty()) {
            blocks += Block.Heading("Similar spelling or sound")
            blocks += Block.Rows(similar.take(4).map(::markRow))
        }
        val hist = us.arr("history")
        if (hist.isNotEmpty()) {
            blocks += Block.Heading("Old marks, no longer active")
            blocks += Block.Rows(hist.take(3).map(::markRow), dim = true)
        }
        blocks += classGrid(us)
        if (blocks.isEmpty()) {
            val searched = (us.str("method_detail") ?: "").substringAfter("spellings searched: ", "").ifBlank { r.str("name") ?: "" }
            blocks += Block.Text("Searched every class for: $searched.")
        }
        blocks += Block.Why(
            "Trademarks protect a name for certain kinds of products or services, called classes. The same name can live in different classes, but the same class, or a famous name, is a real risk.",
        )

        val notes = mutableListOf<String>()
        val next = mutableListOf<String>()
        if (exact.isNotEmpty()) {
            val inTarget = exact.any { it.bool("in_target") }
            notes += "$nExact live trademark${plural(nExact, "", "s")} already use${plural(nExact, "s", "")} this exact name, in " +
                NiceClasses.list(exact.flatMap(::codes), 3) + (if (inTarget) ", including your class" else "") + "."
            next += "Open the USPTO record for ${exact[0].str("wordmark")} and compare what it covers with what you sell."
        }
        kwHits.forEach { k ->
            val marks = k.arr("marks")
            val kc = marks.flatMap(::codes).toSet()
            val kt = marks.count { it.bool("in_target") }
            val count = k.int("count") ?: 0
            val w = (k.str("word") ?: "").uppercase()
            notes += "The word $w on its own is a live trademark $count${if (k.bool("capped")) "+" else ""} time${plural(count, "", "s")}" +
                (if (kc.size > 3) ", across ${kc.size} kinds of products and services" else ", in ${NiceClasses.list(kc.toList(), 3)}") +
                (if (kt > 0) ", including $kt in your class" else "") + "."
            next += "Look at the $w trademarks closest to what you do, or build the name on a different main word."
        }
        kwUnknown.forEach { notes += "The search for the word ${(it.str("word") ?: "").uppercase()} on its own didn't answer." }
        if (partial && exact.isEmpty()) notes += "USPTO has ${cov.int("total")} live marks containing this name and we read the ${cov.int("read")} closest, so some classes weren't fully checked."
        if (similar.isNotEmpty() && exact.isEmpty()) notes += "${similar.size} trademark${plural(similar.size, " is", "s are")} close in spelling or sound."
        return Section(title, state, summary, blocks, notes, next)
    }

    // ---------------- Website addresses ----------------

    fun domains(r: JsonObject): Section {
        val tlds = r.obj("domain").obj("tlds")
        val c = handle(r)
        val ents = tlds.entries.map { it.key to ((it.value as? JsonPrimitive)?.content ?: "unknown") }
        val notes = mutableListOf<String>()
        val state: CheckState
        val summary: String
        val com = tlds.str("com")
        if (ents.isEmpty() || ents.all { it.second == "unknown" }) {
            state = CheckState.UNKNOWN
            summary = "The address check didn't answer."
        } else {
            val taken = ents.filter { it.second == "taken" }.map { "." + it.first }
            state = if (com == "taken") CheckState.TAKEN else if (taken.isNotEmpty()) CheckState.LOOK else CheckState.OPEN
            summary = when {
                taken.isEmpty() -> "No website answers at any of the ${ents.size} addresses."
                com == "taken" -> "$c.com already has a website."
                else -> "In use: ${taken.joinToString(", ")}. The .com looks open."
            }
            if (com == "taken") notes += "$c.com already has a website."
        }
        val pills = ents.map { (t, v) ->
            when (v) {
                "available" -> Row("$c.$t", "Looks open", state = CheckState.OPEN)
                "taken" -> Row("$c.$t", "Has a website", state = CheckState.TAKEN)
                else -> Row("$c.$t", "No answer", state = CheckState.UNKNOWN)
            }
        }
        val blocks = listOf(
            Block.Pills(pills),
            Block.Why("\"Looks open\" means no website answers at that address. It can still be registered and parked, so confirm at the registrar you trust before you count on it."),
        )
        return Section("Website addresses", state, summary, blocks, notes, emptyList())
    }

    // ---------------- Business registries ----------------

    fun registries(r: JsonObject): Section {
        val st = r.obj("state")
        val ents = st.obj("states").entries.map { it.key to it.value }
        val title = "Business registries"
        if (st.str("status") == "not_requested" || ents.isEmpty()) {
            return Section(
                title, CheckState.UNKNOWN, "Not checked. Add the states you care about to get each state's search.",
                listOf(Block.Text(r.str("national_note") ?: "There is no single national business-name registry in the US; each state keeps its own.")),
                emptyList(), emptyList(),
            )
        }
        fun live(x: JsonElement) = x.str("check") == "live"
        val exact = ents.filter { live(it.second) && it.second.bool("exact") }
        val similar = ents.filter { live(it.second) && !it.second.bool("exact") && it.second.arr("evidence").isNotEmpty() }
        val liveOnes = ents.filter { live(it.second) }
        val manual = ents.filter { !live(it.second) }
        fun simNames(x: JsonElement) = x.arr("evidence").take(2).mapNotNull { it.str("entity") }.joinToString(", ")
        val state = when {
            exact.isNotEmpty() || similar.isNotEmpty() -> CheckState.LOOK
            manual.isNotEmpty() -> CheckState.UNKNOWN
            else -> CheckState.OPEN
        }
        fun codes(l: List<Pair<String, JsonElement>>) = l.joinToString(", ") { it.first }
        val summary = when {
            exact.isNotEmpty() -> "A business with this name is registered in ${codes(exact)}."
            similar.isNotEmpty() -> "Similar business names are on file in ${codes(similar)}."
            manual.isNotEmpty() -> (if (liveOnes.isNotEmpty()) "No match in ${codes(liveOnes)}. " else "") +
                "${codes(manual)} ${if (manual.size == 1) "needs" else "need"} a one-minute search on the state site."
            else -> "No business with this exact name in ${codes(liveOnes)}."
        }
        val rows = ents.map { (code, x) ->
            val url = x.str("manual_url") ?: x.str("url")
            val txt = if (live(x)) {
                if (x.bool("exact")) "A business with this name is on file"
                else if (x.arr("evidence").isNotEmpty()) "Similar names on file: ${simNames(x)}"
                else "No exact match on file"
            } else if (x.str("check") == "unknown") "The state site didn't answer" else "This state's site doesn't allow automatic checks"
            Row(code, txt, link = url?.let { Link("Search $code", it) })
        }
        val blocks = mutableListOf<Block>(Block.Rows(rows))
        liveOnes.forEach { (code, x) -> x.str("reason")?.let { blocks += Block.Heading("$code: $it") } }
        blocks += Block.Why("Each state keeps its own list of registered businesses. A match there doesn't own the name everywhere, but it matters if you plan to register in that state.")
        val notes = mutableListOf<String>()
        similar.forEach { notes += "Similar business names are on file in ${it.first}: ${simNames(it.second).trimEnd('.')}." }
        exact.forEach { notes += "A business with this name is registered in ${it.first}." }
        val next = if (manual.isNotEmpty())
            listOf("Search ${manual.joinToString(" and ") { it.first }} on the state site${if (manual.size > 1) "s" else ""} (buttons below). It takes about a minute each.")
        else emptyList()
        val partly = state == CheckState.UNKNOWN && liveOnes.isNotEmpty()
        return Section(
            title, state, summary, blocks, notes, next,
            chip = if (partly) "Partly checked" else null,
            uncheckedPart = if (partly) "business registries in ${codes(manual)}" else null,
        )
    }

    // ---------------- Social handles ----------------

    fun social(r: JsonObject): Section {
        val pl = r.obj("social").obj("platforms")
        val h = handle(r)
        val title = "Social handles"
        if (r.obj("social").str("status") == "skipped") return Section(
            title, CheckState.UNKNOWN, "Not checked. Social handles are turned off in Settings.",
            listOf(Block.Text("Turn them back on in Settings, then check the name again.")), emptyList(), emptyList(),
            chip = "Turned off", uncheckedPart = "",
        )
        val names = pl.keys.toList()
        if (names.isEmpty()) return Section(title, CheckState.UNKNOWN, "Not checked.", emptyList(), emptyList(), emptyList())
        fun main(p: String) = (pl[p] as? JsonObject)?.str(h) ?: "unknown"
        val known = names.filter { main(it) != "unknown" }
        val unknown = names.filter { main(it) == "unknown" }
        val taken = known.filter { main(it) == "taken" }
        val state = if (taken.isNotEmpty()) CheckState.LOOK else if (known.isNotEmpty()) CheckState.OPEN else CheckState.UNKNOWN
        val summary = when {
            taken.isNotEmpty() -> "@$h is taken on ${taken.joinToString(", ")}."
            known.isNotEmpty() -> "@$h looks free on ${known.joinToString(", ")}."
            else -> "Social sites didn't give an answer."
        }
        fun word(v: String?) = when (v) {
            "free", "available" -> "Looks free"
            "taken" -> "Taken"
            else -> "unknown"
        }
        val rows = known.map { p ->
            val alts = (pl[p] as? JsonObject)?.entries?.filter { it.key != h }
                ?.joinToString(" · ") { "@${it.key} ${word(it.value.asStr()).lowercase()}" }?.ifBlank { null }
            Row(p, "@$h: ${word(main(p))}", extra = alts, state = if (main(p) == "taken") CheckState.TAKEN else CheckState.OPEN)
        }
        val blocks = mutableListOf<Block>(Block.Pills(rows))
        if (unknown.isNotEmpty()) {
            blocks += Block.Heading("Couldn't check: ${unknown.joinToString(", ")}")
            blocks += Block.Text("These sites hide the answer from automatic checks, so we don't guess. Search them in the app.")
        }
        val notes = if (taken.isNotEmpty()) listOf("@$h is already taken on ${taken.joinToString(", ")}.") else emptyList()
        return Section(title, state, summary, blocks, notes, emptyList())
    }

    // ---------------- App stores and the web ----------------

    fun storesAndWeb(r: JsonObject): Section {
        val q = urlEncode(r.str("name") ?: "")
        val apple = r.obj("apps").obj("apple")
        val hits = apple.arr("matches").filter { !it.str("name").isNullOrBlank() }
        var state = CheckState.UNKNOWN
        val notes = mutableListOf<String>()
        val blocks = mutableListOf<Block>()
        val summary: String
        if (apple.str("status") == "taken" && hits.isNotEmpty()) {
            state = CheckState.LOOK
            summary = "An App Store app already uses this name."
            val seller = hits[0].str("seller")
            notes += "An App Store app is already named ${hits[0].str("name")}" + (if (seller != null) " (by $seller)" else "") + "."
            blocks += Block.Rows(hits.map { Row(it.str("name") ?: "", it.str("seller") ?: "App Store", link = it.str("url")?.let { u -> Link("See the app", u) }) })
        } else if (apple.str("status") == "open") {
            summary = "No App Store app uses this exact name. Google Play and the web aren't checked automatically."
            blocks += Block.Text("Apple App Store: no app with this exact name right now.")
        } else {
            summary = "Not checked automatically yet. A few taps to look yourself."
        }
        blocks += Block.Text("Apps, plugins and companies can use a name without a trademark. These links search for it:")
        blocks += Block.Links(
            listOf(
                Link("Search the web", "https://www.google.com/search?q=%22$q%22"),
                Link("Google Play", "https://play.google.com/store/search?q=$q&c=apps"),
                Link("Apple App Store", "https://www.google.com/search?q=site%3Aapps.apple.com+%22$q%22"),
            ),
        )
        val partly = apple.str("status") == "open"
        return Section(
            "App stores and the web", state, summary, blocks, notes, emptyList(),
            chip = if (partly) "Partly checked" else null, uncheckedPart = if (partly) "Google Play and the web" else null,
        )
    }

    internal fun urlEncode(s: String): String = buildString {
        for (b in s.encodeToByteArray()) {
            val c = b.toInt().toChar()
            if (c.isLetterOrDigit() && b >= 0 || c in "-_.~") append(c)
            else append('%').append(((b.toInt() and 0xff) or 0x100).toString(16).substring(1).uppercase())
        }
    }
}
