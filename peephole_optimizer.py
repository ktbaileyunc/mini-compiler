from code_generation_visitor import IREntry, Instr, Label
from itertools import pairwise
from math import log2

class Optimizer:
    """Class to perform peephole optimization over RISC-V IR"""
    def __init__(self, code: list[IREntry]):
        self.code = code
        self.to_remove: list[int] = []
        self.mem_iterations = 0
        self.mem_instr = 0
        self.mul_instr = 0
        self.arith_instr = 0
        self.jump_instr = 0

    def peephole(self):
        """Perform all peephole optimizations over IR."""
        removing = True
        while removing: #iterate until fixpoint
            removing = self.memory_simp()
            self.mem_iterations += 1

        self.mult_simp()
        self.one_line_simp()
        self.jump_simp()
        

    def memory_simp(self) -> bool:
        """Remove unnecessary lw and sw operations."""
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
                elif a.ops[1] == b.ops[1] and a.ops[2] == b.ops[2]:
                    self.code[i+1] = Instr("mv",(b.ops[0],a.ops[0]))
            elif a.op == "lw" and b.op == "sw":
                if a.ops == b.ops:
                    self.to_remove.append(i+1)
        if len(self.to_remove) != 0:
            self.mem_instr += len(self.to_remove)
            self.remove_instructions()
            return True
        return False

    def mult_simp(self) -> bool:
        """Turn power of 2 multiplication into shift left."""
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

    def one_line_simp(self):
        """Remove single instructions that do nothing"""
        for i in range(0,len(self.code)):
            a = self.code[i]
            if isinstance(a, Label):
                continue
            elif a.op == "and":
                #and t0 t0 t0
                if a.ops[1] == a.ops[2] and a.ops[0] == a.ops[1]:
                    self.to_remove.append(i)
            elif a.op == "or":
                #or t0 t0 t0
                if a.ops[1] == a.ops[2] and a.ops[0] == a.ops[1]:
                    self.to_remove.append(i)
            elif a.op == "slli":
                #slli t0 t0 0
                if a.ops[0] == a.ops[1] and a.ops[2] == '0':
                    self.to_remove.append(i)
            elif a.op == "slri":
                #slri t0 t0 0
                if a.ops[0] == a.ops[1] and a.ops[2] == '0':
                    self.to_remove.append(i)
            elif a.op == "addi":
                #addi t0 t0 0
                if a.ops[0] == a.ops[1] and a.ops[2] == '0':
                    self.to_remove.append(i)
            elif a.op == "add":
                #add t0 t0 zero
                if a.ops[0] == a.ops[1] and a.ops[2] == "zero":
                    self.to_remove.append(i)
                #add t0 zero t0
                elif a.ops[0] == a.ops[2] and a.ops[1] == "zero":
                    self.to_remove.append(i)
        
        if len(self.to_remove) != 0:
            self.arith_instr += len(self.to_remove)
            self.remove_instructions()

    def jump_simp(self):
        """Remove unnecessary jump instructions"""
        for i in range(0,len(self.code)-1):
            a = self.code[i]
            b = self.code[i+1]
            if isinstance(a, Label):
                continue
            if a.op == "j" and isinstance(b, Label):
                if b.name == a.ops[0]:
                    self.to_remove.append(i)

        if len(self.to_remove) != 0:
            self.jump_instr += len(self.to_remove)
            self.remove_instructions()

    def remove_instructions(self):
        """Remove instructions from code based on given indices."""
        self.code = [instr for i, instr in enumerate(self.code) if i not in self.to_remove]
        self.to_remove = []

    def report(self):
        """Generate text report on # of instructions removed"""
        return f"""Memory: {self.mem_instr} instructions | {self.mem_iterations} iterations
Multiplication: {self.mul_instr} instructions
Arithmetic: {self.arith_instr} instructions"""

    def power_of_two(self, n) -> bool:
        """Check if n is a power of 2"""
        if n <= 0:
            return False
        while n % 2 == 0:
            n //= 2
        return n == 1