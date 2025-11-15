#!/usr/bin/env python3
"""Generate folder-level documentation."""

import os
import json
from pathlib import Path
from collections import defaultdict

DOCS_DIR = Path("./docs")
REPO_ROOT = Path(".")

# Folder descriptions (can be customized)
FOLDER_DESCRIPTIONS = {
    '.': 'Repository root containing configuration files, build scripts, and main codebase',
    'stumpy': 'Main STUMPY library - core matrix profile algorithms and utilities',
    'tests': 'Comprehensive test suite for all STUMPY modules',
    'paper': 'Research paper and related media files',
    'notebooks': 'Jupyter notebooks with tutorials and examples',
    '.github/workflows': 'GitHub Actions CI/CD workflow definitions',
    '.github': 'GitHub-specific configuration files'
}

def get_folder_structure():
    """Get all folders in the repository."""
    folders = set()
    for root, dirs, files in os.walk(REPO_ROOT):
        if '.git' in root or root.startswith('./docs'):
            continue
        rel_root = os.path.relpath(root, REPO_ROOT)
        folders.add(rel_root)
    return sorted(list(folders))

def get_folder_contents(folder_path):
    """Get direct children (files and subfolders) of a folder."""
    abs_folder = REPO_ROOT / folder_path if folder_path != '.' else REPO_ROOT
    files = []
    subfolders = []

    try:
        for item in os.listdir(abs_folder):
            item_path = abs_folder / item
            rel_path = os.path.relpath(item_path, REPO_ROOT)

            if item.startswith('.git') or item == 'docs':
                continue

            if os.path.isdir(item_path):
                subfolders.append(item)
            elif os.path.isfile(item_path):
                files.append(item)
    except:
        pass

    return sorted(files), sorted(subfolders)

def generate_folder_index(folder_path, output_dir):
    """Generate index.md for a folder."""
    folder_name = Path(folder_path).name if folder_path != '.' else 'Repository Root'
    files, subfolders = get_folder_contents(folder_path)

    index = []
    index.append(f"# Index: {folder_name}\n")
    index.append(f"**Path:** `{folder_path}`\n")

    # Subfolders
    if subfolders:
        index.append("## Subfolders\n")
        for subfolder in subfolders:
            # Link to subfolder's index
            subfolder_index_path = f"./{subfolder}/index.md"
            index.append(f"- [{subfolder}/]({subfolder_index_path})")
        index.append("")

    # Files
    if files:
        index.append("## Files\n")
        for file in files:
            # Link to file's documentation
            file_docs_path = f"./{file}_docs.md"
            index.append(f"- [{file}]({file_docs_path})")
        index.append("")

    index.append(f"\n**Total Files:** {len(files)}  ")
    index.append(f"**Total Subfolders:** {len(subfolders)}")

    content = '\n'.join(index)
    index_file = output_dir / "index.md"
    with open(index_file, 'w') as f:
        f.write(content)

    return index_file

def generate_folder_doc(folder_path, output_dir):
    """Generate doc.md with narrative context for a folder."""
    folder_name = Path(folder_path).name if folder_path != '.' else 'Repository Root'
    files, subfolders = get_folder_contents(folder_path)

    # Get description
    description = FOLDER_DESCRIPTIONS.get(folder_path, f"Directory containing {len(files)} files")

    doc = []
    doc.append(f"# {folder_name}\n")
    doc.append(f"**Path:** `{folder_path}`\n")
    doc.append("## Overview\n")
    doc.append(description)
    doc.append("")

    # Analyze file types
    file_types = defaultdict(list)
    for file in files:
        ext = Path(file).suffix or 'no extension'
        file_types[ext].append(file)

    if file_types:
        doc.append("## Contents\n")
        for ext, files_list in sorted(file_types.items()):
            doc.append(f"### {ext} files ({len(files_list)})\n")
            for file in files_list[:20]:  # Limit display
                doc.append(f"- `{file}`")
            if len(files_list) > 20:
                doc.append(f"- ... and {len(files_list) - 20} more")
            doc.append("")

    # Subfolders overview
    if subfolders:
        doc.append("## Subdirectories\n")
        for subfolder in subfolders:
            subfolder_desc = FOLDER_DESCRIPTIONS.get(
                f"{folder_path}/{subfolder}" if folder_path != '.' else subfolder,
                f"Subdirectory {subfolder}"
            )
            doc.append(f"### {subfolder}\n")
            doc.append(subfolder_desc)
            doc.append("")

    content = '\n'.join(doc)
    doc_file = output_dir / "doc.md"
    with open(doc_file, 'w') as f:
        f.write(content)

    return doc_file

