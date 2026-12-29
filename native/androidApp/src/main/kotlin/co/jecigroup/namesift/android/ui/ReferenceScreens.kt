package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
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
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.results.NiceClasses

private val pad = PaddingValues(16.dp)
private val gap = Arrangement.spacedBy(12.dp)

@Composable
fun IndustriesScreen(vm: AppViewModel, onCheck: () -> Unit) {
    val asked = rememberSaveable { vm.takeFind() }
    var classes by rememberSaveable { mutableStateOf(asked.isNotEmpty()) }
    var find by rememberSaveable { mutableStateOf(asked) }
    val q = find.trim()
    // "class 25", "25" and "clothing" all find class 25.
    val number = q.lowercase().removePrefix("class").trim().toIntOrNull()
    LazyColumn(Modifier.fillMaxSize(), contentPadding = pad, verticalArrangement = gap) {
        item {
            Text("What do you sell?", style = MaterialTheme.typography.headlineMedium)
            Muted("Pick your industry and NameSift uses the trademark classes that fit it. Every check still searches all 45.")
        }
        item {
            ChipRow {
                FilterChip(!classes, { classes = false }, { Text("Industries") })
                FilterChip(classes, { classes = true }, { Text("All 45 classes") })
            }
        }
        if (!classes) items(vm.content.industries, key = { it.id }) { i ->
            Card {
                Text(i.name, style = MaterialTheme.typography.titleMedium)
                Muted(i.examples)
                Text("Classes: " + i.classes.joinToString("; ") { NiceClasses.label(it) }, style = MaterialTheme.typography.bodyMedium)
                TextButton(onClick = { vm.industry = i.id; onCheck() }, contentPadding = PaddingValues(0.dp)) { Text("Check a name for this") }
            }
        } else {
            item { FindField(find, { find = it }, "Find a class, like coffee or 25") }
            val shown = vm.content.classes.filter { c -> if (number != null) c.number == number else q.isEmpty() || (c.name + " " + c.covers).contains(q, true) }
            if (shown.isEmpty()) item { Muted("No class matches that. Try a broader word, like food or software.") }
            items(shown, key = { it.code }) { c ->
                Card {
                    Text("Class ${c.number}: ${c.name}", style = MaterialTheme.typography.titleMedium)
                    Text(c.covers, style = MaterialTheme.typography.bodyMedium)
                    Muted(if (c.isService) "Services" else "Goods")
                }
            }
        }
    }
}

@Composable
fun StatesScreen(vm: AppViewModel) {
    val context = LocalContext.current
    var find by rememberSaveable { mutableStateOf(vm.takeFind()) }
    var kind by rememberSaveable { mutableStateOf("all") }
    val all = vm.content.states
    val live = all.count { it.live }
    val q = find.trim()
    val shown = all.filter { s ->
        (kind == "all" || (kind == "live") == s.live) && (q.isEmpty() || s.name.contains(q, true) || s.code.equals(q, true))
    }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = pad, verticalArrangement = gap) {
        item {
            Text("Every state, one list", style = MaterialTheme.typography.headlineMedium)
            Muted("Each state keeps its own list of registered businesses. NameSift asks $live of them for you and links you to the rest, where a search takes about a minute.")
        }
        item { FindField(find, { find = it }, "Find a state") }
        item {
            ChipRow {
                FilterChip(kind == "all", { kind = "all" }, { Text("All ${all.size}") })
                FilterChip(kind == "live", { kind = "live" }, { Text("We check it ($live)") })
                FilterChip(kind == "manual", { kind = "manual" }, { Text("You search it (${all.size - live})") })
            }
        }
        if (shown.isEmpty()) item { Muted("No state matches that.") }
        items(shown, key = { it.code }) { s ->
            Card(accent = if (s.live) Ns.Open else null) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(s.name, style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
                    Text(if (s.live) "We check it" else "You search it", style = MaterialTheme.typography.bodyMedium, color = if (s.live) Ns.Open else Ns.Muted)
                }
                if (s.note.isNotEmpty()) Muted(s.note)
                TextButton(onClick = { openUrl(context, s.url) }, contentPadding = PaddingValues(0.dp)) { Text(s.portal + " ↗") }
            }
        }
    }
}

