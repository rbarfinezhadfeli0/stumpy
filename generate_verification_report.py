#!/usr/bin/env python3
"""Generate verification report."""

import os
import re
from pathlib import Path
import datetime

DOCS_DIR = Path("./docs")
REPO_ROOT = Path(".")

def find_markdown_files():
    """Find all markdown files in docs."""
    return list(DOCS_DIR.glob('**/*.md'))

def extract_links(content):
    """Extract markdown links from content."""
    # Match [text](link)
    pattern = r'\[([^\]]+)\]\(([^\)]+)\)'
    return re.findall(pattern, content)

def validate_link(link, file_path):
    """Validate if a link target exists."""
    # Skip absolute URLs
    if link.startswith('http://') or link.startswith('https://'):
        return True, "external"

    # Skip anchors
    if link.startswith('#'):
        return True, "anchor"

    # Resolve relative link
    file_dir = file_path.parent
    target = (file_dir / link).resolve()

    if target.exists():
        return True, "valid"
    else:
        return False, "broken"

def get_processed_and_skipped():
    """Parse progress log for processed and skipped files."""
    processed = []
    skipped = []
    errors = []

    progress_log = DOCS_DIR / ".progress.log"
    if progress_log.exists():
        for line in progress_log.read_text().split('\n'):
            if 'PROCESSED:' in line:
                filepath = line.split('PROCESSED:')[1].strip()
                processed.append(filepath)
            elif 'SKIPPED' in line:
                filepath = line.split('-')[-1].strip()
                skipped.append(filepath)
            elif 'ERROR:' in line:
                errors.append(line.strip())

    return processed, skipped, errors

