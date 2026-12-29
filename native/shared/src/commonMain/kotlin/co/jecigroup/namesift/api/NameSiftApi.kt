package co.jecigroup.namesift.api

import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.storage.KeyValueStore
import io.ktor.client.HttpClient
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.plugins.HttpTimeout
import io.ktor.client.plugins.cookies.CookiesStorage
import io.ktor.client.plugins.cookies.HttpCookies
import io.ktor.client.plugins.defaultRequest
import io.ktor.client.request.get
import io.ktor.client.request.header
import io.ktor.client.request.post
import io.ktor.client.request.setBody
import io.ktor.client.statement.HttpResponse
import io.ktor.client.statement.bodyAsText
import io.ktor.http.ContentType
import io.ktor.http.Cookie
import io.ktor.http.HttpHeaders
import io.ktor.http.Url
import io.ktor.http.contentType
import kotlinx.coroutines.CancellationException
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.put

/** The platform's HTTP engine: OkHttp on Android/JVM, Darwin on iOS. */
expect fun platformEngine(): HttpClientEngine

/**
 * The NameSift API, the same Python backend the website uses.
 * POST /api/check, GET /api/plans, POST /api/login.
 */
class NameSiftApi(
    private val store: KeyValueStore,
    engine: HttpClientEngine = platformEngine(),
    baseUrl: String = Copy.SITE,
    userAgent: String = "NameSiftNative/0.1",
) {
    private val client = HttpClient(engine) {
        expectSuccess = false
        install(HttpTimeout) {
            requestTimeoutMillis = 90_000
            connectTimeoutMillis = 15_000
        }
        // The monthly allowance lives in a signed cookie (bs_q). Keep it on the device.
        install(HttpCookies) { storage = DeviceCookies(store) }
        defaultRequest {
            url(baseUrl.trimEnd('/') + "/")
            header(HttpHeaders.UserAgent, userAgent)
        }
    }

    suspend fun check(name: String, states: List<String>, session: String?, classes: List<String> = emptyList(), social: Boolean = true): CheckOutcome = guard(
        { CheckOutcome.Failed(it) },
    ) {
        val body = CheckRequest(
            name = name.trim(),
            states = cleanStates(states),
            classes = classes.take(6),
            social = social,
            account = session?.let { AccountRef(it) },
        )
        val res = client.post("api/check") {
            contentType(ContentType.Application.Json)
            setBody(NameSiftJson.encodeToString(CheckRequest.serializer(), body))
        }
        val data = parse(res) ?: return@guard CheckOutcome.Failed(NOT_FINISHED)
        val usage = (data["usage"] as? JsonObject)?.let { NameSiftJson.decodeFromJsonElement(Usage.serializer(), it) }
        when {
            res.status.value == 200 -> CheckOutcome.Done(data, usage)
            data.bool("limit_reached") -> CheckOutcome.LimitReached(data.str("error") ?: "You've used this month's checks.", usage)
            else -> CheckOutcome.Failed(data.str("error") ?: NOT_FINISHED)
        }
    }

    suspend fun plans(): ApiResult<PlansInfo> = guard({ ApiResult.Err(it) }) {
        val res = client.get("api/plans")
        val data = parse(res) ?: return@guard ApiResult.Err("Plans didn't load.", res.status.value)
        if (res.status.value != 200) ApiResult.Err(data.str("error") ?: "Plans didn't load.", res.status.value)
        else ApiResult.Ok(NameSiftJson.decodeFromJsonElement(PlansInfo.serializer(), data))
    }

    /** Email a one-time log in link to the address someone paid with. */
    suspend fun loginStart(email: String): ApiResult<LoginStartResponse> =
        login(buildJsonObject { put("action", "start"); put("email", email.trim()) }, LoginStartResponse.serializer())

    /** Use the emailed link's token once. Returns the plan and a device session. */
    suspend fun loginVerify(token: String): ApiResult<PlanResponse> =
        login(buildJsonObject { put("action", "verify"); put("token", token.trim()) }, PlanResponse.serializer())

    /** Log in once, straight back from Stripe checkout (/login?checkout=cs_...). */
    suspend fun loginCheckout(sessionId: String): ApiResult<PlanResponse> =
        login(buildJsonObject { put("action", "checkout"); put("session_id", sessionId.trim()) }, PlanResponse.serializer())

    /** End this device's session on the server too. */
    suspend fun logout(session: String): ApiResult<LoginStartResponse> =
        login(buildJsonObject { put("action", "logout"); put("session", session) }, LoginStartResponse.serializer())

    /** Current plan for a logged-in device. */
    suspend fun session(session: String): ApiResult<PlanResponse> =
        login(buildJsonObject { put("action", "session"); put("session", session) }, PlanResponse.serializer())

    private suspend fun <T> login(body: JsonObject, s: kotlinx.serialization.KSerializer<T>): ApiResult<T> =
        guard({ ApiResult.Err(it) }) {
            val res = client.post("api/login") {
                contentType(ContentType.Application.Json)
                setBody(body.toString())
            }
            val data = parse(res) ?: return@guard ApiResult.Err("Couldn't do that right now. Try again shortly.", res.status.value)
            if (res.status.value == 200) ApiResult.Ok(NameSiftJson.decodeFromJsonElement(s, data))
            else ApiResult.Err(
                data.str("error") ?: "Couldn't do that right now. Try again shortly.",
                res.status.value,
                comingSoon = data.bool("coming_soon"),
                pending = data.bool("pending"),
                expired = data.bool("expired"),
            )
        }

    fun close() = client.close()

    private suspend fun parse(res: HttpResponse): JsonObject? =
        runCatching { NameSiftJson.parseToJsonElement(res.bodyAsText()).jsonObject }.getOrNull()

    private suspend fun <T> guard(onError: (String) -> T, block: suspend () -> T): T = try {
        block()
    } catch (e: CancellationException) {
        throw e
    } catch (e: Exception) {
        onError("We couldn't reach NameSift. Check your connection and try again. Nothing was guessed.")
    }

    companion object {
        const val NOT_FINISHED = "The check did not finish. Nothing was guessed. Try again in a moment."

        /** Two-letter state codes, at most 8, like the web form. */
        fun cleanStates(states: List<String>): List<String> =
            states.flatMap { it.split(Regex("[\\s,;]+")) }
                .map { it.trim().uppercase() }
                .filter { it.length == 2 && it.all(Char::isLetter) }
                .distinct()
                .take(8)
    }
}

