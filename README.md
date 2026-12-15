# Mini optimizing compiler

A compiler that translates Mini code into RISC-V assembly. Mini is a limited version of C.

## Compiling a program
```
python3 mini_compiler.py [-p] [-s] [-l] [-O] program.mini
```
The output (optimized or unoptimized RISC-V assembly) will be saved as `program.s`. To execute the generated assembly, use a RISC-V simulator like [Venus](https://venus.cs61c.org/).

Command-line options:
* `-p` prints the AST as a nice color-coded tree.
* `-s` prints the symbol tables generated during semantic analysis.
* `-l` prints the linear three-address code IR which is also just the unoptimized RISC-V assembly.
* `-O` performs optimization and outputs the optimized code.

## Design
The compiler is implemented in Python 3. There is much more information about the design of this compiler in the [design document](/docs/design_doc.pdf).

## About
Mini was developed as part of Cal Poly's [compilers course](https://users.csc.calpoly.edu/~akeen/courses/csc431/). This assignment was completed as part of UNC's compilers course.