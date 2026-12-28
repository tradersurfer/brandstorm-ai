package co.jecigroup.namesift.android.ui

import androidx.compose.animation.animateContentSize
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import co.jecigroup.namesift.account.Feature
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.results.Block
import co.jecigroup.namesift.results.CheckState
import co.jecigroup.namesift.results.ResultSheet
import co.jecigroup.namesift.results.Section
import co.jecigroup.namesift.results.Verdict
import kotlinx.coroutines.launch

private fun verdictColor(v: Verdict) = when (v) {
    Verdict.CLEAR -> Ns.Open
    Verdict.CAUTION -> Ns.Look
    Verdict.CONFLICT -> Ns.Taken
}

/** Plain-text report for the share sheet. */
fun reportText(s: ResultSheet): String = buildString {
    appendLine("NameSift™ check: ${s.name}")
    appendLine("${s.verdict.badge}: ${s.verdict.headline}")
    appendLine(s.explain)
    appendLine()
    s.sections.forEach { appendLine("${it.state.mark} ${it.shortTitle}: ${it.summary}") }
    appendLine()
    appendLine("What this means")
    s.meaning.forEach { appendLine("• $it") }
    appendLine()
    appendLine("What to do next")
    s.next.forEachIndexed { i, n -> appendLine("${i + 1}. $n") }
    appendLine()
    append(s.disclaimer)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ResultsScreen(vm: AppViewModel, onCheckAnother: () -> Unit, onPlans: () -> Unit) {
    val s = vm.sheet ?: run {
        Box(Modifier.fillMaxSize().padding(24.dp)) { Muted("Run a check to see results here.") }
        return
    }
    val context = LocalContext.current
    val list = rememberLazyListState()
    val scope = rememberCoroutineScope()
    val open = remember(s) { mutableStateMapOf<Int, Boolean>().apply { s.sections.forEachIndexed { i, sec -> put(i, sec.state == CheckState.TAKEN || sec.state == CheckState.LOOK) } } }
    val sectionStart = 3 // header, meaning, next come first

    LazyColumn(state = list, modifier = Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Card(accent = verdictColor(s.verdict)) {
                Muted("Checked ${shortTime(s.checkedAt)}" + (s.durationSeconds?.let { " · ${it}s" } ?: ""))
                Text(s.name, style = MaterialTheme.typography.headlineMedium)
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(
                        s.verdict.badge,
                        color = Ns.Navy,
                        fontWeight = FontWeight.Bold,
                        fontSize = 12.sp,
                        modifier = Modifier.background(verdictColor(s.verdict), RoundedCornerShape(6.dp)).padding(horizontal = 8.dp, vertical = 4.dp),
                    )
                    Text(s.verdict.headline, style = MaterialTheme.typography.titleLarge)
                }
                Text(s.explain, style = MaterialTheme.typography.bodyLarge)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    s.sections.forEachIndexed { i, sec ->
                        Row(
                            Modifier
                                .background(Ns.of(sec.state).copy(alpha = 0.12f), RoundedCornerShape(10.dp))
                                .clickable { open[i] = true; scope.launch { list.animateScrollToItem(sectionStart + i) } }
                                .padding(horizontal = 10.dp, vertical = 8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            StateDot(sec.state, 20)
                            Column {
                                Text(sec.shortTitle, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                                Text(sec.state.word, style = MaterialTheme.typography.bodyMedium, color = Ns.of(sec.state))
                            }
                        }
                    }
                }
            }
        }
        item {
            Card {
                SectionTitle("What this means")
                s.meaning.forEach { Text("• $it", style = MaterialTheme.typography.bodyMedium) }
            }
        }
        item {
            Card {
                SectionTitle("What to do next")
                s.next.forEachIndexed { i, n -> Text("${i + 1}. $n", style = MaterialTheme.typography.bodyMedium) }
            }
        }
        itemsIndexed(s.sections) { i, sec ->
            SectionCard(sec, open[i] == true, onToggle = { open[i] = !(open[i] ?: false) }, onLink = { openUrl(context, it) })
        }
        item { Actions(vm, s, onCheckAnother, onPlans) }
        item { Muted(s.disclaimer, Modifier.padding(vertical = 8.dp)) }
    }
}

