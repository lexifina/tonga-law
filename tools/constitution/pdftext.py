"""A small standard-library PDF text reader, enough for the Attorney General's Office PDFs of the Acts that amend the
Constitution of Tonga.

It reads every object (including object streams), walks the page tree, decodes the fonts (simple fonts through
WinAnsiEncoding or a ToUnicode CMap; Type0 fonts through their ToUnicode CMap) and runs each page's content stream,
keeping for every string shown its position, its font size, its width and whether the font is bold. It returns
text runs; grouping them into lines is left to the caller.

    runs = read_runs(pdf_bytes)  # [(page, x0, y, x1, size, text, bold), ...]; y grows down from the page top
"""
import re
import zlib

WS = b' \t\r\n\f\x00'
DELIM = b'()<>[]{}/%'


class Name(str):
    pass


class Ref(tuple):
    pass


class Op(str):
    pass


def _skip_ws(d, i):
    n = len(d)
    while i < n:
        c = d[i]
        if c in WS:
            i += 1
        elif c == 0x25:  # % comment
            while i < n and d[i] not in b'\r\n':
                i += 1
        else:
            break
    return i


def _string(d, i):
    """Literal string starting after '('."""
    out, depth, n = bytearray(), 1, len(d)
    while i < n:
        c = d[i]
        if c == 0x5C:  # backslash
            i += 1
            c = d[i]
            esc = {0x6E: 10, 0x72: 13, 0x74: 9, 0x62: 8, 0x66: 12}
            if c in esc:
                out.append(esc[c])
                i += 1
            elif 0x30 <= c <= 0x37:
                j = i
                while j < i + 3 and j < n and 0x30 <= d[j] <= 0x37:
                    j += 1
                out.append(int(d[i:j], 8) & 0xFF)
                i = j
            elif c in b'\r\n':
                i += 1
                if c == 0x0D and i < n and d[i] == 0x0A:
                    i += 1
            else:
                out.append(c)
                i += 1
            continue
        if c == 0x28:
            depth += 1
        elif c == 0x29:
            depth -= 1
            if depth == 0:
                return bytes(out), i + 1
        out.append(c)
        i += 1
    return bytes(out), i


def token(d, i):
    """Next token: (value, new index); value None at the end."""
    i = _skip_ws(d, i)
    if i >= len(d):
        return None, i
    c = d[i]
    if c == 0x2F:  # /Name
        j = i + 1
        while j < len(d) and d[j] not in WS and d[j] not in DELIM:
            j += 1
        raw = d[i + 1:j]
        raw = re.sub(rb'#([0-9A-Fa-f]{2})', lambda m: bytes([int(m.group(1), 16)]), raw)
        return Name(raw.decode('latin-1')), j
    if c == 0x28:
        s, j = _string(d, i + 1)
        return s, j
    if c == 0x3C:
        if d[i + 1:i + 2] == b'<':
            return Op('<<'), i + 2
        j = d.index(b'>', i)
        h = re.sub(rb'\s', b'', d[i + 1:j])
        if len(h) % 2:
            h += b'0'
        return bytes.fromhex(h.decode()), j + 1
    if c == 0x3E and d[i + 1:i + 2] == b'>':
        return Op('>>'), i + 2
    if c in b'[]{}':
        return Op(chr(c)), i + 1
    j = i
    while j < len(d) and d[j] not in WS and d[j] not in DELIM:
        j += 1
    if j == i:
        j = i + 1
    w = d[i:j]
    if re.fullmatch(rb'[+-]?(\d+\.?\d*|\.\d+)', w):
        return (float(w) if b'.' in w else int(w)), j
    return Op(w.decode('latin-1')), j


def parse(d, i):
    """Parse one object (with N G R references) at i."""
    t, i = token(d, i)
    if isinstance(t, Op):
        if t == '<<':
            out = {}
            while True:
                k, j = token(d, i)
                if k == '>>' and isinstance(k, Op):
                    return out, j
                v, i = parse(d, j)
                out[str(k)] = v
        if t == '[':
            out = []
            while True:
                k, j = token(d, i)
                if isinstance(k, Op) and k == ']':
                    return out, j
                v, i = parse(d, i)
                out.append(v)
        if t in ('true', 'false'):
            return t == 'true', i
        if t == 'null':
            return None, i
    if isinstance(t, int):
        save = i
        t2, j = token(d, i)
        if isinstance(t2, int):
            t3, k = token(d, j)
            if isinstance(t3, Op) and t3 == 'R':
                return Ref((t, t2)), k
        return t, save
    return t, i


