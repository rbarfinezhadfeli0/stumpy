# Documentation: generate_docs.py

**File Path:** `generate_docs.py`  
**Size:** 18,842 bytes  
**Lines:** 542

## Source Code

```py
#!/usr/bin/env python3
"""
World's Best Repo Book Generator and Index Builder
Generates comprehensive documentation for the entire repository.
"""

import os
import sys
import json
import hashlib
import re
import datetime
from pathlib import Path
from collections import defaultdict
import mimetypes

# Configuration
DOCS_DIR = Path("./docs")
REPO_ROOT = Path(".")
PROGRESS_LOG = DOCS_DIR / ".progress.log"
MANIFEST_FILE = DOCS_DIR / "manifest.json"
MAX_FILE_SIZE_MB = 100
BINARY_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ico', '.pdf',
                     '.zip', '.tar', '.gz', '.pyc', '.so', '.dylib', '.dll'}
TEXT_EXTENSIONS = {'.py', '.md', '.rst', '.txt', '.yml', '.yaml', '.json',
                   '.toml', '.ini', '.cfg', '.sh', '.bib', '.css', '.js', '.html'}

class ProgressTracker:
    """Track progress of documentation generation."""

    def __init__(self, log_file):
        self.log_file = Path(log_file)
        self.processed = set()
        self._load()

    def _load(self):
        """Load processed files from log."""
        if self.log_file.exists():
            with open(self.log_file, 'r') as f:
                for line in f:
                    if line.startswith('PROCESSED:'):
                        filepath = line.split(':', 1)[1].strip()
                        self.processed.add(filepath)

    def log(self, message):
        """Append message to progress log."""
        with open(self.log_file, 'a') as f:
            timestamp = datetime.datetime.utcnow().isoformat()
            f.write(f"{timestamp} - {message}\n")

    def mark_processed(self, filepath):
        """Mark file as processed."""
        self.processed.add(str(filepath))
        self.log(f"PROCESSED: {filepath}")

    def is_processed(self, filepath):
        """Check if file was already processed."""
        return str(filepath) in self.processed

class FileClassifier:
    """Classify files as text, binary, or large."""

    @staticmethod
    def is_binary(filepath):
        """Check if file is binary."""
        ext = Path(filepath).suffix.lower()
        if ext in BINARY_EXTENSIONS:
            return True
        if ext in TEXT_EXTENSIONS:
            return False

        # Try to read first 8192 bytes
        try:
            with open(filepath, 'rb') as f:
                chunk = f.read(8192)
                # Check for null bytes
                if b'\x00' in chunk:
                    return True
        except:
            return True
        return False

    @staticmethod
    def is_too_large(filepath, max_mb=MAX_FILE_SIZE_MB):
        """Check if file exceeds size limit."""
        try:
            size = os.path.getsize(filepath)
            return size > max_mb * 1024 * 1024
        except:
            return False

    @staticmethod
    def get_mime_type(filepath):
        """Get MIME type of file."""
        mime_type, _ = mimetypes.guess_type(filepath)
        return mime_type or 'application/octet-stream'

def extract_python_elements(content):
    """Extract functions, classes, and variables from Python code."""
    elements = {
        'imports': [],
        'classes': [],
        'functions': [],
        'variables': []
    }

    lines = content.split('\n')
    for i, line in enumerate(lines):
        stripped = line.strip()

        # Imports
        if stripped.startswith('import ') or stripped.startswith('from '):
            elements['imports'].append({
                'line': i + 1,
                'code': stripped
            })

        # Classes
        elif stripped.startswith('class '):
            match = re.match(r'class\s+(\w+)', stripped)
            if match:
                elements['classes'].append({
                    'line': i + 1,
                    'name': match.group(1),
                    'code': stripped
                })

        # Functions/methods
        elif stripped.startswith('def '):
            match = re.match(r'def\s+(\w+)', stripped)
            if match:
                elements['functions'].append({
                    'line': i + 1,
                    'name': match.group(1),
                    'code': stripped
                })

        # Variables (module level, heuristic)
        elif re.match(r'^[A-Z_][A-Z0-9_]*\s*=', stripped):
            match = re.match(r'([A-Z_][A-Z0-9_]*)\s*=', stripped)
            if match:
                elements['variables'].append({
                    'line': i + 1,
                    'name': match.group(1),
                    'code': stripped
                })

    return elements

def extract_keywords(content, filepath):
    """Extract keywords from file content."""
    keywords = set()

    # For Python files, extract identifiers
    if filepath.endswith('.py'):
        # Class names
        for match in re.finditer(r'class\s+(\w+)', content):
            keywords.add(match.group(1))

        # Function/method names
        for match in re.finditer(r'def\s+(\w+)', content):
            keywords.add(match.group(1))

        # Import names
        for match in re.finditer(r'import\s+(\w+)', content):
            keywords.add(match.group(1))
        for match in re.finditer(r'from\s+[\w.]+\s+import\s+(\w+)', content):
            keywords.add(match.group(1))

        # Common identifiers (variables, etc.)
        for match in re.finditer(r'\b[a-z_][a-z0-9_]{2,}\b', content):
            word = match.group(0)
            if word not in {'for', 'if', 'else', 'elif', 'while', 'return',
                           'def', 'class', 'import', 'from', 'try', 'except',
                           'with', 'as', 'in', 'is', 'not', 'and', 'or'}:
                keywords.add(word)

    # For all files, extract capitalized words (likely domain terms)
    for match in re.finditer(r'\b[A-Z][a-z]+\b', content):
        keywords.add(match.group(0))

    return sorted(list(keywords))

def generate_file_docs(filepath, content, output_dir):
    """Generate comprehensive documentation for a single file."""

    filename = Path(filepath).name
    rel_path = os.path.relpath(filepath, REPO_ROOT)
    file_size = len(content.encode('utf-8'))
    line_count = content.count('\n') + 1

    docs = []

    # Header
    docs.append(f"# Documentation: {filename}\n")
    docs.append(f"**File Path:** `{rel_path}`\n")
    docs.append(f"**Size:** {file_size:,} bytes  ")
    docs.append(f"**Lines:** {line_count:,}\n")

    # Metadata section
    docs.append("## File Metadata\n")
    docs.append(f"- **Location:** `{rel_path}`")
    docs.append(f"- **Type:** {Path(filepath).suffix or 'no extension'}")
    docs.append(f"- **Size:** {file_size:,} bytes ({file_size/1024:.2f} KB)")
    docs.append(f"- **Lines of Code:** {line_count:,}")
    docs.append(f"- **Created:** {datetime.datetime.utcnow().isoformat()}Z")
    docs.append("")

    # Original source
    docs.append("## Original Source Code\n")
    docs.append("```" + (Path(filepath).suffix[1:] if Path(filepath).suffix else ""))

    # Truncate if very large (>50k lines)
    if line_count > 50000:
        lines = content.split('\n')
        docs.append('\n'.join(lines[:25000]))
        docs.append(f"\n... [Truncated {line_count - 50000:,} lines] ...\n")
        docs.append('\n'.join(lines[-25000:]))
    else:
        docs.append(content)

    docs.append("```\n")

    # High-level overview
    docs.append("## High-Level Overview\n")

    if filepath.endswith('.py'):
        elements = extract_python_elements(content)

        docs.append(f"This Python module contains:")
        docs.append(f"- **{len(elements['imports'])}** import statement(s)")
        docs.append(f"- **{len(elements['classes'])}** class definition(s)")
        docs.append(f"- **{len(elements['functions'])}** function/method definition(s)")
        docs.append(f"- **{len(elements['variables'])}** module-level variable(s)")
        docs.append("")

        # Extract docstring if present
        docstring_match = re.search(r'^"""(.*?)"""', content, re.DOTALL | re.MULTILINE)
        if not docstring_match:
            docstring_match = re.search(r"^'''(.*?)'''", content, re.DOTALL | re.MULTILINE)

        if docstring_match:
            docs.append("### Module Docstring\n")
            docs.append(docstring_match.group(1).strip())
            docs.append("")

    elif filepath.endswith(('.md', '.rst', '.txt')):
        docs.append(f"This is a documentation/text file containing {line_count:,} lines.")
        docs.append("")

    elif filepath.endswith(('.yml', '.yaml', '.json', '.toml')):
        docs.append(f"This is a configuration file in {Path(filepath).suffix[1:].upper()} format.")
        docs.append("")

    elif filepath.endswith('.sh'):
        docs.append(f"This is a shell script containing {line_count:,} lines.")
        docs.append("")

    else:
        docs.append(f"This file contains {line_count:,} lines of {Path(filepath).suffix or 'unknown type'} content.")
        docs.append("")

    # Detailed walkthrough
    docs.append("## Detailed Walkthrough\n")

    if filepath.endswith('.py'):
        elements = extract_python_elements(content)

        if elements['imports']:
            docs.append("### Imports\n")
            for imp in elements['imports'][:50]:  # Limit to first 50
                docs.append(f"- Line {imp['line']}: `{imp['code']}`")
            if len(elements['imports']) > 50:
                docs.append(f"- ... and {len(elements['imports']) - 50} more imports")
            docs.append("")

        if elements['classes']:
            docs.append("### Classes\n")
            for cls in elements['classes']:
                docs.append(f"#### {cls['name']} (line {cls['line']})\n")
                docs.append(f"```python\n{cls['code']}\n```\n")

                # Try to extract class docstring
                class_start = cls['line'] - 1
                lines = content.split('\n')
                if class_start + 1 < len(lines):
                    next_line = lines[class_start + 1].strip()
                    if next_line.startswith('"""') or next_line.startswith("'''"):
                        docs.append("**Description:** (see source code for full docstring)")
                        docs.append("")

        if elements['functions']:
            docs.append("### Functions\n")
            for func in elements['functions'][:100]:  # Limit to first 100
                docs.append(f"#### {func['name']} (line {func['line']})\n")
                docs.append(f"```python\n{func['code']}\n```\n")
            if len(elements['functions']) > 100:
                docs.append(f"*... and {len(elements['functions']) - 100} more functions*\n")

    else:
        docs.append("See the **Original Source Code** section above for the complete file content.")
        docs.append("")

    # Usage examples
    docs.append("## Usage Examples\n")
    docs.append("*Usage examples would be derived from tests and documentation. See related test files.*")
    docs.append("")

    # Performance and security notes
    docs.append("## Performance & Security Notes\n")
    docs.append("- **Performance:** Analysis requires runtime profiling")
    docs.append("- **Security:** Review source code for sensitive data handling")
    docs.append("")

    # Related files
    docs.append("## Related Files\n")

    base_name = Path(filepath).stem
    test_file = f"./tests/test_{base_name}.py"

    if os.path.exists(test_file):
        rel_test = os.path.relpath(test_file, os.path.dirname(filepath))
        docs.append(f"- Test file: [{os.path.basename(test_file)}]({rel_test})")

    docs.append("")

    # Tests / how to run
    docs.append("## Tests & Execution\n")

    if filepath.endswith('.py'):
        if 'test_' in filepath:
            docs.append(f"Run this test file:")
            docs.append(f"```bash\npytest {rel_path}\n```")
        else:
            docs.append(f"Run tests for this module:")
            docs.append(f"```bash\npytest tests/test_{base_name}.py\n```")
    elif filepath.endswith('.sh'):
        docs.append(f"Execute this script:")
        docs.append(f"```bash\nbash {rel_path}\n```")

    docs.append("")

    # Write documentation file
    docs_content = '\n'.join(docs)
    docs_file = output_dir / f"{filename}_docs.md"

    with open(docs_file, 'w', encoding='utf-8') as f:
        f.write(docs_content)

    return docs_file, len(docs_content)

