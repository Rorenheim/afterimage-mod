"""Read camera and other fixed positions from a compiled LHVM 7 script. chl.load(path) -> [(script, file, native, line, (x,y,z))]"""
import struct
CAM = {1: 'setpos', 2: 'setfoc', 3: 'movepos', 4: 'movefoc', 287: 'pfl'}
def load(path):
    b = open(path, 'rb').read(); p = 8
    def u():
        nonlocal p; v, = struct.unpack_from('<I', b, p); p += 4; return v
    def s():
        nonlocal p; e = b.index(0, p); r = b[p:e].decode('latin1'); p = e + 1; return r
    for _ in range(u()): s()
    n = u(); code = p; p += 20 * n
    n2 = u(); p += 4 * n2
    S = []
    for _ in range(u()):
        name, file = s(), s(); u(); u()
        for _ in range(u()): s()
        a = u(); u(); u(); S.append((a, name, file))
    S.sort(); out = []; k = 0; push = []
    for i in range(n):
        while k + 1 < len(S) and i >= S[k + 1][0]: k += 1; push = []
        op, mode, ty, val, line = struct.unpack_from('<IIIII', b, code + 20 * i)
        if op == 2: push.append(struct.unpack('<f', struct.pack('<I', val))[0] if ty in (2, 3) and mode == 0 else None)
        elif op == 23: pass                      # cast keeps values on the stack
        elif op == 5:
            v = push[-9:]
            for j in range(0, len(push) - 2):
                t = push[j:j + 3]
                if None not in t and 20 < t[0] < 5100 and 20 < t[2] < 5100 and -5 <= t[1] < 1500: out.append((S[k][1], S[k][2], val, line, tuple(t)))
            push = []
        else: push = [] if op not in (30,) else push
    return out
