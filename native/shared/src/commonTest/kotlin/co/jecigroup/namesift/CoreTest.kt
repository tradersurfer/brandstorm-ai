package co.jecigroup.namesift

import co.jecigroup.namesift.account.AccountRepo
import co.jecigroup.namesift.api.ApiResult
import co.jecigroup.namesift.api.CheckOutcome
import co.jecigroup.namesift.api.NameSiftApi
import co.jecigroup.namesift.api.NameSiftJson
import co.jecigroup.namesift.billing.PurchaseStart
import co.jecigroup.namesift.billing.StripeWebBilling
import co.jecigroup.namesift.billing.Catalog
import co.jecigroup.namesift.library.Library
import co.jecigroup.namesift.library.RuledOut
import co.jecigroup.namesift.library.RuledOutChange
import co.jecigroup.namesift.results.CheckState
import co.jecigroup.namesift.results.Results
import co.jecigroup.namesift.results.Verdict
import co.jecigroup.namesift.storage.MemoryStore
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import io.ktor.http.content.TextContent
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.jsonObject
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertIs
import kotlin.test.assertNull
import kotlin.test.assertTrue

class CoreTest {
    private val jordora = """
    {"name":"Jordora","compact":"jordora","verdict":"clear","reasons":[],
     "checked_at":"2026-12-26T15:00:00+00:00","duration_seconds":2.7,
     "domain":{"tlds":{"com":"available","co":"available","app":"taken"}},
     "uspto":{"status":"ok","matches":[],"classes":[{"code":"009","state":"none"},{"code":"025","state":"none"}],
              "coverage":{"complete":true,"total":0,"read":0}},
     "state":{"status":"not_requested","states":{}},
     "social":{"platforms":{"YouTube":{"jordora":"taken"},"X":{"jordora":"free"},"Instagram":{"jordora":"unknown"}}},
     "apps":{"apple":{"status":"open","matches":[]}}}
    """.trimIndent()

    private val conflict = """
    {"name":"Sonora Roast","compact":"sonoraroast","verdict":"conflict",
     "reasons":["Live USPTO mark SONORA ROAST (serial 1) is in your class 030."],
     "checked_at":"2026-12-26T16:00:00+00:00",
     "uspto":{"status":"ok","matches":[{"wordmark":"SONORA ROAST","serial":"1","kind":"exact","in_target":true,"class_codes":["030"],"tsdr_url":"https://tsdr.uspto.gov/#caseNumber=1"}],
              "classes":[{"code":"030","state":"exact","exact":1,"similar":0}],"coverage":{"complete":true,"total":1,"read":1}},
     "domain":{"tlds":{"com":"taken"}},
     "state":{"status":"ok","states":{"AZ":{"check":"blocked","url":"https://ecorp.azcc.gov/"}}},
     "social":{"platforms":{}},"apps":{}}
    """.trimIndent()

    private fun obj(s: String) = NameSiftJson.parseToJsonElement(s).jsonObject

    @Test
    fun passNeverContradictsATakenHandle() {
        val sheet = Results.sheet(obj(jordora))
        assertEquals(Verdict.CLEAR, sheet.verdict)
        assertFalse(sheet.explain.startsWith("Nothing we could check"), sheet.explain)
        val social = sheet.sections.first { it.title == "Social handles" }
        assertEquals(CheckState.LOOK, social.state)
        assertEquals("@jordora is taken on YouTube.", social.summary)
        assertEquals(CheckState.LOOK, sheet.sections.first { it.title == "Website addresses" }.state)
        assertEquals(CheckState.UNKNOWN, sheet.sections.first { it.title == "Business registries" }.state)
        assertTrue(sheet.meaning.any { it.startsWith("Couldn't check automatically") })
    }

    @Test
    fun conflictReadsLikeTheWebsite() {
        val sheet = Results.sheet(obj(conflict))
        assertEquals("REJECT", sheet.verdict.badge)
        val tm = sheet.sections.first()
        assertEquals(CheckState.TAKEN, tm.state)
        assertEquals("1 live trademark uses this exact name.", tm.summary)
        assertTrue(tm.notes.first().contains("Coffee, bakery & snacks (30)"), tm.notes.first())
        assertTrue(tm.notes.first().endsWith("including your class."))
        assertEquals(CheckState.TAKEN, sheet.sections[1].state)
        assertTrue(sheet.sections[2].summary.contains("AZ needs a one-minute search"), sheet.sections[2].summary)
    }

