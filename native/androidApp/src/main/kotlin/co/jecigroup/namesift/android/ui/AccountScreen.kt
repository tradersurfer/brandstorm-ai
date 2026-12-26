package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.android.AppViewModel

@Composable
fun AccountScreen(vm: AppViewModel, onPlans: () -> Unit) {
    val context = LocalContext.current
    var email by rememberSaveable { mutableStateOf("") }
    var link by rememberSaveable { mutableStateOf("") }
    val loggedIn = vm.plan.session != null
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Account", style = MaterialTheme.typography.headlineMedium)
        Card(accent = if (loggedIn) Ns.Open else null) {
            Text(if (loggedIn) "Logged in · ${vm.plan.planName}" else "Not logged in · Free", style = MaterialTheme.typography.titleMedium)
            Muted(
                if (loggedIn) "Your plan is on for this phone. We check it again once a day."
                else "Bought Starter or Pro? Log in with the email you paid with. Your plan switches on only after you open the link we email you, so nobody can unlock it with your email alone.",
            )
            if (loggedIn) QuietButton("LOG OUT", onClick = { vm.logOut() })
        }

        if (!loggedIn) {
            Card {
                Text("Log in or restore a purchase", style = MaterialTheme.typography.titleMedium)
                OutlinedTextField(
                    value = email,
                    onValueChange = { email = it.trim().take(200) },
                    label = { Text("Email you paid with") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                    modifier = Modifier.fillMaxWidth(),
                )
                PrimaryButton(if (vm.accountBusy) "SENDING…" else "EMAIL ME A LOG IN LINK", onClick = { vm.sendLink(email) }, enabled = !vm.accountBusy && email.contains("@"))
                Muted("Open the link on this phone and NameSift logs you in. If it opens in your browser instead, copy it and paste it here. A link from the Stripe checkout page works too.")
                OutlinedTextField(
                    value = link,
                    onValueChange = { link = it.trim() },
                    label = { Text("Paste your log in link") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                QuietButton("LOG IN WITH THIS LINK", onClick = { vm.finishLogin(link) }, enabled = !vm.accountBusy && link.isNotBlank())
            }
        }
        vm.accountNote?.let { Card(accent = Ns.Violet) { Text(it) } }

        Card {
            Text("Help and policies", style = MaterialTheme.typography.titleMedium)
            TextButton(onClick = onPlans) { Text("Plans and prices") }
            TextButton(onClick = { openUrl(context, Copy.SUPPORT_URL) }) { Text("Contact support ↗") }
            TextButton(onClick = { openUrl(context, Copy.HOW_IT_WORKS_URL) }) { Text("How NameSift checks ↗") }
            TextButton(onClick = { openUrl(context, Copy.PRIVACY_URL) }) { Text("Privacy ↗") }
            TextButton(onClick = { openUrl(context, Copy.TERMS_URL) }) { Text("Terms ↗") }
            TextButton(onClick = { openUrl(context, Copy.REFUNDS_URL) }) { Text("Refunds ↗") }
        }
        Muted(Copy.STORAGE)
        Muted("${Copy.APP_NAME} · ${Copy.SLOGAN}")
    }
}
