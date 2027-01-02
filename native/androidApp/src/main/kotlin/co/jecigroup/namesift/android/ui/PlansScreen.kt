package co.jecigroup.namesift.android.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import co.jecigroup.namesift.Copy
import co.jecigroup.namesift.android.AppViewModel
import co.jecigroup.namesift.billing.PurchaseStart

@Composable
fun PlansScreen(vm: AppViewModel, onAccount: () -> Unit) {
    val context = LocalContext.current
    var yearly by remember { mutableStateOf(false) }
    var note by remember { mutableStateOf<String?>(null) }
    val offers = vm.offers().filter { it.id.endsWith(if (yearly) "_year" else "_month") }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Plans", style = MaterialTheme.typography.headlineMedium)
        Muted("You're on ${vm.plan.planName}. Free includes 20 checks a month and keeps your last 10 ruled out names.")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(!yearly, { yearly = false }, { Text("Monthly") })
            FilterChip(yearly, { yearly = true }, { Text("Yearly · 2 months free") })
        }
        offers.forEach { o ->
            val current = vm.plan.plan == o.plan
            Card(accent = if (o.plan == "pro") Ns.Violet else null) {
                Row {
                    Text(o.title, style = MaterialTheme.typography.titleLarge, modifier = Modifier.weight(1f))
                    Text("${o.price} ${o.period}", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold, color = Ns.VioletSoft)
                }
                o.note?.let { Muted(it) }
                if (yearly) Muted(if (o.plan == "pro") "Pro monthly features: no monthly cap, Library, PDF reports, 5 brand projects." else "Starter monthly features: 50 checks a month, Library, PDF reports, 2 brand projects.")
                if (current) Muted("This is your plan.")
                else PrimaryButton("GET ${o.title.uppercase()}", onClick = {
                    when (val s = vm.startPurchase(o)) {
                        is PurchaseStart.OpenWeb -> { note = null; openUrl(context, s.url) }
                        is PurchaseStart.Unavailable -> note = s.reason
                        is PurchaseStart.StoreSheet -> note = "Store billing isn't on in this build."
                    }
                })
            }
        }
        note?.let { Card(accent = Ns.Look) { Text(it) } }
        Card {
            Text("How paying works", style = MaterialTheme.typography.titleMedium)
            Muted("You pay on Stripe's secure checkout page, the same one the website uses. When it's done, come back and log in on the Account tab with the email you paid with, and your plan switches on for this phone.")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = onAccount) { Text("Already paid? Log in") }
                TextButton(onClick = { openUrl(context, Copy.REFUNDS_URL) }) { Text("Refunds") }
            }
        }
    }
}