@Composable
private fun Actions(vm: AppViewModel, s: ResultSheet, onCheckAnother: () -> Unit, onPlans: () -> Unit) {
    val context = LocalContext.current
    val canLib = vm.canUse(Feature.LIBRARY)
    val canProj = vm.canUse(Feature.PROJECTS)
    val saved = vm.isSaved(vm.result)
    var menu by remember { mutableStateOf(false) }
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        if (canLib) PrimaryButton(if (saved) "SAVED ✓" else "SAVE TO LIBRARY", onClick = { vm.saveCurrent() }, enabled = !saved)
        if (canLib && canProj && vm.projects.isNotEmpty()) {
            Box {
                val current = vm.projects.firstOrNull { it.id == vm.projectOfCurrent() }?.name ?: "No project"
                QuietButton("Brand project: $current", onClick = { menu = true })
                DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                    DropdownMenuItem(text = { Text("No project") }, onClick = { vm.saveCurrent(null); menu = false })
                    vm.projects.forEach { p -> DropdownMenuItem(text = { Text(p.name) }, onClick = { vm.saveCurrent(p.id); menu = false }) }
                }
            }
        }
        QuietButton("Share this result", onClick = { shareText(context, "NameSift check: ${s.name}", reportText(s)) })
        if (!canLib) {
            Card {
                Muted("The Library, PDF reports and brand projects come with Starter or Pro.")
                TextButton(onClick = onPlans) { Text("See plans") }
            }
        }
        QuietButton("Check another name", onClick = onCheckAnother)
        vm.toast?.let { Muted(it) }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SectionCard(sec: Section, open: Boolean, onToggle: () -> Unit, onLink: (String) -> Unit) {
    Card(Modifier.animateContentSize(), accent = if (sec.state == CheckState.TAKEN || sec.state == CheckState.LOOK) Ns.of(sec.state) else null) {
        Row(Modifier.fillMaxWidth().clickable(onClick = onToggle), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            StateDot(sec.state)
            Column(Modifier.weight(1f)) {
                Text(sec.title, style = MaterialTheme.typography.titleMedium)
                Muted(sec.summary)
            }
            Text(if (open) "−" else "+", style = MaterialTheme.typography.titleLarge, color = Ns.Muted)
        }
        if (open) sec.blocks.forEach { BlockView(it, onLink) }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BlockView(b: Block, onLink: (String) -> Unit) {
    when (b) {
        is Block.Heading -> Text(b.text, style = MaterialTheme.typography.titleMedium, color = Ns.VioletSoft, modifier = Modifier.padding(top = 6.dp))
        is Block.Text -> Text(b.text, style = MaterialTheme.typography.bodyMedium)
        is Block.Why -> Muted(b.text, Modifier.padding(top = 4.dp))
        is Block.Rows -> Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            b.rows.forEach { r ->
                Column(Modifier.fillMaxWidth().background(Ns.Navy3.copy(alpha = if (b.dim) 0.4f else 1f), RoundedCornerShape(10.dp)).padding(10.dp)) {
                    Text(r.title, fontWeight = FontWeight.SemiBold, color = if (b.dim) Ns.Muted else MaterialTheme.colorScheme.onSurface)
                    Muted(r.detail)
                    r.extra?.let { Muted(it) }
                    r.link?.let { l -> TextButton(onClick = { onLink(l.url) }, contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp)) { Text(l.label + " ↗") } }
                }
            }
        }
        is Block.Pills -> FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            b.pills.forEach { p ->
                val c = p.state?.let(Ns::of) ?: Ns.Unknown
                Column(Modifier.background(c.copy(alpha = 0.12f), RoundedCornerShape(10.dp)).padding(horizontal = 10.dp, vertical = 8.dp)) {
                    Text(p.title, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                    Text(p.detail, color = c, fontSize = 13.sp)
                    p.extra?.let { Text(it, color = Ns.Muted, fontSize = 12.sp) }
                }
            }
        }
        is Block.ClassGrid -> Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                b.cells.forEach { (code, state) ->
                    Box(Modifier.size(30.dp).background(gridColor(state), RoundedCornerShape(6.dp)), contentAlignment = Alignment.Center) {
                        Text("$code", fontSize = 11.sp, color = if (state == "none" || state == "unchecked") Ns.Muted else Ns.Navy, fontWeight = FontWeight.Bold)
                    }
                }
            }
            FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                listOf("exact" to "Same name", "similar" to "Similar", "none" to "No match", "unchecked" to "Not fully checked").forEach { (k, label) ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.size(10.dp).background(gridColor(k), RoundedCornerShape(2.dp)))
                        Text(" $label", fontSize = 12.sp, color = Ns.Muted)
                    }
                }
            }
        }
        is Block.Links -> FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            b.links.forEach { l -> TextButton(onClick = { onLink(l.url) }) { Text(l.label + " ↗") } }
        }
    }
}

private fun gridColor(state: String): Color = when (state) {
    "exact" -> Ns.Taken
    "similar" -> Ns.Look
    "none" -> Ns.Navy3
    else -> Ns.Line
}

