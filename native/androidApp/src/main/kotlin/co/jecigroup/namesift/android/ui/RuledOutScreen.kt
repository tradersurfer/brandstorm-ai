package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.account.Feature
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.library.Filters
import co.jecigroup.namesift.library.Library
import co.jecigroup.namesift.library.RuledOut
import co.jecigroup.namesift.library.RuledOutName
import co.jecigroup.namesift.library.RuledOutOrder
import co.jecigroup.namesift.results.NiceClasses

@Composable
fun RuledOutScreen(vm: AppViewModel, onOpen: () -> Unit, onCheck: () -> Unit, onPlans: () -> Unit, onAccount: () -> Unit) {
    val context = LocalContext.current
    var filter by remember { mutableStateOf("all") }
    // The name without a saved report that is showing its options.
    var openKey by remember { mutableStateOf<String?>(null) }
    var confirmClear by remember { mutableStateOf(false) }
    val all = vm.ruledOut
    var find by rememberSaveable { mutableStateOf(vm.takeFind()) }
    var industry by rememberSaveable { mutableStateOf("") }
    var order by rememberSaveable { mutableStateOf(RuledOutOrder.NEW) }
    // Only industries a match was found in, so no choice leads to an empty list.
    val fields = vm.content.industries.filter { i -> all.any { Filters.hits(it, i) } }
    val list = Filters.ruledOut(all, find, if (filter == "all") "" else filter, fields.firstOrNull { it.id == industry }, order)
    val paid = vm.canUse(Feature.LIBRARY)

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Text("Ruled out", style = MaterialTheme.typography.headlineMedium)
            Muted("Names a check marked Reject or Hold, with the reasons, so you don't spend a check on them twice. Tap a name to open its saved report.")
        }
        item {
            ChipRow {
                FilterChip(filter == "all", { filter = "all" }, { Text("All (${all.size})") })
                FilterChip(filter == "conflict", { filter = "conflict" }, { Text("Reject (${all.count { it.verdict == "conflict" }})") })
                FilterChip(filter == "caution", { filter = "caution" }, { Text("Hold (${all.count { it.verdict == "caution" }})") })
            }
            Muted("${all.size} of ${vm.ruledOutCap} names kept · saved on this device only", Modifier.padding(top = 6.dp))
        }
        if (all.isNotEmpty()) item {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                FindField(find, { find = it }, "Find a ruled out name")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (fields.isNotEmpty()) Picker("Matches in", industry, listOf("" to "Any industry") + fields.map { it.id to it.name }, Modifier.weight(1f)) { industry = it }
                    Picker("Sort", order.name, RuledOutOrder.entries.map { it.name to it.label }, Modifier.weight(1f)) { order = RuledOutOrder.valueOf(it) }
                }
            }
        }
        if (list.isEmpty()) item {
            Muted(if (all.isNotEmpty()) "No ruled out name fits those filters." else "No ruled out names yet. When a check comes back Reject or Hold, the name and the reasons land here.")
        }
        items(list, key = { it.key }) { e ->
            RuledOutCard(
                e,
                hasReport = Library.savedFor(e, vm.library) != null,
                expanded = openKey == e.key,
                canSave = paid,
                onTap = { if (vm.openRuledOut(e)) onOpen() else openKey = if (openKey == e.key) null else e.key },
                onCheckAgain = { vm.prepareRecheck(e); onCheck() },
                onDelete = { vm.removeRuledOut(e.key) },
            )
        }
        if (list.isNotEmpty()) item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = { shareText(context, "NameSift ruled out names", listText(list)) }) { Text("Share this list") }
                TextButton(onClick = { confirmClear = true }) { Text("Clear the list") }
            }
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
private fun RuledOutCard(
    e: RuledOutName,
    hasReport: Boolean,
    expanded: Boolean,
    canSave: Boolean,
    onTap: () -> Unit,
    onCheckAgain: () -> Unit,
    onDelete: () -> Unit,
) {
    val tap = Modifier
        .clip(RoundedCornerShape(16.dp))
        .clickable(role = Role.Button, onClickLabel = if (hasReport) "open the saved report" else if (expanded) "hide options" else "show options", onClick = onTap)
        .semantics { if (!hasReport) stateDescription = if (expanded) "Expanded" else "Collapsed" }
    Card(tap, accent = if (e.verdict == "conflict") Ns.Taken else Ns.Look) {
        Row {
            Column(Modifier.weight(1f)) {
                Text(e.name, style = MaterialTheme.typography.titleMedium)
                val w = where(e)
                Muted(e.word + " · checked " + shortDay(e.checkedAt) + (if (e.times > 1) " · checked ${e.times} times" else "") + (if (w.isNotEmpty()) " · trademarks: $w" else ""))
            }
            TextButton(onClick = onDelete, modifier = Modifier.semantics { contentDescription = "Take ${e.name} off the list" }) { Text("✕") }
        }
        e.reasons.forEach { Text("• $it", style = MaterialTheme.typography.bodyMedium) }
        val ex = e.classes.filter { it.exact > 0 }
        if (ex.isNotEmpty()) Text(
            "• Same name in: " + ex.take(6).joinToString("; ") { NiceClasses.label(it.code) + " (${it.exact})" } + (if (ex.size > 6) "; and ${ex.size - 6} more classes" else "") + ".",
            style = MaterialTheme.typography.bodyMedium,
        )
        if (e.partial) Muted("Not every class was fully read in this check.")
        Text(
            if (hasReport) "Open saved report →" else "Report not saved " + if (expanded) "▴" else "▾",
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = FontWeight.Bold,
            color = if (hasReport) Ns.VioletSoft else MaterialTheme.colorScheme.onSurfaceVariant,
        )
        if (!hasReport && expanded) {
            Text("This report wasn't saved. Only the reasons above were kept. Checking ${e.name} again uses one check and gives you a new report.", style = MaterialTheme.typography.bodyMedium)
            Muted(if (canSave) "Tap Save to Library on it, and it opens from here next time." else "Saving reports so they open from here comes with Starter or Pro.")
            TextButton(onClick = onCheckAgain) { Text("Check it again") }
        }
    }
}
