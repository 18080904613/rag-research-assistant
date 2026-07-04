import os
import re

def fix_html_tags(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    content = re.sub(r'st\.markdown\("""([\s\S]*?)"""\s*,\s*unsafe_allow_html=True\)', r'st.html("""\1""")', content)
    content = re.sub(r'st\.markdown\(\'\'\'([\s\S]*?)\'\'\'\s*,\s*unsafe_allow_html=True\)', r"st.html('''\1''')", content)
    content = re.sub(r'st\.markdown\(\s*["\']([^"\']+)["\']\s*,\s*unsafe_allow_html=True\)', r'st.html("\1")', content)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Updated: {filepath}")

root_dir = os.path.dirname(os.path.abspath(__file__))

for dirpath, dirnames, filenames in os.walk(root_dir):
    if '__pycache__' in dirnames:
        dirnames.remove('__pycache__')
    for filename in filenames:
        if filename.endswith('.py') and filename != 'fix_html.py':
            filepath = os.path.join(dirpath, filename)
            fix_html_tags(filepath)

print("Done!")