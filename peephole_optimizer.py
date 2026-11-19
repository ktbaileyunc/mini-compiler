from code_generation_visitor import IREntry, Instr, Label
from itertools import pairwise
from math import log2

class Optimizer:
    def __init__(self, code: list[IREntry]):
        self.code = code
        self.to_remove: list[IREntry] = []
        self.mem_iterations = 0
        self.mem_instr = 0
        self.mul_instr = 0

    def peephole(self):
        removing = True
        while removing:
            removing = self.memory_simp()
            self.mem_iterations += 1

        self.mult_simp()
        

    def memory_simp(self) -> bool:
        for i in range(0,len(self.code)-1):
            a = self.code[i]
            b = self.code[i+1]
            if isinstance(a, Label) or isinstance(b, Label):
                continue
            elif a.op in ["j","beqz","bne","beq","jal"]: #crosses BB boundary
                continue
            if a.op == "sw" and b.op == "lw":
                if a.ops == b.ops:
                    self.to_remove.append(i+1)
            elif a.op == "lw" and b.op == "sw":
                if a.ops == b.ops:
                    self.to_remove.append(i+1)
        if len(self.to_remove) != 0:
            self.mem_instr += len(self.to_remove)
            self.remove_instructions()
            return True
        return False

    def mult_simp(self) -> bool:
        for i in range(0,len(self.code)-1):
            a = self.code[i]
            b = self.code[i+1]
            if isinstance(a, Label) or isinstance(b, Label):
                continue
            elif a.op == "li" and b.op == "mul":
                if a.ops[0] == b.ops[2]:
                    if self.power_of_two(int(b.ops[2])):
                        shift = log2(int(b.ops[2]))
                        b.op = "slli"
                        b.ops[2] = str(int(shift))
                        self.mul_instr += 1
                elif a.ops[0] == b.ops[1]:
                    if self.power_of_two(int(b.ops[1])):
                        shift = log2(int(b.ops[1]))
                        b.op = "slli"
                        b.ops[1] = b.ops[2]
                        b.ops[2] = str(int(shift))
                        self.mul_instr += 1

    def remove_instructions(self):
        self.code = [instr for i, instr in enumerate(self.code) if i not in self.to_remove]
        self.to_remove = []

    def report(self):
        return f"""Memory: {self.mem_instr} instructions | {self.mem_iterations} iterations
Multiplication: {self.mul_instr} instructions"""

    def power_of_two(self, n) -> bool:
        if n <= 0:
            return False
        while n % 2 == 0:
            n //= 2
        return n == 1