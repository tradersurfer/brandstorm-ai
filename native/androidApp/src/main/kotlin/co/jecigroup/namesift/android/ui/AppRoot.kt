package co.jecigroup.namesift.android.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.HelpOutline
import androidx.compose.material.icons.automirrored.filled.MenuBook
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.Block
import androidx.compose.material.icons.filled.Bookmarks
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.Insights
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Place
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Sell
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.TaskAlt
import androidx.compose.material.icons.filled.WorkspacePremium
import androidx.compose.material3.CenterAlignedTopAppBar
import androidx.compose.material3.DrawerValue
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalDrawerSheet
import androidx.compose.material3.ModalNavigationDrawer
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.NavigationDrawerItem
import androidx.compose.material3.NavigationDrawerItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.rememberDrawerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.content.Target
import kotlinx.coroutines.launch

private data class Tab(val route: String, val label: String, val icon: ImageVector)

private val TABS = listOf(
    Tab("check", "Check", Icons.Filled.TaskAlt),
    Tab("library", "Library", Icons.Filled.Bookmarks),
    Tab("ruledout", "Ruled out", Icons.Filled.Block),
    Tab("plans", "Plans", Icons.Filled.WorkspacePremium),
    Tab("account", "Account", Icons.Filled.AccountCircle),
)

/** The menu: tools for the name they're working on, then settings and help. */
private data class MenuItem(val route: String, val title: String, val detail: String, val icon: ImageVector)

private val MENU = listOf(
    MenuItem("industries", "Industries", "What each trademark class covers", Icons.Filled.Sell),
    MenuItem("states", "State registries", "Official search for every state", Icons.Filled.Place),
    MenuItem("guides", "Naming guides", "Pick well, read your result", Icons.AutoMirrored.Filled.MenuBook),
    MenuItem("sample", "Sample report", "See a full one first", Icons.Filled.Description),
    MenuItem(FULL_REPORT, "Full report ↗", "One deep screen, \$29 once", Icons.Filled.Insights),
    MenuItem("settings", "Settings", "Your industry, states and data", Icons.Filled.Settings),
    MenuItem("help", "Help", "Quick answers and support", Icons.AutoMirrored.Filled.HelpOutline),
)
private const val FULL_REPORT = "full-report"

private val TITLES = mapOf(
    "results" to "Your result", "library" to "Library", "ruledout" to "Ruled out", "plans" to "Plans", "account" to "Account",
    "search" to "Search", "settings" to "Settings", "industries" to "Industries", "states" to "States", "guides" to "Guides",
    "guide" to "Guide", "sample" to "Sample report", "help" to "Help",
)

