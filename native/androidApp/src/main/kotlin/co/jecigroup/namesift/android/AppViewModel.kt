package co.jecigroup.namesift.android

import android.app.Application
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import co.jecigroup.namesift.account.Feature
import co.jecigroup.namesift.account.PlanState
import co.jecigroup.namesift.api.ApiResult
import co.jecigroup.namesift.api.CheckOutcome
import co.jecigroup.namesift.api.PlansInfo
import co.jecigroup.namesift.api.str
import co.jecigroup.namesift.billing.Offer
import co.jecigroup.namesift.billing.PurchaseStart
import co.jecigroup.namesift.content.Content
import co.jecigroup.namesift.content.Search
import co.jecigroup.namesift.library.BrandProject
import co.jecigroup.namesift.library.Library
import co.jecigroup.namesift.library.RuledOut
import co.jecigroup.namesift.library.RuledOutName
import co.jecigroup.namesift.library.SavedCheck
import co.jecigroup.namesift.results.ResultSheet
import co.jecigroup.namesift.results.Results
import co.jecigroup.namesift.settings.Settings
import co.jecigroup.namesift.settings.SettingsRepo
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonObject
import java.time.YearMonth
import java.time.ZoneOffset

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val core = (app as NameSiftApp).core
    val content: Content = (app as NameSiftApp).content
    val search = Search(content)

    // ----- Settings -----
    var settings by mutableStateOf(core.settings.value)
        private set

    /** Saves a setting. The check form follows the new industry and states. */
    fun set(change: (Settings) -> Settings) {
        val before = settings
        settings = core.settings.update(change)
        if (settings.industry != before.industry) industry = settings.industry
        if (settings.states != before.states) states = settings.states
    }

    // ----- Check -----
    var name by mutableStateOf("")
    /** An industry id from the shared content, or "" for all kinds of business. */
    var industry by mutableStateOf(core.settings.value.industry)
    var states by mutableStateOf(core.settings.value.states)
    var checking by mutableStateOf(false)
        private set
    var checkError by mutableStateOf<String?>(null)
        private set
    var limitReached by mutableStateOf(false)
        private set
    var usage by mutableStateOf(core.settings.usage)
        private set
    /** Set when the name was already ruled out on this device, before a check is spent. */
    var seen by mutableStateOf<RuledOutName?>(null)
        private set
    var toast by mutableStateOf<String?>(null)

    // ----- Result on screen -----
    var result by mutableStateOf<JsonObject?>(null)
        private set
    var sheet by mutableStateOf<ResultSheet?>(null)
        private set
    val sample: JsonObject? get() = content.sample

    /** Words for a list screen to open with, set by Search and used once. */
    private var pendingFind = ""
    fun openWith(find: String) { pendingFind = find }
    fun takeFind(): String = pendingFind.also { pendingFind = "" }

    // ----- Device lists -----
    var library by mutableStateOf<List<SavedCheck>>(emptyList())
        private set
    var projects by mutableStateOf<List<BrandProject>>(emptyList())
        private set
    var ruledOut by mutableStateOf<List<RuledOutName>>(emptyList())
        private set

    // ----- Account and plans -----
    var plan by mutableStateOf(PlanState())
        private set
    var plans by mutableStateOf(PlansInfo())
        private set
    var accountBusy by mutableStateOf(false)
        private set
    var accountNote by mutableStateOf<String?>(null)
        private set

    init {
        refreshLists()
        viewModelScope.launch {
            core.account.refreshPlans()
            core.account.recheck()
            refreshLists()
        }
    }

    fun canUse(feature: String) = core.account.canUse(feature)
    val maxProjects: Int get() = core.account.maxProjects
    /** "3 of 20 checks used this month", or null when this month's count isn't known yet. */
    fun usageLine(): String? = if (plan.plan == "pro") null else SettingsRepo.usageLine(usage, YearMonth.now(ZoneOffset.UTC).toString())
    val ruledOutCap: Int get() = core.ruledOut.cap

    private fun refreshLists() {
        library = core.library.items
        projects = core.library.projects
        ruledOut = core.ruledOut.items
        plan = core.account.plan
        plans = core.account.plans
    }

    /** Returns true when a result is ready to show. */
    fun check(force: Boolean = false, onResult: () -> Unit) {
        val n = name.trim()
        if (n.isEmpty() || checking) return
        val prior = if (settings.warn) core.ruledOut.find(n) else null
        if (prior != null && !force && seen?.key != prior.key) {
            seen = prior
            return
        }
        seen = null
        checkError = null
        limitReached = false
        checking = true
        viewModelScope.launch {
            val done = core.check(n, states, content.industry(industry)?.classes.orEmpty())
            checking = false
            when (val o = done.outcome) {
                is CheckOutcome.Done -> {
                    usage = o.usage ?: usage
                    show(o.result)
                    toast = RuledOut.changeNote(done.change, o.result.str("name") ?: n).ifBlank { null }
                    refreshLists()
                    onResult()
                    // The first ask for plans can fail when the app opens offline.
                    if (plans.links.isEmpty()) reloadPlans()
                }
                is CheckOutcome.LimitReached -> {
                    usage = o.usage ?: usage
                    limitReached = true
                    checkError = o.message
                }
                is CheckOutcome.Failed -> checkError = o.message
            }
        }
    }

    fun dismissSeen() { seen = null }

    fun show(r: JsonObject) {
        result = r
        sheet = Results.sheet(r)
    }

    // ----- Library -----
    fun isSaved(r: JsonObject?) = r != null && library.any { Library.same(it.result, r) }

    fun saveCurrent(project: String? = null) {
        val r = result ?: return
        if (!canUse(Feature.LIBRARY)) return
        core.library.save(r, project)
        toast = "Saved to your Library on this device."
        refreshLists()
    }

    fun projectOfCurrent(): String? = result?.let { r -> library.firstOrNull { Library.same(it.result, r) }?.project }

    fun clearLibrary() { core.library.clear(); refreshLists() }
    fun removeSaved(id: String) { core.library.remove(id); refreshLists() }
    fun setProject(id: String, project: String?) { core.library.setProject(id, project); refreshLists() }
    fun addProject(name: String): BrandProject? = core.library.addProject(name).also { refreshLists() }
    fun removeProject(id: String) { core.library.removeProject(id); refreshLists() }

    // ----- Ruled out -----
    fun removeRuledOut(key: String) { core.ruledOut.remove(key); refreshLists() }

    /** Opens the Library report saved for this name. No check is spent. False when none was saved. */
    fun openRuledOut(e: RuledOutName): Boolean {
        val s = Library.savedFor(e, library) ?: return false
        show(s.result)
        toast = if (s.checkedAt != e.checkedAt) "This is the report you saved, from an earlier check of ${e.name}." else null
        return true
    }

    /** Puts the name in the check form with its earlier verdict. Nothing runs until they press the button. */
    fun prepareRecheck(e: RuledOutName) {
        startWith(e.name)
        seen = e
    }

    /** Puts a name in the check form. Nothing runs until they press the button. */
    fun startWith(n: String) {
        name = n.take(80)
        checkError = null
        limitReached = false
        seen = null
    }

    fun clearRuledOut() { core.ruledOut.clear(); refreshLists() }

    // ----- Plans and checkout -----
    fun offers(): List<Offer> = core.billing.offers(plans)
    fun startPurchase(offer: Offer): PurchaseStart = core.billing.start(offer, plans)

    fun reloadPlans() = viewModelScope.launch { core.account.refreshPlans(); refreshLists() }

    // ----- Account -----
    fun sendLink(email: String) {
        if (accountBusy) return
        accountBusy = true
        accountNote = null
        viewModelScope.launch {
            accountNote = when (val r = core.account.sendLoginLink(email)) {
                is ApiResult.Ok -> if (r.value.sent) "Check your email for a log in link. Open it on this phone, or paste it below."
                else "We couldn't find a paid plan for that email. Use the email you paid with."
                is ApiResult.Err -> r.message
            }
            accountBusy = false
        }
    }

    /** From a pasted link or an opened one (deep link). */
    fun finishLogin(link: String) {
        if (accountBusy) return
        accountBusy = true
        accountNote = null
        viewModelScope.launch {
            accountNote = when (val r = core.account.finishLogin(link)) {
                is ApiResult.Ok -> if (r.value.plan == "none") "You're logged in, but no paid plan is active on that email." else "You're logged in. ${r.value.planName} is on for this device."
                is ApiResult.Err -> r.message
            }
            accountBusy = false
            refreshLists()
        }
    }

    fun logOut() = viewModelScope.launch {
        core.account.logOut()
        accountNote = "You're logged out on this device."
        refreshLists()
    }
}
