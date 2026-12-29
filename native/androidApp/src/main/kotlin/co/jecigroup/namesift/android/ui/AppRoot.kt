package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.Block
import androidx.compose.material.icons.filled.Bookmarks
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.WorkspacePremium
import androidx.compose.material3.CenterAlignedTopAppBar
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import co.jecigroup.namesift.android.AppViewModel

private data class Tab(val route: String, val label: String, val icon: ImageVector)

private val TABS = listOf(
    Tab("check", "Check", Icons.Filled.Search),
    Tab("library", "Library", Icons.Filled.Bookmarks),
    Tab("ruledout", "Ruled out", Icons.Filled.Block),
    Tab("plans", "Plans", Icons.Filled.WorkspacePremium),
    Tab("account", "Account", Icons.Filled.AccountCircle),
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
    val route = entry?.destination?.route ?: "check"
    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = { Text("NameSift™", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    if (route == "results") IconButton(onClick = { nav.popBackStack() }) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                    }
                },
                actions = {
                    val s = vm.sheet
                    if (route == "results" && s != null) IconButton(onClick = { shareText(context, "NameSift check: ${s.name}", reportText(s)) }) {
                        Icon(Icons.Filled.Share, contentDescription = "Share result")
                    }
                },
                colors = TopAppBarDefaults.centerAlignedTopAppBarColors(containerColor = Ns.Navy, titleContentColor = Ns.Text),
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
                CheckScreen(vm, onResult = { nav.navigate("results") }, onPlans = { nav.tab("plans") }, onRuledOut = { nav.tab("ruledout") })
            }
            composable("results") {
                ResultsScreen(vm, onCheckAnother = { vm.name = ""; nav.tab("check") }, onPlans = { nav.tab("plans") })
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
        }
    }
}
