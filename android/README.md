# LOOP AI Android app

The Android app provides a native dark chat workspace with direct API access to OpenAI, DeepSeek, and Claude.

## Setup

1. Install the debug APK.
2. Open Settings from the menu or tap the gear near the message box.
3. Select OpenAI, DeepSeek, or Claude.
4. Confirm the model ID and paste the matching API key.
5. Save. The API key is encrypted with an AES-GCM key held by Android Keystore; it is not stored as plaintext in app preferences.
6. Select the provider in the top model picker and start chatting.

Default model IDs are gpt-4.1-mini, deepseek-chat, and claude-sonnet-4-5-20250929. Model IDs can be edited in Settings. API calls go directly from the device to the selected provider over HTTPS. Provider usage may incur charges.

Conversation history is held in memory for the current app session only. The Android app does not yet pair with the Windows engine, run browser tasks, control the Windows desktop, or execute background jobs.

## Build

Use JDK 17 and Gradle 8.9:

\`\`\`sh
gradle assembleDebug
\`\`\`

The debug APK is written to app/build/outputs/apk/debug/app-debug.apk. Debug APKs are for testing and are not Play Store release-signed.
