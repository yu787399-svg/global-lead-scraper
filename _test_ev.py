s = "NashvillebNashvilleaNashvilletNashvilleeNashvillerNashvilleyNashville"
print("String:", s)
print()

# 找 ev
for kw in ['ev', 'battery', 'energy', 'electric', 'storage', 'import', 'export', 'supplier', 'manufacturer']:
    if kw in s.lower():
        # 打印匹配位置
        idx = s.lower().index(kw)
        print(f"  FOUND '{kw}' at pos {idx}: ...{s[max(0,idx-5):idx+10]}...")
    else:
        print(f"  NOT FOUND: '{kw}'")
