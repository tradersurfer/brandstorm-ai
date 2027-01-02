package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.account.Feature
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.library.Filters
import co.jecigroup.namesift.library.Library
import co.jecigroup.namesift.library.SavedOrder
import co.jecigroup.namesift.results.Verdict

private fun vColor(code: String) = when (Verdict.of(code)) {
    Verdict.CLEAR -> Ns.Open
    Verdict.CAUTION -> Ns.Look
    Verdict.CONFLICT -> Ns.Taken
}

@Composable
fun LibraryScreen(vm: AppViewModel, onOpen: () -> Unit, onCheck: () -> Unit, onPlans: () -> Unit, onAccount: () -> Unit) {
    val canLib = vm.canUse(Feature.LIBRARY)
    val canProj = vm.canUse(Feature.PROJECTS)
    var filter by remember { mutableStateOf("all") }
    var newProject by remember { mutableStateOf(false) }
    var find by rememberSaveable { mutableStateOf("") }
    var verdict by rememberSaveable { mutableStateOf("") }
    var order by rememberSaveable { mutableStateOf(SavedOrder.NEW) }
    val items = Filters.saved(
        vm.library.filter { filter == "all" || (filter == "none" && it.project == null) || it.project == filter },
        find, verdict, order,
    )

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Text("Library", style = MaterialTheme.typography.headlineMedium)
            Muted("${vm.library.size} of ${Library.MAX_ITEMS} saved checks · saved on this device only")
        }
        if (!canLib) item {
            Card(accent = Ns.Violet) {
                Text("Save checks with Starter or Pro", style = MaterialTheme.typography.titleMedium)
                Muted("Keep up to ${Library.MAX_ITEMS} checks on this phone, reopen them any time, and group them into brand projects: 2 on Starter, 5 on Pro.")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = onPlans) { Text("See plans") }
                    TextButton(onClick = onAccount) { Text("Paid already? Log in") }
                }
            }
        }
        if (canLib && canProj) item {
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(selected = filter == "all", onClick = { filter = "all" }, label = { Text("All") })
                vm.projects.forEach { p -> FilterChip(selected = filter == p.id, onClick = { filter = p.id }, label = { Text(p.name) }) }
                FilterChip(selected = filter == "none", onClick = { filter = "none" }, label = { Text("No project") })
                if (vm.projects.size < vm.maxProjects) TextButton(onClick = { newProject = true }) { Text("+ New project") }
            }
        }
        if (vm.library.isNotEmpty()) item {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                FindField(find, { find = it }, "Find a saved name")
                ChipRow {
                    listOf("" to "Any result", "clear" to "Pass", "caution" to "Hold", "conflict" to "Reject").forEach { (v, l) -> FilterChip(verdict == v, { verdict = v }, { Text(l) }) }
                }
                Picker("Sort", order.name, SavedOrder.entries.map { it.name to it.label }) { order = SavedOrder.valueOf(it) }
            }
        }
        if (vm.library.isEmpty()) item {
            // A sample card, so an empty Library shows what a saved check looks like.
            Muted(if (canLib) "Nothing saved yet. After a check, tap Save to Library. A saved check looks like this:" else "A saved check looks like this:")
            SavedRow("Desert Roast Co.", "caution", "Dec 26, 2:15 PM", "Coffee roastery", sample = true, onClick = {}, onDelete = null)
            Spacer8()
            PrimaryButton("CHECK A NAME", onClick = onCheck)
        } else if (items.isEmpty()) item {
            Muted(if (find.isBlank() && verdict.isEmpty()) "No saved checks in this project yet." else "No saved check fits those filters.")
            if (find.isNotBlank() || verdict.isNotEmpty()) TextButton(onClick = { find = ""; verdict = "" }) { Text("Show all") }
        }
        items(items, key = { it.id }) { it ->
            SavedRow(
                it.name, it.verdict, shortTime(it.checkedAt),
                vm.projects.firstOrNull { p -> p.id == it.project }?.name,
                onClick = { vm.show(it.result); onOpen() },
                onDelete = { vm.removeSaved(it.id) },
            )
        }
        item { Muted(Copy.STORAGE, Modifier.padding(top = 8.dp)) }
    }

    if (newProject) {
        var text by remember { mutableStateOf("") }
        AlertDialog(
            onDismissRequest = { newProject = false },
            title = { Text("New brand project") },
            text = { OutlinedTextField(value = text, onValueChange = { text = it.take(40) }, singleLine = true, label = { Text("Project name") }) },
            confirmButton = { TextButton(onClick = { vm.addProject(text); newProject = false }, enabled = text.isNotBlank()) { Text("Add") } },
            dismissButton = { TextButton(onClick = { newProject = false }) { Text("Cancel") } },
        )
    }
}

@Composable
private fun Spacer8() = androidx.compose.foundation.layout.Spacer(Modifier.padding(4.dp))

@Composable
private fun SavedRow(name: String, verdict: String, whenText: String, project: String?, sample: Boolean = false, onClick: () -> Unit, onDelete: (() -> Unit)?) {
    val v = Verdict.of(verdict)
    Row(
        Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surface, RoundedCornerShape(14.dp)).clickable(enabled = !sample, onClick = onClick).padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text(
            v.badge, color = Ns.Navy, fontWeight = FontWeight.Bold, fontSize = 11.sp,
            modifier = Modifier.background(vColor(verdict).copy(alpha = if (sample) 0.5f else 1f), RoundedCornerShape(6.dp)).padding(horizontal = 6.dp, vertical = 3.dp),
        )
        Column(Modifier.weight(1f)) {
            Text(name + if (sample) " (sample)" else "", style = MaterialTheme.typography.titleMedium, color = if (sample) Ns.Muted else MaterialTheme.colorScheme.onSurface)
            Muted(listOfNotNull("Checked $whenText", project).joinToString(" · "))
        }
        if (onDelete != null) TextButton(onClick = onDelete) { Text("✕") }
    }
}
