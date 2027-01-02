package co.jecigroup.namesift.android

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.toArgb
import androidx.navigation.compose.rememberNavController
import co.jecigroup.namesift.android.ui.AppRoot
import co.jecigroup.namesift.android.ui.NameSiftTheme
import co.jecigroup.namesift.android.ui.Ns

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()
    private var openAccount by mutableStateOf(false)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // The app is always dark, so the phone's own icons are always light.
        enableEdgeToEdge(SystemBarStyle.dark(Color.TRANSPARENT), SystemBarStyle.dark(Ns.Navy2.toArgb()))
        handle(intent)
        setContent {
            NameSiftTheme(vm.settings.largeText) {
                val nav = rememberNavController()
                LaunchedEffect(openAccount) {
                    if (openAccount) {
                        nav.navigate("account") { launchSingleTop = true }
                        openAccount = false
                    }
                }
                AppRoot(vm, nav)
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handle(intent)
    }

    /** An emailed log in link or the Stripe checkout return opened the app. */
    private fun handle(intent: Intent?) {
        val data = intent?.data ?: return
        if (intent.action != Intent.ACTION_VIEW || data.host !in LOGIN_HOSTS || data.path != "/login") return
        if (data.getQueryParameter("token") != null || data.getQueryParameter("checkout") != null) {
            vm.finishLogin(data.toString())
            openAccount = true
        }
    }

    private companion object {
        /** The site's address, and its first one, which older emails and checkout links still use. */
        val LOGIN_HOSTS = setOf("namesift.jecigroup.co", "brandstorm.jecigroup.co")
    }
}
