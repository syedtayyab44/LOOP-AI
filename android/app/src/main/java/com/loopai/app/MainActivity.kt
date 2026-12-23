package com.loopai.app

import android.app.Activity
import android.app.AlertDialog
import android.Manifest
import android.content.pm.PackageManager
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import java.util.Locale
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import android.view.Gravity
import android.view.View
import android.view.inputmethod.InputMethodManager
import android.widget.ArrayAdapter
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.security.KeyStore
import java.util.concurrent.Executors
import java.io.ByteArrayOutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : Activity() {
    private val bg = Color.rgb(10, 14, 20)
    private val panel = Color.rgb(19, 25, 34)
    private val panel2 = Color.rgb(26, 34, 45)
    private val border = Color.rgb(43, 54, 69)
    private val text = Color.rgb(238, 243, 249)
    private val muted = Color.rgb(145, 158, 175)
    private val accent = Color.rgb(113, 226, 190)
    private val executor = Executors.newSingleThreadExecutor()
    private val conversation = mutableListOf<JSONObject>()
    private val prefs by lazy { getSharedPreferences("loop_ai_settings", Context.MODE_PRIVATE) }
    private lateinit var messages: LinearLayout
    private lateinit var scroll: ScrollView
    private lateinit var composer: EditText
    private lateinit var modelButton: TextView
    private lateinit var statusLabel: TextView
    private lateinit var sendButton: TextView
    private var selectedModel = "DeepSeek"
    private var messageCount = 0
    private var requestInProgress = false
    private var speechRecognizer: SpeechRecognizer? = null
    private var textToSpeech: TextToSpeech? = null
    private var speechReady = false
    private var speakReplies = false
    private val audioPermissionRequest = 8421
    private var pendingProjectZip: ByteArray? = null
    private val createProjectZipRequest = 7314

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg
        window.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
        selectedModel = prefs.getString("provider", "DeepSeek") ?: "DeepSeek"
        speakReplies = prefs.getBoolean("voice_replies", false)
        initializeVoice()
        buildWorkspace()
        statusLabel.text = if (readApiKeys(selectedModel).isEmpty()) {
            "  Ready · Add your provider API key"
        } else {
            "  $selectedModel · API key ready"
        }
    }

    override fun onDestroy() {
        speechRecognizer?.destroy()
        textToSpeech?.stop()
        textToSpeech?.shutdown()
        executor.shutdownNow()
        super.onDestroy()
    }

    private fun initializeVoice() {
        textToSpeech = TextToSpeech(this) { result ->
            speechReady = result == TextToSpeech.SUCCESS
            if (speechReady) textToSpeech?.language = Locale.getDefault()
        }
    }

    private fun toggleVoiceInput() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            Toast.makeText(this, "Speech recognition is unavailable on this device.", Toast.LENGTH_LONG).show()
            return
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), audioPermissionRequest)
            return
        }
        startVoiceRecognition()
    }

    private fun startVoiceRecognition() {
        speechRecognizer?.destroy()
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this).also { recognizer ->
            recognizer.setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) { statusLabel.text = "  Listening · Speak now" }
                override fun onBeginningOfSpeech() { statusLabel.text = "  Listening..." }
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() { statusLabel.text = "  Processing voice input..." }
                override fun onError(error: Int) {
                    statusLabel.text = "  Voice input stopped · Try again"
                    Toast.makeText(this@MainActivity, "Could not recognize speech (code $error).", Toast.LENGTH_SHORT).show()
                }
                override fun onResults(results: Bundle?) {
                    val spoken = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull().orEmpty()
                    if (spoken.isNotBlank()) {
                        composer.setText(spoken)
                        composer.setSelection(composer.text.length)
                        statusLabel.text = "  Voice input ready · Review and send"
                    } else statusLabel.text = "  No speech detected"
                }
                override fun onPartialResults(partialResults: Bundle?) {}
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
                putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak to LOOP AI")
            }
            recognizer.startListening(intent)
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == audioPermissionRequest) {
            if (grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) startVoiceRecognition()
            else Toast.makeText(this, "Microphone permission is needed for voice input.", Toast.LENGTH_LONG).show()
        }
    }

    private fun toggleSpokenReplies(button: TextView) {
        speakReplies = !speakReplies
        prefs.edit().putBoolean("voice_replies", speakReplies).apply()
        button.text = if (speakReplies) "🔊" else "🔈"
        Toast.makeText(this, if (speakReplies) "Spoken replies enabled" else "Spoken replies disabled", Toast.LENGTH_SHORT).show()
        if (!speakReplies) textToSpeech?.stop()
    }

    private fun speakReply(value: String) {
        if (speakReplies && speechReady) textToSpeech?.speak(value.take(3500), TextToSpeech.QUEUE_FLUSH, null, "loop-reply")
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
        status.addView(label("●", 9f, accent, true))
        statusLabel = label("  Ready · Add your provider API key", 11f, muted, false)
        status.addView(statusLabel)
        status.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        status.addView(label("⋯", 22f, muted, true).apply {
            setPadding(dp(8), 0, dp(4), 0)
            setOnClickListener { showWorkspaceMenu() }
        })
        root.addView(status)
        root.addView(View(this).apply { setBackgroundColor(border) }, LinearLayout.LayoutParams(-1, dp(1)))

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
            setTextColor(this@MainActivity.text)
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
        controls.addView(smallControl("＋") {
            Toast.makeText(this, "File attachments are not available yet.", Toast.LENGTH_SHORT).show()
        })
        controls.addView(smallControl("⚙") { showSettingsInfo() })
        controls.addView(smallControl("🎙") { toggleVoiceInput() })
        controls.addView(smallControl(if (speakReplies) "🔊" else "🔈") { toggleSpokenReplies(it) })
        controls.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        controls.addView(label("Enter to send", 10f, muted, false).apply {
            setPadding(0, 0, dp(10), 0)
        })
        sendButton = label("↑", 20f, bg, true).apply {
            gravity = Gravity.CENTER
            background = rounded(accent, 16)
            setPadding(dp(15), dp(7), dp(15), dp(7))
            setOnClickListener { sendMessage() }
        }
        controls.addView(sendButton)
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
        intro.addView(label("◉", 34f, accent, true).apply {
            gravity = Gravity.CENTER
            background = rounded(panel2, 24)
            setPadding(dp(18), dp(10), dp(18), dp(10))
        })
        intro.addView(label("What can I help you build?", 25f, text, true).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(22), 0, dp(8))
        })
        intro.addView(label("Ask, create, debug, or explore an idea.", 13f, muted, false).apply {
            gravity = Gravity.CENTER
        })
        messages.addView(intro)
        val suggestions = listOf("Explain a complex topic", "Help me debug code", "Plan a new project", "Review my ideas")
        val grid = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        for (pair in suggestions.chunked(2)) {
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            pair.forEach { prompt ->
                val chip = label(prompt, 12f, text, false).apply {
                    background = rounded(panel, 14, border)
                    setPadding(dp(12), dp(14), dp(8), dp(14))
                    setOnClickListener {
                        composer.setText(prompt)
                        composer.setSelection(composer.text.length)
                    }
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
        if (value.isEmpty() || requestInProgress) return
        if (readApiKeys(selectedModel).isEmpty()) {
            Toast.makeText(this, "Add an API key in Settings first.", Toast.LENGTH_LONG).show()
            showSettingsInfo()
            return
        }
        if (messageCount == 0) messages.removeAllViews()
        messageCount++
        addBubble(value, true)
        conversation.add(JSONObject().put("role", "user").put("content", value))
        composer.setText("")
        val imm = getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(composer.windowToken, 0)
        requestInProgress = true
        sendButton.isEnabled = false
        statusLabel.text = "  $selectedModel · Thinking..."
        val historySnapshot = conversation.map { JSONObject(it.toString()) }
        executor.execute {
            try {
                val reply = requestProviderReply(selectedModel, historySnapshot)
                conversation.add(JSONObject().put("role", "assistant").put("content", reply))
                runOnUiThread {
                    addBubble(reply, false)
                    speakReply(reply)
                    statusLabel.text = "  $selectedModel · Connected"
                    requestInProgress = false
                    sendButton.isEnabled = true
                }
            } catch (error: Exception) {
                val detail = error.message ?: "Unknown provider error"
                val (friendlyMessage, status) = explainProviderError(selectedModel, detail)
                runOnUiThread {
                    addBubble(friendlyMessage + "\n\nProvider detail: " + detail, false)
                    statusLabel.text = "  $selectedModel · $status"
                    requestInProgress = false
                    sendButton.isEnabled = true
                }
            }
        }
    }

    private fun explainProviderError(provider: String, detail: String): Pair<String, String> {
        val message = detail.lowercase()
        return when {
            message.contains("insufficient balance") ||
                message.contains("balance is insufficient") ||
                message.contains("quota exceeded") ||
                message.contains("billing") -> Pair(
                    "$provider account has insufficient balance or available API credits. Add credits or check billing in your provider dashboard, then try again.",
                    "Billing/credits required"
                )
            message.contains("invalid api key") ||
                message.contains("incorrect api key") ||
                message.contains("authentication") ||
                message.contains("unauthorized") ||
                message.contains("http 401") -> Pair(
                    "$provider rejected the API key. Check the key in Settings and save a valid key.",
                    "API key needs attention"
                )
            message.contains("rate limit") ||
                message.contains("too many requests") ||
                message.contains("http 429") -> Pair(
                    "$provider rate limit reached. Wait briefly and try again, or check your provider limits.",
                    "Rate limited · Retry later"
                )
            message.contains("does not exist") ||
                message.contains("model_not_found") ||
                message.contains("model not found") -> Pair(
                    "$provider model ID is invalid or unavailable. Open Settings and use a valid model ID; the provider name is not a model ID.",
                    "Invalid model ID"
                )
            message.contains("http 403") ||
                message.contains("permission") ||
                message.contains("access denied") -> Pair(
                    "$provider denied this request. Check your account access, model permissions, and API project settings.",
                    "Provider access denied"
                )
            message.contains("unable to resolve host") ||
                message.contains("timeout") ||
                message.contains("connection") ||
                message.contains("network") -> Pair(
                    "Could not reach $provider. Check your internet connection and try again.",
                    "Network unavailable"
                )
            else -> Pair(
                "$provider could not complete the request. Check the provider details below; your message is still available in this chat.",
                "Request failed · See details"
            )
        }
    }

    private class ProviderHttpException(val statusCode: Int, detail: String) :
        IllegalStateException("$detail (HTTP $statusCode)")

    private fun requestProviderReply(provider: String, history: List<JSONObject>): String {
        val keys = readApiKeys(provider)
        if (keys.isEmpty()) throw IllegalStateException("No API keys are saved for $provider.")
        val start = prefs.getInt("key_cursor_$provider", 0).coerceIn(0, keys.lastIndex)
        var lastError: Exception? = null
        for (offset in keys.indices) {
            val index = (start + offset) % keys.size
            try {
                val answer = requestProviderReplyWithKey(provider, keys[index], history)
                prefs.edit().putInt("key_cursor_$provider", index).apply()
                return answer
            } catch (error: ProviderHttpException) {
                lastError = error
                val detail = error.message.orEmpty().lowercase()
                val insufficientCredits = detail.contains("insufficient balance") ||
                    detail.contains("balance is insufficient") || detail.contains("insufficient_quota") ||
                    detail.contains("exceeded your current quota") || detail.contains("billing")
                val canFailOver = error.statusCode == 401 || error.statusCode == 402 || insufficientCredits
                if (!canFailOver || offset == keys.lastIndex) throw error
            }
        }
        throw lastError ?: IllegalStateException("No usable API key is configured for $provider.")
    }

    private fun requestProviderReplyWithKey(
        provider: String,
        apiKey: String,
        history: List<JSONObject>
    ): String {
        val configuredModel = prefs.getString("model_$provider", null)?.trim().orEmpty()
        val invalidModelLabels = setOf("openai", "chatgpt", "chatgpt / openai", "deepseek", "claude")
        val model = if (configuredModel.isBlank() || configuredModel.lowercase() in invalidModelLabels) {
            defaultModel(provider)
        } else {
            configuredModel
        }
        val endpoint = providerEndpoint(provider)
        if (endpoint.isBlank()) throw IllegalStateException("Configure a valid HTTPS endpoint for $provider.")

        val body = JSONObject().put("model", model)
        val payloadMessages = JSONArray()
        history.takeLast(20).forEach { item ->
            payloadMessages.put(JSONObject().put("role", item.getString("role")).put("content", item.getString("content")))
        }
        if (provider == "Claude") {
            body.put("max_tokens", 2048)
            body.put("system", "You are LOOP AI, a helpful and precise assistant. Be honest about actions and capabilities.")
            body.put("messages", payloadMessages)
        } else {
            val allMessages = JSONArray()
            allMessages.put(JSONObject().put("role", "system").put("content", "You are LOOP AI, a helpful and precise assistant. Be honest about actions and capabilities."))
            for (i in 0 until payloadMessages.length()) allMessages.put(payloadMessages.getJSONObject(i))
            body.put("messages", allMessages)
            body.put("temperature", 0.2)
        }
        val connection = (URL(endpoint).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 20_000
            readTimeout = 90_000
            doOutput = true
            setRequestProperty("Content-Type", "application/json")
            if (provider == "Claude") {
                setRequestProperty("x-api-key", apiKey)
                setRequestProperty("anthropic-version", "2023-06-01")
            } else {
                setRequestProperty("Authorization", "Bearer $apiKey")
            }
        }
        try {
            connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val responseText = stream.bufferedReader(Charsets.UTF_8).use { it.readText() }
            if (status !in 200..299) {
                val message = try {
                    JSONObject(responseText).optJSONObject("error")?.optString("message")
                } catch (_: Exception) {
                    null
                }
                throw ProviderHttpException(status, message ?: "HTTP $status from provider")
            }
            val json = JSONObject(responseText)
            val answer = if (provider == "Claude") {
                val blocks = json.optJSONArray("content") ?: JSONArray()
                (0 until blocks.length()).mapNotNull { index ->
                    blocks.optJSONObject(index)?.takeIf { it.optString("type") == "text" }?.optString("text")
                }.joinToString("\n")
            } else {
                json.getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content")
            }
            if (answer.isBlank()) throw IllegalStateException("Provider returned an empty response.")
            return answer
        } finally {
            connection.disconnect()
        }
    }

    private fun showModelPicker() {
        val models = arrayOf(
            "DeepSeek", "ChatGPT / OpenAI", "Claude", "Groq",
            "OpenRouter", "Together AI", "Mistral", "Fireworks AI", "xAI",
            "Custom (OpenAI-compatible)"
        )
        AlertDialog.Builder(this)
            .setTitle("Choose a provider")
            .setItems(models) { _, which ->
                selectedModel = when (which) {
                    1 -> "OpenAI"
                    2 -> "Claude"
                    3 -> "Groq"
                    4 -> "OpenRouter"
                    5 -> "Together AI"
                    6 -> "Mistral"
                    7 -> "Fireworks AI"
                    8 -> "xAI"
                    9 -> "Custom"
                    else -> "DeepSeek"
                }
                prefs.edit().putString("provider", selectedModel).apply()
                modelButton.text = "$selectedModel  ▾"
                statusLabel.text = if (readApiKeys(selectedModel).isEmpty()) {
                    "  Add your $selectedModel API key in Settings"
                } else {
                    "  $selectedModel · Ready"
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun showWorkspaceMenu() {
        val options = arrayOf("＋  New chat", "▣  Build project (ZIP)", "◷  Recent chats", "⚙  Settings", "ⓘ  About LOOP AI")
        AlertDialog.Builder(this)
            .setTitle("LOOP AI")
            .setItems(options) { _, which ->
                when (which) {
                    0 -> {
                        messages.removeAllViews()
                        conversation.clear()
                        messageCount = 0
                        showWelcome()
                    }
                    1 -> showProjectBuilderDialog()
                    2 -> Toast.makeText(this, "Conversation history is kept for this session only.", Toast.LENGTH_SHORT).show()
                    3 -> showSettingsInfo()
                    4 -> AlertDialog.Builder(this).setTitle("LOOP AI").setMessage(
                        "A provider-powered AI chat workspace. Browser and desktop task automation are being developed separately."
                    ).setPositiveButton("Close", null).show()
                }
            }
            .setNegativeButton("Close", null)
            .show()
    }

    private fun showProjectBuilderDialog() {
        val promptInput = EditText(this).apply {
            hint = "Describe the app, website, API or tool you want LOOP to create"
            setTextColor(this@MainActivity.text)
            setHintTextColor(muted)
            minLines = 4
            maxLines = 8
            gravity = Gravity.TOP
        }
        val wrapper = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(12), dp(20), 0)
            addView(promptInput, LinearLayout.LayoutParams(-1, -2))
            addView(label(
                "LOOP returns a ZIP project after checking file paths, size limits and JSON structure. Generated code is not executed and dependencies are not installed.",
                10f, muted, false
            ).apply { setPadding(0, dp(10), 0, 0) })
        }
        AlertDialog.Builder(this)
            .setTitle("Build a project with LOOP")
            .setView(wrapper)
            .setPositiveButton("Generate ZIP") { _, _ ->
                val prompt = promptInput.text.toString().trim()
                if (prompt.isBlank()) {
                    Toast.makeText(this, "Describe the project first.", Toast.LENGTH_SHORT).show()
                } else if (readApiKeys(selectedModel).isEmpty()) {
                    Toast.makeText(this, "Configure an API key first.", Toast.LENGTH_LONG).show()
                    showSettingsInfo()
                } else {
                    generateAndroidProject(prompt)
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun generateAndroidProject(prompt: String) {
        if (requestInProgress) return
        requestInProgress = true
        sendButton.isEnabled = false
        statusLabel.text = "  LOOP · Planning project..."
        val instruction = """Create a complete software project for this requirement:
$prompt

Return ONLY valid JSON, no Markdown fences, with this exact shape:
{"files":[{"path":"README.md","content":"..."}]}
Rules: provide 1 to 40 text files; each file at most 128000 UTF-8 bytes; total at most 1000000 bytes. Use relative POSIX paths only. Never include .env, credentials, tokens, private keys, .git, absolute paths or parent traversal. Include a useful README and relevant tests. Do not claim tests were run. Keep every file content as a JSON string."""
        executor.execute {
            try {
                val response = requestProviderReply(
                    selectedModel,
                    listOf(JSONObject().put("role", "user").put("content", instruction))
                )
                val start = response.indexOf('{')
                val end = response.lastIndexOf('}')
                if (start < 0 || end <= start) throw IllegalStateException("Model did not return a JSON project manifest.")
                val manifest = JSONObject(response.substring(start, end + 1))
                val files = manifest.optJSONArray("files")
                    ?: throw IllegalStateException("Project manifest is missing its files array.")
                if (files.length() !in 1..40) throw IllegalStateException("Project must contain between 1 and 40 files.")
                val entries = LinkedHashMap<String, String>()
                var totalBytes = 0
                for (index in 0 until files.length()) {
                    val item = files.getJSONObject(index)
                    val path = item.getString("path")
                    val parts = path.split('/')
                    val lower = path.lowercase()
                    if (path.isBlank() || path.length > 240 || path.startsWith('/') ||
                        path.contains('\\') || path.contains(':') ||
                        parts.any { it.isBlank() || it == "." || it == ".." } ||
                        lower == ".git" || lower.startsWith(".git/") ||
                        parts.any { it.equals(".env", true) || it.startsWith(".env.", true) } ||
                        listOf(".pem", ".key", ".p12", ".pfx").any { lower.endsWith(it) } ||
                        listOf("credential", "secret", "password", "token").any { parts.last().contains(it, true) }) {
                        throw IllegalStateException("Unsafe generated path rejected: $path")
                    }
                    val content = item.getString("content")
                    val size = content.toByteArray(Charsets.UTF_8).size
                    if (size > 128000) throw IllegalStateException("Generated file exceeds size limit: $path")
                    if (entries.containsKey(path)) throw IllegalStateException("Duplicate generated path: $path")
                    totalBytes += size
                    if (totalBytes > 1000000) throw IllegalStateException("Generated project exceeds 1 MB.")
                    entries[path] = content
                }
                val output = ByteArrayOutputStream()
                ZipOutputStream(output).use { zip ->
                    entries.forEach { (path, content) ->
                        zip.putNextEntry(ZipEntry(path))
                        zip.write(content.toByteArray(Charsets.UTF_8))
                        zip.closeEntry()
                    }
                }
                pendingProjectZip = output.toByteArray()
                runOnUiThread {
                    requestInProgress = false
                    sendButton.isEnabled = true
                    statusLabel.text = "  Project ready · ${entries.size} files"
                    Toast.makeText(this, "Project generated. Choose where to save the ZIP.", Toast.LENGTH_LONG).show()
                    val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE)
                        type = "application/zip"
                        putExtra(Intent.EXTRA_TITLE, "LOOP-AI-Project.zip")
                    }
                    startActivityForResult(intent, createProjectZipRequest)
                }
            } catch (error: Exception) {
                runOnUiThread {
                    requestInProgress = false
                    sendButton.isEnabled = true
                    statusLabel.text = "  Project build failed"
                    Toast.makeText(this, "Project generation stopped: ${error.message}", Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    @Deprecated("Use Activity Result APIs in a future UI refactor")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: android.content.Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != createProjectZipRequest) return
        if (resultCode != RESULT_OK || data?.data == null) {
            pendingProjectZip = null
            statusLabel.text = "  Project export cancelled"
            return
        }
        val bytes = pendingProjectZip ?: return
        try {
            contentResolver.openOutputStream(data.data!!)?.use { it.write(bytes) }
                ?: throw IllegalStateException("Could not open the selected destination.")
            pendingProjectZip = null
            statusLabel.text = "  Project ZIP saved"
            Toast.makeText(this, "LOOP project ZIP saved successfully.", Toast.LENGTH_LONG).show()
        } catch (error: Exception) {
            Toast.makeText(this, "Could not save ZIP: ${error.message}", Toast.LENGTH_LONG).show()
        }
    }

    private fun showSettingsInfo() {
        val form = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(12), dp(20), 0)
        }
        val providers = arrayOf(
            "DeepSeek", "OpenAI", "Claude", "Groq", "OpenRouter",
            "Together AI", "Mistral", "Fireworks AI", "xAI", "Custom"
        )
        val providerSpinner = Spinner(this)
        providerSpinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, providers)
        providerSpinner.setSelection(providers.indexOf(selectedModel).coerceAtLeast(0))
        form.addView(label("Provider", 12f, muted, true))
        form.addView(providerSpinner)
        val modelInput = EditText(this).apply {
            setText(prefs.getString("model_$selectedModel", defaultModel(selectedModel)))
            hint = "Model ID"
            setTextColor(this@MainActivity.text)
            setHintTextColor(muted)
            setSingleLine(true)
        }
        providerSpinner.onItemSelectedListener = object : android.widget.AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent: android.widget.AdapterView<*>?) = Unit
            override fun onItemSelected(
                parent: android.widget.AdapterView<*>?,
                view: View?,
                position: Int,
                id: Long
            ) {
                val provider = providers[position]
                modelInput.setText(prefs.getString("model_$provider", defaultModel(provider)))
            }
        }
        form.addView(label("Model ID", 12f, muted, true))
        form.addView(modelInput)
        val endpointInput = EditText(this).apply {
            setText(prefs.getString("endpoint_$selectedModel", ""))
            hint = "Custom HTTPS base URL (Custom provider only)"
            setTextColor(this@MainActivity.text)
            setHintTextColor(muted)
            setSingleLine(true)
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_URI
        }
        providerSpinner.onItemSelectedListener = object : android.widget.AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent: android.widget.AdapterView<*>?) = Unit
            override fun onItemSelected(
                parent: android.widget.AdapterView<*>?,
                view: View?,
                position: Int,
                id: Long
            ) {
                val provider = providers[position]
                modelInput.setText(prefs.getString("model_$provider", defaultModel(provider)))
                endpointInput.setText(prefs.getString("endpoint_$provider", ""))
            }
        }
        form.addView(label("Custom API base URL (optional)", 12f, muted, true))
        form.addView(endpointInput)
        val keyInput = EditText(this).apply {
            hint = "Paste API keys (one per line; replaces this provider's key pool)"
            setTextColor(this@MainActivity.text)
            setHintTextColor(muted)
            inputType = android.text.InputType.TYPE_CLASS_TEXT or
                android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD or
                android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE
            setSingleLine(false)
            minLines = 2
            maxLines = 5
        }
        form.addView(label("API key", 12f, muted, true))
        form.addView(keyInput)
        form.addView(label("API key is encrypted with Android Keystore and is not stored as plain text. Provider API usage may incur charges.", 10f, muted, false))
        AlertDialog.Builder(this)
            .setTitle("Connect an AI provider")
            .setView(form)
            .setPositiveButton("Save securely") { _, _ ->
                val provider = providerSpinner.selectedItem.toString()
                val model = modelInput.text.toString().trim().ifBlank { defaultModel(provider) }
                val customEndpoint = endpointInput.text.toString().trim()
                val pastedKeys = keyInput.text.toString()
                    .lineSequence()
                    .map { it.trim() }
                    .filter { it.isNotEmpty() }
                    .distinct()
                    .toList()
                try {
                    if (pastedKeys.isNotEmpty()) saveApiKeys(provider, pastedKeys)
                    val savedKeys = readApiKeys(provider)
                    if (savedKeys.isEmpty()) {
                        Toast.makeText(this, "At least one API key is required for $provider.", Toast.LENGTH_LONG).show()
                        return@setPositiveButton
                    }
                    selectedModel = provider
                    prefs.edit()
                        .putString("provider", provider)
                        .putString("model_$provider", model)
                        .putString("endpoint_$provider", customEndpoint)
                        .apply()
                    modelButton.text = "$selectedModel  ▾"
                    statusLabel.text = "  $selectedModel · API key stored securely"
                    Toast.makeText(
                        this,
                        "$provider configured with ${savedKeys.size} API key(s).",
                        Toast.LENGTH_SHORT
                    ).show()
                } catch (error: Exception) {
                    Toast.makeText(this, "Secure storage error: " + error.message, Toast.LENGTH_LONG).show()
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun defaultModel(provider: String): String = when (provider) {
        "OpenAI" -> "gpt-4.1-mini"
        "Claude" -> "claude-sonnet-4-5-20250929"
        "Groq" -> "llama-3.3-70b-versatile"
        "OpenRouter" -> "openai/gpt-4o-mini"
        "Together AI" -> "meta-llama/Llama-3.3-70B-Instruct-Turbo"
        "Mistral" -> "mistral-small-latest"
        "Fireworks AI" -> "accounts/fireworks/models/llama-v3p3-70b-instruct"
        "xAI" -> "grok-3-mini"
        else -> "deepseek-chat"
    }

    private fun providerEndpoint(provider: String): String {
        val builtIn = when (provider) {
            "Claude" -> "https://api.anthropic.com/v1/messages"
            "DeepSeek" -> "https://api.deepseek.com/v1/chat/completions"
            "OpenAI" -> "https://api.openai.com/v1/chat/completions"
            "Groq" -> "https://api.groq.com/openai/v1/chat/completions"
            "OpenRouter" -> "https://openrouter.ai/api/v1/chat/completions"
            "Together AI" -> "https://api.together.xyz/v1/chat/completions"
            "Mistral" -> "https://api.mistral.ai/v1/chat/completions"
            "Fireworks AI" -> "https://api.fireworks.ai/inference/v1/chat/completions"
            "xAI" -> "https://api.x.ai/v1/chat/completions"
            "Custom" -> prefs.getString("endpoint_Custom", "").orEmpty().trim()
            else -> ""
        }
        if (provider != "Custom") return builtIn
        if (!builtIn.startsWith("https://")) return ""
        return if (builtIn.endsWith("/chat/completions")) builtIn
            else builtIn.trimEnd('/') + "/chat/completions"
    }

    private fun getOrCreateEncryptionKey(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val alias = "loop_ai_api_key_aes"
        val existing = store.getKey(alias, null)
        if (existing is SecretKey) return existing
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(
            KeyGenParameterSpec.Builder(
                alias,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build()
        )
        return generator.generateKey()
    }

    private fun saveApiKeys(provider: String, apiKeys: List<String>) {
        val payload = JSONArray()
        apiKeys.forEach { payload.put(it) }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateEncryptionKey())
        val encrypted = cipher.doFinal(payload.toString().toByteArray(Charsets.UTF_8))
        prefs.edit()
            .putString("key_pool_iv_$provider", Base64.encodeToString(cipher.iv, Base64.NO_WRAP))
            .putString("key_pool_data_$provider", Base64.encodeToString(encrypted, Base64.NO_WRAP))
            .putInt("key_cursor_$provider", 0)
            .apply()
    }

    private fun readApiKeys(provider: String): List<String> {
        val ivValue = prefs.getString("key_pool_iv_$provider", null)
        val dataValue = prefs.getString("key_pool_data_$provider", null)
        if (ivValue != null && dataValue != null) {
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(
                Cipher.DECRYPT_MODE,
                getOrCreateEncryptionKey(),
                GCMParameterSpec(128, Base64.decode(ivValue, Base64.NO_WRAP))
            )
            val json = JSONArray(String(
                cipher.doFinal(Base64.decode(dataValue, Base64.NO_WRAP)),
                Charsets.UTF_8
            ))
            return (0 until json.length())
                .map { json.optString(it).trim() }
                .filter { it.isNotEmpty() }
                .distinct()
        }
        // Backward compatibility: migrate a previously saved single key on next settings save.
        return readApiKey(provider)?.let { listOf(it) } ?: emptyList()
    }

    private fun readApiKey(provider: String): String? {
        val ivValue = prefs.getString("key_iv_$provider", null) ?: return null
        val dataValue = prefs.getString("key_data_$provider", null) ?: return null
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        val iv = Base64.decode(ivValue, Base64.NO_WRAP)
        val data = Base64.decode(dataValue, Base64.NO_WRAP)
        cipher.init(Cipher.DECRYPT_MODE, getOrCreateEncryptionKey(), GCMParameterSpec(128, iv))
        return String(cipher.doFinal(data), Charsets.UTF_8)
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
        row.addView(
            bubble,
            LinearLayout.LayoutParams(
                if (isUser) (resources.displayMetrics.widthPixels * 0.78f).toInt()
                else (resources.displayMetrics.widthPixels * 0.88f).toInt(),
                -2
            )
        )
        messages.addView(row)
        scroll.post { scroll.fullScroll(View.FOCUS_DOWN) }
    }

    private fun smallControl(symbol: String, action: (TextView) -> Unit): TextView =
        label(symbol, 19f, muted, true).apply {
            gravity = Gravity.CENTER
            setPadding(dp(9), dp(5), dp(9), dp(5))
            setOnClickListener { action(this) }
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