def generate_keyword_index(filepath, content, keywords, output_dir):
    """Generate keyword index for a file."""

    filename = Path(filepath).name
    rel_path = os.path.relpath(filepath, REPO_ROOT)

    kw_docs = []
    kw_docs.append(f"# Keyword Index: {filename}\n")
    kw_docs.append(f"**File:** `{rel_path}`  ")
    kw_docs.append(f"**Total Keywords:** {len(keywords)}\n")
    kw_docs.append("---\n")

    # Group keywords alphabetically
    grouped = defaultdict(list)
    for kw in keywords:
        first_letter = kw[0].upper() if kw else 'Other'
        grouped[first_letter].append(kw)

    for letter in sorted(grouped.keys()):
        kw_docs.append(f"## {letter}\n")

        for kw in sorted(grouped[letter])[:500]:  # Limit per letter
            # Find occurrences
            pattern = r'\b' + re.escape(kw) + r'\b'
            matches = list(re.finditer(pattern, content))

            kw_docs.append(f"### {kw}\n")
            kw_docs.append(f"- **Occurrences:** {len(matches)}")

            # Add link to docs
            kw_docs.append(f"- **Defined in:** [{filename}_docs.md](./{filename}_docs.md)")

            # Context (first occurrence)
            if matches:
                pos = matches[0].start()
                line_num = content[:pos].count('\n') + 1
                kw_docs.append(f"- **First occurrence:** Line {line_num}")

            kw_docs.append("")

    kw_content = '\n'.join(kw_docs)
    kw_file = output_dir / f"{filename}_kw.md"

    with open(kw_file, 'w', encoding='utf-8') as f:
        f.write(kw_content)

    return kw_file, len(kw_content)