def generate_report():
    """Generate comprehensive verification report."""
    print("Generating verification report...")

    report = []
    report.append("# Documentation Generation Verification Report\n")
    report.append(f"**Generated:** {datetime.datetime.utcnow().isoformat()}Z  ")
    report.append(f"**Repository:** stumpy\n")
    report.append("---\n")

    # File processing summary
    processed, skipped, errors = get_processed_and_skipped()

    report.append("## File Processing Summary\n")
    report.append(f"- **Files Processed:** {len(processed)}")
    report.append(f"- **Files Skipped:** {len(skipped)}")
    report.append(f"- **Errors:** {len(errors)}\n")

    # Skipped files
    if skipped:
        report.append("### Skipped Files\n")
        report.append("The following files were skipped during processing:\n")
        for skip in skipped[:50]:
            report.append(f"- `{skip}`")
        if len(skipped) > 50:
            report.append(f"- ... and {len(skipped) - 50} more\n")
        report.append("")

    # Errors
    if errors:
        report.append("### Errors Encountered\n")
        for error in errors:
            report.append(f"- {error}")
        report.append("")
    else:
        report.append("### Errors\n")
        report.append("No errors encountered during processing.\n")

    # Documentation statistics
    report.append("## Documentation Statistics\n")

    all_md_files = find_markdown_files()
    all_docs = list(DOCS_DIR.glob('**/*_docs.md'))
    all_kw = list(DOCS_DIR.glob('**/*_kw.md'))
    all_index = list(DOCS_DIR.glob('**/index.md'))
    all_doc = list(DOCS_DIR.glob('**/doc.md'))
    all_sub = list(DOCS_DIR.glob('**/sub.md'))

    report.append(f"- **Total Markdown Files:** {len(all_md_files)}")
    report.append(f"- **File Documentation Files (*_docs.md):** {len(all_docs)}")
    report.append(f"- **Keyword Index Files (*_kw.md):** {len(all_kw)}")
    report.append(f"- **Folder Index Files (index.md):** {len(all_index)}")
    report.append(f"- **Folder Documentation Files (doc.md):** {len(all_doc)}")
    report.append(f"- **Folder Keyword Files (sub.md):** {len(all_sub)}\n")

    # Calculate total size
    total_size = sum(f.stat().st_size for f in all_md_files)
    report.append(f"**Total Documentation Size:** {total_size:,} bytes ({total_size/(1024*1024):.2f} MB)\n")

    # Link validation
    report.append("## Link Validation\n")

    broken_links = []
    total_links = 0

    print("Validating links...")
    for md_file in all_md_files:
        try:
            content = md_file.read_text()
            links = extract_links(content)
            total_links += len(links)

            for text, link in links:
                is_valid, status = validate_link(link, md_file)
                if not is_valid:
                    rel_file = os.path.relpath(md_file, DOCS_DIR)
                    broken_links.append({
                        'file': rel_file,
                        'link': link,
                        'text': text
                    })
        except Exception as e:
            print(f"  Warning: {md_file} - {e}")

    report.append(f"- **Total Links Checked:** {total_links}")
    report.append(f"- **Broken Links Found:** {len(broken_links)}\n")

    if broken_links:
        report.append("### Broken Links\n")
        for item in broken_links[:50]:
            report.append(f"- **File:** `{item['file']}`")
            report.append(f"  - **Link:** `{item['link']}`")
            report.append(f"  - **Text:** {item['text']}")
            report.append("")
        if len(broken_links) > 50:
            report.append(f"*... and {len(broken_links) - 50} more broken links*\n")
    else:
        report.append("All internal links are valid!\n")

    # Binary files
    report.append("## Binary Files\n")

    binary_files = []
    for root, dirs, files in os.walk(REPO_ROOT):
        if '.git' in root or 'docs' in root:
            continue
        for file in files:
            filepath = os.path.join(root, file)
            ext = Path(filepath).suffix.lower()
            if ext in {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ico', '.pdf'}:
                binary_files.append(os.path.relpath(filepath, REPO_ROOT))

    report.append(f"**Total Binary Files:** {len(binary_files)}\n")

    if binary_files:
        report.append("Binary files documented:\n")
        for bf in sorted(binary_files):
            report.append(f"- `{bf}`")
        report.append("")

    # Verification checks
    report.append("## Verification Checks\n")

    checks = []

    # Check 1: manifest.json exists
    manifest_exists = (DOCS_DIR / "manifest.json").exists()
    checks.append(("manifest.json exists", manifest_exists))

    # Check 2: index.md exists
    index_exists = (DOCS_DIR / "index.md").exists()
    checks.append(("index.md exists", index_exists))

    # Check 3: keywords.md exists
    keywords_exists = (DOCS_DIR / "keywords.md").exists()
    checks.append(("keywords.md exists", keywords_exists))

    # Check 4: comprehensive_book.md exists
    book_exists = (DOCS_DIR / "comprehensive_book.md").exists()
    checks.append(("comprehensive_book.md exists", book_exists))

    # Check 5: All processed files have docs
    all_have_docs = True
    for proc in processed:
        filename = Path(proc).name
        folder = Path(proc).parent
        folder_name = 'root' if str(folder) == '.' else str(folder)
        doc_file = DOCS_DIR / folder_name / f"{filename}_docs.md"
        if not doc_file.exists() and not os.path.islink(REPO_ROOT / proc):
            all_have_docs = False
            break
    checks.append(("All processed files have documentation", all_have_docs))

    for check_name, passed in checks:
        status = "✓ PASS" if passed else "✗ FAIL"
        report.append(f"- {status}: {check_name}")

    report.append("")

    # Final status
    report.append("## Final Status\n")

    all_passed = all(passed for _, passed in checks)
    if all_passed and len(errors) == 0:
        report.append("**Status:** All checks passed! Documentation generation complete.\n")
    else:
        report.append("**Status:** Some issues detected. Please review the report above.\n")

    # Write report
    content = '\n'.join(report)
    report_file = DOCS_DIR / "verification_report.md"
    report_file.write_text(content)

    print(f"Created: {report_file}")
    return report_file, len(content)

if __name__ == '__main__':
    print("=" * 80)
    print("Verification Report Generation")
    print("=" * 80)

    report_file, size = generate_report()

    print("\n" + "=" * 80)
    print("COMPLETE")
    print("=" * 80)
    print(f"Report size: {size:,} bytes")
