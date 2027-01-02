package co.jecigroup.namesift

import co.jecigroup.namesift.account.AccountRepo
import co.jecigroup.namesift.account.Feature
import co.jecigroup.namesift.api.CheckOutcome
import co.jecigroup.namesift.api.NameSiftApi
import co.jecigroup.namesift.api.platformEngine
import co.jecigroup.namesift.billing.BillingGateway
import co.jecigroup.namesift.billing.StripeWebBilling
import co.jecigroup.namesift.library.Library
import co.jecigroup.namesift.library.RuledOut
import co.jecigroup.namesift.library.RuledOutChange
import co.jecigroup.namesift.settings.SettingsRepo
import co.jecigroup.namesift.storage.KeyValueStore
import io.ktor.client.engine.HttpClientEngine

/**
 * Everything the screens need, shared by Android and iOS. The platform app
 * gives it a device store and a clock; the screens only draw what it returns.
 */
class NameSiftCore(
    store: KeyValueStore,
    now: () -> Long,
    engine: HttpClientEngine = platformEngine(),
    baseUrl: String = Copy.SITE,
    userAgent: String = "NameSiftNative/0.1",
    val billing: BillingGateway = StripeWebBilling(),
) {
    val api = NameSiftApi(store, engine, baseUrl, userAgent)
    val account = AccountRepo(store, api, now)
    val library = Library(store, now) { account.maxProjects }
    val settings = SettingsRepo(store)
    val ruledOut = RuledOut(store) { account.canUse(Feature.LIBRARY) }

    data class Checked(val outcome: CheckOutcome, val change: RuledOutChange? = null)

    /** Run a check with this device's plan and record Reject/Hold names. */
    suspend fun check(name: String, states: List<String>, classes: List<String> = emptyList()): Checked {
        val outcome = api.check(name, states, account.session, classes, settings.value.social)
        val change = (outcome as? CheckOutcome.Done)?.takeIf { settings.value.keep }?.let { ruledOut.record(it.result) }
        when (outcome) {
            is CheckOutcome.Done -> outcome.usage?.let { settings.usage = it }
            is CheckOutcome.LimitReached -> outcome.usage?.let { settings.usage = it }
            is CheckOutcome.Failed -> Unit
        }
        return Checked(outcome, change)
    }
}
