package co.jecigroup.namesift.android.ui

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.browser.customtabs.CustomTabColorSchemeParams
import androidx.browser.customtabs.CustomTabsIntent
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.InputChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MenuAnchorType
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import co.jecigroup.namesift.content.StateRegistry
import co.jecigroup.namesift.results.CheckState
import co.jecigroup.namesift.settings.SettingsRepo

/** Opens a page in a Custom Tab (Stripe checkout, USPTO records, state searches). */
fun openUrl(context: Context, url: String) {
    val tab = CustomTabsIntent.Builder()
        .setDefaultColorSchemeParams(CustomTabColorSchemeParams.Builder().setToolbarColor(Ns.Navy.toArgb()).build())
        .setShowTitle(true)
        .build()
    try {
        tab.launchUrl(context, Uri.parse(url))
    } catch (e: ActivityNotFoundException) {
        runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
    }
}

fun shareText(context: Context, subject: String, text: String) {
    val send = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_SUBJECT, subject)
        putExtra(Intent.EXTRA_TEXT, text)
    }
    context.startActivity(Intent.createChooser(send, "Share").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
}

@Composable
fun Card(modifier: Modifier = Modifier, accent: Color? = null, content: @Composable ColumnScope.() -> Unit) {
    Column(
        modifier
            .fillMaxWidth()
            .background(MaterialTheme.colorScheme.surface, RoundedCornerShape(16.dp))
            .border(1.dp, accent?.copy(alpha = 0.55f) ?: MaterialTheme.colorScheme.outline, RoundedCornerShape(16.dp))
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
        content = content,
    )
}

/** A round state mark: ✓ ! ✕ ? in the state's color. */
@Composable
fun StateDot(state: CheckState, size: Int = 26) {
    Box(
        Modifier.size(size.dp).background(Ns.of(state).copy(alpha = 0.18f), CircleShape).border(1.5.dp, Ns.of(state), CircleShape),
        contentAlignment = Alignment.Center,
    ) {
        Text(state.mark, color = Ns.of(state), fontWeight = FontWeight.Bold, fontSize = (size * 0.5).sp)
    }
}

/** Full-width main button. The label fills its box (Muse's walkthrough note). */
@Composable
fun PrimaryButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true) {
    Button(
        onClick = onClick,
        enabled = enabled,
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        contentPadding = PaddingValues(vertical = 16.dp),
        colors = ButtonDefaults.buttonColors(containerColor = Ns.Violet, contentColor = Ns.Navy),
    ) { Text(text, style = MaterialTheme.typography.labelLarge) }
}

@Composable
fun QuietButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true) {
    OutlinedButton(
        onClick = onClick,
        enabled = enabled,
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        contentPadding = PaddingValues(vertical = 14.dp),
    ) { Text(text, style = MaterialTheme.typography.labelLarge, color = Ns.VioletSoft) }
}

@Composable
fun Muted(text: String, modifier: Modifier = Modifier) =
    Text(text, modifier = modifier, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)

@Composable
fun SectionTitle(text: String) =
    Text(text, style = MaterialTheme.typography.titleMedium, color = Ns.VioletSoft, modifier = Modifier.padding(top = 8.dp))

/** Chips that scroll sideways instead of wrapping. */
@Composable
fun ChipRow(content: @Composable RowScope.() -> Unit) =
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically, content = content)

@Composable
fun FindField(value: String, onChange: (String) -> Unit, label: String, modifier: Modifier = Modifier) = OutlinedTextField(
    value = value,
    onValueChange = { onChange(it.take(60)) },
    label = { Text(label) },
    singleLine = true,
    leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null) },
    trailingIcon = if (value.isEmpty()) null else ({ IconButton(onClick = { onChange("") }) { Icon(Icons.Filled.Close, contentDescription = "Clear") } }),
    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
    keyboardActions = LocalFocusManager.current.let { f -> KeyboardActions(onSearch = { f.clearFocus() }) },
    modifier = modifier.fillMaxWidth(),
)

