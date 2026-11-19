from code_generation_visitor import IREntry, Instr, Label
from itertools import pairwise

class Optimizer:
    def __init__(self, code: list[IREntry]):
        self.code = code
        self.to_remove: list[IREntry] = []

    def peephole(self):
        for i in range(0,len(self.code)-1):
            a = self.code[i]
            b = self.code[i+1]
            if isinstance(a, Label) or isinstance(b, Label):
                continue
            elif a.op in ["j","beqz","bne","beq","jal"]: #crosses BB boundary
                continue
            self.memory_simp(i, i+1)

        self.remove_instructions()
        

    def memory_simp(self, i1: int, i2: int):
        a = self.code[i1]
        b = self.code[i2]
        if a.op == "sw" and b.op == "lw":
            if a.ops == b.ops:
                self.to_remove.append(i2)
        elif a.op == "lw" and b.op == "sw":
            if a.ops == b.ops:
                self.to_remove.append(i2)

    def remove_instructions(self):
        self.code = [instr for i, instr in enumerate(self.code) if i not in self.to_remove]
        self.to_remove = []