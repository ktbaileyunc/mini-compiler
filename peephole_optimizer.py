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
        self.dead_instr = 0

    def peephole(self):
        """Perform all peephole optimizations over IR."""
        removing = True
        while removing: #iterate until fixpoint
            removing = self.lw_sw_simp()
            removing |= self.forward_simp()
            removing |= self.arith_identity_simp()
            removing |= self.mult_simp()
            removing |= self.dead_reg_simp()
            self.mem_iterations += 1
        self.one_line_simp()
        self.jump_simp()
        

    def lw_sw_simp(self) -> bool:
        """Remove unnecessary lw -> sw operations."""
        for i in range(0,len(self.code)-1):
            a = self.code[i]
            b = self.code[i+1]
            if isinstance(a, Label) or isinstance(b, Label):
                continue
            elif a.op in ["j","beqz","bne","beq","jal"]: #crosses BB boundary
                continue
            elif a.op == "lw" and b.op == "sw":
                if a.ops == b.ops:
                    self.to_remove.append(i+1)
        if len(self.to_remove) != 0:
            self.mem_instr += len(self.to_remove)
            self.remove_instructions()
            return True
        return False

    def forward_simp(self) -> bool:
        """Replace lw with register/imm value based on earlier sw"""
        changed = False
        for i in range(0,len(self.code)):
            a = self.code[i]
            if isinstance(a, Label):
                continue
            #looking for instr of form sw rd offset(sp)
            elif a.op != "sw" or a.ops[2] != "sp":
                continue
            rd, offset = a.ops[0], str(a.ops[1])
            #figure out if stored rd has an immediate
            #if it does, remember the immediate
            const = self.constant_in(i, rd)
            overwritten = False #has rd been overwritten since the sw
            for j in range(i+1,len(self.code)):
                b = self.code[j]
                if isinstance(b, Label):
                    break
                elif b.op in ["j","ret"] or (b.op == "jal" and const is None):
                    break #crossed bb
                if b.op == "sw" and b.ops[2] == "sp" and str(b.ops[1]) == offset: 
                    break #stack slot overwritten
                if b.op == "lw" and b.ops[2] == "sp" and str(b.ops[1]) == offset:
                    #unncessary lw
                    if b.ops[0] == rd and not overwritten:
                        self.to_remove.append(j)
                    #turn lw into li
                    elif const is not None:
                        self.code[j] = Instr("li",(b.ops[0],const))
                    
                    #replace lw with mv
                    else:
                        self.code[j] = Instr("mv",(b.ops[0],rd))
                    self.mem_instr += 1
                    changed = True
                elif b.op == "jal" or (b.op not in ["sw", "j", "ret", "beqz", "bne", "beq", "jal"] and b.ops[0] == rd):
                    if const is None:
                        break #register overwritten 
                    overwritten = True

        self.remove_instructions()
        return changed

    def mult_simp(self) -> bool:
        """Turn power of 2 multiplication into shift left."""
        before = self.mul_instr
        for i in range(0,len(self.code)-1):
            a = self.code[i]
            if isinstance(a, Label) or a.op != "mul":
                continue
            else:
                n = self.constant_in(i, a.ops[1])
                if n is not None and self.power_of_two(n):
                    shift = str(n.bit_length() - 1)
                    self.code[i] = Instr("slli",(a.ops[0],a.ops[2],shift))
                    self.mul_instr += 1
                else:
                    n = self.constant_in(i, a.ops[2])
                    if n is not None and self.power_of_two(n):
                        shift = str(n.bit_length() - 1)
                        self.code[i] = Instr("slli",(a.ops[0],a.ops[1],shift))
                        self.mul_instr += 1
        if self.mul_instr - before != 0:
            return True
        return False

    def constant_in(self, i: int, reg: str):
        """Look through basic block to get constant value of reg in instruction i"""
        for k in range(i-1,-1,-1):
            a = self.code[k]
            if isinstance(a, Label) or a.op == "jal":
                return None
            if a.op == "li" and a.ops[0] == reg:
                return int(a.ops[1])
            if a.op not in ["sw", "j", "ret", "beqz", "bne", "beq", "jal"] and a.ops[0] == reg:
                return None #register overwritten
        return None

    def dead_reg_simp(self) -> bool:
        """Remove instructions that write to a register that is never read"""
        for i in range(0, len(self.code)):
            a = self.code[i]
            if isinstance(a, Label):
                continue
            if a.op in ["li","la","mv","add","sub","mul","and","or","xor","slt","sltu","addi","xori","slli","srli"] or (a.op == "lw" and a.ops[2] == "sp"):
                reg = a.ops[0]
                if reg[0] == "t" and not self.reg_read_later(i, reg):
                    self.to_remove.append(i)
        if len(self.to_remove) != 0:
            self.dead_instr += len(self.to_remove)
            self.remove_instructions()
            return True
        return False

    def reg_read_later(self, i: int, reg: str) -> bool:
        """Decide if value in reg is used later in bb"""
        for b in self.code[i+1:]:
            if isinstance(b, Label) or b.op in ["j","ret","jal"]:
                return False
            if b.op in ["sw","beqz","bne","beq"]:
                if reg in b.ops:
                    return True
            elif reg in b.ops[1:]:
                return True
            elif b.op not in ["sw","j","ret","beqz","bne","beq","jal"] and b.ops[0] == reg:
                return False #overwritten
        return False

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
                if a.ops[0] == a.ops[1] and str(a.ops[2]) == '0':
                    self.to_remove.append(i)
            elif a.op == "srli":
                #slri t0 t0 0
                if a.ops[0] == a.ops[1] and str(a.ops[2]) == '0':
                    self.to_remove.append(i)
            elif a.op == "addi":
                #addi t0 t0 0
                if a.ops[0] == a.ops[1] and str(a.ops[2]) == '0':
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

    def arith_identity_simp(self):
        """Simplify arithmetic identities and multiplications by 0."""
        changed = False
        IDENTITY = {"add": 0, "sub": 0, "mul": 1, "div": 1}
        for i in range(0, len(self.code)):
            a = self.code[i]
            if isinstance(a, Label) or a.op not in ["add","sub","mul","div"]:
                continue
            rd, rs1, rs2 = a.ops
            if a.op == "mul" and (self.constant_in(i, rs1) == 0 or self.constant_in(i, rs2) == 0): #x * 0 or 0 * x
                self.code[i] = Instr("li",(rd,0)) 
                self.arith_instr += 1
                changed = True
                continue
            elif self.constant_in(i, rs2) == IDENTITY[a.op]:
                other = rs1
            elif a.op not in ["sub","div"] and self.constant_in(i, rs1) == IDENTITY[a.op]:
                other = rs2
            else:
                continue #no const
            if other == rd: #doesn't do anything
                self.to_remove.append(i) 
            else: #copy
                self.code[i] = Instr("mv",(rd,other))
            self.arith_instr += 1
            changed = True
        self.remove_instructions()
        return changed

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
        return f"""Memory: {self.mem_instr} instructions
Multiplication: {self.mul_instr} instructions
Arithmetic: {self.arith_instr} instructions
Dead code: {self.dead_instr} instructions
Jumps: {self.jump_instr} instructions
{self.mem_iterations} Iterations"""

    def power_of_two(self, n) -> bool:
        """Check if n is a power of 2"""
        if n <= 0:
            return False
        while n % 2 == 0:
            n //= 2
        return n == 1