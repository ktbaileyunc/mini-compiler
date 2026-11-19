# Milestone 2 write-up
Kate Bailey - 11/17/2026

## Memory model
I use a memory-to-memory model in code generation. All values have their home base on the stack; values are loaded into registers only for computation. No values (except for sp, etc.) live in registers between statements; even expressions store their values on the stack. For example, the line `a = (b + c) * d` would compute b+c, put it on the stack, then compute (b+c)*d, put that on the stack, and then finally bring the calculated value back into a register to peform the assignment.

## Register allocation
Because my code uses a memory-to-memory model, there is no register pressure. The only registers used for computation are `t0`, `t1`, and `t2`. So, I do not need to perform a second pass for register allocation. Thus, the emitted IR is executable assembly.

## Code generator design
My code generator (`code_generation_visitor.py`) traverses the AST in same manner/order as the AST pretty printer and semantic analysis visitor. Code is emitted in the order nodes are visited. Expression visitor methods emit code to compute the expression and return the stack slot where the value lives. Statement visitor methods emit code to perform the statement and return nothing. I did not find it necessary to emit code for the type visitor methods, as types are not used in the code generator. Function code uses the RISC-V calling convention (i.e. the first 8 arguments are passed in a0-a7 and the rest are passed on the stack).

Thus, I complete code generation in a single pass. By strategically calling child nodes, I was able to emit code in order; for example, `visit_binary_expression` calls `visit_expression` on the left and right operands before emitting its own code, so those operands are calculated before the expression begins to compute. The only issue that really came up in which I was not able to emit code in order was the function prologue. The code can't know how big the locals area needs to be because it doesn't know how many tempory stack slots will be needed. However, since the Instr(uction) objects are call by reference, I just save the instruction and edit its operands at the end of the function, when we know the size of the frame. 

## Instruction selection and future optimizations
Obviously, this memory model results in many unnecessary loads and stores. Much of the time, values can be kept in registers across expressions and statements; however, this never happens in my code. I hope that future optimization passes can reduce the size of my code and more effectively use registers. I am also aware of other inefficiencies in my code. For example, usually the end of main looks something like this:
```
li t0 0
sw t0 12(sp)
lw a0 12(sp)
j .Lexit_main12
.Lexit_main12:
lw ra 0(sp)
addi sp sp 20
addi a0 zero 0
jal exit
```
That's not pretty! In my instruction selection, I was mostly going for correctness, not compactness. I hope to ameliorate these issues in future milestones, whether that is in explicit optimization passes or just a cleanup of the code generator.

## AI use
I used AI to help with Python syntax. I also asked AI about how the memory-to-memory model typically works to get a better sense of what my IR should look like, which also helped me figure out that I needed to have temporary stack slots instead of temporary registers. I used AI to help debug a few places where I got stuck, including stack passing of arguments and figuring out how to call the semantic analysis visitor to get the type of structs.