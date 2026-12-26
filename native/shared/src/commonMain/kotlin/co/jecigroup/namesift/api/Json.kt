package co.jecigroup.namesift.api

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.doubleOrNull
import kotlinx.serialization.json.intOrNull

val NameSiftJson = Json {
    ignoreUnknownKeys = true
    explicitNulls = false
    encodeDefaults = true
}

// Small, forgiving readers for the check result. The engine adds fields over
// time, so the result is read the way the web page reads it: missing = empty.
fun JsonElement?.obj(key: String): JsonObject = (this as? JsonObject)?.get(key) as? JsonObject ?: JsonObject(emptyMap())
fun JsonElement?.arr(key: String): List<JsonElement> = ((this as? JsonObject)?.get(key) as? JsonArray) ?: emptyList()
fun JsonElement?.str(key: String): String? {
    val v = (this as? JsonObject)?.get(key)
    return if (v is JsonPrimitive && v !is JsonNull) v.content else null
}
fun JsonElement?.int(key: String): Int? = ((this as? JsonObject)?.get(key) as? JsonPrimitive)?.let { it.intOrNull ?: it.doubleOrNull?.toInt() }
fun JsonElement?.num(key: String): Double? = ((this as? JsonObject)?.get(key) as? JsonPrimitive)?.doubleOrNull
fun JsonElement?.bool(key: String): Boolean = ((this as? JsonObject)?.get(key) as? JsonPrimitive)?.booleanOrNull ?: false
fun JsonElement?.has(key: String): Boolean = (this as? JsonObject)?.get(key).let { it != null && it !is JsonNull }
fun JsonElement.asStr(): String? = (this as? JsonPrimitive)?.takeIf { it !is JsonNull }?.content
