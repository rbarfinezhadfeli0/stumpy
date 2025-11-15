# Documentation: process_remaining_files.py

**File Path:** `process_remaining_files.py`  
**Size:** 6,807 bytes  
**Lines:** 199

## Source Code

```py
#!/usr/bin/env python3
"""Process remaining repository files - optimized version."""

import os
import sys
import json
import re
from pathlib import Path
from collections import defaultdict

# Configuration
DOCS_DIR = Path("./docs")
REPO_ROOT = Path(".")
PROGRESS_LOG = DOCS_DIR / ".progress.log"
SKIP_LARGE_FILES_MB = 50  # Skip files larger than 50MB for now

def is_symlink(filepath):
    """Check if file is a symlink."""
    return os.path.islink(filepath)

def get_processed_files():
    """Get list of already processed files."""
    processed = set()
    if PROGRESS_LOG.exists():
        with open(PROGRESS_LOG, 'r') as f:
            for line in f:
                if line.startswith('PROCESSED:'):
                    filepath = line.split(':', 1)[1].strip()
                    processed.add(filepath)
    return processed

def log_progress(message):
    """Log progress message."""
    import datetime
    with open(PROGRESS_LOG, 'a') as f:
        timestamp = datetime.datetime.utcnow().isoformat()
        f.write(f"{timestamp} - {message}\n")
    print(message)

def is_binary(filepath):
    """Quick binary check."""
    ext = Path(filepath).suffix.lower()
    binary_exts = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ico', '.pdf', '.zip', '.tar', '.gz', '.pyc'}
    if ext in binary_exts:
        return True
    try:
        with open(filepath, 'rb') as f:
            chunk = f.read(8192)
            if b'\x00' in chunk:
                return True
    except:
        return True
    return False

def extract_keywords_simple(content, filepath):
    """Simple keyword extraction."""
    keywords = set()
    if filepath.endswith('.py'):
        for match in re.finditer(r'\bclass\s+(\w+)', content):
            keywords.add(match.group(1))
        for match in re.finditer(r'\bdef\s+(\w+)', content):
            keywords.add(match.group(1))
    return sorted(list(keywords))[:200]  # Limit to 200 keywords

def generate_simple_docs(filepath, content, output_dir):
    """Generate simplified documentation."""
    filename = Path(filepath).name
    rel_path = os.path.relpath(filepath, REPO_ROOT)
    file_size = len(content.encode('utf-8'))
    line_count = content.count('\n') + 1

    docs = [
        f"# Documentation: {filename}\n",
        f"**File Path:** `{rel_path}`  ",
        f"**Size:** {file_size:,} bytes  ",
        f"**Lines:** {line_count:,}\n",
        "## Source Code\n",
        "```" + (Path(filepath).suffix[1:] if Path(filepath).suffix else ""),
        content,
        "```\n"
    ]

    docs_content = '\n'.join(docs)
    docs_file = output_dir / f"{filename}_docs.md"
    with open(docs_file, 'w', encoding='utf-8') as f:
        f.write(docs_content)
    return docs_file, len(docs_content)

def generate_simple_keywords(filepath, keywords, output_dir):
    """Generate simplified keyword index."""
    filename = Path(filepath).name
    kw_docs = [
        f"# Keywords: {filename}\n",
        f"**Total:** {len(keywords)}\n"
    ]
    for kw in keywords:
        kw_docs.append(f"- {kw}")
    kw_docs.append("")

    kw_content = '\n'.join(kw_docs)
    kw_file = output_dir / f"{filename}_kw.md"
    with open(kw_file, 'w', encoding='utf-8') as f:
        f.write(kw_content)
    return kw_file, len(kw_content)

def process_remaining():
    """Process files that haven't been processed yet."""
    processed = get_processed_files()
    stats = {'processed': 0, 'skipped': 0, 'errors': 0, 'bytes': 0}

    # Get all files
    all_files = []
    for root, dirs, files in os.walk(REPO_ROOT):
        if '.git' in root or root.startswith('./docs'):
            continue
        for filename in files:
            filepath = os.path.join(root, filename)
            all_files.append(filepath)

    all_files.sort()
    remaining = [f for f in all_files if os.path.relpath(f, REPO_ROOT) not in processed]

    print(f"Total files: {len(all_files)}")
    print(f"Already processed: {len(processed)}")
    print(f"Remaining: {len(remaining)}")

    for i, filepath in enumerate(remaining, 1):
        rel_path = os.path.relpath(filepath, REPO_ROOT)

        # Skip symlinks
        if is_symlink(filepath):
            print(f"[{i}/{len(remaining)}] SKIP (symlink): {rel_path}")
            log_progress(f"SKIPPED (symlink): {rel_path}")
            stats['skipped'] += 1
            continue

        # Skip very large files
        try:
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            if size_mb > SKIP_LARGE_FILES_MB:
                print(f"[{i}/{len(remaining)}] SKIP (large {size_mb:.1f}MB): {rel_path}")
                log_progress(f"SKIPPED (large): {rel_path}")
                stats['skipped'] += 1
                continue
        except:
            pass

        try:
            # Create output directory
            file_dir = Path(filepath).parent
            rel_dir = os.path.relpath(file_dir, REPO_ROOT)
            output_dir = DOCS_DIR / ('root' if rel_dir == '.' else rel_dir)
            output_dir.mkdir(parents=True, exist_ok=True)

            # Handle binary files
            if is_binary(filepath):
                print(f"[{i}/{len(remaining)}] BINARY: {rel_path}")
                # Create simple binary file marker
                marker = output_dir / f"{Path(filepath).name}_docs.md"
                marker.write_text(f"# Binary File: {Path(filepath).name}\n\n**Path:** `{rel_path}`\n")
                log_progress(f"PROCESSED (binary): {rel_path}")
                stats['processed'] += 1
                continue

            # Read and process text file
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
            except:
                with open(filepath, 'r', encoding='latin-1') as f:
                    content = f.read()

            print(f"[{i}/{len(remaining)}] PROCESS: {rel_path}")

            # Generate docs
            doc_file, doc_bytes = generate_simple_docs(filepath, content, output_dir)
            keywords = extract_keywords_simple(content, filepath)
            kw_file, kw_bytes = generate_simple_keywords(filepath, keywords, output_dir)

            stats['bytes'] += doc_bytes + kw_bytes
            stats['processed'] += 1
            log_progress(f"PROCESSED: {rel_path}")

        except Exception as e:
            print(f"[{i}/{len(remaining)}] ERROR: {rel_path} - {e}")
            log_progress(f"ERROR: {rel_path} - {e}")
            stats['errors'] += 1

    return stats

if __name__ == '__main__':
    print("Processing remaining files...")
    stats = process_remaining()
    print("\n=== SUMMARY ===")
    print(f"Processed: {stats['processed']}")
    print(f"Skipped: {stats['skipped']}")
    print(f"Errors: {stats['errors']}")
    print(f"Bytes written: {stats['bytes']:,}")

```
