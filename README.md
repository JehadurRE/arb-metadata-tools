# ARB Metadata Tools

<div align="center">

![PyPI version](https://img.shields.io/pypi/v/arb-metadata-tools.svg)
![PyPI downloads](https://img.shields.io/pypi/dm/arb-metadata-tools.svg)
![Python versions](https://img.shields.io/pypi/pyversions/arb-metadata-tools.svg)
![GitHub stars](https://img.shields.io/github/stars/JehadurRE/arb-metadata-tools?style=social)
![License](https://img.shields.io/github/license/JehadurRE/arb-metadata-tools)

</div>

A collection of Python scripts to automatically manage metadata in ARB (Application Resource Bundle) localization files.

**Works with:** Flutter, Angular, Chrome Extensions, and any application using ARB format for internationalization (i18n/l10n).

## Problem

When using ARB files for localization, the Google ARB VS Code extension shows warnings for keys without metadata. Manually adding metadata to hundreds of keys is tedious and time-consuming.

**This affects developers using:**
- Flutter apps
- Angular applications  
- Chrome extensions
- Any project using ARB format for i18n/l10n

## Solution

These tools automatically add and manage metadata for your ARB files:

1. **`arb-metadata`** (`add_arb_metadata.py`) - Adds empty metadata blocks to all keys
2. **`arb-descriptions`** (`add_descriptions_intelligently.py`) - Fills in the descriptions of those blocks, using the key names and values

> **Run them in this order.** `arb-descriptions` only fills in metadata blocks that already exist, so on a file with no `@key` entries it updates nothing. Run `arb-metadata` first, then `arb-descriptions`.

## Features

- ✅ Automatically adds metadata to all ARB keys
- ✅ Intelligently generates contextual descriptions
- ✅ Preserves existing metadata with placeholders
- ✅ Supports multiple ARB files
- ✅ Pattern-based description generation
- ✅ Handles bilingual keys (e.g., `*Bn` for Bengali)

## Installation

### Option 1: Install from PyPI (Recommended)

```bash
pip install arb-metadata-tools
```

### Option 2: Install from Source

```bash
# Clone the repository
git clone https://github.com/JehadurRE/arb-metadata-tools.git
cd arb-metadata-tools

# Install in development mode
pip install -e .

# Or install directly
pip install .
```

**Requirements:** Python 3.6+ (no external dependencies)

## Usage

After installation, you can use the command-line tools:

### Step 1: Add Metadata Blocks

```bash
# Process default files (lib/l10n/app_en.arb, lib/l10n/app_bn.arb)
arb-metadata

# Process specific files
arb-metadata path/to/file1.arb path/to/file2.arb

# Show help
arb-metadata --help

# Show version
arb-metadata --version
```

This adds empty metadata blocks to all keys without metadata.

### Step 2: Generate Descriptions (run after step 1)

```bash
# Process default files
arb-descriptions

# Process specific files
arb-descriptions path/to/file1.arb path/to/file2.arb

# Show each description being added (verbose mode)
arb-descriptions --verbose path/to/file.arb

# Show help
arb-descriptions --help

# Show version
arb-descriptions --version
```

This generates contextual descriptions based on:
- Key naming patterns (Label, Hint, Desc, etc.)
- Action verbs (send, create, confirm, etc.)
- Content analysis (questions, exclamations, labels)
- Context clues (Dashboard, Management, History, etc.)

## Examples

### Before
```json
{
  "loginButton": "Login",
  "emailLabel": "Email"
}
```

### After `arb-metadata app_en.arb`
```json
{
  "loginButton": "Login",
  "@loginButton": {
    "description": ""
  },
  "emailLabel": "Email",
  "@emailLabel": {
    "description": ""
  }
}
```

### After `arb-descriptions app_en.arb`
```json
{
  "loginButton": "Login",
  "@loginButton": {
    "description": "Text: 'Login'"
  },
  "emailLabel": "Email",
  "@emailLabel": {
    "description": "Label for email input field"
  }
}
```

The descriptions are drafts generated from patterns, so review them and edit where needed.

## Configuration

### For Command-Line Usage

The tools look for ARB files in the standard Flutter location: `lib/l10n/`

### For Custom Paths

Pass the file paths on the command line:

```bash
arb-metadata path/to/app_en.arb path/to/app_fr.arb
arb-descriptions path/to/app_en.arb path/to/app_fr.arb
```

If you run the scripts directly from a clone instead of installing, you can edit the default `arb_files` list in the scripts.

## Pattern Recognition

The intelligent description generator recognizes:

- **Labels**: `*Label` → "Label for {field} input field"
- **Hints**: `*Hint` → "Placeholder or hint text for {field}"
- **Actions**: `send*`, `create*`, `confirm*` → Action descriptions
- **Validation**: `please*`, `*Must*` → Validation messages
- **Status**: `*Successful`, `*Failed` → Status messages
- **Screens**: `*Dashboard`, `*Management` → Screen titles

## Requirements

- Python 3.6+
- No external dependencies

## 📋 Changelog

See [CHANGELOG.md](CHANGELOG.md) for a complete list of changes and release notes for each version.

**Latest Release (v1.1.0):**
- Added proper `--help` and `--version` command-line arguments
- Enhanced CLI with `argparse` for better user experience
- Added `--verbose` flag for detailed output
- Improved error messages and documentation

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - see LICENSE file for details

## 👨‍💻 Author

<div align="center">

### **Md. Jehadur Rahman Emran**
*Software Engineer • Researcher • Full-Stack Developer*

[![GitHub](https://img.shields.io/badge/GitHub-JehadurRE-black?style=flat&logo=github)](https://github.com/JehadurRE)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-jehadurre-blue?style=flat&logo=linkedin)](https://www.linkedin.com/in/jehadurre)
[![Twitter](https://img.shields.io/badge/Twitter-JehadurRE-blue?style=flat&logo=twitter)](https://x.com/JehadurRE)
[![Portfolio](https://img.shields.io/badge/Portfolio-jehadurre.me-green?style=flat&logo=google-chrome)](https://jehadurre.me)
[![Email](https://img.shields.io/badge/Email-emran.jehadur@gmail.com-red?style=flat&logo=gmail)](mailto:emran.jehadur@gmail.com)

</div>

## Acknowledgments

Created to solve ARB metadata management for Flutter localization projects.

## Support

If you find this tool helpful, please ⭐ star the repository!

## Related

- [Flutter Internationalization](https://docs.flutter.dev/ui/internationalization)
- [ARB Format Specification](https://github.com/google/app-resource-bundle)