    @Test
    fun checkRecordsRuledOutAndSendsOnlySession() = runTest {
        var sentBody = ""
        val engine = MockEngine { req ->
            sentBody = (req.body as TextContent).text
            assertTrue(req.url.encodedPath.endsWith("/api/check"))
            respond(conflict, HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val store = MemoryStore()
        val core = NameSiftCore(store, { 1_000L }, engine, "https://example.test")
        val first = core.check("Sonora Roast", listOf("az, nc", "zz9", "TX"))
        assertIs<CheckOutcome.Done>(first.outcome)
        assertEquals(RuledOutChange.ADDED, first.change)
        assertTrue(sentBody.contains("\"states\":[\"AZ\",\"NC\",\"TX\"]"), sentBody)
        assertFalse(sentBody.contains("email"))
        assertEquals("Reject", core.ruledOut.find("sonora-roast")?.word)
        assertEquals(RuledOutChange.UPDATED, core.check("Sonora Roast", emptyList()).change)
        assertEquals(2, core.ruledOut.items.first().times)
    }

    @Test
    fun limitReachedIsNotAnError() = runTest {
        val engine = MockEngine {
            respond(
                """{"error":"You've used your 20 free checks this month.","limit_reached":true,"usage":{"plan":"none","used":20,"limit":20,"left":0}}""",
                HttpStatusCode.PaymentRequired, headersOf(HttpHeaders.ContentType, "application/json"),
            )
        }
        val out = NameSiftApi(MemoryStore(), engine, "https://example.test").check("x", emptyList(), null)
        assertIs<CheckOutcome.LimitReached>(out)
        assertEquals(0, out.usage?.left)
    }

    @Test
    fun quotaCookieIsKeptOnTheDevice() = runTest {
        val store = MemoryStore()
        var seenCookie: String? = null
        val engine = MockEngine { req ->
            seenCookie = req.headers[HttpHeaders.Cookie]
            respond(jordora, HttpStatusCode.OK, headersOf(
                HttpHeaders.ContentType to listOf("application/json"),
                HttpHeaders.SetCookie to listOf("bs_q=abc.def; Path=/api; Max-Age=3600; HttpOnly; Secure"),
            ))
        }
        val api = NameSiftApi(store, engine, "https://example.test")
        api.check("a", emptyList(), null)
        assertNull(seenCookie)
        NameSiftApi(store, engine, "https://example.test").check("b", emptyList(), null)
        assertEquals("bs_q=abc.def", seenCookie)
    }

    @Test
    fun loginTokenFromLinkOrPaste() {
        val tok = "A".repeat(43)
        assertEquals(tok, AccountRepo.tokenFrom("https://namesift.jecigroup.co/login?token=$tok"))
        assertEquals(tok, AccountRepo.tokenFrom("https://brandstorm.jecigroup.co/login?token=$tok"))
        assertEquals(tok, AccountRepo.tokenFrom("  $tok "))
        assertNull(AccountRepo.tokenFrom("hello"))
        assertEquals("cs_test_abcdefghijk", AccountRepo.checkoutFrom("https://brandstorm.jecigroup.co/login?checkout=cs_test_abcdefghijk"))
    }

    @Test
    fun paidFeaturesStayLockedWithoutAnAnswer() = runTest {
        val engine = MockEngine { req ->
            val body = if (req.url.encodedPath.endsWith("/api/plans"))
                """{"links":{"pro_month":"https://buy.stripe.com/abc","starter_month":"http://evil.test/x"},"gating":true,"login":true}"""
            else """{"plan":"pro","features":["library","pdf","projects"],"session":"${"s".repeat(40)}"}"""
            respond(body, HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val core = NameSiftCore(MemoryStore(), { 5L }, engine, "https://example.test")
        assertFalse(core.account.canUse("library"))
        core.account.refreshPlans()
        assertFalse(core.account.canUse("library"))
        val billing = StripeWebBilling()
        val pro = Catalog.ALL.first { it.id == "pro_month" }
        assertEquals(PurchaseStart.OpenWeb("https://buy.stripe.com/abc"), billing.start(pro, core.account.plans))
        assertIs<PurchaseStart.Unavailable>(billing.start(Catalog.ALL.first { it.id == "starter_month" }, core.account.plans))
        val res = core.account.finishLogin("https://x/login?token=${"t".repeat(40)}", wait = {})
        assertIs<ApiResult.Ok<*>>(res)
        assertTrue(core.account.canUse("projects"))
        assertEquals("Pro", core.account.plan.planName)
    }
}

class CheckoutLoginTest {
    @Test
    fun checkoutReturnWaitsForStripe() = runTest {
        var calls = 0
        val engine = MockEngine { req ->
            val body = (req.body as TextContent).text
            assertTrue(body.contains("\"action\":\"checkout\""), body)
            calls++
            if (calls < 3) respond("""{"pending":true,"error":"Your payment is still on its way from Stripe."}""", HttpStatusCode.NotFound, headersOf(HttpHeaders.ContentType, "application/json"))
            else respond("""{"plan":"starter","features":["library","pdf"],"session":"${"k".repeat(40)}"}""", HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val core = NameSiftCore(MemoryStore(), { 9L }, engine, "https://example.test")
        val res = core.account.finishLogin("https://namesift.jecigroup.co/login?checkout=cs_live_abcdefghijklmn", wait = {})
        assertIs<ApiResult.Ok<*>>(res)
        assertEquals(3, calls)
        assertEquals("Starter", core.account.plan.planName)
    }
}

class RuledOutReportTest {
    private fun check(name: String, at: String) = NameSiftJson.parseToJsonElement(
        """{"name":"$name","verdict":"caution","reasons":["why"],"checked_at":"$at"}""",
    ).jsonObject

    @Test
    fun ruledOutNameFindsItsSavedReport() {
        val store = MemoryStore()
        var t = 0L
        val lib = Library(store, now = { ++t })
        val out = RuledOut(store) { false }
        listOf("my ceo" to "2026-12-20T10:00:00Z", "MyCEO" to "2026-12-24T10:00:00Z", "MYCEO" to "2026-12-22T10:00:00Z")
            .forEach { (n, at) -> lib.save(check(n, at)) }
        // The very same check wins.
        out.record(check("MyCEO", "2026-12-22T10:00:00Z"))
        assertEquals("2026-12-22T10:00:00Z", Library.savedFor(out.find("myceo")!!, lib.items)?.checkedAt)
        // Checked again but not saved: the newest saved one.
        out.record(check("MyCEO", "2026-12-29T10:00:00Z"))
        assertEquals("2026-12-24T10:00:00Z", Library.savedFor(out.find("myceo")!!, lib.items)?.checkedAt)
        // Never saved: nothing to open. Taking a name off the list leaves the Library alone.
        out.record(check("Comedumpme", "2026-12-29T10:00:00Z"))
        assertNull(Library.savedFor(out.find("comedumpme")!!, lib.items))
        out.remove("myceo")
        assertEquals(3, lib.items.size)
    }
}
