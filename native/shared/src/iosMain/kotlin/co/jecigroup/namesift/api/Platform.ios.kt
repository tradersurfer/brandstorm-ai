package co.jecigroup.namesift.api

import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.engine.darwin.Darwin
import platform.Foundation.NSDate
import platform.Foundation.timeIntervalSince1970

actual fun platformEngine(): HttpClientEngine = Darwin.create()

internal actual fun nowSeconds(): Long = NSDate().timeIntervalSince1970.toLong()
