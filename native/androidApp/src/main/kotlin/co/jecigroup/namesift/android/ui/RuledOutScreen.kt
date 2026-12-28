package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.account.Feature
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.library.RuledOut
import co.jecigroup.namesift.library.RuledOutName
import co.jecigroup.namesift.results.NiceClasses

@Composable
fun RuledOutScreen(vm: AppViewModel, onPlans: () -> Unit, onAccount: () -> Unit) {
    val context = LocalContext.current
    var filter by remember { mutableStateOf("all") }
    var confirmClear by remember { mutableStateOf(false) }
    val all = vm.ruledOut
    val list = all.filter { filter == "all" || it.verdict == filter }
    val paid = vm.canUse(Feature.LIBRARY)

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Text("Ruled out", style = MaterialTheme.typography.headlineMedium)
            Muted("Names a check marked Reject or Hold, with the reasons, so you don't spend a check on them twice.")
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(filter == "all", { filter = "all" }, { Text("All (${all.size})") })
                FilterChip(filter == "conflict", { filter = "conflict" }, { Text("Reject (${all.count { it.verdict == "conflict" }})") })
                FilterChip(filter == "caution", { filter = "caution" }, { Text("Hold (${all.count { it.verdict == "caution" }})") })
            }
            Muted("${all.size} of ${vm.ruledOutCap} names kept · saved on this device only", Modifier.padding(top = 6.dp))
        }
        if (!paid) item {
            Card(accent = Ns.Violet) {
                Muted("Free keeps your last ${RuledOut.FREE_MAX} ruled out names. Starter and Pro keep up to ${RuledOut.PAID_MAX}.")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = onPlans) { Text("See plans") }
                    TextButton(onClick = onAccount) { Text("Paid already? Log in") }
                }
            }
        }
        if (list.isEmpty()) item {
            Muted(if (all.isNotEmpty()) "No names with this verdict." else "No ruled out names yet. When a check comes back Reject or Hold, the name and the reasons land here.")
        }
        items(list, key = { it.key }) { e -> RuledOutCard(e, onDelete = { vm.removeRuledOut(e.key) }) }
        if (list.isNotEmpty()) item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = { shareText(context, "NameSift ruled out names", listText(list)) }) { Text("Share this list") }
                TextButton(onClick = { confirmClear = true }) { Text("Clear the list") }
            }
        }
        item { Muted(Copy.STORAGE) }
    }
    if (confirmClear) AlertDialog(
        onDismissRequest = { confirmClear = false },
        title = { Text("Clear ruled out names?") },
        text = { Text("This removes every name from this phone's list. It can't be undone.") },
        confirmButton = { TextButton(onClick = { vm.clearRuledOut(); confirmClear = false }) { Text("Clear") } },
        dismissButton = { TextButton(onClick = { confirmClear = false }) { Text("Keep them") } },
    )
}

private fun where(e: RuledOutName): String {
    val ex = e.classes.filter { it.exact > 0 }
    val sim = e.classes.filter { it.exact == 0 }
    return listOfNotNull(
        ex.takeIf { it.isNotEmpty() }?.let { "same name in ${it.size} class${if (it.size > 1) "es" else ""}" },
        sim.takeIf { it.isNotEmpty() }?.let { "similar names in ${it.size} more" },
    ).joinToString(", ")
}

private fun listText(list: List<RuledOutName>) = buildString {
    appendLine("NameSift™ ruled out names")
    list.forEach { e ->
        appendLine()
        appendLine("${e.name}: ${e.word} (checked ${shortDay(e.checkedAt)})")
        e.reasons.forEach { appendLine("• $it") }
    }
    appendLine()
    append(Copy.DISCLAIMER)
}

@Composable
private fun RuledOutCard(e: RuledOutName, onDelete: () -> Unit) {
    Card(accent = if (e.verdict == "conflict") Ns.Taken else Ns.Look) {
        Row {
            Column(Modifier.weight(1f)) {
                Text(e.name, style = MaterialTheme.typography.titleMedium)
                val w = where(e)
                Muted(e.word + " · checked " + shortDay(e.checkedAt) + (if (e.times > 1) " · checked ${e.times} times" else "") + (if (w.isNotEmpty()) " · trademarks: $w" else ""))
            }
            TextButton(onClick = onDelete) { Text("✕") }
        }
        e.reasons.forEach { Text("• $it", style = MaterialTheme.typography.bodyMedium) }
        val ex = e.classes.filter { it.exact > 0 }
        if (ex.isNotEmpty()) Text(
            "• Same name in: " + ex.take(6).joinToString("; ") { NiceClasses.label(it.code) + " (${it.exact})" } + (if (ex.size > 6) "; and ${ex.size - 6} more classes" else "") + ".",
            style = MaterialTheme.typography.bodyMedium,
        )
        if (e.partial) Muted("Not every class was fully read in this check.")
    }
}