@Composable
fun GuidesScreen(vm: AppViewModel, onGuide: (String) -> Unit) {
    var topic by rememberSaveable { mutableStateOf("") }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = pad, verticalArrangement = gap) {
        item {
            Text("Name it right the first time", style = MaterialTheme.typography.headlineMedium)
            Muted("Short reads on picking a name, reading your result and staying out of trouble.")
        }
        item {
            ChipRow {
                FilterChip(topic.isEmpty(), { topic = "" }, { Text("All") })
                vm.content.guides.map { it.topic }.distinct().forEach { t -> FilterChip(topic == t, { topic = t }, { Text(t) }) }
            }
        }
        items(vm.content.guides.filter { topic.isEmpty() || it.topic == topic }, key = { it.slug }) { g ->
            LinkRow(g.title, g.summary, tag = g.topic) { onGuide(g.slug) }
        }
    }
}

/** One guide. Links inside go to the matching screen in the app. */
@Composable
fun GuideScreen(vm: AppViewModel, slug: String, onPath: (String) -> Unit) {
    val context = LocalContext.current
    val g = vm.content.guides.firstOrNull { it.slug == slug } ?: return
    LazyColumn(Modifier.fillMaxSize(), contentPadding = pad, verticalArrangement = gap) {
        item {
            Text(g.topic, style = MaterialTheme.typography.labelLarge, color = Ns.Violet)
            Text(g.title, style = MaterialTheme.typography.headlineMedium)
            Muted(g.summary, Modifier.padding(top = 4.dp))
        }
        items(g.blocks) { b ->
            when (b.t) {
                "h" -> Text(b.text, style = MaterialTheme.typography.titleLarge, modifier = Modifier.padding(top = 8.dp))
                "ul", "ol" -> Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    b.items.forEachIndexed { i, t ->
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Text(if (b.t == "ol") "${i + 1}." else "•", color = Ns.Violet, fontWeight = FontWeight.Bold)
                            Text(t, style = MaterialTheme.typography.bodyLarge)
                        }
                    }
                }
                else -> Text(b.text, style = MaterialTheme.typography.bodyLarge)
            }
        }
        item {
            Card {
                Text("Next", style = MaterialTheme.typography.titleMedium)
                g.links.forEach { l -> TextButton(onClick = { onPath(l.path) }, contentPadding = PaddingValues(0.dp)) { Text(l.label) } }
            }
        }
        if (g.sources.isNotEmpty()) item {
            Muted("Sources")
            g.sources.forEach { s -> TextButton(onClick = { openUrl(context, s.url) }, contentPadding = PaddingValues(0.dp)) { Text(s.label + " ↗") } }
        }
        item { Muted("General information, not legal advice.") }
    }
}

@Composable
fun HelpScreen(vm: AppViewModel, onAccount: () -> Unit) {
    val context = LocalContext.current
    var open by rememberSaveable { mutableStateOf(vm.takeFind()) }
    // Search can send them to one answer: open it and scroll there.
    val start = remember {
        var at = 1
        var hit = 0
        vm.content.help.forEach { g -> at++; g.items.forEach { if (it.q == open) hit = at; at++ } }
        hit
    }
    LazyColumn(Modifier.fillMaxSize(), state = rememberLazyListState(start), contentPadding = pad, verticalArrangement = gap) {
        item {
            Text("Quick answers", style = MaterialTheme.typography.headlineMedium)
            Muted("The things people ask most. Still stuck? Write to us and a person reads it.")
        }
        vm.content.help.forEach { group ->
            item { SectionTitle(group.group) }
            items(group.items, key = { it.q }) { h ->
                val on = open == h.q
                Card(accent = if (on) Ns.Violet else null) {
                    Row(Modifier.fillMaxWidth().clickable(role = Role.Button) { open = if (on) "" else h.q }, verticalAlignment = Alignment.CenterVertically) {
                        Text(h.q, style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
                        Text(if (on) "−" else "+", style = MaterialTheme.typography.titleLarge, color = Ns.Muted)
                    }
                    if (on) Text(h.a, style = MaterialTheme.typography.bodyLarge)
                }
            }
        }
        item {
            PrimaryButton("CONTACT SUPPORT", onClick = { openUrl(context, Copy.SUPPORT_URL) })
            TextButton(onClick = onAccount) { Text("Your account") }
        }
    }
}
