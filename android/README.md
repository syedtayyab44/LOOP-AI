# LOOP AI Android app

This is the initial installable Android companion shell. It confirms the app can be packaged and installed; it does not yet connect to or control the Python engine. Authenticated pairing, task controls, telemetry, and on-device execution remain future work.

Build with JDK 17 and Gradle 8.9:

```sh
gradle assembleDebug
```

The debug APK is written to `app/build/outputs/apk/debug/app-debug.apk`.
