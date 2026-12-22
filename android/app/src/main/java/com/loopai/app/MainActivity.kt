package com.loopai.app

import android.app.Activity
import android.app.ActivityManager
import android.os.BatteryManager
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.StatFs
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.util.Locale

class MainActivity : Activity() {
    private lateinit var details: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(28, 36, 28, 28)
            setBackgroundColor(0xFF10151D.toInt())
        }
        val title = TextView(this).apply {
            text = "LOOP AI"
            textSize = 30f
            setTextColor(0xFF7DE3C3.toInt())
            gravity = Gravity.CENTER
        }
        val subtitle = TextView(this).apply {
            text = "ANDROID COMPANION  •  v0.1.0"
            textSize = 12f
            setTextColor(0xFF9AA8B8.toInt())
            gravity = Gravity.CENTER
            setPadding(0, 8, 0, 24)
        }
        details = TextView(this).apply {
            textSize = 15f
            setTextColor(0xFFE8EEF5.toInt())
            setLineSpacing(8f, 1f)
            setPadding(18, 18, 18, 18)
            setBackgroundColor(0xFF1B2531.toInt())
        }
        val refresh = Button(this).apply {
            text = "Refresh device diagnostics"
            setOnClickListener { refreshDiagnostics() }
        }
        val note = TextView(this).apply {
            text = "\nENGINE STATUS\nNot paired — Windows engine connection is not implemented yet. This app currently provides local device diagnostics only."
            textSize = 13f
            setTextColor(0xFFFFD28A.toInt())
            setPadding(4, 20, 4, 4)
        }
        root.addView(title, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        root.addView(subtitle, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        root.addView(details, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        root.addView(refresh, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        root.addView(note, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        setContentView(ScrollView(this).apply { addView(root) })
        refreshDiagnostics()
    }

    private fun refreshDiagnostics() {
        val manager = getSystemService(ACTIVITY_SERVICE) as ActivityManager
        val memory = ActivityManager.MemoryInfo()
        manager.getMemoryInfo(memory)
        val storage = StatFs(Environment.getDataDirectory().path)
        val batteryManager = getSystemService(BATTERY_SERVICE) as BatteryManager
        val battery = batteryManager.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        val batteryText = if (battery in 0..100) "$battery%" else "Unavailable"
        val lowMemoryText = if (memory.lowMemory) "Active" else "No"
        details.text = "DEVICE\n" +
            Build.MANUFACTURER + " " + Build.MODEL + "\n" +
            "Android " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")\n" +
            "Architecture: " + (Build.SUPPORTED_ABIS.firstOrNull() ?: "Unknown") + "\n\n" +
            "MEMORY\nTotal RAM: " + formatBytes(memory.totalMem) +
            "\nAvailable RAM: " + formatBytes(memory.availMem) + "\n\n" +
            "STORAGE\nFree: " + formatBytes(storage.availableBytes) +
            "\nTotal: " + formatBytes(storage.totalBytes) + "\n\n" +
            "POWER\nBattery: " + batteryText +
            "\nLow-memory mode: " + lowMemoryText + "\n\n" +
            "PROFILE HINT\n" + profileHint(memory.totalMem)
    }

    private fun profileHint(totalMemory: Long): String {
        val ramGiB = totalMemory / (1024.0 * 1024.0 * 1024.0)
        val profile = when {
            ramGiB < 4.0 -> "Mobile / low-resource — short tasks and compact models."
            ramGiB < 8.0 -> "Balanced — keep background work limited."
            else -> "Higher headroom — still respect thermal and battery limits."
        }
        return profile + "\nNo background engine or model is running."
    }

    private fun formatBytes(value: Long): String {
        val gib = value / (1024.0 * 1024.0 * 1024.0)
        return String.format(Locale.US, "%.2f GiB", gib)
    }
}
