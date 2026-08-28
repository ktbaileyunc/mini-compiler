from miniast import mini_ast, program_ast, type_ast, statement_ast, expression_ast, lvalue_ast

class PPASTVisitor(mini_ast.ASTVisitor):
    """Print the AST using indentation to show its structure."""

    def visit_program(self, program: program_ast.Program, indent=0):
        """To help you get started, this is my implementation of the visit_program() function.
        You don't have to use this code or even pretty print using indentation. 
        You could do something entirely different and prettier! 
        You could build a graphviz graph which would be beautiful!"""
        program_str = "Type (Struct) Declarations:\n"
        for tdecls in program.types:
            program_str += str(self.visit_type_declaration(tdecls, indent+1))
        program_str += "Declarations:\n"
        for decls in program.declarations:
            program_str += str(self.visit_declaration(decls, indent+1))
        program_str += "\nFunctions:\n"
        for funcs in program.functions:
            program_str += str(self.visit_function(funcs, indent+1))
        return program_str

    def visit_declaration(self, declaration: program_ast.Declaration, indent):
        # return str(declaration.name)
        pass

# for an eg Declaration where there is multiple kinds of declarations you can call accept which is a class method and then that calls the appropriate visit_ method in the visitor

    def visit_type_declaration(self, type_declaration: program_ast.TypeDeclaration, indent):
        # return str(type_declaration.fields)
        pass

    def visit_function(self, function: program_ast.Function, indent):
        # return str(function)
        pass
   
    def visit_type(self, type_: type_ast.Type, indent):
        pass

    def visit_int_type(self, int_type: type_ast.IntType, indent):
        pass

    def visit_bool_type(self, bool_type: type_ast.BoolType, indent):
        pass

    def visit_struct_type(self, struct_type: type_ast.StructType, indent):
        pass
    
    def visit_return_type_real(self, return_type_real: type_ast.ReturnTypeReal, indent):
        pass
    
    def visit_return_type_void(self, return_type_void, indent) -> mini_ast.Any:
        pass

    def visit_statement(self, statement: statement_ast.Statement, indent):
        pass
        
    def visit_assignment_statement(self, assignment_statement: statement_ast.AssignmentStatement, indent):
        pass

    def visit_conditional_statement(self, conditional_statement: statement_ast.ConditionalStatement, indent):
        pass

    def visit_block_statement(self, block_statement: statement_ast.BlockStatement, indent):
        pass

    def visit_while_statement(self, while_statement: statement_ast.WhileStatement, indent):
        pass

    def visit_delete_statement(self, delete_statement: statement_ast.DeleteStatement, indent):
        pass

    def visit_invocation_statement(self, invocation_statement: statement_ast.InvocationStatement, indent):
        pass

    def visit_println_statement(self, println_statement: statement_ast.PrintLnStatement, indent):
        pass

    def visit_print_statement(self, print_statement: statement_ast.PrintStatement, indent):
        pass

    def visit_return_empty_statement(self, return_empty_statement: statement_ast.ReturnEmptyStatement, indent):
        pass

    def visit_return_statement(self, return_statement: statement_ast.ReturnStatement, indent):
        pass

    def visit_expression(self, expression: expression_ast.Expression, indent):
        pass

    def visit_dot_expression(self, dot_expression: expression_ast.DotExpression, indent):
        pass

    def visit_false_expression(self, false_expression: expression_ast.FalseExpression, indent):
        pass

    def visit_true_expression(self, true_expression: expression_ast.TrueExpression, indent):
        pass

    def visit_identifier_expression(self, identifier_expression: expression_ast.IdentifierExpression, indent):
        pass

    def visit_new_expression(self, new_expression: expression_ast.NewExpression, indent):
        pass

    def visit_null_expression(self, null_expression: expression_ast.NullExpression, indent):
        pass

    def visit_read_expression(self, read_expression: expression_ast.ReadExpression, indent):
        pass

    def visit_integer_expression(self, integer_expression: expression_ast.IntegerExpression, indent):
        pass

    def visit_invocation_expression(self, invocation_expression: expression_ast.InvocationExpression, indent):
        pass

    def visit_unary_expression(self, unary_expression: expression_ast.UnaryExpression, indent):
        pass

    def visit_binary_expression(self, binary_expression: expression_ast.BinaryExpression, indent):
        pass

    def visit_lvalue(self, lvalue: lvalue_ast.LValue, indent):
        pass
        
    def visit_lvalue_dot(self, lvalue_dot: lvalue_ast.LValueDot, indent):
        pass

    def visit_lvalue_id(self, lvalue_id: lvalue_ast.LValueID, indent):
        pass

    
