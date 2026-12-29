package co.jecigroup.namesift.content

import co.jecigroup.namesift.api.NameSiftJson
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

/**
 * The reference content the website shows too: industries, trademark classes,
 * state registries, guides and help. scripts/build_pages.py writes one JSON file
 * for both, so the app and the site never say two things.
 */
@Serializable
data class Industry(val id: String, val name: String, val classes: List<String>, val examples: String = "")

@Serializable
data class TrademarkClass(val code: String, val name: String, val covers: String = "") {
    val number: Int get() = code.toIntOrNull() ?: 0
    /** Classes 1 to 34 are goods, 35 to 45 are services. */
    val isService: Boolean get() = number >= 35
}

@Serializable
data class StateRegistry(val code: String, val name: String, val portal: String, val url: String, val live: Boolean = false, val note: String = "")

/** One piece of a guide: t is "p", "h", "ul" or "ol". */
@Serializable
data class GuideBlock(val t: String, val text: String = "", val items: List<String> = emptyList())

@Serializable
data class GuideLink(val label: String, val path: String)

@Serializable
data class GuideSource(val label: String, val url: String)

@Serializable
data class Guide(
    val slug: String,
    val topic: String,
    val title: String,
    val summary: String,
    val blocks: List<GuideBlock> = emptyList(),
    val links: List<GuideLink> = emptyList(),
    val sources: List<GuideSource> = emptyList(),
)

@Serializable
data class HelpItem(val q: String, val a: String)

@Serializable
data class HelpGroup(val group: String, val items: List<HelpItem>)

@Serializable
data class Content(
    val industries: List<Industry> = emptyList(),
    val classes: List<TrademarkClass> = emptyList(),
    val states: List<StateRegistry> = emptyList(),
    val guides: List<Guide> = emptyList(),
    val help: List<HelpGroup> = emptyList(),
    val sample: JsonObject? = null,
) {
    fun industry(id: String?): Industry? = industries.firstOrNull { it.id == id }

    /** The industry a check was run for, found again by the classes it used. */
    fun industryFor(classes: List<String>): Industry? =
        classes.takeIf { it.isNotEmpty() }?.sorted()?.let { key -> industries.firstOrNull { it.classes.sorted() == key } }

    fun stateName(code: String): String = states.firstOrNull { it.code == code }?.name ?: code

    companion object {
        fun parse(json: String): Content =
            runCatching { NameSiftJson.decodeFromString(serializer(), json) }.getOrDefault(Content())
    }
}
