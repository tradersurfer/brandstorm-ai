package co.jecigroup.namesift.results

import co.jecigroup.namesift.api.arr
import co.jecigroup.namesift.api.asStr
import co.jecigroup.namesift.api.int
import co.jecigroup.namesift.api.obj
import co.jecigroup.namesift.api.str
import co.jecigroup.namesift.content.Industry
import kotlinx.serialization.json.JsonObject

/** One industry at a time, read from the 45-class table already in a result. Costs no check. */
data class IndustryView(val headline: String, val rows: List<Row>) {
    companion object {
        fun targetClasses(r: JsonObject?): List<String> = r?.obj("uspto").arr("target_classes").mapNotNull { it.asStr() }

        fun available(r: JsonObject?): Boolean = r?.obj("uspto").arr("classes").isNotEmpty()

        fun of(r: JsonObject, industry: Industry): IndustryView {
            val all = r.obj("uspto").arr("classes")
            val pick = industry.classes.mapNotNull { c -> all.firstOrNull { it.str("code") == c } }
            fun ex(c: kotlinx.serialization.json.JsonElement) = c.int("exact") ?: 0
            fun sim(c: kotlinx.serialization.json.JsonElement) = c.int("similar") ?: 0
            val hits = pick.count { ex(it) + sim(it) > 0 }
            val many = pick.size > 1
            val headline = when {
                hits > 0 && hits == pick.size -> "Matches in every class this business uses."
                hits > 0 -> "Matches in $hits of the ${pick.size} classes this business uses."
                pick.any { it.str("state") == "unchecked" } -> "No match read so far, but not every class was fully checked."
                else -> "No live mark has this full name in the class${if (many) "es" else ""} this business uses."
            }
            return IndustryView(headline, pick.map { c ->
                val parts = listOfNotNull(ex(c).takeIf { it > 0 }?.let { "$it with this exact name" }, sim(c).takeIf { it > 0 }?.let { "$it similar" })
                Row(
                    NiceClasses.label(c.str("code") ?: ""),
                    parts.joinToString(", ").ifEmpty { if (c.str("state") == "unchecked") "not fully checked" else "no live match" },
                    state = if (ex(c) > 0) CheckState.TAKEN else if (sim(c) > 0) CheckState.LOOK else if (c.str("state") == "unchecked") CheckState.UNKNOWN else CheckState.OPEN,
                )
            })
        }
    }
}
