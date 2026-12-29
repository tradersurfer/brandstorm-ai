package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.android.AppViewModel

@Composable
fun SettingsScreen(vm: AppViewModel, version: String, onAccount: () -> Unit, onHelp: () -> Unit) {
    val context = LocalContext.current
    val s = vm.settings
    // "library" or "ruledout" while they confirm a delete.
    var wipe by remember { mutableStateOf<String?>(null) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Settings", style = MaterialTheme.typography.headlineMedium)
        Muted("Set these once and every check uses them. They're saved on this phone.")

        SectionTitle("Your checks")
        Card {
            Picker("Your industry", s.industry, listOf("" to "Not set: all kinds count the same") + vm.content.industries.map { it.id to it.name }) { id -> vm.set { it.copy(industry = id) } }
            Muted("Matches in your field count more in the result.")
            Text("Your states", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(top = 8.dp))
            Muted("Up to 8. We include them in every check.")
            StatesPicker(vm.content.states, s.states) { list -> vm.set { it.copy(states = list) } }
        }
        Card {
            Toggle("Check social handles", "Turn off if you only care about records and websites.", s.social) { on -> vm.set { it.copy(social = on) } }
            Toggle("Warn me about names I ruled out", "Shows why a name failed before you spend a check on it again.", s.warn) { on -> vm.set { it.copy(warn = on) } }
            Toggle("Keep a list of ruled out names", "Adds every Hold and Reject to Ruled out, with the reasons.", s.keep) { on -> vm.set { it.copy(keep = on) } }
        }

        SectionTitle("Display")
        Card {
            Toggle("Large text", "Makes words and buttons bigger on every screen.", s.largeText) { on -> vm.set { it.copy(largeText = on) } }
            Toggle("Vibration", "A light buzz when a result lands or a check is saved.", s.haptics) { on -> vm.set { it.copy(haptics = on) } }
        }

        SectionTitle("Saved on this phone")
        Card {
            Saved("Library", count(vm.library.size, "saved check"), vm.library.isNotEmpty() || vm.projects.isNotEmpty()) { wipe = "library" }
            Saved("Ruled out names", count(vm.ruledOut.size, "name"), vm.ruledOut.isNotEmpty()) { wipe = "ruledout" }
            Muted("NameSift's servers don't keep these. Deleting them here is final.")
        }

        SectionTitle("Plan and help")
        LinkRow("Account", vm.plan.planName + (vm.usageLine()?.let { " · $it" } ?: ""), onClick = onAccount)
        LinkRow("Help", "Quick answers and support", onClick = onHelp)

        SectionTitle("About NameSift")
        Card {
            listOf("How it works" to Copy.HOW_IT_WORKS_URL, "Product news" to Copy.NEWS_URL, "Privacy" to Copy.PRIVACY_URL, "Terms" to Copy.TERMS_URL, "Refunds" to Copy.REFUNDS_URL).forEach { (label, url) ->
                TextButton(onClick = { openUrl(context, url) }) { Text("$label ↗") }
            }
        }
        if (version.isNotEmpty()) Muted("Version $version")
    }
    wipe?.let { w ->
        val lib = w == "library"
        AlertDialog(
            onDismissRequest = { wipe = null },
            title = { Text(if (lib) "Delete your Library?" else "Delete ruled out names?") },
            text = { Text(if (lib) "This deletes every saved check and brand project on this phone. It can't be undone." else "This deletes every ruled out name on this phone. It can't be undone.") },
            confirmButton = { TextButton(onClick = { if (lib) vm.clearLibrary() else vm.clearRuledOut(); wipe = null }) { Text("Delete all") } },
            dismissButton = { TextButton(onClick = { wipe = null }) { Text("Keep them") } },
        )
    }
}

private fun count(n: Int, word: String) = "$n $word" + if (n == 1) "" else "s"

@Composable
private fun Toggle(title: String, detail: String, on: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        Modifier.fillMaxWidth().toggleable(on, role = Role.Switch, onValueChange = onChange).padding(vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            Muted(detail)
        }
        Switch(checked = on, onCheckedChange = null)
    }
}

@Composable
private fun Saved(title: String, detail: String, any: Boolean, onDelete: () -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            Muted(detail)
        }
        TextButton(onClick = onDelete, enabled = any) { Text("Delete all") }
    }
}
