package com.loopai.app

import android.app.Activity
import android.app.AlertDialog
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.InputMethodManager
import android.content.Context
import android.widget.Button
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast

class MainActivity : Activity() {
    private val bg = Color.rgb(10, 14, 20)
    private val panel = Color.rgb(19, 25, 34)
    private val panel2 = Color.rgb(26, 34, 45)
    private val border = Color.rgb(43, 54, 69)
    private val text = Color.rgb(238, 243, 249)
    private val muted = Color.rgb(145, 158, 175)
    private val accent = Color.rgb(113, 226, 190)
    private lateinit var messages: LinearLayout
    private lateinit var scroll: ScrollView
    private lateinit var composer: EditText
    private lateinit var modelButton: TextView
    private var selectedModel = "DeepSeek"
    private var messageCount = 0

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg
        window.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
        buildWorkspace()
    }

    private fun buildWorkspace() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(bg)
            setPadding(dp(16), dp(12), dp(16), dp(12))
        }

        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val menu = label("☰", 22f, text, true).apply {
            gravity = Gravity.CENTER
            background = rounded(panel2, 12)
            setPadding(dp(12), dp(9), dp(12), dp(9))
            setOnClickListener { showWorkspaceMenu() }
        }
        val brand = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), 0, 0, 0)
        }
        brand.addView(label("LOOP AI", 18f, text, true))
        brand.addView(label("YOUR AI WORKSPACE", 9f, muted, true))
        modelButton = label("$selectedModel  ▾", 12f, accent, true).apply {
            gravity = Gravity.CENTER
            background = rounded(panel2, 18)
            setPadding(dp(13), dp(10), dp(13), dp(10))
            setOnClickListener { showModelPicker() }
        }
        top.addView(menu)
        top.addView(brand, LinearLayout.LayoutParams(0, dp(44), 1f))
        top.addView(modelButton)
        root.addView(top)

        val status = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(2), dp(13), 0, dp(12))
        }
        val dot = label("●", 9f, accent, true)
        status.addView(dot)
        status.addView(label("  UI preview  ·  Provider not connected", 11f, muted, false))
        status.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        status.addView(label("⋯", 22f, muted, true).apply {
            setPadding(dp(8), 0, dp(4), 0)
            setOnClickListener { showWorkspaceMenu() }
        })
        root.addView(status)

        val divider = View(this).apply { setBackgroundColor(border) }
        root.addView(divider, LinearLayout.LayoutParams(-1, dp(1)))

        scroll = ScrollView(this).apply {
            isFillViewport = true
            overScrollMode = View.OVER_SCROLL_NEVER
        }
        messages = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(20), 0, dp(18))
        }
        scroll.addView(messages)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        val composerPanel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = rounded(panel, 22, border)
            setPadding(dp(12), dp(12), dp(12), dp(10))
        }
        composer = EditText(this).apply {
            hint = "Message LOOP AI..."
            setHintTextColor(muted)
            setTextColor(text)
            textSize = 15f
            minLines = 2
            maxLines = 5
            gravity = Gravity.TOP
            background = null
            setPadding(dp(4), dp(4), dp(4), dp(8))
            imeOptions = android.view.inputmethod.EditorInfo.IME_ACTION_SEND
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == android.view.inputmethod.EditorInfo.IME_ACTION_SEND) {
                    sendMessage()
                    true
                } else false
            }
        }
        composerPanel.addView(composer, LinearLayout.LayoutParams(-1, -2))
        val controls = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val attach = smallControl("＋") {
            Toast.makeText(this, "Attachments will be enabled with the engine integration.", Toast.LENGTH_SHORT).show()
        }
        val tools = smallControl("⚙") { showSettingsInfo() }
        val spacer = View(this)
        val send = label("↑", 20f, bg, true).apply {
            gravity = Gravity.CENTER
            background = rounded(accent, 16)
            setPadding(dp(15), dp(7), dp(15), dp(7))
            setOnClickListener { sendMessage() }
        }
        controls.addView(attach)
        controls.addView(tools)
        controls.addView(spacer, LinearLayout.LayoutParams(0, 1, 1f))
        controls.addView(label("Enter to send", 10f, muted, false).apply {
            setPadding(0, 0, dp(10), 0)
        })
        controls.addView(send)
        composerPanel.addView(controls)
        root.addView(composerPanel, LinearLayout.LayoutParams(-1, -2))
        root.addView(label("LOOP can make mistakes. Verify important information.", 10f, muted, false).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(9), 0, 0)
        })

        setContentView(root)
        showWelcome()
    }

    private fun showWelcome() {
        val intro = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(dp(8), dp(42), dp(8), dp(24))
        }
        val mark = label("◉", 34f, accent, true).apply {
            gravity = Gravity.CENTER
            background = rounded(panel2, 24)
            setPadding(dp(18), dp(10), dp(18), dp(10))
        }
        intro.addView(mark)
        intro.addView(label("What can I help you build?", 25f, text, true).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(22), 0, dp(8))
        })
        intro.addView(label("Ask, create, debug, or explore an idea.", 13f, muted, false).apply {
            gravity = Gravity.CENTER
        })
        messages.addView(intro)

        val suggestions = listOf(
            "Explain a complex topic",
            "Help me debug code",
            "Plan a new project",
            "Review my ideas"
        )
        val grid = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }
        for (pair in suggestions.chunked(2)) {
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            pair.forEach { prompt ->
                val chip = label(prompt, 12f, text, false).apply {
                    background = rounded(panel, 14, border)
                    setPadding(dp(12), dp(14), dp(8), dp(14))
                    setOnClickListener { composer.setText(prompt); composer.setSelection(composer.text.length) }
                }
                row.addView(chip, LinearLayout.LayoutParams(0, -2, 1f).apply {
                    setMargins(dp(3), dp(4), dp(3), dp(4))
                })
            }
            if (pair.size == 1) row.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
            grid.addView(row)
        }
        messages.addView(grid)
    }

    private fun sendMessage() {
        val value = composer.text.toString().trim()
        if (value.isEmpty()) return
        if (messageCount == 0) messages.removeAllViews()
        messageCount++
        addBubble(value, true)
        composer.setText("")
        val imm = getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(composer.windowToken, 0)
        addBubble(
            "Your message is ready. Connect an AI provider in a future engine update to receive live responses. This preview does not send your text to any service.",
            false
        )
    }

    private fun addBubble(value: String, isUser: Boolean) {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = if (isUser) Gravity.END else Gravity.START
            setPadding(0, dp(6), 0, dp(6))
        }
        val bubble = label(value, 14f, text, false).apply {
            background = rounded(if (isUser) Color.rgb(35, 66, 62) else panel2, 18)
            setPadding(dp(14), dp(12), dp(14), dp(12))
        }
        row.addView(bubble, LinearLayout.LayoutParams(
            if (isUser) (resources.displayMetrics.widthPixels * 0.78f).toInt() else (resources.displayMetrics.widthPixels * 0.88f).toInt(),
            -2
        ))
        messages.addView(row)
        scroll.post { scroll.fullScroll(View.FOCUS_DOWN) }
    }

    private fun showModelPicker() {
        val models = arrayOf("DeepSeek", "ChatGPT / OpenAI", "Claude", "Local model")
        AlertDialog.Builder(this)
            .setTitle("Choose a model")
            .setItems(models) { _, which ->
                selectedModel = models[which]
                modelButton.text = "$selectedModel  ▾"
                Toast.makeText(this, "$selectedModel selected · provider not connected", Toast.LENGTH_SHORT).show()
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun showWorkspaceMenu() {
        val options = arrayOf("＋  New chat", "◷  Recent chats", "⚙  Settings", "ⓘ  About LOOP AI")
        AlertDialog.Builder(this)
            .setTitle("LOOP AI")
            .setItems(options) { _, which ->
                when (which) {
                    0 -> { messages.removeAllViews(); messageCount = 0; showWelcome() }
                    1 -> Toast.makeText(this, "Conversation history is not enabled yet.", Toast.LENGTH_SHORT).show()
                    2 -> showSettingsInfo()
                    3 -> AlertDialog.Builder(this).setTitle("LOOP AI").setMessage(
                        "A safety-first AI workspace for chat, coding, browser tasks and verified improvements.\n\nCurrent screen: interface preview."
                    ).setPositiveButton("Close", null).show()
                }
            }
            .setNegativeButton("Close", null)
            .show()
    }

    private fun showSettingsInfo() {
        AlertDialog.Builder(this)
            .setTitle("Provider settings")
            .setMessage(
                "Provider setup is not connected to this Android screen yet. API keys are not requested or stored in this UI preview.\n\nPlanned providers: OpenAI, DeepSeek, Claude and local models."
            )
            .setPositiveButton("Got it", null)
            .show()
    }

    private fun smallControl(symbol: String, action: () -> Unit): TextView =
        label(symbol, 19f, muted, true).apply {
            gravity = Gravity.CENTER
            setPadding(dp(9), dp(5), dp(9), dp(5))
            setOnClickListener { action() }
        }

    private fun label(value: String, size: Float, color: Int, bold: Boolean): TextView =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) setTypeface(typeface, Typeface.BOLD)
            includeFontPadding = true
        }

    private fun rounded(color: Int, radius: Int, stroke: Int? = null): GradientDrawable =
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(radius).toFloat()
            if (stroke != null) setStroke(dp(1), stroke)
        }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
