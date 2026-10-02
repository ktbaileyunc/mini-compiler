from __future__ import annotations
from pprint import pprint
from miniast import mini_ast, program_ast, type_ast, statement_ast, expression_ast, lvalue_ast
from typing import Any
from dataclasses import dataclass

@dataclass
class SymTabEntry:
    type: type_ast.Type
    line_num: int
    func: bool

    def __repr__(self):
        return f"type: {self.type.accept(SemAnalysisASTVisitor())} | line num: {self.line_num} | func: {self.func}\n"

@dataclass
class SymTab:
    name: str
    parent: SymTab | None
    data: dict[str, SymTabEntry]

    def __repr__(self):
        return f"\nSymbol Table: {self.name}\nParent: {self.parent.name if self.parent is not None else 'none'}\nContents:\n{self.data}\n"

class SemAnalysisASTVisitor(mini_ast.ASTVisitor):
    errors: list[str] = []
    symtabs: list[SymTab] = []
    current: SymTab 

    def visit_program(self, program: program_ast.Program):
        global_symtab = SymTab(name="global", parent=None, data={})
        self.current = global_symtab

        self.symtabs.append(global_symtab)
        for decl in program.declarations:
            self.visit_declaration(decl)

        for tdecl in program.types: #structs
            self.visit_type_declaration(tdecl)

        for func in program.functions:
            self.visit_function(func) 

        # check main
        if ("main" not in global_symtab.data):
            self.errors.append(f"ERROR. main function not declared. #0")
        elif not global_symtab.data['main'].func:
            self.errors.append(f"ERROR. main is not declared as a function. #{global_symtab.data['main'].line_num}")
        elif not isinstance(global_symtab.data["main"].type, type_ast.IntType):
            self.errors.append(f"ERROR. main must return an int. #{global_symtab.data['main'].line_num}")

        #create symbol table for each defined function
        #symbol table for each struct?
        return self.symtabs, self.errors

    def visit_declaration(self, declaration: program_ast.Declaration) -> Any:
        """Visit a program_ast.Declaration node."""
        if declaration.name.id in self.current.data:
            self.errors.append(f"ERROR. {declaration.name.id} already declared on line {self.current.data[declaration.name.id].line_num}. #{declaration.linenum}")
        else:
            self.current.data[declaration.name.id] = SymTabEntry(declaration.type, declaration.linenum, func=False)

    def visit_type_declaration(self, type_declaration: program_ast.TypeDeclaration) -> Any:
        """Visit a program_ast.TypeDeclaration node."""
        pass

    def visit_function(self, function: program_ast.Function) -> Any:
        """Visit a program_ast.Function node."""
        #add func decl to global symtab
        if function.name.id in self.current.data:
            self.errors.append(f"ERROR. {function.name.id} already declared on line {self.current.data[function.name.id].line_num}. #{function.linenum}")
            return
        else:
            self.current.data[function.name.id] = SymTabEntry(function.ret_type, function.linenum, True)

        func_symtab = SymTab(function.name.id, parent=self.current, data={})
        self.symtabs.append(func_symtab)
        self.current = func_symtab

        for param in function.params:
            if self.current.name == "main":
                self.errors.append(f"ERROR. main cannot have any parameters. #{function.linenum}")
            self.visit_declaration(param)

        for local in function.locals:
            self.visit_declaration(local)

        for stmt in function.body:
            stmt.accept(self)

        #check that return stmt (last stmt) matches return type? or just make sure last stmt was a return stmt since will check return type when visiting return stmt
        self.current = func_symtab.parent
        pass


    def visit_int_type(self, int_type: type_ast.IntType) -> Any:
        """Visit a type_ast.IntType node."""
        return "int" #This is just for printing

    def visit_bool_type(self, bool_type: type_ast.BoolType) -> Any:
        """Visit a type_ast.BoolType node."""
        return "bool"

    def visit_struct_type(self, struct_type: type_ast.StructType) -> Any:
        """Visit a type_ast.StructType node."""
        return struct_type.name.id

    def visit_return_type_real(self, return_type_real: type_ast.ReturnTypeReal) -> Any:
        """Visit a type_ast.ReturnTypeReal"""
        pass

    def visit_return_type_void(self, return_type_void: type_ast.ReturnTypeVoid) -> Any:
        """Visit a type_ast.ReturnTypeVoid"""
        pass

    def visit_assignment_statement(self, assignment_statement: statement_ast.AssignmentStatement) -> Any:
        """Visit a statement_ast.AssignmentStatement node."""
        target_type = assignment_statement.target.get_type(self)
        source_type = assignment_statement.source.get_type(self)

        if isinstance(target_type, type_ast.NotDeclaredType) or isinstance(source_type, type_ast.NotDeclaredType):
            return #already caught when visiting expr

        if not target_type:
            self.errors.append(f"ERROR. target cannot be null. #{assignment_statement.linenum}")
        
        #only acceptable mismatch: null and struct
        elif not source_type:
            if not (isinstance(target_type,type_ast.StructType)):
                self.errors.append(f"ERROR. only structs can be assigned null. #{assignment_statement.linenum}")
            else:
                return
        #otherwise, types have to match
        elif type(target_type) != type(source_type):
            self.errors.append(f"ERROR. {source_type.accept(self)} cannot be assigned to {target_type.accept(self)}. #{assignment_statement.linenum}")


    def visit_block_statement(self, block_statement: statement_ast.BlockStatement) -> Any:
        """Visit a statement_ast.BlockStatement node."""
        for stmt in block_statement.statements:
            stmt.accept(self)
        
        return

    def visit_conditional_statement(self, conditional_statement: statement_ast.ConditionalStatement) -> Any:
        """Visit a statement_ast.ConditionalStatement node."""
        conditional_statement.guard.accept(self)
        conditional_statement.then_block.accept(self)
        conditional_statement.else_block.accept(self)

        if not isinstance(conditional_statement.guard.get_type(self), type_ast.BoolType):
            self.errors.append(f"ERROR. guard must be a boolean. #{conditional_statement.linenum}")
        
        return


    def visit_while_statement(self, while_statement: statement_ast.WhileStatement) -> Any:
        """Visit a statement_ast.WhileStatement node."""
        while_statement.guard.accept(self)
        while_statement.body.accept(self)
        if not isinstance(while_statement.guard.get_type(self), type_ast.BoolType):
            self.errors.append(f"ERROR. guard must be a boolean. #{while_statement.linenum}")

        return

    def visit_delete_statement(self, delete_statement: statement_ast.DeleteStatement) -> Any:
        """Visit a statement_ast.DeleteStatement node."""
        pass

    def visit_invocation_statement(self, invocation_statement: statement_ast.InvocationStatement) -> Any:
        """Visit a statement_ast.InvocationStatement node."""
        pass

    def visit_println_statement(self, println_statement: statement_ast.PrintLnStatement) -> Any:
        """Visit a statement_ast.PrintLnStatement node."""
        pass

    def visit_print_statement(self, print_statement: statement_ast.PrintStatement) -> Any:
        """Visit a statement_ast.PrintStatement node."""
        #print requires an integer argument
        arg_type = print_statement.expression.get_type(self)
        if not isinstance(arg_type, type_ast.IntType):
            self.errors.append(f"ERROR. print statement requires int argument. #{print_statement.linenum}")
        return

    def visit_return_empty_statement(self, return_empty_statement: statement_ast.ReturnEmptyStatement) -> Any:
        """Visit a statement_ast.ReturnEmptyStatement node."""
        pass

    def visit_return_statement(self, return_statement: statement_ast.ReturnStatement) -> Any:
        """Visit a statement_ast.ReturnStatement node."""
        pass

    def visit_dot_expression(self, dot_expression: expression_ast.DotExpression) -> Any:
        """Visit an expression_ast.DotExpression node"""
        pass

    def visit_false_expression(self, false_expression: expression_ast.FalseExpression) -> Any:
        """Visit an expression_ast.FalseExpression node."""
        pass

    def visit_true_expression(self, true_expression: expression_ast.TrueExpression) -> Any:
        """Visit an expression_ast.TrueExpression node."""
        pass

    def visit_identifier_expression(self, identifier_expression: expression_ast.IdentifierExpression) -> Any:
        """Visit an expression_ast.IdentifierExpression node."""
        pass

    def visit_new_expression(self, new_expression: expression_ast.NewExpression) -> Any:
        """Visit an expression_ast.NewExpression node."""
        pass

    def visit_null_expression(self, null_expression: expression_ast.NullExpression) -> Any:
        """Visit an expression_ast.NullExpression node."""
        pass

    def visit_read_expression(self, read_expression: expression_ast.ReadExpression) -> Any:
        """Visit an expression_ast.ReadExpression node."""
        pass

    def visit_integer_expression(self, integer_expression: expression_ast.IntegerExpression) -> Any:
        """Visit an expression_ast.IntegerExpression node."""
        pass

    def visit_invocation_expression(self, invocation_expression: expression_ast.InvocationExpression) -> Any:
        """Visit an expression_ast.InvocationExpression node."""
        pass

    def visit_unary_expression(self, unary_expression: expression_ast.UnaryExpression) -> Any:
        """Visit an expression_ast.UnaryExpression node."""
        operand_type = unary_expression.operand.get_type(self)
        operator_type = self.get_operator_type(unary_expression.operator)

        if isinstance(operand_type, type_ast.NotDeclaredType):
            return
        
        if operator_type and (type(operand_type) != type(operator_type)):
            self.errors.append(f"ERROR. {operand_type.accept(self)} can't be used with {unary_expression.operator.value}. #{unary_expression.linenum}")
        return

    def visit_binary_expression(self, binary_expression: expression_ast.BinaryExpression) -> Any:
        """Visit an expression_ast.BinaryExpression node."""
        left_type = binary_expression.left.get_type(self)
        right_type = binary_expression.right.get_type(self)
        op_type = self.get_operator_type(binary_expression.operator)

        if isinstance(left_type, type_ast.NotDeclaredType) or isinstance(right_type, type_ast.NotDeclaredType):
            return # no point type checking if one of the operands isn't declared
        
        # check that operand types match
        if left_type and right_type and (type(left_type) != type(right_type)):
            self.errors.append(f"ERROR. type mismatch in expression. #{binary_expression.linenum}")
        # check that operands type works with operator
        elif op_type and (type(left_type) != type(op_type)):
            self.errors.append(f"ERROR. {left_type.accept(self)} can't be used with {binary_expression.operator.value}. #{binary_expression.linenum}")
        # equality operators
        # we already checked if left and right types match
        elif not op_type:
            #can't be boolean
            if isinstance(left_type, type_ast.BoolType):
                self.errors.append(f"ERROR. bool can't be used with {binary_expression.operator.value}. #{binary_expression.linenum}")
            #if one side is null must be struct on other side
            elif not left_type and not isinstance(right_type, type_ast.StructType):
                self.errors.append(f"ERROR. null can't be compared to non-struct. #{binary_expression.linenum}")
            elif not right_type and not isinstance(left_type, type_ast.StructType):
                self.errors.append(f"ERROR. null can't be compared to non-struct. #{binary_expression.linenum}")
        return

    def visit_lvalue_dot(self, lvalue_dot: lvalue_ast.LValueDot) -> Any:
        """Visit a lvalue_ast.LValueDot node."""
        pass

    def visit_lvalue_id(self, lvalue_id: lvalue_ast.LValueID) -> Any:
        """Visit a lvalue_ast.LValueID node."""
        pass

    def get_identifier_type(self, identifier: expression_ast.IdentifierExpression) -> Any:
        #todo: structure type must be defined
        if identifier.id in self.current.data:
            return self.current.data[identifier.id].type
        elif self.current.parent and identifier.id in self.current.parent.data:
            return self.current.parent.data[identifier.id].type
        else:
            self.errors.append(f"ERROR. {identifier.id} not declared or not in scope. #{identifier.linenum}")
            return type_ast.NotDeclaredType()

    def get_function_invocation_type(self, function: expression_ast.InvocationExpression) -> Any:
        return self.get_identifier_type(function.name)

    def get_binary_expression_type(self, expression: expression_ast.BinaryExpression) -> Any:
        match expression.operator:
            case expression_ast.Operator.TIMES:
                return type_ast.IntType()
            case expression_ast.Operator.MINUS:
                return type_ast.IntType()
            case expression_ast.Operator.PLUS:
                return type_ast.IntType()
            case expression_ast.Operator.LT:
                return type_ast.BoolType()
            case expression_ast.Operator.LE:
                return type_ast.BoolType()
            case expression_ast.Operator.GT:
                return type_ast.BoolType()
            case expression_ast.Operator.GE:
                return type_ast.BoolType()
            case expression_ast.Operator.EQ:
                return type_ast.BoolType()
            case expression_ast.Operator.NE:
                return type_ast.BoolType()
            case expression_ast.Operator.AND:
                return type_ast.BoolType()
            case expression_ast.Operator.OR:
                return type_ast.BoolType()
            case _:
                return None

    def get_unary_expression_type(self, expression: expression_ast.UnaryExpression) -> Any:
        #options: - or !
        #operand/operator type match check should happen in visit method. so don't need to confirm here.
        match expression.operator:
            case expression_ast.Operator.NOT:
                return type_ast.BoolType()
            case expression_ast.Operator.MINUS:
               return type_ast.IntType() 
            case _:
                return None

    def get_dot_expression_type(self, expression: expression_ast.DotExpression) -> Any:
        pass

    def get_operator_type(self, op: expression_ast.Operator):
        match op:
            case expression_ast.Operator.TIMES:
                return type_ast.IntType()
            case expression_ast.Operator.MINUS:
                return type_ast.IntType()
            case expression_ast.Operator.PLUS:
                return type_ast.IntType()
            case expression_ast.Operator.LT:
                return type_ast.IntType()
            case expression_ast.Operator.LE:
                return type_ast.IntType()
            case expression_ast.Operator.GT:
                return type_ast.IntType()
            case expression_ast.Operator.GE:
                return type_ast.IntType()
            case expression_ast.Operator.AND:
                return type_ast.BoolType()
            case expression_ast.Operator.OR:
                return type_ast.BoolType()
            case expression_ast.Operator.NOT:
                return type_ast.BoolType()
            case _: # eq and neq can take whatever type
                return None

    def get_lvalue_type(self, lvalue: lvalue_ast.LValueID):
        return lvalue.id.get_type(self)

    def get_lvalue_dot_type(self, lvalue: lvalue_ast.LValueDot):
        return lvalue.id.get_type(self)

    def get_new_expression_type(self, new_expression: expression_ast.NewExpression):
        #check if structure type is defined in get id type method?
        return new_expression.id.get_type(self)
    