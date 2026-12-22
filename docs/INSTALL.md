# Installing LOOP AI

## Windows

The Windows build is a portable command-line executable, not a graphical desktop installer.

1. Download `LOOP-AI.exe` from the Windows asset in the latest GitHub Release.
2. Save it in a folder such as `C:\\Tools\\LOOP-AI`.
3. Open PowerShell in that folder and run:

```powershell
.\\LOOP-AI.exe doctor
.\\LOOP-AI.exe hardware
```

For repository audits and AI-assisted improvement, install Python 3.11+, Git, and the development extras in the repository, then use the Python CLI as described in the README. The standalone executable currently focuses on packaged CLI diagnostics and hardware inspection.

## Android

1. Download `app-debug.apk` from the Android asset in the latest GitHub Release.
2. Open the APK on the Android device.
3. If Android asks, allow installation from the app used to open the file.
4. Install and launch **LOOP AI**.

The initial APK is a debug-signed diagnostics companion. It displays device information and an advisory resource profile. It does not yet pair with a Windows engine, run autonomous tasks, or host a local AI model. Debug APKs are for testing and are not Play Store releases.

## Release integrity

Only install assets attached to a GitHub Release for this repository. Do not install APKs or executables copied from unverified third-party sources.
