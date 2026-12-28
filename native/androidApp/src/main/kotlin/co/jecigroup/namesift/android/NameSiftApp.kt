package co.jecigroup.namesift.android

import android.app.Application
import android.content.Context
import co.jecigroup.namesift.NameSiftCore
import co.jecigroup.namesift.storage.KeyValueStore

/** Device store for the shared core: SharedPreferences, private to this app. */
class PrefsStore(context: Context) : KeyValueStore {
    private val prefs = context.getSharedPreferences("namesift", Context.MODE_PRIVATE)
    override fun get(key: String): String? = prefs.getString(key, null)
    override fun put(key: String, value: String?) {
        prefs.edit().apply { if (value == null) remove(key) else putString(key, value) }.apply()
    }
}

class NameSiftApp : Application() {
    val core: NameSiftCore by lazy {
        val version = runCatching { packageManager.getPackageInfo(packageName, 0).versionName }.getOrNull() ?: "1"
        NameSiftCore(
            store = PrefsStore(this),
            now = System::currentTimeMillis,
            userAgent = "NameSiftAndroid/$version",
        )
    }
}
