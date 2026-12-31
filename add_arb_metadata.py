#!/usr/bin/env python3
"""
ARB Metadata Generator
======================

Automatically adds empty metadata blocks to Flutter ARB localization files.

This tool solves the problem of Google ARB VS Code extension warnings about
missing metadata by adding empty metadata blocks to all keys that don't have them.

Author: Md. Jehadur Rahman Emran
License: MIT
Repository: https://github.com/JehadurRE/arb-metadata-tools
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple


def add_metadata_to_arb(file_path: str) -> int:
    """
    Add empty metadata blocks to ARB file for keys without metadata.
    
    Args:
        file_path: Path to the ARB file
        
    Returns:
        Number of metadata blocks added
        
    Raises:
        FileNotFoundError: If the ARB file doesn't exist
        json.JSONDecodeError: If the ARB file is not valid JSON
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"ARB file not found: {file_path}")
    
    # Read the file
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Create new ordered dict with metadata
    new_data: Dict[str, Any] = {}
    added_count = 0
    
    for key, value in data.items():
        # Add the key-value pair
        new_data[key] = value
        
        # If it's not a metadata key and doesn't have metadata, add empty metadata
        if not key.startswith('@') and not key.startswith('@@'):
            metadata_key = f'@{key}'
            if metadata_key not in data:
                # Add empty metadata block
                new_data[metadata_key] = {
                    "description": ""
                }
                added_count += 1
    
    # Write back to file with proper formatting
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(new_data, f, ensure_ascii=False, indent=2)
    
    return added_count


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


def main(argv=None) -> int:
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Add empty metadata blocks to ARB localization files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  arb-metadata                              # Process default files (lib/l10n/*.arb)
  arb-metadata file1.arb file2.arb          # Process specific files
  arb-metadata --check file1.arb            # CI dry run: report keys missing
                                            # metadata or a description, exit
                                            # non-zero if any, modify nothing

Default behavior:
  If no files are specified, processes:
    - lib/l10n/app_en.arb
    - lib/l10n/app_bn.arb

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
    
    print("ARB Metadata Generator")
    print("=" * 50)
    print()

    if args.check:
        # Dry run for CI: report every issue in every file, modify nothing,
        # and exit non-zero when anything is missing or unreadable.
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

    total_added = 0

    for arb_file in arb_files:
        try:
            print(f"Processing: {arb_file}")
            count = add_metadata_to_arb(arb_file)
            total_added += count
            print(f"✓ Added {count} metadata blocks")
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
    print(f"✓ Complete! Added {total_added} metadata blocks total")
    return 0


if __name__ == '__main__':
    sys.exit(main())
