package co.jecigroup.namesift.api

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

/** POST /api/check body. The name travels in the body, never the URL. */
@Serializable
data class CheckRequest(
    val name: String,
    val states: List<String> = emptyList(),
    /** Trademark classes for the person's industry, six at most. The check still reads all 45. */
    val classes: List<String> = emptyList(),
    val social: Boolean = true,
    val account: AccountRef? = null,
)

/** Which plan this device has. Only a login session is sent; never a payment email alone. */
@Serializable
data class AccountRef(val session: String? = null)

/** Monthly allowance the server returns with each check. limit = null means no cap (Pro). */
@Serializable
data class Usage(
    val plan: String = "none",
    val used: Int = 0,
    val limit: Int? = null,
    val left: Int? = null,
    val month: String? = null,
)

/** GET /api/plans. Links are Stripe Payment Links; gating = paid features lock. */
@Serializable
data class PlansInfo(
    val links: Map<String, String> = emptyMap(),
    @SerialName("test_mode") val testMode: Boolean = false,
    val waitlist: String = "",
    /** Locked unless the site says plans aren't on sale. No answer never opens a paid feature. */
    val gating: Boolean = true,
    val login: Boolean = false,
    @SerialName("email_unlock") val emailUnlock: Boolean = false,
)

@Serializable
data class LoginStartResponse(val sent: Boolean = false, val plan: String? = null)

@Serializable
data class PlanResponse(
    val plan: String = "none",
    val features: List<String> = emptyList(),
    val session: String? = null,
)

/** What a check came back with. The result is kept as raw JSON so new engine fields survive a save. */
sealed interface CheckOutcome {
    data class Done(val result: JsonObject, val usage: Usage?) : CheckOutcome
    data class LimitReached(val message: String, val usage: Usage?) : CheckOutcome
    data class Failed(val message: String) : CheckOutcome
}

/** Anything the API answers that isn't a check. */
sealed interface ApiResult<out T> {
    data class Ok<T>(val value: T) : ApiResult<T>
    data class Err(val message: String, val status: Int = 0, val comingSoon: Boolean = false, val expired: Boolean = false, val pending: Boolean = false) : ApiResult<Nothing>
}
