//! Small, dependency-free language detection core for LOOP AI.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Language {
    pub name: &'static str,
    pub extensions: &'static [&'static str],
    pub manifests: &'static [&'static str],
}

pub const LANGUAGES: &[Language] = &[
    Language {
        name: "Rust",
        extensions: &["rs"],
        manifests: &["Cargo.toml"],
    },
    Language {
        name: "Python",
        extensions: &["py", "pyi"],
        manifests: &["pyproject.toml", "requirements.txt"],
    },
    Language {
        name: "JavaScript",
        extensions: &["js", "mjs", "cjs", "jsx"],
        manifests: &["package.json"],
    },
    Language {
        name: "TypeScript",
        extensions: &["ts", "tsx", "mts", "cts"],
        manifests: &["tsconfig.json"],
    },
    Language {
        name: "Go",
        extensions: &["go"],
        manifests: &["go.mod"],
    },
    Language {
        name: "Java",
        extensions: &["java"],
        manifests: &["pom.xml", "build.gradle"],
    },
    Language {
        name: "Kotlin",
        extensions: &["kt", "kts"],
        manifests: &["build.gradle.kts"],
    },
    Language {
        name: "C",
        extensions: &["c", "h"],
        manifests: &["CMakeLists.txt", "Makefile"],
    },
    Language {
        name: "C++",
        extensions: &["cc", "cpp", "cxx", "hpp"],
        manifests: &["CMakeLists.txt"],
    },
    Language {
        name: "C#",
        extensions: &["cs"],
        manifests: &[],
    },
    Language {
        name: "PHP",
        extensions: &["php"],
        manifests: &["composer.json"],
    },
    Language {
        name: "Ruby",
        extensions: &["rb"],
        manifests: &["Gemfile"],
    },
    Language {
        name: "Swift",
        extensions: &["swift"],
        manifests: &["Package.swift"],
    },
    Language {
        name: "Dart",
        extensions: &["dart"],
        manifests: &["pubspec.yaml"],
    },
    Language {
        name: "Shell",
        extensions: &["sh", "bash", "zsh"],
        manifests: &[],
    },
    Language {
        name: "PowerShell",
        extensions: &["ps1", "psm1", "psd1"],
        manifests: &[],
    },
    Language {
        name: "SQL",
        extensions: &["sql"],
        manifests: &[],
    },
    Language {
        name: "HTML",
        extensions: &["html", "htm"],
        manifests: &[],
    },
    Language {
        name: "CSS",
        extensions: &["css", "scss", "sass", "less"],
        manifests: &[],
    },
];

pub fn language_for_extension(extension: &str) -> Option<&'static Language> {
    let normalized = extension.trim_start_matches('.').to_ascii_lowercase();
    LANGUAGES
        .iter()
        .find(|language| language.extensions.contains(&normalized.as_str()))
}

pub fn language_for_filename(filename: &str) -> Option<&'static Language> {
    let extension = filename.rsplit_once('.')?.1;
    language_for_extension(extension)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_rust_and_typescript() {
        assert_eq!(language_for_filename("main.rs").unwrap().name, "Rust");
        assert_eq!(language_for_filename("view.TSX").unwrap().name, "TypeScript");
    }

    #[test]
    fn unknown_extensions_are_not_guessed() {
        assert!(language_for_filename("blob.unknown").is_none());
        assert!(language_for_filename("Makefile").is_none());
    }

    #[test]
    fn supports_native_and_scripting_languages() {
        for extension in [
            "c", "cpp", "go", "java", "kt", "php", "rb", "swift", "dart", "ps1", "sql",
        ] {
            assert!(
                language_for_extension(extension).is_some(),
                "{extension}"
            );
        }
    }
}
