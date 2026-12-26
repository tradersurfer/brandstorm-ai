package co.jecigroup.namesift.api

import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.engine.okhttp.OkHttp

actual fun platformEngine(): HttpClientEngine = OkHttp.create()

internal actual fun nowSeconds(): Long = System.currentTimeMillis() / 1000
