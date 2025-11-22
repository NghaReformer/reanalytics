#!/usr/bin/env python3
"""
Temporal script to fix UTF-8 encoding errors in Django admin.py files.
Replaces emoji characters with HTML entities.
"""
import re
from pathlib import Path

# Mapping of emoji/special characters to HTML entities or text
REPLACEMENTS = {
    # Lock emoji
    b'\xf0\x9f\x94\x92': b'&#128274;',  # 🔒
    b'\xe2\x9c\x93': b'&#10004;',  # ✓
    b'\xe2\x9c\x97': b'&#10008;',  # ✗
    b'\xe2\x9a\xa0': b'&#9888;',   # ⚠
    b'\xe2\x9c\x89': b'&#9993;',   # ✉
    b'\xe2\xad\x90': b'&#11088;',  # ⭐
    # Handle various malformed byte sequences
    b'\x12': b'&#128274;',  # Malformed lock
    b'\xf0\x0f': b'&#9888;',  # Malformed warning
    b'\x3d\xe7': b'&#9993;',  # Malformed envelope
    b'\x13': b'&#10004;',  # Malformed checkmark
}

def fix_file(file_path):
    """Fix encoding issues in a single file"""
    print(f"Processing: {file_path}")

    # Read file in binary mode
    with open(file_path, 'rb') as f:
        content = f.read()

    original_content = content

    # Apply replacements
    for bad_bytes, good_bytes in REPLACEMENTS.items():
        if bad_bytes in content:
            print(f"  Found problematic bytes: {bad_bytes.hex()} -> replacing with {good_bytes.decode()}")
            content = content.replace(bad_bytes, good_bytes)

    # Additional pattern-based fixes for malformed sequences
    # Fix line 153 in users/admin.py: ">=\x12 LOCKED" -> "&#128274; LOCKED"
    content = re.sub(rb'>=[\x00-\x1f\x7f-\xff]+\s+LOCKED', b'&#128274; LOCKED', content)

    # Fix line 157 in users/admin.py: ">\xf0\x0f Inactive" -> "&#9888; Inactive"
    content = re.sub(rb'>[\xf0\x0f\x80-\xff]+\s+Inactive', b'>&#9888; Inactive', content)

    # Fix line 159 in users/admin.py: ">=\xe7 Unverified" -> "&#9993; Unverified"
    content = re.sub(rb'>=[\xe7\x80-\xff]+\s+Unverified', b'>&#9993; Unverified', content)

    # Fix line 161 in users/admin.py: ">\x13 Active" -> "&#10004; Active"
    content = re.sub(rb'>[\x00-\x1f\x7f-\xff]+\s+Active', b'>&#10004; Active', content)

    # Fix stars in testimonials/admin.py line 235
    # Replace any remaining star-like sequences
    content = re.sub(rb"stars = '[^']*' \* obj\.rating \+ '[^']*' \* \(5 - obj\.rating\)",
                    b"stars = '&#9733;' * obj.rating + '&#9734;' * (5 - obj.rating)", content)

    # Write back if changed
    if content != original_content:
        with open(file_path, 'wb') as f:
            f.write(content)
        print(f"  ✓ Fixed!")
        return True
    else:
        print(f"  No changes needed")
        return False

def main():
    """Main function to fix all admin.py files"""
    backend_dir = Path('/mnt/d/scripts_path/reanalytics/backend')
    admin_files = list(backend_dir.glob('apps/*/admin.py'))

    print(f"Found {len(admin_files)} admin.py files to check\n")

    fixed_count = 0
    for admin_file in sorted(admin_files):
        if fix_file(admin_file):
            fixed_count += 1
        print()

    print(f"\nSummary: Fixed {fixed_count} out of {len(admin_files)} files")

if __name__ == '__main__':
    main()
