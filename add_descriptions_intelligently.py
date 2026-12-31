#!/usr/bin/env python3
"""
Intelligent ARB Description Generator
======================================

Automatically generates contextual descriptions for Flutter ARB localization
file metadata based on key names and values.

This tool uses pattern recognition and natural language processing to generate
meaningful descriptions for ARB metadata, making your localization files more
maintainable and developer-friendly.

Author: Md. Jehadur Rahman Emran
License: MIT
Repository: https://github.com/JehadurRE/arb-metadata-tools
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, Any, Tuple, List


# Mapping of key patterns to description templates
DESCRIPTION_PATTERNS = {
    # Labels
    r'.*Label$': 'Label for {field} input field',
    r'.*Hint$': 'Placeholder or hint text for {field} field',
    r'.*Desc$': 'Description text for {field}',
    r'.*Bn$': 'Bengali translation for {field}',
    
    # Actions/Buttons
    r'^send.*': 'Button text to send {action}',
    r'^resend.*': 'Button text to resend {action}',
    r'^enter.*': 'Placeholder text to enter {field}',
    r'^please.*': 'Validation or instruction message',
    r'^confirm.*': 'Confirmation action or dialog',
    r'^create.*': 'Action to create {item}',
    r'^go.*': 'Navigation action',
    r'^continue.*': 'Button to continue to next step',
    
    # Status/Messages
    r'.*Successful$': 'Success message when {action} completes successfully',
    r'.*Failed$': 'Error message when {action} fails',
    r'.*Error$': 'Error message for {issue}',
    r'.*Warning$': 'Warning message about {issue}',
    r'.*Note$': 'Informational note about {topic}',
    r'.*Message$': 'Message displayed to user',
    
    # Validation
    r'^.*Must.*': 'Validation error message',
    r'^invalid.*': 'Validation error for invalid {field}',
    
    # Screens/Sections
    r'.*Dashboard$': 'Dashboard screen or section title',
    r'.*Screen$': 'Screen title or heading',
    r'.*Management$': 'Management section or feature title',
    r'.*History$': 'History or past records section',
    r'.*Details$': 'Detailed information section',
    r'.*Information$': 'Information display section',
}


def camel_case_to_words(text: str) -> str:
    """
    Convert camelCase or PascalCase to space-separated words.
    
    Args:
        text: The camelCase string
        
    Returns:
        Space-separated lowercase words
    """
    # Insert space before uppercase letters
    words = re.sub(r'([A-Z])', r' \1', text).strip().lower()
    return words


def generate_description(key: str, value: str) -> str:
    """
    Generate a contextual description based on key name and value.
    
    Args:
        key: The ARB key name
        value: The localized text value
        
    Returns:
        A contextual description for the metadata
    """
    # Check if it's already a good description based on value
    if value and len(value) > 10 and not value.startswith('{'):
        # Use the value itself as basis for description
        if '?' in value:
            return f"Question: {value[:50]}..."
        elif value.endswith('!'):
            return f"Exclamation or emphasis: {value[:50]}..."
        elif value.endswith(':'):
            return f"Label: {value[:50]}..."
    
    # Extract meaningful parts from key name
    words = camel_case_to_words(key)
    
    # Check patterns
    for pattern, template in DESCRIPTION_PATTERNS.items():
        if re.match(pattern, key, re.IGNORECASE):
            # Extract context from key name
            field = words.replace('label', '').replace('hint', '').replace('desc', '').strip()
            action = words.replace('send', '').replace('resend', '').strip()
            item = words.replace('create', '').strip()
            issue = words.replace('error', '').replace('warning', '').strip()
            topic = words.replace('note', '').strip()
            
            desc = template.format(
                field=field or 'input',
                action=action or 'action',
                item=item or 'item',
                issue=issue or 'issue',
                topic=topic or 'topic'
            )
            return desc
    
    # Default: use the value or key as description
    if value and len(value) < 100:
        return f"Text: '{value}'"
    else:
        return f"Localization key for {words}"


def find_metadata_issues(data: Dict[str, Any]) -> List[Tuple[str, str]]:
    """
    Find keys that are missing metadata or a description.

    Args:
        data: Parsed ARB file contents

    Returns:
        List of (key, problem) tuples, in file order. A key is reported
        when it has no ``@key`` metadata block, or when that block has no
        usable ``description`` (missing, empty, whitespace-only, or not a
        string). ``@@`` entries such as ``@@locale`` are not message keys
        and are ignored.
    """
    issues: List[Tuple[str, str]] = []

    for key in data:
        # '@key' metadata and '@@locale'-style entries are not message keys
        if key.startswith('@'):
            continue

        metadata_key = f'@{key}'
        if metadata_key not in data:
            issues.append((key, f'missing metadata block ({metadata_key})'))
            continue

        metadata = data[metadata_key]
        description = metadata.get('description') if isinstance(metadata, dict) else None
        if not isinstance(description, str) or not description.strip():
            issues.append((key, f'missing description in {metadata_key}'))

    return issues


def check_arb_file(file_path: str) -> List[Tuple[str, str]]:
    """
    Check an ARB file for keys missing metadata or a description.

    This is a dry run: the file is only read, never modified.

    Args:
        file_path: Path to the ARB file

    Returns:
        List of (key, problem) tuples; empty when the file is clean

    Raises:
        FileNotFoundError: If the ARB file doesn't exist
        json.JSONDecodeError: If the ARB file is not valid JSON
        ValueError: If the top-level JSON value is not an object
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"ARB file not found: {file_path}")

    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError("expected a JSON object at the top level")

    return find_metadata_issues(data)