class PDF:
    def __init__(self, data):
        self.d = data
        self.objs = {}
        self._read()

    def _read(self):
        d, pos, pending = self.d, 0, []
        rx = re.compile(rb'(\d+)\s+(\d+)\s+obj\b')
        while True:
            m = rx.search(d, pos)
            if not m:
                break
            num = int(m.group(1))
            val, i = parse(d, m.end())
            j = _skip_ws(d, i)
            if d[j:j + 6] == b'stream':
                j += 6
                if d[j:j + 2] == b'\r\n':
                    j += 2
                elif d[j:j + 1] in (b'\n', b'\r'):
                    j += 1
                ln = val.get('Length')
                if isinstance(ln, int) and d[j + ln:j + ln + 20].lstrip().startswith(b'endstream'):
                    end = j + ln
                else:
                    end = d.index(b'endstream', j)
                self.objs[num] = (val, d[j:end])
                pos = end + 9
            else:
                self.objs[num] = (val, None)
                pos = i
        for num, (val, raw) in list(self.objs.items()):
            if isinstance(val, dict) and val.get('Type') == 'ObjStm':
                pending.append((val, self.stream(num)))
        for val, data in pending:
            n, first = val['N'], val['First']
            head = data[:first].split()
            for k in range(n):
                onum, off = int(head[2 * k]), int(head[2 * k + 1])
                if onum not in self.objs:
                    self.objs[onum] = (parse(data, first + off)[0], None)

    def get(self, v):
        while isinstance(v, Ref):
            v = self.objs.get(v[0], (None, None))[0]
        return v

    def stream(self, num):
        val, raw = self.objs[num]
        f = self.get(val.get('Filter'))
        if isinstance(f, list):
            f = f[0] if f else None
        return zlib.decompress(raw) if f == 'FlateDecode' else raw

    def pages(self):
        root = next(v for v, _ in self.objs.values() if isinstance(v, dict) and v.get('Type') == 'Catalog')
        out = []

        def walk(node, res):
            node = self.get(node)
            res = node.get('Resources', res)
            if node.get('Type') == 'Pages':
                for k in self.get(node['Kids']):
                    walk(k, res)
            else:
                out.append((node, self.get(res)))
        walk(root['Pages'], None)
        return out


def _cmap(data):
    m = {}
    for blk in re.findall(rb'beginbfchar(.*?)endbfchar', data, re.S):
        for a, b in re.findall(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>', blk):
            m[int(a, 16)] = bytes.fromhex(b.decode()).decode('utf-16-be', 'replace')
    for blk in re.findall(rb'beginbfrange(.*?)endbfrange', data, re.S):
        for a, b, rest in re.findall(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(\[[^\]]*\]|<[0-9A-Fa-f]*>)', blk):
            lo, hi = int(a, 16), int(b, 16)
            if rest.startswith(b'['):
                for k, h in enumerate(re.findall(rb'<([0-9A-Fa-f]*)>', rest)):
                    m[lo + k] = bytes.fromhex(h.decode()).decode('utf-16-be', 'replace')
            else:
                base = bytearray(bytes.fromhex(rest[1:-1].decode()))
                for c in range(lo, hi + 1):
                    m[c] = bytes(base).decode('utf-16-be', 'replace')
                    base[-1] = (base[-1] + 1) & 0xFF
    return m


class Font:
    def __init__(self, pdf, fd):
        self.two = fd.get('Subtype') == 'Type0'
        self.bold = 'Bold' in str(fd.get('BaseFont', ''))
        self.map = {}
        tu = fd.get('ToUnicode')
        if isinstance(tu, Ref):
            self.map = _cmap(pdf.stream(tu[0]))
        self.widths, self.dw = {}, 1000
        if self.two:
            desc = pdf.get(pdf.get(fd['DescendantFonts'])[0])
            self.dw = desc.get('DW', 1000)
            w = pdf.get(desc.get('W', []))
            k = 0
            while k < len(w):
                c = w[k]
                nxt = pdf.get(w[k + 1])
                if isinstance(nxt, list):
                    for j, x in enumerate(nxt):
                        self.widths[c + j] = pdf.get(x)
                    k += 2
                else:
                    for j in range(c, nxt + 1):
                        self.widths[j] = pdf.get(w[k + 2])
                    k += 3
        else:
            fc = fd.get('FirstChar', 0)
            for j, x in enumerate(pdf.get(fd.get('Widths', [])) or []):
                self.widths[fc + j] = pdf.get(x)
            self.dw = 0

    def codes(self, s):
        if self.two:
            return [(s[k] << 8) | s[k + 1] for k in range(0, len(s) - 1, 2)]
        return list(s)

    def char(self, c):
        if c in self.map:
            return self.map[c]
        if self.two:
            return '�'
        return bytes([c]).decode('cp1252', 'replace')


def _mul(a, b):
    return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3],
            a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
            a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5])


