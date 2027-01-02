package co.jecigroup.namesift.billing

import co.jecigroup.namesift.api.PlansInfo

/** A plan someone can buy, with the price the website shows. */
data class Offer(
    val id: String,
    val plan: String,
    val title: String,
    val price: String,
    val period: String,
    val note: String? = null,
)

/** What the app does to start a purchase. */
sealed interface PurchaseStart {
    /** Open this Stripe checkout page in the browser (Custom Tab on Android, Safari view on iOS). */
    data class OpenWeb(val url: String) : PurchaseStart
    /** Hand off to the store's own billing sheet (Google Play Billing or StoreKit), later. */
    data class StoreSheet(val productId: String) : PurchaseStart
    data class Unavailable(val reason: String) : PurchaseStart
}

/**
 * The billing layer. Today it's Stripe on the web (Adrian's pick, Dec 26 2026):
 * the app opens Stripe's checkout page, then the buyer logs in with the emailed
 * link. A Google Play Billing or StoreKit gateway can plug in here later
 * without touching the screens.
 */
interface BillingGateway {
    fun offers(plans: PlansInfo): List<Offer>
    fun start(offer: Offer, plans: PlansInfo): PurchaseStart
}

object Catalog {
    // Prices from the website's Plans page (Dec 2026). Yearly = 2 months free.
    val ALL = listOf(
        Offer("starter_month", "starter", "Starter", "$7.99", "a month", "50 checks a month, Library, PDF reports, 2 brand projects"),
        Offer("starter_year", "starter", "Starter", "$79.90", "a year", "2 months free"),
        Offer("pro_month", "pro", "Pro", "$14.99", "a month", "No monthly cap, Library, PDF reports, 5 brand projects"),
        Offer("pro_year", "pro", "Pro", "$149.90", "a year", "2 months free"),
    )
}

class StripeWebBilling : BillingGateway {
    override fun offers(plans: PlansInfo): List<Offer> = Catalog.ALL

    override fun start(offer: Offer, plans: PlansInfo): PurchaseStart {
        val url = plans.links[offer.id]
        return when {
            url == null -> PurchaseStart.Unavailable("Checkout for ${offer.title} isn't open yet.")
            !url.startsWith("https://buy.stripe.com/") -> PurchaseStart.Unavailable("Checkout link didn't look right, so it wasn't opened.")
            else -> PurchaseStart.OpenWeb(url)
        }
    }
}
