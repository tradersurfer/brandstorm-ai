package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.android.AppViewModel

@Composable
fun CheckScreen(vm: AppViewModel, onResult: () -> Unit, onPlans: () -> Unit, onRuledOut: () -> Unit) {
    val focus = LocalFocusManager.current
    val run = { force: Boolean -> focus.clearFocus(); vm.check(force, onResult) }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("Is the name free?", style = MaterialTheme.typography.headlineMedium)
        Muted("One check looks at trademarks in all 45 classes, website addresses, the state business registries you pick, social handles and the App Store.")

        OutlinedTextField(
            value = vm.name,
            onValueChange = { vm.name = it.take(80); vm.dismissSeen() },
            label = { Text("Business or brand name") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
            keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words, imeAction = ImeAction.Next),
        )
        // States sit above the button, so the button is the last step (walkthrough fix).
        OutlinedTextField(
            value = vm.states,
            onValueChange = { vm.states = it.uppercase().take(40) },
            label = { Text("States to search (optional)") },
            placeholder = { Text("DC, NC, VA") },
            supportingText = { Text("Two-letter codes, up to 8.") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
            keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Characters, imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { run(false) }),
        )

        vm.seen?.let { prior ->
            Card(accent = Ns.Look) {
                Text("You checked ${prior.name} on ${shortDay(prior.checkedAt)}: ${prior.word}.", style = MaterialTheme.typography.titleMedium)
                prior.reasons.firstOrNull()?.let { Muted(it) }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = { run(true) }) { Text("Check it again") }
                    TextButton(onClick = onRuledOut) { Text("See ruled out names") }
                }
            }
        }

        PrimaryButton(if (vm.checking) "CHECKING…" else "CHECK IT", onClick = { run(false) }, enabled = !vm.checking && vm.name.isNotBlank())
        if (vm.checking) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                CircularProgressIndicator(Modifier.height(20.dp), strokeWidth = 2.dp)
                Muted("Asking USPTO, the registries and the social sites. Most checks take a few seconds.")
            }
        }
        vm.checkError?.let { msg ->
            Card(accent = Ns.Taken) {
                Text(msg, color = MaterialTheme.colorScheme.onSurface)
                if (vm.limitReached) TextButton(onClick = onPlans) { Text("See plans") }
            }
        }
        vm.usage?.let { u ->
            if (u.limit != null) {
                val kind = if (u.plan == "starter") "Starter" else "free"
                Muted("${minOf(u.used, u.limit!!)} of ${u.limit} $kind checks used this month.")
            }
        }

        Spacer(Modifier.height(8.dp))
        Card {
            Text(Copy.SLOGAN, style = MaterialTheme.typography.titleMedium, color = Ns.VioletSoft)
            Muted("Unknown stays unknown. ${Copy.TRUST_LINE}")
            Muted(Copy.STORAGE)
        }
    }
}
