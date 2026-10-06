# Milestone 0 write-up
Kate Bailey; 8/29/26

## Pretty printer
My code pretty prints the AST as a tree. I hope the result is easy to read, but for completeness: **Indentation** indicates child elements (e.g., list of local variables) and node fields (e.g., function return type). **Colors** indicate the category of object: green for statements, cyan for literals, and blue/purple for identifiers (I don't know if the colors will work on non-unix machines). Line numbers are in gray and surrounded by square brackets, e.g., [42].

Pretty-printing is turned on with the `-p` or `-prettyprint` flag for `mini_compiler.py`.

## Design decisions
Code structure: My code uses the visitor design pattern discussed in class.

Verbosity: I tried to be faithful to the actual code-representation of each node in the AST, even when that meant adding more lines to the pretty-printed tree. For example, it would have been more concise and readable to print "Return: 0" instead of "Return \n ↳ Expression: 0". However, the latter is closer to the structure of `ReturnStatement` objects (which have a field for the `Expression` being returned). I hope that having a close mirror of the real AST will help with future debugging.

Indentation: I use indentation to show parent/child relationships and to enhance readability. Originally I planned to have an indent argument for each visitor method, but I would have needed to modify the accept methods too, and I didn't want to modify the miniast classes. Instead of passing the indentation as an argument, I have a class-wide field (`PPASTVisitor.prefix`) to keep track of the current indentation. The `prefix_in()` and `prefix_out()` methods increase and decrease the indentation; so my code calls `prefix_in()` before starting to print child elements, then calls `prefix_out()` when that's done. `prefix` is just a string, so it can be appended to the front of each line.

## Compiler driver so far
So far, `mini_compiler.py` parses the input file and (optionally) pretty prints the AST. I am managing runtime arguments with argparse from the standard library. There is a required positional argument for the input filename, and two optional flags, for pretty printing (`-p`) and help (`-h`, provided by argparse). Eventually I would want to separate the functionality out of `main` and into separate functions, but I think having most things in `main` is fine for now, since it's not doing much.

## Files edited
I edited `mini_ast_visitor.py` and `mini_compiler.py`. I decided against changing any of the given miniast classes, mostly to maximize compatibility with future milestones.
