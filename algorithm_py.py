import hashlib
import random

class algorithm_py:
    def __init__(self):
        self._VM_TABLE = [((x << 1) ^ 27) & 0xFF if x & 0x80 else (x << 1) & 0xFF for x in range(256)]
        self._QM_TABLE = [self._VM_TABLE[x] ^ x for x in range(256)]
        self._DOLLAR_M_TABLE = [self._QM_TABLE[self._VM_TABLE[x]] for x in range(256)]
        self._YM_TABLE = [self._DOLLAR_M_TABLE[self._QM_TABLE[self._VM_TABLE[x]]] for x in range(256)]
        self._GM_TABLE = [self._YM_TABLE[x] ^ self._DOLLAR_M_TABLE[x] ^ self._QM_TABLE[x] for x in range(256)]
    
    def Vm(self, e):
        """对应 JavaScript 的 Vm"""
        return self._VM_TABLE[e & 0xFF]

    def qm(self,e):
        """对应 JavaScript 的 qm"""
        return self._QM_TABLE[e & 0xFF]

    def dollar_m(self, e):  # 原名 $m，避免特殊字符
        """对应 JavaScript 的 $m"""
        return self._DOLLAR_M_TABLE[e & 0xFF]

    def Ym(self, e):
        """对应 JavaScript 的 Ym"""
        return self._YM_TABLE[e & 0xFF]

    def Gm(self, e):
        """对应 JavaScript 的 Gm"""
        return self._GM_TABLE[e & 0xFF]

    def Km(self, e):
        """对应 JavaScript 的 Km，直接修改传入的列表并返回"""
        t = [0, 0, 0, 0]
        t[0] = self.Gm(e[0]) ^ self.Ym(e[1]) ^ self.dollar_m(e[2]) ^ self.qm(e[3])
        t[1] = self.qm(e[0]) ^ self.Gm(e[1]) ^ self.Ym(e[2]) ^ self.dollar_m(e[3])
        t[2] = self.dollar_m(e[0]) ^ self.qm(e[1]) ^ self.Gm(e[2]) ^ self.Ym(e[3])
        t[3] = self.Ym(e[0]) ^ self.dollar_m(e[1]) ^ self.qm(e[2]) ^ self.Gm(e[3])
        for i in range(4):
            e[i] = t[i] & 0xFF
        return e

    def av(self,e, t, n):
        """
        对应 JavaScript 的 av
        e: 输入字符串
        t: 映射源字符串
        n: 截取 t[:n] 作为实际映射表
        """
        table = t[:n]
        result = []
        for ch in e:
            result.append(table[ord(ch) % len(table)])
        return ''.join(result)

    def sv(self, e, t):
        """
        对应 JavaScript 的 sv
        e: 输入字符串
        t: 映射源字符串
        """
        result = []
        for ch in e:
            result.append(t[ord(ch) % len(t)])
        return ''.join(result)

    def ov(self, e, t, n):
        """
        对应 JavaScript 的 ov
        e: 原始路径字符串
        t: 时间戳（数字）
        n: 大写 MD5 字符串
        """
        # 标准化路径：去掉空段，前后加 "/"
        parts = [p for p in e.split('/') if p]
        e_norm = '/' + '/'.join(parts) + '/'

        r = "AB45STUVWZEFGJ6CH01D237IXYPQRKLMN89"

        # 构造三个映射字符串
        t_str = str(t)
        arr = [
            self.av(t_str, r, -2),   # r[:-2]
            self.sv(e_norm, r),
            self.sv(n, r)
        ]

        # 交织并取前 20 个字符
        max_len = max(len(s) for s in arr)
        interleaved = []
        for i in range(max_len):
            for s in arr:
                if i < len(s):
                    interleaved.append(s[i])
        i_str = ''.join(interleaved[:20])

        # 计算 MD5（小写）
        o = hashlib.md5(i_str.encode()).hexdigest()

        # 计算校验位 a
        last6_codes = [ord(c) for c in o[-6:]]     # 最后 6 个字符的 ASCII 码
        transformed = self.Km(last6_codes)              # 长度保持 6，前 4 个被修改
        a_num = sum(transformed) % 100
        a = str(a_num).zfill(2)

        # 生成前缀 s
        s = self.av(o[:5], r, -4)   # r[:-4]

        return s + a


    # ==================== 主签名函数 ====================

    def vv(self, e_string: str, t) -> dict:
        """
        对应 JavaScript 的 vv 函数
        传入字符串 e，返回签名对象（字典形式）
        """
        Wm = ['a', 'b', 'e', 'g', 'h', 'i', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'w']

        # 随机字符串的 MD5（大写）
        rand_str = str(random.random())
        r = hashlib.md5((str(t) + rand_str).encode()).hexdigest().upper()

        # 调用 lv['g']，即 ov(e, t+1, r)
        n = self.ov(e_string, t + 1, r)

        # 构建返回对象
        result = {}
        # 第一个键值对: "hkey"
        result[Wm[4] + 'k' + Wm[2] + 'y'] = n
        # 第二个键值对: "_time"
        result['_' + Wm[13] + Wm[5] + Wm[6] + Wm[2]] = t
        # 第三个键值对: "nonce"
        result[Wm[7] + Wm[8] + Wm[7] + 'c' + Wm[2]] = r

        return result