def add_descriptions(file_path: str, verbose: bool = True,
                     fill_missing_descriptions: bool = False) -> int:
    """
    Add intelligent descriptions to ARB file metadata.

    By default only metadata blocks whose ``description`` is present but
    empty are filled, exactly as before. With
    ``fill_missing_descriptions=True``, blocks with no usable description
    at all are filled too -- for example placeholder-only blocks such as
    ``"@greeting": {"placeholders": {...}}``. Only the ``description``
    field is set; ``placeholders`` and every other existing metadata field
    are left untouched, and an existing non-empty description is never
    overwritten.

    Args:
        file_path: Path to the ARB file
        verbose: Whether to print progress for each key
        fill_missing_descriptions: Also fill blocks whose description is
            missing, whitespace-only, or not a string

    Returns:
        Number of descriptions added

    Raises:
        FileNotFoundError: If the ARB file doesn't exist
        json.JSONDecodeError: If the ARB file is not valid JSON
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"ARB file not found: {file_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    updated_count = 0
    
    # Process each key
    keys_to_process = [k for k in data.keys() 
                      if not k.startswith('@') and not k.startswith('@@')]
    
    for key in keys_to_process:
        metadata_key = f'@{key}'
        value = data[key]

        metadata = data.get(metadata_key)
        if not isinstance(metadata, dict):
            # No metadata block (run arb-metadata first), or a malformed
            # one we should not overwrite
            continue

        existing = metadata.get('description')
        # Default behaviour is unchanged: only an empty description is
        # filled. Opting in also fills a missing/unusable description,
        # e.g. inside a placeholder-only block.
        needs_description = existing == '' or (
            fill_missing_descriptions
            and not (isinstance(existing, str) and existing.strip())
        )
        if needs_description:
            # Generate and add description. Only this field is set, so
            # placeholders and other metadata fields stay exactly as-is.
            description = generate_description(
                key, value if isinstance(value, str) else '')
            metadata['description'] = description
            updated_count += 1

            if verbose:
                print(f"  {key}: {description[:60]}...")
    
    # Write back
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return updated_count


def main(argv=None) -> int:
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Generate intelligent descriptions for ARB localization file metadata',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  arb-descriptions                          # Process default files (lib/l10n/*.arb)
  arb-descriptions file1.arb file2.arb      # Process specific files
  arb-descriptions --verbose file.arb       # Show each description being added
  arb-descriptions --fill-missing-descriptions file.arb
                                            # Also fill placeholder-only @key
                                            # blocks that have no description
  arb-descriptions --check file.arb         # CI dry run: report keys missing
                                            # metadata or a description, exit
                                            # non-zero if any, modify nothing

Default behavior:
  If no files are specified, processes:
    - lib/l10n/app_en.arb
    - lib/l10n/app_bn.arb

Description Generation:
  The tool uses pattern recognition to generate contextual descriptions:
  - Labels: "Label for {field} input field"
  - Hints: "Placeholder or hint text for {field}"
  - Actions: "Button text to {action}"
  - Status: "Success/Error message when {action}"
  - And many more intelligent patterns...

Author: Md. Jehadur Rahman Emran
Repository: https://github.com/JehadurRE/arb-metadata-tools
        '''
    )
    
    parser.add_argument(
        'files',
        nargs='*',
        help='ARB files to process (default: lib/l10n/app_en.arb lib/l10n/app_bn.arb)'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show each description being added'
    )

    parser.add_argument(
        '--fill-missing-descriptions',
        action='store_true',
        help='Also add a description to existing @key blocks that have none '
             '(e.g. placeholder-only blocks), preserving placeholders and '
             'other metadata fields. Without this flag, only empty '
             'descriptions are filled'
    )

    parser.add_argument(
        '--check',
        action='store_true',
        help='Dry run for CI: report keys missing metadata or a description '
             'and exit non-zero if any are found, without modifying files'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='arb-metadata-tools 1.2.0'
    )

    args = parser.parse_args(argv)
    
    # Determine which files to process
    if args.files:
        arb_files = args.files
    else:
        # Default files
        arb_files = [
            'lib/l10n/app_en.arb',
            'lib/l10n/app_bn.arb'
        ]
    
    print("Intelligent ARB Description Generator")
    print("=" * 50)
    print()

    if args.check:
        # Dry run for CI: report every issue in every file, modify nothing,
        # and exit non-zero when anything is missing or unreadable.
        # --check takes precedence over --fill-missing-descriptions.
        total_issues = 0

        for arb_file in arb_files:
            try:
                print(f"Checking: {arb_file}")
                issues = check_arb_file(arb_file)
                for key, problem in issues:
                    print(f"✗ {arb_file}: {key}: {problem}")
                if not issues:
                    print(f"✓ {arb_file}: all keys have metadata and descriptions")
                total_issues += len(issues)
                print()
            except FileNotFoundError as e:
                print(f"✗ Error: {e}")
                total_issues += 1
            except json.JSONDecodeError as e:
                print(f"✗ Invalid JSON in {arb_file}: {e}")
                total_issues += 1
            except ValueError as e:
                print(f"✗ Invalid ARB in {arb_file}: {e}")
                total_issues += 1
            except Exception as e:
                print(f"✗ Unexpected error: {e}")
                total_issues += 1

        print("=" * 50)
        if total_issues:
            print(f"✗ Check failed: {total_issues} issue(s) found")
            return 1
        print("✓ Check passed: no missing metadata or descriptions")
        return 0

    total_updated = 0

    for arb_file in arb_files:
        try:
            print(f"Processing: {arb_file}")
            count = add_descriptions(
                arb_file,
                verbose=args.verbose,
                fill_missing_descriptions=args.fill_missing_descriptions,
            )
            total_updated += count
            print(f"✓ Updated {count} descriptions")
            print()
        except FileNotFoundError as e:
            print(f"✗ Error: {e}")
            return 1
        except json.JSONDecodeError as e:
            print(f"✗ Invalid JSON in {arb_file}: {e}")
            return 1
        except Exception as e:
            print(f"✗ Unexpected error: {e}")
            return 1

    print("=" * 50)
    print(f"✓ Complete! Updated {total_updated} descriptions total")
    return 0


if __name__ == '__main__':
    sys.exit(main())
