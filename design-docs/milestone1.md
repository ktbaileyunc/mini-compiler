# Milestone 1 write-up
Kate Bailey - 10/5/2026

## Symbol tables
Each program gets at least three symbol tables. The three top-level symbol tables are `global-defs` (for global variables), `function-defs` (for function declarations), and `struct-defs` (for struct type declarations). They could be empty depending on the program, e.g. if there are no struct declarations, `struct-defs` would be empty.

Each symbol table contains:
- a name (for printing)
- a parent (for the three top-level symbol tables, this is null)
- a data dictionary containing the relevant variables/declarations
- the function's return type (for function symbol tables)

Entries in the data dictionary have the symbol's name (a string) as a key and a `SymTabEntry` tuple as a value. The tuple contains:
- the symbol's type (a type_ast class object, e.g., an instance of `IntType`)
- the line number of the declaration
- for struct declarations: a list of fields
- for functions: a list of parameters
- for functions: a reference to the function AST object
  
### Scoping
I feel my approach to scoping is fairly intuitive. Global variables live in the `global-defs` symbol table, and local variables (including passed parameters) live in the respective function's symbol table. So, when visiting an expression, my code first scans the function's symbol table, then -- iff nothing is found -- scans the globals symbol table. So the code does not even consider variables that are out of scope, i.e., in other functions' symbol tables. The locals-then-globals ordering also permits locals to shadow globals.

## Design decisions
### Visitor
I use the visitor design pattern with the ANTLR-generated visitor. However, I added an additional type of visitor methods. The `get_x_type` methods return the type of the expression and they are invoked via the `get_type` dispatch method added to classes in `expression_ast.py`. The difference is that the get type methods **return the type** of the expression, whereas, in my implementation, the visit methods **return nothing**. Expressions are processed/checked with the `get_type` methods; statements and declarations are processed/checked with the `visit` methods.

The `get_type` methods do behave like the visit methods, in that they catch type errors. My code catches undeclared variables in `get_expression_type`, for example. `get_unary_expression_type` and `get_binary_expression_type` also catch type mismatches between operators and operands. However, when an error is caught, I have to be careful to not duplicate that error when control flow returns to the statement visitor. For instance, in `visit_assignment_statement`, if the target or source is undeclared, that will be raised in the `get_type` method. So when `visit_assignment_statement` sees that the "type" of the target is undeclared, it will silently return rather than raising another error.

I made this choice because expressions have a type but statements and declarations do not. I think this choice makes my code more readable: I often need to get the type of expressions when visiting statements (e.g., `visit_assignnment_statement` needs to check that the target and source have the same type). Calling `get_x_type` makes it clear that the method is returning a type.

### Errors
The semantic analysis visitor has a list of errors as a class attribute. Any time an error is encountered, an error-message string is appended to the list. Because `visit_program` visits declarations then functions in (roughly) source order, the errors are added in source order. Then the entire list is printed once semantic analysis concludes. The number of errors is just the length of the list.
`
### Roads not taken
Functions each have their own symbol table for local variables. Initially I tried to add a function symbol table for each function call. Not only is this unncessary, it did not work because of recursion! When my code encountereed a recursive function, it would keep adding function symbol tables forever, since there is no real control-flow analysis to determine when recursion terminates. Part of why I did this is because I thought the "parent" symbol table of a function should be the caller. However, that does not really matter for scoping, since the only in-scope variables are globals and locals.

Similarly, I tried to make a symbol table for each instance of a struct. This did not work because structs can be recursive, i.e., a field of a struct can be another instance of the struct.

Instead, I don't even have symbol tables for individual struct declarations. I just have a list of fields (along with their types) as part of each entry in the "struct-defs" symbol table. This setup makes it easier to type-check fields: Instead of going looking for a struct's individual symbol table, the code can simply find the struct name in the "struct-defs" symbol table, then look for the field in question in `fields`.


## Changes to AST files

As discussed above, I added `get_type` dispatch methods to classes in the `expression_ast` file.

I also added a new type to `type_ast`: `NotDeclaredType`. The `get_type` methods return `NotDeclaredType` when the variable in question is not declared or not in scope. Initially I had tried to return None in these cases, but I also return None when the variable is null type. So I added `NotDeclaredType` to disambiguate.

Finally I added `__repr__` magic methods to some of the classes in `type_ast` and `declaration_ast`. This makes it so I can print type and declaration objects directly when I'm pretty printing the symbol tables.

## AI use
I mainly used AI to ask about Python syntax and conventions, e.g., I asked it "what is the Pythonic way to instantiate a named tuple?" (answer: dataclass). I also used AI to debug the `get_field_type` function at a moment when I was very turned around (specifically, I had it walk me through the recursive control flow).

As a sort of experiment at the end, I gave it my whole semantic analysis file and asked it to find bugs (without explaining what I was trying to do or uploading any of the miniast classes...). AI did find a potential array-index bug in the `valid_return` function, which I fixed. Perhaps unsurprisingly, it was able to infer a lot about the intended behavior of the program!