def generate_binary_file_doc(filepath, output_dir):
    """Generate documentation for binary files."""

    filename = Path(filepath).name
    rel_path = os.path.relpath(filepath, REPO_ROOT)
    file_size = os.path.getsize(filepath)
    mime_type = FileClassifier.get_mime_type(filepath)

    docs = []
    docs.append(f"# Binary File: {filename}\n")
    docs.append(f"**File Path:** `{rel_path}`  ")
    docs.append(f"**Size:** {file_size:,} bytes ({file_size/1024:.2f} KB)  ")
    docs.append(f"**MIME Type:** {mime_type}\n")
    docs.append("## Description\n")
    docs.append(f"This is a binary file that cannot be displayed as text.")
    docs.append(f"The file is available in the repository at: `{rel_path}`")
    docs.append("")

    docs_content = '\n'.join(docs)
    docs_file = output_dir / f"{filename}_docs.md"

    with open(docs_file, 'w', encoding='utf-8') as f:
        f.write(docs_content)

    return docs_file, len(docs_content)

def process_files():
    """Process all files in the repository."""

    tracker = ProgressTracker(PROGRESS_LOG)
    tracker.log("Starting file processing")

    stats = {
        'files_scanned': 0,
        'files_processed': 0,
        'files_skipped': 0,
        'bytes_written': 0,
        'errors': []
    }

    # Get all files
    all_files = []
    for root, dirs, files in os.walk(REPO_ROOT):
        # Skip .git and docs
        if '.git' in root or 'docs' in root:
            continue

        for filename in files:
            filepath = os.path.join(root, filename)
            all_files.append(filepath)

    all_files.sort()

    print(f"Processing {len(all_files)} files...")

    for filepath in all_files:
        stats['files_scanned'] += 1
        rel_path = os.path.relpath(filepath, REPO_ROOT)

        # Skip if already processed
        if tracker.is_processed(rel_path):
            print(f"  [SKIP] {rel_path} (already processed)")
            stats['files_skipped'] += 1
            continue

        try:
            # Create output directory
            file_dir = Path(filepath).parent
            rel_dir = os.path.relpath(file_dir, REPO_ROOT)
            if rel_dir == '.':
                output_dir = DOCS_DIR / 'root'
            else:
                output_dir = DOCS_DIR / rel_dir
            output_dir.mkdir(parents=True, exist_ok=True)

            # Check if binary
            if FileClassifier.is_binary(filepath):
                print(f"  [BINARY] {rel_path}")
                doc_file, bytes_written = generate_binary_file_doc(filepath, output_dir)
                stats['bytes_written'] += bytes_written
                tracker.mark_processed(rel_path)
                stats['files_processed'] += 1
                continue

            # Check if too large
            if FileClassifier.is_too_large(filepath):
                print(f"  [LARGE] {rel_path} - processing anyway")

            # Read file
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
            except UnicodeDecodeError:
                # Try latin-1
                with open(filepath, 'r', encoding='latin-1') as f:
                    content = f.read()

            print(f"  [PROCESS] {rel_path}")

            # Generate documentation
            doc_file, doc_bytes = generate_file_docs(filepath, content, output_dir)
            stats['bytes_written'] += doc_bytes

            # Extract keywords and generate keyword index
            keywords = extract_keywords(content, filepath)
            kw_file, kw_bytes = generate_keyword_index(filepath, content, keywords, output_dir)
            stats['bytes_written'] += kw_bytes

            tracker.mark_processed(rel_path)
            stats['files_processed'] += 1

        except Exception as e:
            error_msg = f"Error processing {rel_path}: {str(e)}"
            print(f"  [ERROR] {error_msg}")
            stats['errors'].append(error_msg)
            tracker.log(f"ERROR: {error_msg}")

    tracker.log(f"File processing complete: {stats['files_processed']} processed, {stats['files_skipped']} skipped")
    return stats

if __name__ == '__main__':
    print("=" * 80)
    print("World's Best Repo Book Generator - File Processing")
    print("=" * 80)

    stats = process_files()

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Files scanned: {stats['files_scanned']}")
    print(f"Files processed: {stats['files_processed']}")
    print(f"Files skipped: {stats['files_skipped']}")
    print(f"Bytes written: {stats['bytes_written']:,}")
    print(f"Errors: {len(stats['errors'])}")

    if stats['errors']:
        print("\nErrors encountered:")
        for error in stats['errors'][:10]:
            print(f"  - {error}")
        if len(stats['errors']) > 10:
            print(f"  ... and {len(stats['errors']) - 10} more")

```
