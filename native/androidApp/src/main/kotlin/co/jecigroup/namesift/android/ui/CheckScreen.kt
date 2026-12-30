package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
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
import co.jecigroup.namesift.content.Search
import co.jecigroup.namesift.library.RuledOut

private class Recent(val name: String, val word: String, val at: String?, val open: () -> Unit)

private val FIRST_READS = setOf("pick-a-strong-name", "read-your-result", "before-you-launch")

@Composable
fun CheckScreen(vm: AppViewModel, onResult: () -> Unit, onPlans: () -> Unit, onRuledOut: () -> Unit, onLibrary: () -> Unit, onOpen: (String) -> Unit) {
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
            keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words, imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { run(false) }),
        )
        Picker("What do you sell? (optional)", vm.industry, listOf("" to "Not set: all kinds count the same") + vm.content.industries.map { it.id to it.name }) { vm.industry = it }
        // States sit above the button, so the button is the last step (walkthrough fix).
        Column {
            Muted("Your states (optional, up to 8)")
            StatesPicker(vm.content.states, vm.states) { vm.states = it }
        }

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
                CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp)
                Muted("Asking USPTO, the registries and the social sites. Most checks take a few seconds.")
            }
        }
        vm.checkError?.let { msg ->
            Card(accent = Ns.Taken) {
                Text(msg, color = MaterialTheme.colorScheme.onSurface)
                if (vm.limitReached) TextButton(onClick = onPlans) { Text("See plans") }
            }
        }
        vm.usageLine()?.let { Muted("$it.") }

        // The last three names, saved or ruled out, newest first.
        val saved = vm.library.map { c -> Recent(c.name, Search.word(c.verdict), c.checkedAt) { vm.show(c.result); onResult() } }
        val have = vm.library.map { RuledOut.norm(it.name) }.toSet()
        val out = vm.ruledOut.filter { it.key !in have }.map { e -> Recent(e.name, e.word, e.checkedAt) { if (vm.openRuledOut(e)) onResult() else { vm.openWith(e.name); onRuledOut() } } }
        val recent = (saved + out).sortedByDescending { it.at ?: "" }.take(3)
        if (recent.isNotEmpty()) {
            SectionTitle("Pick up where you left off")
            recent.forEach { r -> LinkRow(r.name, r.word + " · checked " + shortDay(r.at), onClick = r.open) }
        }

        SectionTitle("Do your homework")
        LinkRow("Industries", "What each of the 45 trademark classes covers, and which ones fit your business.") { onOpen("industries") }
        LinkRow("State registries", "Every state's official business search, and which ones we check for you.") { onOpen("states") }
        LinkRow("Sample report", "A full report on a made-up name, so you know what you'll get.") { onOpen("sample") }
        LinkRow("Your library", "Save checks and group them into brand projects with Starter or Pro.") { onLibrary() }
        vm.content.guides.filter { it.slug in FIRST_READS }.forEach { g -> LinkRow(g.title, g.summary, tag = "Guide") { onOpen("guide/${g.slug}") } }

        Spacer(Modifier.height(8.dp))
        Card {
            Text(Copy.SLOGAN, style = MaterialTheme.typography.titleMedium, color = Ns.VioletSoft)
            Muted("Unknown stays unknown. ${Copy.TRUST_LINE}")
            Muted(Copy.STORAGE)
        }
    }
}
