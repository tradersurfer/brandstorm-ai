package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.content.Hit

/** Searches the whole app: their own names, guides, answers, classes, states and pages. */
@Composable
fun SearchScreen(vm: AppViewModel, onHit: (Hit) -> Unit, onCheckName: (String) -> Unit) {
    var q by rememberSaveable { mutableStateOf("") }
    val focus = remember { FocusRequester() }
    LaunchedEffect(Unit) { if (q.isEmpty()) focus.requestFocus() }
    val mine = remember(vm.library, vm.ruledOut) { vm.search.mine(vm.library, vm.ruledOut) }
    val groups = remember(q, mine) { vm.search.find(q, mine) }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("Search", style = MaterialTheme.typography.headlineMedium)
            FindField(q, { q = it }, "Names, guides, states, classes", Modifier.focusRequester(focus))
        }
        val typed = q.trim()
        if (typed.isEmpty()) {
            item { Muted("Search covers your saved and ruled out names, the guides, every trademark class, every state and help. What you type stays on this phone.") }
            items(vm.search.starters) { h -> LinkRow(h.title, h.detail) { onHit(h) } }
        } else {
            if (groups.isEmpty()) item { Muted("Nothing in the app matches “$typed”.") }
            groups.forEach { (group, hits) ->
                item { SectionTitle(group) }
                items(hits) { h -> LinkRow(h.title, h.detail) { onHit(h) } }
            }
            if (typed.length > 1) item { LinkRow("Check “$typed”", "Put it in the check form. Nothing runs until you tap Check it.", tag = "Is this a name?") { onCheckName(typed) } }
        }
    }
}