def collect_keywords_from_folder(folder_path):
    """Collect all keywords from files in folder and subfolders."""
    folder_name = 'root' if folder_path == '.' else folder_path
    keywords = defaultdict(set)  # keyword -> set of files

    # Look in docs directory for keyword files
    docs_folder = DOCS_DIR / folder_name

    if docs_folder.exists():
        for kw_file in docs_folder.glob('**/*_kw.md'):
            try:
                content = kw_file.read_text()
                # Extract keywords from the file
                for line in content.split('\n'):
                    if line.startswith('- ') and not line.startswith('- **'):
                        keyword = line[2:].strip()
                        if keyword:
                            rel_file = os.path.relpath(kw_file, docs_folder)
                            keywords[keyword].add(rel_file)
            except:
                pass

    return keywords

def generate_folder_sub(folder_path, output_dir):
    """Generate sub.md with merged keyword index."""
    folder_name = Path(folder_path).name if folder_path != '.' else 'Repository Root'
    keywords = collect_keywords_from_folder(folder_path)

    sub = []
    sub.append(f"# Keyword Index: {folder_name}\n")
    sub.append(f"**Path:** `{folder_path}`  ")
    sub.append(f"**Total Keywords:** {len(keywords)}\n")
    sub.append("---\n")

    # Group by first letter
    grouped = defaultdict(list)
    for kw in keywords.keys():
        first_letter = kw[0].upper() if kw else 'Other'
        grouped[first_letter].append(kw)

    for letter in sorted(grouped.keys()):
        sub.append(f"## {letter}\n")
        for kw in sorted(grouped[letter])[:100]:  # Limit per letter
            files = keywords[kw]
            sub.append(f"### {kw}")
            sub.append(f"Found in {len(files)} file(s)")
            sub.append("")

    content = '\n'.join(sub)
    sub_file = output_dir / "sub.md"
    with open(sub_file, 'w') as f:
        f.write(content)

    return sub_file

def process_folders():
    """Process all folders."""
    folders = get_folder_structure()
    print(f"Processing {len(folders)} folders...")

    stats = {'folders': 0, 'files': 0}

    for folder in folders:
        # Determine output directory
        if folder == '.':
            output_dir = DOCS_DIR / 'root'
        else:
            output_dir = DOCS_DIR / folder

        output_dir.mkdir(parents=True, exist_ok=True)

        print(f"[{folder}]")

        # Generate index.md
        index_file = generate_folder_index(folder, output_dir)
        print(f"  Created: {index_file.name}")
        stats['files'] += 1

        # Generate doc.md
        doc_file = generate_folder_doc(folder, output_dir)
        print(f"  Created: {doc_file.name}")
        stats['files'] += 1

        # Generate sub.md
        sub_file = generate_folder_sub(folder, output_dir)
        print(f"  Created: {sub_file.name}")
        stats['files'] += 1

        stats['folders'] += 1

    return stats

if __name__ == '__main__':
    print("=" * 80)
    print("Generating folder-level documentation")
    print("=" * 80)

    stats = process_folders()

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Folders processed: {stats['folders']}")
    print(f"Files created: {stats['files']}")
