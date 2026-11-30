# Milestone 3 write-up
Kate Bailey - 11/29/2026

## Optimizer design
The optimization is implemented in `peephole_optimizer.py`. That file defines a class called `Optimizer`. Unlike all other passes in my compiler, the optimization operates over linear IR from the code generation step. (The linear IR is a list of instructions and labels and it is executable assembly.) The main `optimize` method repeatedly performs optimizations (described below) until a fixpoint is reached, i.e., nothing is being changed by additional passes. The actual optimizations are split into separate methods. In most optimization passes, the instruction to remove are collected into to_remove and then removed at the end so the loop doesn't skip any instructions.

## Optimizations
### Memory operation simplification
This optimization happens in two parts of the optimizer. First, `lw_sw_simp` removes the unnecessary sw from instruction patterns like: `lw t0 4(sp); sw t0 4(sp)`. Then `forward_simp` removes the unnecessary lw from instruction patterns like `sw t0 4(sp); lw t0 4(sp)` (discussed below).

### Forward simplification
This optimization replaces lw instructions with li or mv instructions where possible. Because I implemented code generation with a memory-to-memory model, there are a lot of unnecessary lw's. For example if the code has `x+2`, 2 will be stored on the stack and then loaded into a register from the stack. We don't need the lw here; we can just put it in a register with li. Alternatively, the lw is deleted, not replaced, when the lw's rd is the same rd as a prior sw (provided the rd hasn't been overwritten).

### Multiplication strength reduction
This optimization turns mul instructions into shift left instructions provided one of the mul operands is an immediate power of 2. Without the forward simplification pass, multiplication simplification didn't do anything because the li - mul pattern wasn't present in my code. However, forward simplification turns relevant lw's into li's, which allows this pass to detect power of 2 immediates. 

### Dead register simplification
This optimization removes instructions that write to a register that is never read again. It does so by scanning the rest of the basic block for reads of that register. Again, this pass was not part of the original assignment, but I found that it was necessary for implementing the arithmetic simplifications.

### Arithmetic simplification
This optimization removes instructions based on given arithmetic patterns. 

Specifically, in `one_line_simp`, instructions that add/sub/and/or/shift with 0 are removed, because they don't do anything. Here we only need to look at one instruction at a time. However, when I was testing this simplification it seems like it doesn't do much, because my code generation step doesn't tend to produce code that follows these patterns. Instead, 0 will typically be in a register.

In `arith_identity_simp`, instructions that perform identity operations are removed (e.g. multiplying by 1). Multiplications by 0 are also simplified. Catching these cases requires looking at prior code to determine if the register is referencing a constant. If rd equals the non-constant operand (e.g. `mul t0 t0 1`) then the operation is removed. Otherwise, if rd is not the non-constant operand (e.g. `mul t1 t0 1`), the operation is turned into a mv. The li is not removed here, but it will be removed in the next dead register simplification pass if it is not used again.

### Jump simplification
This optimization removes jumps to labels on the next line. These jumps are unnecessary because execution will fall through anyway.

## AI Use
I used AI to help with Python syntax. I also used AI to help understand (at a high level) what additional/non-peephole optimizations I needed to get the multiplication simplification working. 