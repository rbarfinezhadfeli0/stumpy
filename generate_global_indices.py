#!/usr/bin/env python3
"""Generate global indices and comprehensive book."""

import os
import json
from pathlib import Path
from collections import defaultdict
import datetime

DOCS_DIR = Path("./docs")
REPO_ROOT = Path(".")

def collect_all_keywords():
    """Collect all keywords from all _kw.md files."""
    keywords = defaultdict(set)  # keyword -> set of files
    all_kw_files = list(DOCS_DIR.glob('**/*_kw.md'))

    print(f"Collecting keywords from {len(all_kw_files)} files...")

    for kw_file in all_kw_files:
        try:
            content = kw_file.read_text()
            rel_file = os.path.relpath(kw_file, DOCS_DIR)

            for line in content.split('\n'):
                if line.startswith('- ') and not line.startswith('- **'):
                    keyword = line[2:].strip()
                    if keyword:
                        keywords[keyword].add(rel_file)
        except Exception as e:
            print(f"  Warning: {kw_file} - {e}")

    return keywords

def generate_global_keywords():
    """Generate global keywords.md file."""
    print("\nGenerating global keywords.md...")

    keywords = collect_all_keywords()

    kw_doc = []
    kw_doc.append("# Global Keyword Index\n")
    kw_doc.append(f"**Repository:** stumpy  ")
    kw_doc.append(f"**Total Unique Keywords:** {len(keywords)}  ")
    kw_doc.append(f"**Generated:** {datetime.datetime.utcnow().isoformat()}Z\n")
    kw_doc.append("---\n")

    # Group alphabetically
    grouped = defaultdict(list)
    for kw in keywords.keys():
        first_letter = kw[0].upper() if kw and kw[0].isalpha() else 'Other'
        grouped[first_letter].append(kw)

    for letter in sorted(grouped.keys()):
        kw_doc.append(f"## {letter}\n")

        # Limit keywords per letter for readability
        for kw in sorted(grouped[letter])[:200]:
            files = keywords[kw]
            kw_doc.append(f"### {kw}\n")
            kw_doc.append(f"Found in {len(files)} file(s)")
            # List first few files
            for f in sorted(list(files))[:5]:
                kw_doc.append(f"- `{f}`")
            if len(files) > 5:
                kw_doc.append(f"- ... and {len(files) - 5} more")
            kw_doc.append("")

        if len(grouped[letter]) > 200:
            kw_doc.append(f"*... and {len(grouped[letter]) - 200} more keywords starting with {letter}*\n")

    content = '\n'.join(kw_doc)
    keywords_file = DOCS_DIR / "keywords.md"
    keywords_file.write_text(content)

    print(f"Created: {keywords_file}")
    return keywords_file, len(content)

def generate_root_index():
    """Generate root index.md linking to all folders."""
    print("\nGenerating root index.md...")

    # Find all folder index files
    folder_indices = []
    for index_file in DOCS_DIR.glob('**/index.md'):
        rel_path = os.path.relpath(index_file, DOCS_DIR)
        if rel_path != 'index.md':  # Skip root index itself
            folder_indices.append(rel_path)

    index_doc = []
    index_doc.append("# STUMPY Repository Documentation\n")
    index_doc.append(f"**Repository:** stumpy  ")
    index_doc.append(f"**Generated:** {datetime.datetime.utcnow().isoformat()}Z\n")
    index_doc.append("## Overview\n")
    index_doc.append("This documentation provides comprehensive coverage of the STUMPY repository, ")
    index_doc.append("including source code documentation, keyword indices, and a comprehensive book.\n")
    index_doc.append("## Quick Links\n")
    index_doc.append("- [Comprehensive Book](./comprehensive_book.md)")
    index_doc.append("- [Global Keywords Index](./keywords.md)")
    index_doc.append("- [Verification Report](./verification_report.md)")
    index_doc.append("- [Manifest](./manifest.json)\n")

    index_doc.append("## Folder Indices\n")

    # Group by top-level folder
    for folder_index in sorted(folder_indices):
        folder_name = Path(folder_index).parent
        index_doc.append(f"- [{folder_name}/](./{folder_index})")

    index_doc.append("")
    index_doc.append(f"\n**Total Folders:** {len(folder_indices)}")

    content = '\n'.join(index_doc)
    index_file = DOCS_DIR / "index.md"
    index_file.write_text(content)

    print(f"Created: {index_file}")
    return index_file, len(content)

def generate_comprehensive_book():
    """Generate comprehensive_book.md by stitching together folder docs."""
    print("\nGenerating comprehensive_book.md...")

    book = []
    book.append("# STUMPY: The Comprehensive Repository Book\n")
    book.append(f"**Generated:** {datetime.datetime.utcnow().isoformat()}Z\n")
    book.append("---\n")

    # Introduction from root doc.md
    root_doc = DOCS_DIR / 'root' / 'doc.md'
    if root_doc.exists():
        book.append("# Introduction\n")
        book.append(root_doc.read_text())
        book.append("\n---\n")

    # Root index
    root_index = DOCS_DIR / 'root' / 'index.md'
    if root_index.exists():
        book.append("# Repository Structure\n")
        book.append(root_index.read_text())
        book.append("\n---\n")

    # Chapters from each folder
    folders = ['stumpy', 'tests', 'notebooks', 'paper', 'root']

    for folder in folders:
        folder_doc = DOCS_DIR / folder / 'doc.md'
        if folder_doc.exists():
            book.append(f"\n# Chapter: {folder.upper()}\n")
            book.append(folder_doc.read_text())
            book.append("\n---\n")

        # Add folder index
        folder_index = DOCS_DIR / folder / 'index.md'
        if folder_index.exists():
            book.append(f"\n## {folder} - File Index\n")
            book.append(folder_index.read_text())
            book.append("\n---\n")

    # Appendix: Keywords
    book.append("\n# Appendix: Keywords\n")
    book.append("For a complete keyword index, see [keywords.md](./keywords.md)\n")

    content = '\n'.join(book)
    book_file = DOCS_DIR / "comprehensive_book.md"
    book_file.write_text(content)

    print(f"Created: {book_file}")
    print(f"Size: {len(content):,} bytes")

    return book_file, len(content)

def main():
    print("=" * 80)
    print("Generating Global Indices")
    print("=" * 80)

    stats = {'files': 0, 'bytes': 0}

    # Generate global keywords
    kw_file, kw_bytes = generate_global_keywords()
    stats['files'] += 1
    stats['bytes'] += kw_bytes

    # Generate root index
    idx_file, idx_bytes = generate_root_index()
    stats['files'] += 1
    stats['bytes'] += idx_bytes

    # Generate comprehensive book
    book_file, book_bytes = generate_comprehensive_book()
    stats['files'] += 1
    stats['bytes'] += book_bytes

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Files created: {stats['files']}")
    print(f"Total bytes: {stats['bytes']:,}")

    return stats

if __name__ == '__main__':
    main()
