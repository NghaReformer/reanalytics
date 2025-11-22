#!/usr/bin/env python3
"""
Temporal script to fix remaining UTF-8 encoding errors in Django admin.py files.
"""
import re
from pathlib import Path

def fix_customers_admin():
    """Fix customers/admin.py specifically"""
    file_path = Path('/mnt/d/scripts_path/reanalytics/backend/apps/customers/admin.py')

    with open(file_path, 'rb') as f:
        content = f.read()

    original = content

    # Fix line 238: ">\xf3 Pending" -> ">&#8987; Pending" (hourglass)
    content = re.sub(rb'>[\xf3\x80-\xff]+\s+Pending', b'>&#8987; Pending', content)

    # Fix line 240: ">=A Under Review" -> ">&#128270; Under Review" (magnifying glass)
    content = content.replace(b'>=A Under Review', b'>&#128270; Under Review')

    # Fix line 242: ">\x17 Rejected" -> ">&#10008; Rejected" (cross mark)
    content = re.sub(rb'>[\x17\x00-\x1f\x7f-\xff]+\s+Rejected', b'>&#10008; Rejected', content)

    if content != original:
        with open(file_path, 'wb') as f:
            f.write(content)
        print("Fixed customers/admin.py")
        return True
    return False

def fix_testimonials_admin():
    """Fix testimonials/admin.py specifically"""
    file_path = Path('/mnt/d/scripts_path/reanalytics/backend/apps/testimonials/admin.py')

    with open(file_path, 'rb') as f:
        content = f.read()

    # Check if stars are using emoji
    if b"stars = '" in content and b"rating" in content:
        # Replace the problematic line with safe HTML entities
        # Line should be: stars = '&#9733;' * obj.rating + '&#9734;' * (5 - obj.rating)
        content = re.sub(
            rb"stars = '[^']*' \* obj\.rating \+ '[^']*' \* \(5 - obj\.rating\)",
            b"stars = '&#9733;' * obj.rating + '&#9734;' * (5 - obj.rating)",
            content
        )

        with open(file_path, 'wb') as f:
            f.write(content)
        print("Fixed testimonials/admin.py")
        return True
    return False

def main():
    """Main function"""
    print("Fixing remaining encoding issues...\n")

    fixed = []

    if fix_customers_admin():
        fixed.append("customers/admin.py")

    if fix_testimonials_admin():
        fixed.append("testimonials/admin.py")

    if fixed:
        print(f"\nFixed: {', '.join(fixed)}")
    else:
        print("\nNo additional fixes needed")

if __name__ == '__main__':
    main()