/** A labeled field that opens a list. Options are id to label. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Picker(label: String, value: String, options: List<Pair<String, String>>, modifier: Modifier = Modifier, onPick: (String) -> Unit) {
    var open by remember { mutableStateOf(false) }
    ExposedDropdownMenuBox(expanded = open, onExpandedChange = { open = it }, modifier = modifier) {
        OutlinedTextField(
            value = options.firstOrNull { it.first == value }?.second ?: options.first().second,
            onValueChange = {},
            readOnly = true,
            singleLine = true,
            label = { Text(label) },
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = open) },
            modifier = Modifier.menuAnchor(MenuAnchorType.PrimaryNotEditable).fillMaxWidth(),
        )
        // The list may be wider than a half-width field.
        ExposedDropdownMenu(expanded = open, onDismissRequest = { open = false }, matchTextFieldWidth = false) {
            options.forEach { (id, text) -> DropdownMenuItem(text = { Text(text) }, onClick = { onPick(id); open = false }) }
        }
    }
}

/** The states on a check: a chip each to take off, and a list to add more. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun StatesPicker(states: List<StateRegistry>, picked: List<String>, onChange: (List<String>) -> Unit) {
    var open by remember { mutableStateOf(false) }
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(0.dp)) {
        picked.forEach { code ->
            val name = states.firstOrNull { it.code == code }?.name ?: code
            InputChip(
                selected = true,
                onClick = { onChange(picked - code) },
                label = { Text(name) },
                trailingIcon = { Icon(Icons.Filled.Close, contentDescription = "Take off", modifier = Modifier.size(16.dp)) },
            )
        }
        if (picked.size < SettingsRepo.MAX_STATES) AssistChip(onClick = { open = true }, label = { Text(if (picked.isEmpty()) "+ Add a state" else "+ Add") })
    }
    if (open) StatesDialog(states, picked, onClose = { open = false }, onDone = { onChange(it); open = false })
}

@Composable
private fun StatesDialog(states: List<StateRegistry>, picked: List<String>, onClose: () -> Unit, onDone: (List<String>) -> Unit) {
    var now by remember { mutableStateOf(picked) }
    var find by remember { mutableStateOf("") }
    val shown = states.filter { find.isBlank() || it.name.contains(find.trim(), true) || it.code.equals(find.trim(), true) }
    AlertDialog(
        onDismissRequest = onClose,
        title = { Text("Pick your states (${now.size} of ${SettingsRepo.MAX_STATES})") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                FindField(find, { find = it }, "Find a state")
                LazyColumn(Modifier.heightIn(max = 340.dp)) {
                    items(shown, key = { it.code }) { s ->
                        val on = s.code in now
                        val can = on || now.size < SettingsRepo.MAX_STATES
                        Row(
                            Modifier.fillMaxWidth().toggleable(on, enabled = can, role = Role.Checkbox) { now = if (on) now - s.code else now + s.code }.padding(vertical = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Checkbox(checked = on, onCheckedChange = null, enabled = can, modifier = Modifier.padding(10.dp))
                            Column {
                                Text(s.name)
                                Muted(if (s.live) "We check it for you" else "You get the search link")
                            }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = { onDone(now) }) { Text("Done") } },
        dismissButton = { TextButton(onClick = onClose) { Text("Cancel") } },
    )
}

/** A row that opens something: title, one line under it, and an arrow. */
@Composable
fun LinkRow(title: String, detail: String, tag: String? = null, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(MaterialTheme.colorScheme.surface).clickable(role = Role.Button, onClick = onClick).padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            tag?.let { Text(it, style = MaterialTheme.typography.labelMedium, color = Ns.Violet) }
            Text(title, style = MaterialTheme.typography.titleMedium)
            if (detail.isNotEmpty()) Text(detail, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 3, overflow = TextOverflow.Ellipsis)
        }
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, contentDescription = null, tint = Ns.Muted)
    }
}

/** "Dec 26, 3:04 PM" from an ISO time, or the input when it can't be read. */
fun shortTime(iso: String?): String {
    if (iso.isNullOrBlank()) return ""
    return runCatching {
        val t = java.time.OffsetDateTime.parse(iso).atZoneSameInstant(java.time.ZoneId.systemDefault())
        t.format(java.time.format.DateTimeFormatter.ofPattern("MMM d, h:mm a"))
    }.getOrDefault(iso)
}

fun shortDay(iso: String?): String {
    if (iso.isNullOrBlank()) return ""
    return runCatching {
        val t = java.time.OffsetDateTime.parse(iso).atZoneSameInstant(java.time.ZoneId.systemDefault())
        t.format(java.time.format.DateTimeFormatter.ofPattern("MMM d, yyyy"))
    }.getOrDefault(iso)
}
