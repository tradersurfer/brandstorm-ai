package co.jecigroup.namesift.account

import co.jecigroup.namesift.api.ApiResult
import co.jecigroup.namesift.api.NameSiftApi
import co.jecigroup.namesift.api.NameSiftJson
import co.jecigroup.namesift.api.PlansInfo
import co.jecigroup.namesift.storage.KeyValueStore
import kotlinx.serialization.Serializable

/** Paid features: library (Starter, Pro), pdf (Starter, Pro, Full Report), projects (Starter 2, Pro 5). */
object Feature {
    const val LIBRARY = "library"
    const val PDF = "pdf"
    const val PROJECTS = "projects"
}

/** The plan this device logged in to. Only a session from an emailed link counts. */
@Serializable
data class PlanState(
    val plan: String = "none",
    val features: List<String> = emptyList(),
    val session: String? = null,
    val email: String? = null,
    val checkedAt: Long = 0,
) {
    val planName: String get() = when (plan) {
        "pro" -> "Pro"
        "starter" -> "Starter"
        "report" -> "Full Report"
        else -> "Free"
    }
}

/**
 * Who this device is and what it may use. Paid features stay locked unless the
 * site answers that plans aren't on sale (GET /api/plans gating=false), like the website.
 */
class AccountRepo(private val store: KeyValueStore, private val api: NameSiftApi, private val now: () -> Long) {
    private val key = "namesift.plan.v1"
    private val plansKey = "namesift.plans.v1"

    var plan: PlanState = load()
        private set

    var plans: PlansInfo = loadPlans()
        private set

    fun canUse(feature: String): Boolean = !plans.gating || feature in plan.features

    /** How many brand projects this plan can hold. */
    val maxProjects: Int get() = when {
        !plans.gating || plan.plan == "pro" -> 5
        canUse(Feature.PROJECTS) -> 2
        else -> 0
    }

    val session: String? get() = plan.session

    private fun load(): PlanState = store.get(key)?.let {
        runCatching { NameSiftJson.decodeFromString(PlanState.serializer(), it) }.getOrNull()
    } ?: PlanState()

    private fun loadPlans(): PlansInfo = store.get(plansKey)?.let {
        runCatching { NameSiftJson.decodeFromString(PlansInfo.serializer(), it) }.getOrNull()
    } ?: PlansInfo()

    private fun save(p: PlanState?) {
        plan = p ?: PlanState()
        store.put(key, if (p == null || p.session == null) null else NameSiftJson.encodeToString(PlanState.serializer(), p))
    }

    /** Fetch checkout links and whether paid features lock. Keeps the last good answer offline. */
    suspend fun refreshPlans(): ApiResult<PlansInfo> {
        val res = api.plans()
        if (res is ApiResult.Ok) {
            plans = res.value
            store.put(plansKey, NameSiftJson.encodeToString(PlansInfo.serializer(), res.value))
        }
        return res
    }

    suspend fun sendLoginLink(email: String) = api.loginStart(email)

    /**
     * Accepts the emailed link (…/login?token=…), the checkout return link
     * (…/login?checkout=cs_…) or a bare token. A checkout return can arrive a few
     * seconds before Stripe tells the server, so it waits and tries again.
     */
    suspend fun finishLogin(linkOrToken: String, email: String? = null, wait: suspend (Long) -> Unit = { kotlinx.coroutines.delay(it) }): ApiResult<PlanState> {
        val checkout = checkoutFrom(linkOrToken)
        val res = if (checkout != null) {
            var r = api.loginCheckout(checkout)
            var tries = 5
            while (r is ApiResult.Err && r.pending && tries-- > 0) {
                wait(2_500)
                r = api.loginCheckout(checkout)
            }
            r
        } else {
            val token = tokenFrom(linkOrToken) ?: return ApiResult.Err("That doesn't look like a NameSift log in link.")
            api.loginVerify(token)
        }
        return when (res) {
            is ApiResult.Ok -> {
                val p = PlanState(res.value.plan, res.value.features, res.value.session, email, now())
                save(p)
                ApiResult.Ok(plan)
            }
            is ApiResult.Err -> res
        }
    }

    /** Re-read the plan once a day, like the website does. A 401 logs the device out. */
    suspend fun recheck(force: Boolean = false) {
        val p = plan
        val s = p.session ?: return
        if (!force && now() - p.checkedAt < DAY_MS) return
        when (val res = api.session(s)) {
            is ApiResult.Ok -> save(p.copy(plan = res.value.plan, features = res.value.features, checkedAt = now()))
            is ApiResult.Err -> if (res.status == 401 || res.expired) save(null)
        }
    }

    suspend fun logOut() {
        plan.session?.let { api.logout(it) }
        save(null)
    }

    companion object {
        const val DAY_MS = 24L * 60 * 60 * 1000
        private val TOKEN = Regex("[A-Za-z0-9_\\-]{30,80}")

        private val CHECKOUT = Regex("[?&]checkout=(cs_(?:live|test)_[A-Za-z0-9]{10,200})")

        fun checkoutFrom(input: String): String? = CHECKOUT.find(input.trim())?.groupValues?.get(1)

        fun tokenFrom(input: String): String? {
            val t = input.trim()
            val fromQuery = Regex("[?&]token=([^&#\\s]+)").find(t)?.groupValues?.get(1)
            val candidate = fromQuery ?: t
            return candidate.takeIf { TOKEN.matches(it) }
        }
    }
}
