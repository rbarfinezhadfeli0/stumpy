#!/usr/bin/env python3
"""Finalize manifest with checksums and statistics."""

import os
import json
import hashlib
import datetime
from pathlib import Path

DOCS_DIR = Path("./docs")
REPO_ROOT = Path(".")
MANIFEST_FILE = DOCS_DIR / "manifest.json"

def compute_sha256(filepath):
    """Compute SHA256 hash of a file."""
    sha256 = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()
    except:
        return None

def count_words_in_file(filepath):
    """Estimate word count in a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            # Simple word count
            words = content.split()
            return len(words)
    except:
        return 0

def finalize():
    """Finalize manifest with checksums and statistics."""
    print("Finalizing manifest...")

    # Get all markdown files
    all_md_files = list(DOCS_DIR.glob('**/*.md'))

    print(f"Computing checksums for {len(all_md_files)} files...")

    file_checksums = {}
    total_bytes = 0
    total_words = 0

    for i, md_file in enumerate(all_md_files, 1):
        rel_path = os.path.relpath(md_file, DOCS_DIR)
        checksum = compute_sha256(md_file)
        size = md_file.stat().st_size
        words = count_words_in_file(md_file)

        file_checksums[rel_path] = {
            'sha256': checksum,
            'size': size,
            'words': words
        }

        total_bytes += size
        total_words += words

        if i % 50 == 0:
            print(f"  Processed {i}/{len(all_md_files)}...")

    # Count different file types
    docs_count = len(list(DOCS_DIR.glob('**/*_docs.md')))
    kw_count = len(list(DOCS_DIR.glob('**/*_kw.md')))
    index_count = len(list(DOCS_DIR.glob('**/index.md')))

    # Get repo files count
    repo_files = 0
    for root, dirs, files in os.walk(REPO_ROOT):
        if '.git' in root or 'docs' in root:
            continue
        repo_files += len(files)

    # Load existing manifest or create new
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            manifest = json.load(f)
    else:
        manifest = {}

    # Update manifest
    manifest.update({
        'repo_name': 'stumpy',
        'repo_source': 'local',
        'repo_fingerprint': '423c679fdfcdd547744d2b9a2aed7565124fd6e1',
        'generator_version': '1.0.0',
        'generation_complete_timestamp': datetime.datetime.utcnow().isoformat() + 'Z',
        'file_count': repo_files,
        'docs_count': len(all_md_files),
        'docs_types': {
            'file_docs': docs_count,
            'keyword_indices': kw_count,
            'folder_indices': index_count
        },
        'bytes_written': total_bytes,
        'words_estimated': total_words,
        'file_checksums': file_checksums,
        'status': 'complete'
    })

    # Write manifest
    with open(MANIFEST_FILE, 'w') as f:
        json.dump(manifest, f, indent=2)

    print(f"\nManifest updated: {MANIFEST_FILE}")

    return manifest

if __name__ == '__main__':
    print("=" * 80)
    print("Finalizing Manifest")
    print("=" * 80)

    manifest = finalize()

    print("\n" + "=" * 80)
    print("MANIFEST SUMMARY")
    print("=" * 80)
    print(f"Repository files: {manifest['file_count']}")
    print(f"Documentation files: {manifest['docs_count']}")
    print(f"Total bytes: {manifest['bytes_written']:,}")
    print(f"Estimated words: {manifest['words_estimated']:,}")
    print(f"Status: {manifest['status']}")

    # Output JSON summary
    summary = {
        'repo_source': manifest['repo_source'],
        'repo_fingerprint': manifest['repo_fingerprint'],
        'files_scanned': manifest['file_count'],
        'docs_created': manifest['docs_count'],
        'words_estimated': manifest['words_estimated'],
        'bytes_written': manifest['bytes_written'],
        'errors': []
    }

    print("\n" + "=" * 80)
    print("JSON SUMMARY")
    print("=" * 80)
    print(json.dumps(summary, indent=2))