def _content_tokens(d):
    i, n = 0, len(d)
    while True:
        t, i = token(d, i)
        if t is None:
            return
        if isinstance(t, Op) and t == 'BI':
            k = re.compile(rb'\sEI[\s]').search(d, i)
            i = k.end() if k else n
            continue
        if isinstance(t, Op) and t in ('[', '<<'):
            v, i = parse(d, i - (1 if t == '[' else 2))
            yield v
            continue
        yield t


def read_runs(data):
    pdf = PDF(data)
    runs = []
    fonts = {}
    for pno, (page, res) in enumerate(pdf.pages(), 1):
        mb = pdf.get(page.get('MediaBox', [0, 0, 595, 842]))
        top = mb[3]
        fres = pdf.get((res or {}).get('Font', {})) or {}
        cont = pdf.get(page.get('Contents')) if not isinstance(page.get('Contents'), Ref) else page.get('Contents')
        refs = [r for r in (cont if isinstance(cont, list) else [cont]) if isinstance(r, Ref)]
        data_c = b'\n'.join(pdf.stream(r[0]) for r in refs)
        ctm = (1, 0, 0, 1, 0, 0)
        st = {'Tc': 0, 'Tw': 0, 'Tz': 100, 'TL': 0, 'Ts': 0, 'font': None, 'size': 0}
        stack = []
        tm = tlm = (1, 0, 0, 1, 0, 0)
        ops = []

        def show(s):
            nonlocal tm
            f = st['font']
            if f is None:
                return
            m0 = _mul((1, 0, 0, 1, 0, st['Ts']), _mul(tm, ctm))
            scale = (m0[2] ** 2 + m0[3] ** 2) ** 0.5
            txt = []
            for c in f.codes(s):
                txt.append(f.char(c))
                w = f.widths.get(c, f.dw) / 1000.0
                tx = (w * st['size'] + st['Tc'] + (st['Tw'] if (not f.two and c == 32) else 0)) * st['Tz'] / 100.0
                tm = _mul((1, 0, 0, 1, tx, 0), tm)
            m1 = _mul(tm, ctm)
            runs.append((pno, m0[4], top - m0[5], m1[4], st['size'] * scale, ''.join(txt), f.bold))

        for t in _content_tokens(data_c):
            if not isinstance(t, Op) or t in ('[', ']', '<<', '>>'):
                ops.append(t)
                continue
            o, a = str(t), ops
            ops = []
            if o == 'q':
                stack.append((ctm, dict(st)))
            elif o == 'Q':
                if stack:
                    ctm, st = stack.pop()
            elif o == 'cm':
                ctm = _mul(tuple(a[-6:]), ctm)
            elif o == 'BT':
                tm = tlm = (1, 0, 0, 1, 0, 0)
            elif o == 'Tf':
                key = a[-2]
                fref = fres.get(key)
                ident = fref[0] if isinstance(fref, Ref) else id(fref)
                if ident not in fonts:
                    fonts[ident] = Font(pdf, pdf.get(fref))
                st['font'], st['size'] = fonts[ident], a[-1]
            elif o in ('Tc', 'Tw', 'Tz', 'TL', 'Ts'):
                st[o] = a[-1]
            elif o in ('Td', 'TD'):
                if o == 'TD':
                    st['TL'] = -a[-1]
                tlm = _mul((1, 0, 0, 1, a[-2], a[-1]), tlm)
                tm = tlm
            elif o == 'Tm':
                tlm = tm = tuple(a[-6:])
            elif o == 'T*':
                tlm = _mul((1, 0, 0, 1, 0, -st['TL']), tlm)
                tm = tlm
            elif o == 'Tj':
                show(a[-1])
            elif o == "'":
                tlm = _mul((1, 0, 0, 1, 0, -st['TL']), tlm)
                tm = tlm
                show(a[-1])
            elif o == '"':
                st['Tw'], st['Tc'] = a[-3], a[-2]
                tlm = _mul((1, 0, 0, 1, 0, -st['TL']), tlm)
                tm = tlm
                show(a[-1])
            elif o == 'TJ':
                for el in a[-1]:
                    if isinstance(el, bytes):
                        show(el)
                    elif isinstance(el, (int, float)):
                        tm = _mul((1, 0, 0, 1, -el / 1000.0 * st['size'] * st['Tz'] / 100.0, 0), tm)
    return runs