/** Keeps NameSift's own API cookies (the bs_q allowance count) on the device. */
internal class DeviceCookies(private val store: KeyValueStore) : CookiesStorage {
    private val key = "namesift.cookies.v1"

    private fun load(): MutableMap<String, Pair<String, Long>> {
        val raw = store.get(key) ?: return mutableMapOf()
        return runCatching {
            NameSiftJson.parseToJsonElement(raw).jsonObject.mapNotNull { (k, v) ->
                val value = v.str("v") ?: return@mapNotNull null
                k to (value to (v.num("e")?.toLong() ?: 0L))
            }.toMap().toMutableMap()
        }.getOrDefault(mutableMapOf())
    }

    private fun save(map: Map<String, Pair<String, Long>>) {
        store.put(key, buildJsonObject {
            map.forEach { (k, p) -> put(k, buildJsonObject { put("v", p.first); put("e", p.second) }) }
        }.toString())
    }

    override suspend fun get(requestUrl: Url): List<Cookie> {
        val now = nowSeconds()
        val map = load()
        val live = map.filterValues { it.second == 0L || it.second > now }
        if (live.size != map.size) save(live)
        return live.map { (name, p) -> Cookie(name, p.first) }
    }

    override suspend fun addCookie(requestUrl: Url, cookie: Cookie) {
        val map = load()
        val age = cookie.maxAge
        if (age != null && age <= 0) map.remove(cookie.name)
        else map[cookie.name] = cookie.value to (if (age != null) nowSeconds() + age else 0L)
        save(map)
    }

    override fun close() {}
}

internal expect fun nowSeconds(): Long
