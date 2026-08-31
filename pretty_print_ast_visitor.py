from miniast import mini_ast, program_ast, type_ast, statement_ast, expression_ast, lvalue_ast

class PPASTVisitor(mini_ast.ASTVisitor):
    """Print the AST using indentation to show its structure."""

    prefix: str = ""
    CHILD_STR: str = "✿ "
    CAT_STR: str = "↳ "

    def visit_program(self, program: program_ast.Program, indent=0):
        """To help you get started, this is my implementation of the visit_program() function.
        You don't have to use this code or even pretty print using indentation. 
        You could do something entirely different and prettier! 
        You could build a graphviz graph which would be beautiful!"""
        program_str = self.fmt_header("\nTypes\n")
        if len(program.types) == 0:
            program_str += "No type declarations.\n"
        else:
            for tdecls in program.types:
                program_str += str(self.visit_type_declaration(tdecls, indent+1))

        program_str += self.fmt_header("\nDeclarations\n")
        if len(program.declarations) == 0:
            program_str += "No variable declarations.\n"
        else: 
            for decls in program.declarations:
                program_str += str(self.visit_declaration(decls, indent+1))

        program_str += self.fmt_header("\nFunctions\n")
        if len(program.functions) == 0:
            program_str += "No functions.\n"
        else:
            for funcs in program.functions:
                program_str += str(self.visit_function(funcs, indent+1))

        return program_str

    def visit_declaration(self, declaration: program_ast.Declaration, indent=0):
        declaration_str = self.prefix + self.CHILD_STR
        self.prefix_in()
        declaration_str += f"{declaration.type.accept(self)} {declaration.name.accept(self)} {self.fmt_line(declaration.linenum)}\n"
        self.prefix_out()
        return declaration_str

    def visit_type_declaration(self, type_declaration: program_ast.TypeDeclaration, indent=0):
        # Type/struct name
        type_declaration_str = self.prefix + self.CHILD_STR
        type_declaration_str += f"struct {type_declaration.name.accept(self)} {self.fmt_line(type_declaration.linenum)} \n"

        # Fields
        self.prefix_in()
        type_declaration_str += self.prefix + self.CAT_STR + "Fields:\n"
        self.prefix_in()
        for field in type_declaration.fields:
            type_declaration_str += field.accept(self)
        self.prefix_out()
        self.prefix_out()

        return type_declaration_str

    def visit_function(self, function: program_ast.Function, indent=0):
        # Function name
        function_str = self.prefix + self.CHILD_STR
        function_str += f"{self.fmt_func(function.name.accept(self))} {self.fmt_line(function.linenum)}\n"

        # Parameters
        self.prefix_in()
        function_str += self.prefix + self.CAT_STR + "Parameters:"
        function_str += (" None\n" if len(function.params) == 0 else"\n")

        ## List parameters
        self.prefix_in()
        for param in function.params:
            function_str += f"{self.prefix}{self.CHILD_STR}{param.type.accept(self)} {param.name.accept(self)}\n"
        self.prefix_out()

        # Return type (no prefix stuff b/c no children)
        function_str += self.prefix + self.CAT_STR + "Return type: "
        function_str += function.ret_type.accept(self) + "\n"

        # Local vars
        function_str += self.prefix + self.CAT_STR + "Local variables:"
        function_str += (" None\n" if len(function.locals) == 0 else"\n")

        ## List locals
        self.prefix_in()
        for local in function.locals:
            function_str += f"{self.prefix}{self.CHILD_STR}{local.type.accept(self)} {local.name.accept(self)}\n"
        self.prefix_out()

        # Body
        function_str += self.prefix + self.CAT_STR + "Body:"
        function_str += (" Empty\n" if len(function.body) == 0 else"\n")

        ##List statements
        self.prefix_in()
        for stmt in function.body:
            function_str += f"{self.prefix}{self.CHILD_STR}{stmt.accept(self)}\n"
        self.prefix_out()

        self.prefix_out()
        return function_str
        pass

   
    def visit_type(self, type_: type_ast.Type, indent=0):
        return "weird type"

    def visit_int_type(self, int_type: type_ast.IntType, indent=0):
        return "int"

    def visit_bool_type(self, bool_type: type_ast.BoolType, indent=0):
        return "bool"

    def visit_struct_type(self, struct_type: type_ast.StructType, indent=0):
        return "struct " + struct_type.name.id
    
    def visit_return_type_real(self, return_type_real: type_ast.ReturnTypeReal, indent=0):
        return return_type_real.type_.accept(self)
    
    def visit_return_type_void(self, return_type_void, indent=0) -> mini_ast.Any:
        return "void"

    def visit_statement(self, statement: statement_ast.Statement, indent=0):
        return "weird statement"
        
    def visit_assignment_statement(self, assignment_statement: statement_ast.AssignmentStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Assignment")} " + self.fmt_line(assignment_statement.linenum) + "\n"
        self.prefix_in()
        stmt_str += self.prefix + self.CAT_STR + "Target: " + assignment_statement.target.accept(self) + "\n"
        stmt_str += self.prefix + self.CAT_STR + "Source: " + assignment_statement.source.accept(self)
        self.prefix_out()
        return stmt_str
        pass

    def visit_conditional_statement(self, conditional_statement: statement_ast.ConditionalStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Conditional")} " + self.fmt_line(conditional_statement.linenum) + "\n"
        self.prefix_in()
        stmt_str += self.prefix + self.CAT_STR + "Guard: " + conditional_statement.guard.accept(self) + "\n"
        stmt_str += self.prefix + self.CAT_STR + "Then-block: " + conditional_statement.then_block.accept(self) + "\n"
        if conditional_statement.else_block.linenum == -1:
            stmt_str += self.prefix + self.CAT_STR + "Else-block: None" 
        else:
            stmt_str += self.prefix + self.CAT_STR + "Else-block: " + conditional_statement.else_block.accept(self) 
        self.prefix_out()
        return stmt_str
        pass

    def visit_block_statement(self, block_statement: statement_ast.BlockStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Block")} " + self.fmt_line(block_statement.linenum) + "\n"
        self.prefix_in()
        stmt_str += self.prefix + self.CAT_STR + "Statements: \n"
        self.prefix_in()
        for stmt in block_statement.statements:
            stmt_str += self.prefix + self.CHILD_STR + stmt.accept(self) + "\n"
        if len(block_statement.statements) > 0:
            stmt_str = stmt_str[:-1]
        self.prefix_out()
        self.prefix_out()
        return stmt_str

    def visit_while_statement(self, while_statement: statement_ast.WhileStatement, indent=0):
        stmt_str = f"{self.fmt_statement("While")} " + self.fmt_line(while_statement.linenum) + "\n"
        self.prefix_in()
        stmt_str += self.prefix + self.CAT_STR + "Guard: " + while_statement.guard.accept(self) + "\n"
        stmt_str += self.prefix + self.CAT_STR + "Body: " + while_statement.body.accept(self)
        self.prefix_out()
        return stmt_str

    def visit_delete_statement(self, delete_statement: statement_ast.DeleteStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Delete")} " + self.fmt_line(delete_statement.linenum) + "\n"
        self.prefix_in()
        stmt_str += self.prefix + self.CAT_STR + "Expression: " + delete_statement.expression.accept(self)
        self.prefix_out()
        
        return stmt_str
        pass

    def visit_invocation_statement(self, invocation_statement: statement_ast.InvocationStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Invocation")}: " +invocation_statement.expression.accept(self)
        return stmt_str
        pass

    def visit_println_statement(self, println_statement: statement_ast.PrintLnStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Println")} " + self.fmt_line(println_statement.linenum) + "\n"
        self.prefix_in()
        stmt_str += self.prefix + self.CAT_STR + "Expression: " + println_statement.expression.accept(self)
        self.prefix_out()
        return stmt_str
        pass

    def visit_print_statement(self, print_statement: statement_ast.PrintStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Print")} " + self.fmt_line(print_statement.linenum) + "\n"
        self.prefix_in()
        stmt_str += self.prefix + self.CAT_STR + "Expression: " + print_statement.expression.accept(self)
        self.prefix_out()
        return stmt_str
        pass

    def visit_return_empty_statement(self, return_empty_statement: statement_ast.ReturnEmptyStatement, indent=0):
        stmt_str = f"{self.fmt_statement("Return")}: None " + self.fmt_line(return_empty_statement.linenum)
        
        return stmt_str

    def visit_return_statement(self, return_statement: statement_ast.ReturnStatement, indent=0):
        if return_statement.expression == None:
            stmt_str = self.visit_return_empty_statement(return_statement)
        else: 
            stmt_str = f"{self.fmt_statement("Return")} " + self.fmt_line(return_statement.linenum) + "\n"
            self.prefix_in()
            stmt_str += self.prefix + self.CAT_STR + "Expression: " + return_statement.expression.accept(self)
            self.prefix_out()
        return stmt_str

    def visit_expression(self, expression: expression_ast.Expression, indent=0):
        return "weird expression"
    
    def visit_dot_expression(self, dot_expression: expression_ast.DotExpression, indent=0):
        dot_str = "Dot expression\n"
        self.prefix_in()
        dot_str += self.prefix + self.CAT_STR + "Left: " + dot_expression.left.accept(self) + "\n"
        dot_str += self.prefix + self.CAT_STR + "ID: " + dot_expression.id.accept(self)
        self.prefix_out()
        return dot_str

    def visit_false_expression(self, false_expression: expression_ast.FalseExpression, indent=0):
        return self.fmt_literal("false")

    def visit_true_expression(self, true_expression: expression_ast.TrueExpression, indent=0):
        return self.fmt_literal("true")

    def visit_identifier_expression(self, identifier_expression: expression_ast.IdentifierExpression, indent=0):
        return self.fmt_id(identifier_expression.id)
    
    def visit_new_expression(self, new_expression: expression_ast.NewExpression, indent=0):
        new_str = "New " + new_expression.id.accept(self)
        return new_str

    def visit_null_expression(self, null_expression: expression_ast.NullExpression, indent=0):
        return self.fmt_literal("null")

    def visit_read_expression(self, read_expression: expression_ast.ReadExpression, indent=0):
        return "Read from stdin"

    def visit_integer_expression(self, integer_expression: expression_ast.IntegerExpression, indent=0):
        return self.fmt_literal(f"{integer_expression.value}")

    def visit_invocation_expression(self, invocation_expression: expression_ast.InvocationExpression, indent=0):
        invocation_str = f"Invocation {self.fmt_line(invocation_expression.linenum)}\n"
        self.prefix_in()
        invocation_str += self.prefix + self.CAT_STR + "Function: " + invocation_expression.name.accept(self) + "\n"
        invocation_str += self.prefix + self.CAT_STR + "Arguments: "
        invocation_str += (" none\n" if len(invocation_expression.arguments) == 0 else"\n")
        self.prefix_in()
        for arg in invocation_expression.arguments:
                invocation_str += self.prefix + self.CHILD_STR + arg.accept(self) + "\n"
        if len(invocation_expression.arguments) > 0:
            invocation_str = invocation_str[:-1] #delete last newline
        self.prefix_out()
        self.prefix_out()
        return invocation_str

    def visit_unary_expression(self, unary_expression: expression_ast.UnaryExpression, indent=0):
        expr_str = "Unary expression\n"
        self.prefix_in()
        expr_str += self.prefix + self.CAT_STR + f"Operator: {unary_expression.operator.name} ({unary_expression.operator.value})\n"
        expr_str += self.prefix + self.CAT_STR + "Operand: " + unary_expression.operand.accept(self) 
        self.prefix_out()
        return expr_str

    def visit_binary_expression(self, binary_expression: expression_ast.BinaryExpression, indent=0):
        # expr_str = f"Binary expression ({left_str} {binary_expression.operator.value} {right_str}) \n"
        expr_str = "Binary expression\n"

        self.prefix_in()
        expr_str += self.prefix + self.CAT_STR + "Left: " + binary_expression.left.accept(self) + "\n"
        expr_str += self.prefix + self.CAT_STR + f"Operator: {binary_expression.operator.name} ({binary_expression.operator.value})" + "\n"
        expr_str += self.prefix + self.CAT_STR + "Right: " + binary_expression.right.accept(self) 
        
        self.prefix_out()
        return expr_str

    def visit_lvalue(self, lvalue: lvalue_ast.LValue, indent=0):
        return "Lvalue"
        
    def visit_lvalue_dot(self, lvalue_dot: lvalue_ast.LValueDot, indent=0):
        return lvalue_dot.id.accept(self)

    def visit_lvalue_id(self, lvalue_id: lvalue_ast.LValueID, indent=0):
        return lvalue_id.id.accept(self)

    # Helper functions for printing
    def prefix_in(self):
        self.prefix += "    "

    def prefix_out(self):
        self.prefix = self.prefix[:-4]

    def fmt_line(self, num):
        GRAY: str = "\033[90m"
        return f"{GRAY}[{num}]\033[00m"

    def fmt_header(self, s):
        UNDERLINE: str = "\033[4m"
        return UNDERLINE + s + "\033[00m"

    def fmt_func(self, s):
        BOLD: str = "\033[1m"
        return BOLD + s + "\033[00m"

    def fmt_id(self, s):
        BLUE: str = "\033[94m"
        return BLUE + s + "\033[00m"

    def fmt_literal(self, s):
        BOLDCYAN: str = "\033[1;36m"
        return BOLDCYAN + s + "\033[00m"

    def fmt_statement(self, s):
        GREEN: str = "\033[32m"
        return GREEN + s + "\033[00m"