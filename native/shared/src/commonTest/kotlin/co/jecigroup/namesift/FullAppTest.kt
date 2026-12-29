package co.jecigroup.namesift

import co.jecigroup.namesift.api.NameSiftJson
import co.jecigroup.namesift.api.Usage
import co.jecigroup.namesift.content.Content
import co.jecigroup.namesift.content.Industry
import co.jecigroup.namesift.content.Search
import co.jecigroup.namesift.content.Target
import co.jecigroup.namesift.library.ClassHit
import co.jecigroup.namesift.library.Filters
import co.jecigroup.namesift.library.RuledOutName
import co.jecigroup.namesift.library.RuledOutOrder
import co.jecigroup.namesift.results.IndustryView
import co.jecigroup.namesift.results.Results
import co.jecigroup.namesift.settings.SettingsRepo
import co.jecigroup.namesift.storage.MemoryStore
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpStatusCode
import io.ktor.http.content.TextContent
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.jsonObject
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class FullAppTest {
    private val content = Content.parse(
        """{"industries":[{"id":"restaurant","name":"Restaurants and catering","classes":["043","030"],"examples":"Cafes"},{"id":"store","name":"Online or retail store","classes":["035"]}],
            "classes":[{"code":"030","name":"Coffee, bakery & snacks","covers":"Coffee, tea"},{"code":"043","name":"Restaurants & lodging","covers":"Cafes"}],
            "states":[{"code":"TX","name":"Texas","portal":"Texas Secretary of State","url":"https://x","live":true},{"code":"NC","name":"North Carolina","portal":"NC SOS","url":"https://y"}],
            "guides":[{"slug":"a","topic":"Basics","title":"LLC name or trademark?","summary":"Four records","blocks":[{"t":"p","text":"A domain is an address."}]}],
            "help":[{"group":"Plans","items":[{"q":"How do I cancel?","a":"Write to support."}]}],"future":1}""",
    )
    private val result = """{"name":"Copper Finch","compact":"copperfinch","verdict":"caution","checked_at":"2026-12-29T10:00:00+00:00","reasons":["Close."],
        "uspto":{"status":"ok","target_classes":["030","043"],"matches":[],"coverage":{"complete":true,"total":1,"read":1},
          "classes":[{"code":"030","state":"similar","exact":0,"similar":1},{"code":"035","state":"none"},{"code":"043","state":"none"}]},
        "domain":{"tlds":{"com":"available"}},
        "state":{"status":"mixed","states":{"TX":{"check":"live"},"NC":{"check":"manual","manual_url":"https://y"}}},
        "social":{"status":"skipped"},"apps":{"apple":{"status":"open","matches":[]}},
        "usage":{"plan":"none","used":3,"limit":20,"left":17,"month":"2026-12"}}"""

    private fun obj(s: String) = NameSiftJson.parseToJsonElement(s).jsonObject

    @Test
    fun aCheckSendsTheIndustryAndHonorsSettings() = runTest {
        var body = ""
        val engine = MockEngine { req ->
            body = (req.body as TextContent).text
            respond(result, HttpStatusCode.OK, headersOf("Content-Type", "application/json"))
        }
        val core = NameSiftCore(MemoryStore(), { 0L }, engine)
        core.settings.update { it.copy(social = false, keep = false) }
        core.check("Copper Finch", listOf("TX", "NC"), content.industry("restaurant")!!.classes)
        assertTrue("\"classes\":[\"043\",\"030\"]" in body && "\"social\":false" in body, body)
        assertTrue(core.ruledOut.items.isEmpty(), "keep is off")
        core.settings.update { it.copy(keep = true) }
        core.check("Copper Finch", emptyList())
        assertEquals(1, core.ruledOut.items.size)
        assertEquals("3 of 20 checks used this month", SettingsRepo.usageLine(core.settings.usage, "2026-12"))
        assertNull(SettingsRepo.usageLine(core.settings.usage, "2027-01"))
    }

    @Test
    fun settingsSurviveARestartAndKeepEightStates() {
        val store = MemoryStore()
        SettingsRepo(store).update { it.copy(industry = "store", states = listOf("TX", "TX", "NC", "NY", "CO", "OR", "PA", "CT", "DC", "VA"), largeText = true) }
        val again = SettingsRepo(store).value
        assertEquals("store", again.industry)
        assertEquals(8, again.states.size)
        assertTrue(again.largeText)
        assertNull(SettingsRepo.usageLine(Usage(plan = "pro", used = 90, limit = null, month = "2026-12"), "2026-12"))
    }

    @Test
    fun reportSaysPartlyCheckedAndTurnedOff() {
        val s = Results.sheet(obj(result))
        assertEquals("Partly checked", s.sections.first { it.title == "Business registries" }.stateWord)
        assertEquals("Turned off", s.sections.first { it.title == "Social handles" }.stateWord)
        val line = s.meaning.first { it.startsWith("Couldn't check automatically") }
        assertEquals("Couldn't check automatically: business registries in NC, Google Play and the web.", line)
    }

    @Test
    fun industryViewReadsTheClassesAlreadyInTheReport() {
        val r = obj(result)
        assertEquals("restaurant", content.industryFor(IndustryView.targetClasses(r))?.id)
        val v = IndustryView.of(r, content.industry("restaurant")!!)
        assertEquals("Matches in 1 of the 2 classes this business uses.", v.headline)
        assertEquals("1 similar", v.rows.first { "(30)" in it.title }.detail)
        assertEquals("No live mark has this full name in the class this business uses.", IndustryView.of(r, content.industry("store")!!).headline)
    }

    @Test
    fun searchFindsContentAndOwnNames() {
        val s = Search(content)
        val mine = s.mine(emptyList(), listOf(RuledOutName("copperfinch", "Copper Finch", "caution")))
        assertEquals(Search.MINE, s.find("copper", mine).first().first)
        assertEquals(Target.StateRow("North Carolina"), s.find("nc", mine).first { it.first == "States" }.second.first().target)
        assertEquals(Target.ClassRow("class 30"), s.find("coffee", mine).first().second.first().target)
        assertEquals(Target.Help("How do I cancel?"), s.find("cancel", mine).first().second.first().target)
        assertEquals(Target.GuidePage("a"), s.find("llc", mine).first { it.first == "Guides" }.second.first().target)
        assertTrue(s.find("zzzz", mine).isEmpty())
        assertEquals(6, s.starters.size)
    }

    @Test
    fun ruledOutFiltersByIndustryAndOrder() {
        val food = Industry("f", "Food", listOf("030"))
        val a = RuledOutName("a", "Aster", "conflict", classes = listOf(ClassHit("030", "exact", 1)), checkedAt = "2026-12-01", times = 1)
        val b = RuledOutName("b", "Birch", "caution", classes = listOf(ClassHit("009", "similar", 0, 1)), checkedAt = "2026-12-02", times = 4)
        assertEquals(listOf(a), Filters.ruledOut(listOf(a, b), industry = food))
        assertEquals(listOf(b, a), Filters.ruledOut(listOf(a, b), order = RuledOutOrder.MOST))
        assertEquals(listOf(b), Filters.ruledOut(listOf(a, b), find = "bir"))
        assertFalse(Filters.hits(b, food))
    }
}