private fun NavHostController.tab(route: String) = navigate(route) {
    popUpTo(graph.findStartDestination().id) { saveState = true }
    launchSingleTop = true
    restoreState = true
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppRoot(vm: AppViewModel, nav: NavHostController = rememberNavController()) {
    val context = LocalContext.current
    val entry by nav.currentBackStackEntryAsState()
    val route = (entry?.destination?.route ?: "check").substringBefore('/')
    val isTab = TABS.any { it.route == route }
    val drawer = rememberDrawerState(DrawerValue.Closed)
    val scope = rememberCoroutineScope()
    val haptics = LocalHapticFeedback.current
    val buzz = { if (vm.settings.haptics) haptics.performHapticFeedback(HapticFeedbackType.LongPress) }
    val open = { to: String -> nav.navigate(to) { launchSingleTop = true } }
    val toCheck = { nav.popBackStack("check", inclusive = false); Unit }

    fun go(t: Target) {
        when (t) {
            is Target.Saved -> vm.library.firstOrNull { it.id == t.id }?.let { vm.show(it.result); open("results") }
            is Target.RuledOutName -> vm.ruledOut.firstOrNull { it.name == t.name }?.let { e ->
                if (vm.openRuledOut(e)) open("results") else { vm.openWith(e.name); open("ruledout") }
            }
            is Target.GuidePage -> open("guide/${t.slug}")
            is Target.Help -> { vm.openWith(t.question); open("help") }
            is Target.ClassRow -> { vm.openWith(t.query); open("industries") }
            is Target.StateRow -> { vm.openWith(t.query); open("states") }
            is Target.Industries -> open("industries")
            is Target.Screen -> when {
                t.route == "check" -> toCheck()
                TABS.any { it.route == t.route } -> nav.tab(t.route)
                else -> open(t.route)
            }
        }
    }

    /** A guide's link, written as a website path, opens the matching screen. */
    fun goPath(path: String) = when {
        path == "/" -> toCheck()
        path == "/pricing" -> nav.tab("plans")
        path == "/rejected" -> nav.tab("ruledout")
        path == "/library" -> nav.tab("library")
        path == "/sample-report" -> open("sample")
        path.startsWith("/guides/") -> open("guide/" + path.removePrefix("/guides/"))
        path in setOf("/industries", "/states", "/settings", "/help", "/guides") -> open(path.drop(1))
        else -> openUrl(context, Copy.SITE + path)
    }

    BackHandler(enabled = drawer.isOpen) { scope.launch { drawer.close() } }
    ModalNavigationDrawer(
        drawerState = drawer,
        // Swipe closes it. Opening is the menu button, so Android's back swipe keeps working.
        gesturesEnabled = drawer.isOpen,
        drawerContent = {
            ModalDrawerSheet(drawerContainerColor = Ns.Navy2) {
                Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 12.dp, vertical = 16.dp)) {
                    Text("NameSift™", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 16.dp))
                    val used = if (vm.plan.plan == "pro") "No monthly cap" else vm.usageLine() ?: if (vm.plan.plan == "starter") "50 checks a month" else "20 checks a month"
                    Muted("${vm.plan.planName} plan · $used", Modifier.padding(start = 16.dp, end = 16.dp, bottom = 12.dp))
                    MENU.forEach { m ->
                        if (m.route == "settings") HorizontalDivider(Modifier.padding(vertical = 8.dp), color = Ns.Line)
                        NavigationDrawerItem(
                            icon = { Icon(m.icon, contentDescription = null) },
                            label = { Column(Modifier.padding(vertical = 8.dp)) { Text(m.title, style = MaterialTheme.typography.titleMedium); Muted(m.detail) } },
                            selected = route == m.route,
                            onClick = {
                                scope.launch { drawer.close() }
                                if (m.route == FULL_REPORT) openUrl(context, Copy.FULL_REPORT_URL) else open(m.route)
                            },
                            colors = NavigationDrawerItemDefaults.colors(unselectedContainerColor = Ns.Navy2, selectedContainerColor = Ns.Navy3),
                        )
                    }
                }
            }
        },
    ) { Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = { Text(TITLES[route] ?: "NameSift™", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    if (isTab) IconButton(onClick = { scope.launch { drawer.open() } }) { Icon(Icons.Filled.Menu, contentDescription = "Open menu") }
                    else IconButton(onClick = { nav.popBackStack() }) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back") }
                },
                actions = {
                    val s = vm.sheet
                    if (route != "search") IconButton(onClick = { open("search") }) { Icon(Icons.Filled.Search, contentDescription = "Search the app") }
                    if (route != "results" && route != "settings") IconButton(onClick = { open("settings") }) { Icon(Icons.Filled.Settings, contentDescription = "Settings") }
                    if (route == "results" && s != null) IconButton(onClick = { shareText(context, "NameSift check: ${s.name}", reportText(s)) }) {
                        Icon(Icons.Filled.Share, contentDescription = "Share result")
                    }
                },
                colors = TopAppBarDefaults.centerAlignedTopAppBarColors(containerColor = Ns.Navy, titleContentColor = Ns.Text, navigationIconContentColor = Ns.Text, actionIconContentColor = Ns.Text),
            )
        },
        bottomBar = {
            NavigationBar(containerColor = Ns.Navy2) {
                TABS.forEach { t ->
                    val selected = route == t.route || (t.route == "check" && route == "results")
                    NavigationBarItem(
                        selected = selected,
                        onClick = { nav.tab(t.route) },
                        icon = { Icon(t.icon, contentDescription = null) },
                        label = { Text(t.label, style = MaterialTheme.typography.labelSmall) },
                        colors = NavigationBarItemDefaults.colors(indicatorColor = Ns.BlueViolet, selectedIconColor = Ns.Text, selectedTextColor = Ns.VioletSoft),
                    )
                }
            }
        },
        containerColor = Ns.Navy,
    ) { pad ->
        NavHost(nav, startDestination = "check", modifier = Modifier.padding(pad)) {
            composable("check") {
                CheckScreen(
                    vm, onResult = { buzz(); nav.navigate("results") }, onPlans = { nav.tab("plans") }, onRuledOut = { nav.tab("ruledout") },
                    onLibrary = { nav.tab("library") }, onOpen = { open(it) },
                )
            }
            composable("results") {
                ResultsScreen(vm, onSaved = { buzz() }, onCheckAnother = { vm.name = ""; toCheck() }, onPlans = { nav.tab("plans") })
            }
            composable("library") {
                LibraryScreen(vm, onOpen = { nav.navigate("results") }, onCheck = { nav.tab("check") }, onPlans = { nav.tab("plans") }, onAccount = { nav.tab("account") })
            }
            composable("ruledout") { RuledOutScreen(
                vm,
                onOpen = { nav.navigate("results") },
                // Check is always the bottom screen, so pop back to it rather than restore an old result.
                onCheck = { nav.popBackStack("check", inclusive = false) },
                onPlans = { nav.tab("plans") }, onAccount = { nav.tab("account") },
            ) }
            composable("plans") { PlansScreen(vm, onAccount = { nav.tab("account") }) }
            composable("account") { AccountScreen(vm, onPlans = { nav.tab("plans") }) }
            composable("search") { SearchScreen(vm, onHit = { go(it.target) }, onCheckName = { vm.startWith(it); toCheck() }) }
            composable("settings") {
                val version = remember { runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }.getOrNull() ?: "" }
                SettingsScreen(vm, version, onAccount = { nav.tab("account") }, onHelp = { open("help") })
            }
            composable("industries") { IndustriesScreen(vm, onCheck = toCheck) }
            composable("states") { StatesScreen(vm) }
            composable("guides") { GuidesScreen(vm, onGuide = { open("guide/$it") }) }
            composable("guide/{slug}") { e -> GuideScreen(vm, e.arguments?.getString("slug") ?: "", onPath = { goPath(it) }) }
            composable("sample") { SampleScreen(vm, onCheck = toCheck) }
            composable("help") { HelpScreen(vm, onAccount = { nav.tab("account") }) }
        }
    } }
}
