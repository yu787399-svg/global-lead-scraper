# -*- coding: utf-8 -*-
"""后台运行 WhatsApp 号码验证 (wa.me 检测), 输出到 <out>/_whatsapp_valid*.csv"""
import sys, os, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _desktop_app as app

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--conc', type=int, default=25)
    ap.add_argument('--limit', type=int, default=3000)
    a = ap.parse_args()

    state = {'last': 0}
    def cb(c):
        total = getattr(c, 'total', 0)
        if total and c.checked - state['last'] >= 50:
            state['last'] = c.checked
            print(f"[wa] {c.checked:,}/{total:,} 有效{c.valid:,} 无效{c.invalid:,} 不确定{c.unknown:,}", flush=True)
    c = app.WhatsAppChecker(a.out, a.conc, a.limit, cb)
    c.start()
    while c.is_alive():
        time.sleep(10)
        cb(c)
    err = getattr(c, 'error', None)
    print(f"[wa] 完成: 有效 {c.valid:,} 无效 {c.invalid:,} 不确定 {c.unknown:,}" + (f" | 错误: {err}" if err else ""), flush=True)

if __name__ == '__main__':
    main()
