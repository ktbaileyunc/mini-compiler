from __future__ import annotations
from pprint import pprint
from miniast import mini_ast, program_ast, type_ast, statement_ast, expression_ast, lvalue_ast
from typing import Any
from dataclasses import dataclass

@dataclass
class SymTabEntry:
    type: type_ast.Type
    line_num: int
    fields: list[program_ast.Declaration] | None = None
    params: list[program_ast.Declaration] | None = None
    function: program_ast.Function | None = None
    written: bool = False
    # inst_fields: SymTab | None = None
    # undeclared_field: bool = False

    def __repr__(self):
        return f"type: {self.type} | line num: {self.line_num}{f' | fields: {self.fields}' if self.fields else ''}{f' | params: {self.params}' if self.params != None else ''}\n"

@dataclass
class SymTab:
    name: str
    parent: SymTab | None
    data: dict[str, SymTabEntry] 
    # struct_namespace: bool = False
    expected_return_type: type_ast.ReturnType | None = None

    def __repr__(self):
        return f"\nSymbol Table: {self.name}\nParent: {self.parent.name if self.parent is not None else 'none'}\nReturn type: {self.expected_return_type if self.expected_return_type else 'n/a'}\nContents:\n{self.data}\n"

class SemAnalysisASTVisitor(mini_ast.ASTVisitor):
    errors: list[str] = []
    symtabs: list[SymTab] = []
    current: SymTab = None
    global_symtab: SymTab = None

    def visit_program(self, program: program_ast.Program):
        global_symtab = SymTab(name="global", parent=None, data={})
        self.global_symtab = global_symtab
        self.current = global_symtab

        self.symtabs.append(global_symtab)
        for tdecl in program.types: #structs
            self.visit_type_declaration(tdecl)
        
        for decl in program.declarations:
            self.visit_declaration(decl)

        for func in program.functions:
            self.visit_function(func) 

        for func in program.functions:
            self.analyze_function(func)
        # check main
        # if ("main" not in self.current.data):
        #     self.errors.append(f"ERROR. main function not declared. #0")
        if "main" not in global_symtab.data:
            self.errors.append(f"ERROR. main function not declared. #0")
        elif not self.current.data['main'].function:
            self.errors.append(f"ERROR. main is not declared as a function. #{self.current.data['main'].line_num}")
        elif not isinstance(self.current.data["main"].type, type_ast.IntType):
            self.errors.append(f"ERROR. main must return an int. #{self.current.data['main'].line_num}")

        return self.symtabs, self.errors

    def analyze_function(self, function: program_ast.Function):
        func_symtab = SymTab(function.name.id,parent=self.global_symtab,data={},expected_return_type=function.ret_type)
        self.symtabs.append(func_symtab)
        self.current = func_symtab

        if function.name.id == 'main' and function.params:
            self.errors.append(f"ERROR. main cannot have any parameters. #{function.linenum}")

        for param in function.params:
            if param.name.id not in self.current.data:
                self.visit_declaration(param)

        for local in function.locals:
            self.visit_declaration(local)

        for stmt in function.body:
            stmt.accept(self)

        last_stmt = function.body[-1]
        if not isinstance(self.current.expected_return_type,type_ast.ReturnTypeVoid):
            if not self.valid_return(last_stmt):
                self.errors.append(f"ERROR. function does not return. #{function.linenum}")

        self.current = self.global_symtab

    def visit_declaration(self, declaration: program_ast.Declaration) -> Any:
        """Visit a program_ast.Declaration node."""
        if declaration.name.id in self.current.data:
            self.errors.append(f"ERROR. {declaration.name.id} already declared on line {self.current.data[declaration.name.id].line_num}. #{declaration.linenum}")
        else:
            if isinstance(declaration.type, type_ast.StructType):
                # print("it is a struct type")
                struct_loc = self.valid_struct_type(declaration)
                if struct_loc:
                    #create new symtab for declared struct
                    # struct_symtab = SymTab(name=declaration.name.id,parent=self.current,data={},struct_namespace=True)
                    # self.symtabs.append(struct_symtab)

                    # #add variable to current symtab
                    self.current.data[declaration.name.id] = SymTabEntry(declaration.type,  declaration.linenum)

                    # #add fields to new symtab
                    # for field, decl in struct_loc.data[declaration.type.name.id].fields.items():
                    #     struct_symtab.data[field] = SymTabEntry(decl.type, decl.type.accept(self),line_num=decl.linenum)
                    pass
            else:
                self.current.data[declaration.name.id] = SymTabEntry(declaration.type, declaration.linenum)


    def valid_struct_type(self, declaration: program_ast.Declaration):
        # print("what!!")
        # print(declaration.type,declaration.name.id)

        if declaration.type.name.id not in self.global_symtab.data:
            self.errors.append(f"ERROR. struct type {declaration.type.name.id} has not been declared in parent. #{declaration.linenum}")
            return None
        if self.global_symtab.data[declaration.type.name.id].line_num > declaration.linenum:
            self.errors.append(f"ERROR. must declare struct type before declaring struct instance. #{declaration.linenum}")
            return None
        else:
            return self.global_symtab

        #struct declararions have to be in global....
        # found_symtab = self.current
        
        # if declaration.type.name.id not in self.current.data:
        #     if self.current.parent:
        #         if declaration.type.name.id not in self.current.parent.data:
        #             self.errors.append(f"ERROR. struct type {declaration.type.name.id} has not been declared in parent. #{declaration.linenum}")
        #             return None
        #         else:
        #             found_symtab = self.current.parent
        #     else:
        #         self.errors.append(f"ERROR. struct type {declaration.type.name.id} has not been declared. #{declaration.linenum}")
        #         return None

        # if found_symtab.data[declaration.type.name.id].line_num > declaration.linenum:
        #     self.errors.append(f"ERROR. must declare struct type before declaring struct instance. #{declaration.linenum}")
        #     return None
        # else:
        #     return found_symtab

    def visit_type_declaration(self, type_declaration: program_ast.TypeDeclaration) -> Any:
        """Visit a program_ast.TypeDeclaration node."""
        if type_declaration.name.id in self.current.data:
            self.errors.append(f"ERROR. {type_declaration.name.id} already declared on line {self.current.data[type_declaration.name.id].line_num}. #{type_declaration.linenum}")
        else:
            self.current.data[type_declaration.name.id] = SymTabEntry(
                type=type_ast.StructType(linenum=type_declaration.linenum,
                name=type_declaration.name),
                line_num=type_declaration.linenum,
                fields=[])

            #add fields to symbol table entry
            for field in type_declaration.fields:
                if field.name.id in [f.name.id for f in self.current.data[type_declaration.name.id].fields]:
                    self.errors.append(f"ERROR. {field.name.id} in {type_declaration.name.id} already declared. #{field.linenum}")
                else:
                    #typecheck fields (primitive or prev declared struct)
                    if isinstance(field.type,type_ast.BoolType) or isinstance(field.type,type_ast.IntType):
                        pass
                    elif isinstance(field.type,type_ast.StructType):
                        if field.type.name.id not in self.global_symtab.data:
                            self.errors.append(f"ERROR. struct type {field.type.name.id} has not been declared. #{field.linenum}")
                        elif self.global_symtab.data[field.type.name.id].fields is None:
                            self.errors.append(f"ERROR. {field.type.name.id} is not a declared as struct. #{field.linenum}")
                        elif self.global_symtab.data[field.type.name.id].line_num > field.linenum:
                            self.errors.append(f"ERROR. struct type {field.type.name.id} declared below use. #{field.linenum}")
                    self.current.data[type_declaration.name.id].fields.append(field)
        pass

    def visit_function(self, function: program_ast.Function) -> Any:
        """Visit a program_ast.Function node."""
        #add func decl to global symtab
        if function.name.id in self.current.data:
            self.errors.append(f"ERROR. {function.name.id} already declared on line {self.current.data[function.name.id].line_num}. #{function.linenum}")
            return
        
        self.current.data[function.name.id] = SymTabEntry(function.ret_type, function.linenum,params=[],function=function)

        for param in function.params:
            if param.name.id in [p.name.id for p in self.current.data[function.name.id].params]:
                self.errors.append(f"ERROR. duplicate parameter {param.name.id} in {function.name.id}. #{param.linenum}")
            else:
                #add to params dict
                self.current.data[function.name.id].params.append(param)

    def valid_return(self, statement: statement_ast.Statement):
        match statement:
            case statement_ast.ReturnStatement():
                return True
            case statement_ast.ReturnEmptyStatement():
                return True
            case statement_ast.WhileStatement():
                return self.valid_return(statement.body)
            case statement_ast.ConditionalStatement():
                if statement.else_block.linenum == -1:
                    #no else block
                    return self.valid_return(statement.then_block.statements[-1])
                else:
                    return self.valid_return(statement.then_block.statements[-1]) and self.valid_return(statement.else_block.statements[-1])
            case statement_ast.BlockStatement():
                return self.valid_return(statement.statements[-1])
            case _:
                return False
            
    def block_returns(self, block_statement: statement_ast.BlockStatement):
        match block_statement.statements[-1]:
            case statement_ast.ReturnStatement():
                return True
            case statement_ast.ReturnEmptyStatement():
                return True
            case statement_ast.WhileStatement():
                return self.block_returns(block_statement.statements[-1].body)
            case statement_ast.ConditionalStatement():
                if block_statement.statements[-1].else_block.linenum == -1:
                    #no else block
                    return self.block_returns(block_statement.statements[-1].then_block)
                else:
                    return self.block_returns(block_statement.statements[-1].then_block) and self.block_returns(block_statement.statements[-1].else_block)
            case _:
                return False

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
        # print("target type",target_type,assignment_statement.linenum)
        source_type = assignment_statement.source.get_type(self)
        # print("source type",source_type,assignment_statement.linenum)
        # print(type(assignment_statement.source), source_type)
        if isinstance(target_type, type_ast.NotDeclaredType) or isinstance(source_type, type_ast.NotDeclaredType):
            return #already caught when visiting expr

        if not target_type:
            self.errors.append(f"ERROR. target cannot be null. #{assignment_statement.linenum}")
        
        #only acceptable mismatch: null and struct
        elif not source_type:
            if not (isinstance(target_type,type_ast.StructType)):
                self.errors.append(f"ERROR. only structs can be assigned null. #{assignment_statement.linenum}")
            else:
                return #null assigned to struct, that is fine, and we dont need to check that types match
        #otherwise, types have to match
        elif not self.check_type_equality(target_type,source_type):
            self.errors.append(f"ERROR. {source_type.accept(self)} cannot be assigned to {target_type.accept(self)}. #{assignment_statement.linenum}")


    def visit_block_statement(self, block_statement: statement_ast.BlockStatement) -> Any:
        """Visit a statement_ast.BlockStatement node."""
        for stmt in block_statement.statements:
            stmt.accept(self)
        
        return

    def visit_conditional_statement(self, conditional_statement: statement_ast.ConditionalStatement) -> Any:
        """Visit a statement_ast.ConditionalStatement node."""
        # conditional_statement.guard.accept(self)
        conditional_statement.then_block.accept(self)
        conditional_statement.else_block.accept(self)

        if not isinstance(conditional_statement.guard.get_type(self), type_ast.BoolType):
            self.errors.append(f"ERROR. guard must be a boolean. #{conditional_statement.linenum}")
        
        return


    def visit_while_statement(self, while_statement: statement_ast.WhileStatement) -> Any:
        """Visit a statement_ast.WhileStatement node."""
        # while_statement.guard.accept(self)
        while_statement.body.accept(self)
        if not isinstance(while_statement.guard.get_type(self), type_ast.BoolType):
            self.errors.append(f"ERROR. guard must be a boolean. #{while_statement.linenum}")

        return

    def visit_delete_statement(self, delete_statement: statement_ast.DeleteStatement) -> Any:
        """Visit a statement_ast.DeleteStatement node."""
        #find expression
        expr_type = delete_statement.expression.get_type(self)
        if isinstance(expr_type,type_ast.NotDeclaredType):
            return
        elif not isinstance(expr_type, type_ast.StructType):
            self.errors.append(f"ERROR. delete can only take a struct. #{delete_statement.linenum}")

    def visit_invocation_statement(self, invocation_statement: statement_ast.InvocationStatement) -> Any:
        """Visit a statement_ast.InvocationStatement node."""
        #delegate error checking to visit_invocation_expression?
        self.visit_invocation_expression(invocation_statement.expression)

    def visit_println_statement(self, println_statement: statement_ast.PrintLnStatement) -> Any:
        """Visit a statement_ast.PrintLnStatement node."""
        arg_type = println_statement.expression.get_type(self)

    def visit_print_statement(self, print_statement: statement_ast.PrintStatement) -> Any:
        """Visit a statement_ast.PrintStatement node."""
        #print requires an integer argument
        arg_type = print_statement.expression.get_type(self)
        if not isinstance(arg_type, type_ast.IntType):
            self.errors.append(f"ERROR. print statement requires int argument. #{print_statement.linenum}")
        return

    def visit_return_empty_statement(self, return_empty_statement: statement_ast.ReturnEmptyStatement) -> Any:
        """Visit a statement_ast.ReturnEmptyStatement node."""
        if not isinstance(self.current.expected_return_type, type_ast.ReturnTypeVoid):
            self.errors.append(f"ERROR. unexpected void return. #{return_empty_statement.linenum}")

    def visit_return_statement(self, return_statement: statement_ast.ReturnStatement) -> Any:
        """Visit a statement_ast.ReturnStatement node."""
        given_ret_type = return_statement.expression.get_type(self)
        if isinstance(self.current.expected_return_type, type_ast.ReturnTypeVoid):
            self.errors.append(f"ERROR. expected void return. #{return_statement.linenum}")
        elif not self.check_type_equality(self.current.expected_return_type, given_ret_type):
            self.errors.append(f"ERROR. expected {self.current.expected_return_type} return type, got {given_ret_type}. #{return_statement.linenum}")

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

        function_name = invocation_expression.name
        
        #find function in global symtab
        if function_name.id not in self.global_symtab.data:
            self.errors.append(f"ERROR. {function_name.id} not declared. #{invocation_expression.linenum}")
        elif self.global_symtab.data[function_name.id].function == None:
            self.errors.append(f"ERROR. {function_name.id} is not a function. #{invocation_expression.linenum}")
        elif self.global_symtab.data[function_name.id].line_num > invocation_expression.linenum:
            self.errors.append(f"ERROR. {function_name.id} is called before it is defined. #{invocation_expression.linenum}")
        else: #valid func
            expected_params = self.global_symtab.data[function_name.id].params
            # print("function",function_name.id,expected_params,invocation_expression.arguments)

            #typecheck arguments + check # of arguments
            if len(expected_params) != len(invocation_expression.arguments):
                self.errors.append(f"ERROR. {function_name.id} expects {len(expected_params)} params but got {len(invocation_expression.arguments)}. #{invocation_expression.linenum}")
            else:
                for arg, param in zip(invocation_expression.arguments,expected_params):
                    arg_type = arg.get_type(self)
                    if isinstance(arg_type, type_ast.NotDeclaredType):
                        continue
                    # print("TYPECHECK",param.type, arg.get_type(self))
                    if not self.check_type_equality(param.type, arg.get_type(self)):
                        self.errors.append(f"ERROR. parameter {param.name.id} to function {function_name.id} should be an {param.type}. #{arg.linenum}")

    def visit_unary_expression(self, unary_expression: expression_ast.UnaryExpression) -> Any:
        """Visit an expression_ast.UnaryExpression node."""
        self.get_unary_expression_type(unary_expression)

    def visit_binary_expression(self, binary_expression: expression_ast.BinaryExpression) -> Any:
        """Visit an expression_ast.BinaryExpression node."""
        self.get_binary_expression_type(binary_expression)

    def visit_lvalue_dot(self, lvalue_dot: lvalue_ast.LValueDot) -> Any:
        """Visit a lvalue_ast.LValueDot node."""
        pass

    def visit_lvalue_id(self, lvalue_id: lvalue_ast.LValueID) -> Any:
        """Visit a lvalue_ast.LValueID node."""
        pass

    def get_identifier_type(self, identifier: expression_ast.IdentifierExpression) -> Any:
        #todo: structure type must be defined but this should be checked in the dot expression part
        if identifier.id in self.current.data:
            if identifier.linenum < self.current.data[identifier.id].line_num:
                self.errors.append(f"ERROR. {identifier.id} used before declared. #{identifier.linenum}")
                return type_ast.NotDeclaredType()
            elif self.current.data[identifier.id].function is not None:
                self.errors.append(f"ERROR. {identifier.id} is a function; can't be used here. #{identifier.linenum}")
            elif self.current.data[identifier.id].fields is not None:
                self.errors.append(f"ERROR. {identifier.id} is a struct; can't be used here. #{identifier.linenum}")
            return self.current.data[identifier.id].type
        elif identifier.id in self.global_symtab.data:
            if identifier.linenum < self.global_symtab.data[identifier.id].line_num:
                self.errors.append(f"ERROR. {identifier.id} used before declared. #{identifier.linenum}")
                return type_ast.NotDeclaredType()
            elif self.global_symtab.data[identifier.id].function is not None:
                self.errors.append(f"ERROR. {identifier.id} is a function; can't be used here. #{identifier.linenum}")
            elif self.global_symtab.data[identifier.id].fields is not None:
                self.errors.append(f"ERROR. {identifier.id} is a struct; can't be used here. #{identifier.linenum}")
            return self.global_symtab.data[identifier.id].type
        else:
            # print('didnt find',identifier.id)
            self.errors.append(f"ERROR. {identifier.id} not declared or not in scope. #{identifier.linenum}")
            return type_ast.NotDeclaredType()

    def get_function_invocation_type(self, function: expression_ast.InvocationExpression) -> Any:
        if function.name.id in self.current.data:
            self.errors.append(f"ERROR. {function.name.id} redeclared as local. #{function.linenum}")
            return type_ast.NotDeclaredType()
        elif function.name.id in self.global_symtab.data:
            if self.global_symtab.data[function.name.id].function is None:
                self.errors.append(f"ERROR. {function.name.id} is not a function. #{function.linenum}")
                return type_ast.NotDeclaredType()
            if function.linenum < self.global_symtab.data[function.name.id].line_num:
                self.errors.append(f"ERROR. {function.name.id} used before declared. #{function.linenum}")
                return type_ast.NotDeclaredType()
            return self.global_symtab.data[function.name.id].type
        else:
            # print('didnt find',identifier.id)
            self.errors.append(f"ERROR. {function.name.id} not declared. #{function.linenum}")
            return type_ast.NotDeclaredType()

    def binary_result_type(self, expression: expression_ast.BinaryExpression) -> Any:
        match expression.operator:
            case expression_ast.Operator.TIMES:
                return type_ast.IntType()
            case expression_ast.Operator.MINUS:
                return type_ast.IntType()
            case expression_ast.Operator.PLUS:
                return type_ast.IntType()
            case expression_ast.Operator.DIVIDE:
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
                print("operator type not defined.... weird")
                return None
    
    def get_binary_expression_type(self, expression: expression_ast.BinaryExpression):
        left_type = expression.left.get_type(self)
        right_type = expression.right.get_type(self)
        result_type = self.binary_result_type(expression)
        if isinstance(left_type, type_ast.NotDeclaredType) or isinstance(right_type, type_ast.NotDeclaredType):
            return result_type
        op_type = self.get_operator_type(expression.operator)

        if left_type and right_type and not self.check_type_equality(left_type, right_type):
            self.errors.append(f"ERROR. type mismatch in binary expression. #{expression.linenum}")
        elif op_type and not (isinstance(left_type, type(op_type)) and isinstance(right_type, type(op_type))):
            bad_type = left_type if not isinstance(left_type, type(op_type)) else right_type
            self.errors.append(f"ERROR. {bad_type} can't be used with {expression.operator.name}. #{expression.linenum}")
        elif not op_type:
            if isinstance(left_type, type_ast.BoolType):
                self.errors.append(f"ERROR. bool can't be used with {expression.operator.name}. #{expression.linenum}")
            elif isinstance(right_type, type_ast.BoolType):
                self.errors.append(f"ERROR. bool can't be used with {expression.operator.name}. #{expression.linenum}")
            elif not left_type and not isinstance(right_type, type_ast.StructType):
                self.errors.append(f"ERROR. null can't be compared to non-struct. #{expression.linenum}")
            elif not right_type and not isinstance(left_type, type_ast.StructType):
                self.errors.append(f"ERROR. null can't be compared to non-struct. #{expression.linenum}")
        return result_type

    def unary_result_type(self, expression: expression_ast.UnaryExpression) -> Any:

        match expression.operator:
            case expression_ast.Operator.NOT:
                return type_ast.BoolType()
            case expression_ast.Operator.MINUS:
               return type_ast.IntType() 
            case _:
                return None

    def get_unary_expression_type(self, expression: expression_ast.UnaryExpression):
        operand_type = expression.operand.get_type(self)
        operator_type = self.get_operator_type(expression.operator)
        if isinstance(operand_type, type_ast.NotDeclaredType):
            return operator_type
        if operator_type and not isinstance(operand_type,type(operator_type)):
            self.errors.append(f"ERROR. {operand_type} can't be used with {expression.operator.name}. #{expression.linenum}")
        return self.unary_result_type(expression)
    
    def get_dot_expression_type(self, expression: expression_ast.DotExpression) -> Any:
        left_type = expression.left.get_type(self)
        if isinstance(left_type, type_ast.NotDeclaredType):
            return type_ast.NotDeclaredType()
        return self.get_field_type(left_type, expression.id.id, expression.linenum)
        
    def get_operator_type(self, op: expression_ast.Operator):
        match op:
            case expression_ast.Operator.TIMES:
                return type_ast.IntType()
            case expression_ast.Operator.MINUS:
                return type_ast.IntType()
            case expression_ast.Operator.PLUS:
                return type_ast.IntType()
            case expression_ast.Operator.DIVIDE:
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
        left_type = lvalue.left.get_type(self)
        if isinstance(left_type,type_ast.NotDeclaredType):
            return type_ast.NotDeclaredType()
        
        return self.get_field_type(left_type, lvalue.id.id, lvalue.linenum)

    def get_field_type(self, left_type: type_ast.Type, field_name: str, linenum: int):
        if isinstance(left_type, type_ast.NotDeclaredType):
            return type_ast.NotDeclaredType()

        if not isinstance(left_type, type_ast.StructType):
            self.errors.append(f"ERROR. left side of dot access must be struct. #{linenum}")
            return type_ast.NotDeclaredType()

        struct_name = left_type.name.id
        if struct_name not in self.global_symtab.data or self.global_symtab.data[struct_name].fields is None:
            self.errors.append(f"ERROR. struct type {struct_name} has not been declared. #{linenum}") 
            return type_ast.NotDeclaredType()
        elif self.global_symtab.data[struct_name].line_num > linenum:
            self.errors.append(f"ERROR. struct type {struct_name} has not been declared. #{linenum}")
            return type_ast.NotDeclaredType()

        fields = self.global_symtab.data[struct_name].fields

        for f in fields:
            if f.name.id == field_name:
                return f.type

        #field not in struct field list in symtab
        self.errors.append(f"ERROR. {field_name} is not a field of {struct_name}. #{linenum}")
        return type_ast.NotDeclaredType()

    def get_new_expression_type(self, new_expression: expression_ast.NewExpression):
        name = new_expression.id.id
        if name not in self.global_symtab.data:
            self.errors.append(f"ERROR. struct type {name} has not been declared. #{new_expression.linenum}")
            return type_ast.NotDeclaredType()
        elif self.global_symtab.data[name].line_num > new_expression.linenum:
            self.errors.append(f"ERROR. struct type {name} is not in scope yet. #{new_expression.linenum}")
            return type_ast.NotDeclaredType()
        elif self.global_symtab.data[name].fields is None:
            self.errors.append(f"ERROR. {name} is not a struct type. #{new_expression.linenum}")
            return type_ast.NotDeclaredType()
        return self.global_symtab.data[name].type

    def check_type_equality(self, left_type: type_ast.Type, right_type: type_ast.Type):
        match left_type:
            case type_ast.IntType():
                return isinstance(right_type, type_ast.IntType)
            case type_ast.BoolType():
                return isinstance(right_type, type_ast.BoolType)
            case type_ast.StructType():
                if isinstance(right_type, type_ast.StructType):
                    return left_type.name.id == right_type.name.id
                elif isinstance(right_type, type(None)):
                    return True
                else:
                    return False
            case None:
                if isinstance(right_type, type_ast.StructType) or isinstance(right_type, type(None)):
                    return True
                else:
                    return False
            case _:
                return False   