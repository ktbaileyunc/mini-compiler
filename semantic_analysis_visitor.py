from __future__ import annotations
from miniast import mini_ast, program_ast, type_ast, statement_ast, expression_ast, lvalue_ast
from typing import Any
from dataclasses import dataclass

@dataclass
class SymTabEntry:
    """Named tuple value for symbol table entries."""
    type: type_ast.Type
    line_num: int
    fields: list[program_ast.Declaration] | None = None
    params: list[program_ast.Declaration] | None = None
    function: program_ast.Function | None = None

    def __repr__(self):
        # representation for printing
        return f"type: {self.type} | line num: {self.line_num}{f' | fields: {self.fields}' if self.fields else ''}{f' | params: {self.params}' if self.params != None else ''}\n"

@dataclass
class SymTab:
    """Symbol table class."""
    name: str
    parent: SymTab | None
    data: dict[str, SymTabEntry] # main data dictionary
    expected_return_type: type_ast.ReturnType | None = None

    def __repr__(self):
        # representation for printing
        return f"\nSymbol Table: {self.name}\nParent: {self.parent.name if self.parent is not None else 'none'}\nReturn type: {self.expected_return_type if self.expected_return_type else 'n/a'}\nContents:\n{self.data}\n"

class SemAnalysisASTVisitor(mini_ast.ASTVisitor):
    """Construct symbol tables and perform semantic analysis. Option to print symbol tables."""
    errors: list[str] = [] # running list of errors
    symtabs: list[SymTab] = [] # running list of symbol tables
    current: SymTab = None # current symbol table scope
    global_symtab: SymTab = None # global variable symtab
    struct_symtab: SymTab = None # struct defs symtab
    function_symtab: SymTab = None # function defs symtab

    def visit_program(self, program: program_ast.Program):
        """Visit top-level program node in AST."""
        self.errors = [] # reset to empty for each new program
        self.symtabs = [] # reset to empty for each new program

        # create global symtab (variables)
        global_symtab = SymTab(name="global-defs", parent=None, data={})
        self.symtabs.append(global_symtab)
        self.global_symtab = global_symtab
        self.current = global_symtab

        # create function symtab
        function_symtab = SymTab(name="function-defs", parent=None, data={})
        self.symtabs.append(function_symtab)
        self.function_symtab = function_symtab

        # create struct symtab (structure names)
        struct_symtab = SymTab(name="struct-defs", parent=None, data={})
        self.struct_symtab = struct_symtab
        self.symtabs.append(struct_symtab)

        # structs
        for tdecl in program.types:
            self.visit_type_declaration(tdecl)

        # global vars
        for decl in program.declarations:
            self.visit_declaration(decl)

        # add function entry to function defs symbol table
        for func in program.functions:
            self.visit_function(func) 

        # create locals symbol table for each function (add params, locals, and visit statements)
        for func in program.functions:
            self.analyze_function(func)

        # check criteria for main fn
        self.check_main()

        return self.symtabs, self.errors

    def check_main(self):
        """Checks requirements for main() as specified by Mini language."""
        # check that main is declared
        if "main" not in self.function_symtab.data:
            self.errors.append(f"ERROR. main function not declared. #0")
        else:
            # check that main returns an int
            if not isinstance(self.function_symtab.data["main"].type, type_ast.IntType):
                self.errors.append(f"ERROR. main must return an int. #{self.function_symtab.data['main'].line_num}")
            # check if main has parameters
            if self.function_symtab.data["main"].params:
                self.errors.append(f"ERROR. main cannot have parameters. #{self.function_symtab.data['main'].line_num}")

    def visit_declaration(self, declaration: program_ast.Declaration) -> Any:
        """Visit a program_ast.Declaration node."""
        if declaration.name.id in self.current.data:
            self.errors.append(f"ERROR. {declaration.name.id} already declared on line {self.current.data[declaration.name.id].line_num}. #{declaration.linenum}")
        else:
            if isinstance(declaration.type, type_ast.StructType):
                self.valid_struct_type(declaration)

            self.current.data[declaration.name.id] = SymTabEntry(declaration.type, declaration.linenum)

    def visit_type_declaration(self, type_declaration: program_ast.TypeDeclaration) -> Any:
        """Visit a program_ast.TypeDeclaration node."""
        # check if another struct type of same name has been declared
        if type_declaration.name.id in self.struct_symtab.data:
            self.errors.append(f"ERROR. {type_declaration.name.id} already declared on line {self.struct_symtab.data[type_declaration.name.id].line_num}. #{type_declaration.linenum}")
        else:
            # add entry to struct-defs symtab
            self.struct_symtab.data[type_declaration.name.id] = SymTabEntry(
                type=type_ast.StructType(linenum=type_declaration.linenum,
                name=type_declaration.name),
                line_num=type_declaration.linenum,
                fields=[])

            #add fields to symbol table entry
            for field in type_declaration.fields:
                #check if field is already delcared for struct
                if field.name.id in [f.name.id for f in self.struct_symtab.data[type_declaration.name.id].fields]:
                    self.errors.append(f"ERROR. {field.name.id} field in {type_declaration.name.id} already declared. #{field.linenum}")
                else:
                    # typecheck fields (must be either a primitive or a previously declared struct)
                    if isinstance(field.type,type_ast.BoolType) or isinstance(field.type,type_ast.IntType):
                        pass
                    elif isinstance(field.type,type_ast.StructType):
                        self.valid_struct_type(field) # catches + prints struct errors
                    else:
                        #not sure what type this would be, but...?
                        self.errors.append(f"ERROR. struct field {field.name.id} cannot be an {field.type}. #{field.linenum}")

                    self.struct_symtab.data[type_declaration.name.id].fields.append(field)

    def visit_function(self, function: program_ast.Function) -> Any:
        """Visit a program_ast.Function node: add function info to function-defs symtab."""
        #add func decl to function symtab
        # check if it's already in function-defs
        if function.name.id in self.function_symtab.data:
            self.errors.append(f"ERROR. {function.name.id} already declared on line {self.function_symtab.data[function.name.id].line_num}. #{function.linenum}")
            return

        #check validity of struct return type
        if isinstance(function.ret_type, type_ast.StructType):
            struct_name = function.ret_type.name.id
            if struct_name not in self.struct_symtab.data:
                self.errors.append(f"ERROR. struct type {struct_name} has not been declared. #{function.linenum}")
            elif self.struct_symtab.data[struct_name].line_num > function.linenum:
                self.errors.append(f"ERROR. struct type {struct_name} used before declared. #{function.linenum}")

        # add to symtab
        self.function_symtab.data[function.name.id] = SymTabEntry(function.ret_type, function.linenum,params=[],function=function)

        # add params to function-defs symtab entry
        for param in function.params:
            if param.name.id in [p.name.id for p in self.function_symtab.data[function.name.id].params]:
                #check if param already declared
                self.errors.append(f"ERROR. duplicate parameter {param.name.id} in {function.name.id}. #{param.linenum}")
            else:
                #add to params dict
                self.function_symtab.data[function.name.id].params.append(param)
    
    def analyze_function(self, function: program_ast.Function):
        """Build local symbol table for each function."""
        # create function symbol table (one per function decl not one per invocation)
        func_symtab = SymTab(function.name.id,parent=self.global_symtab,data={},expected_return_type=function.ret_type)
        self.symtabs.append(func_symtab)
        self.current = func_symtab

        # add formal parameters to function's symbol table
        for param in function.params:
            # duplicates reported in visit_function !
            if param.name.id not in self.current.data:
                self.visit_declaration(param)

        # add locals to function's symbol table
        for local in function.locals:
            self.visit_declaration(local)

        # analyze and type-check statements
        for stmt in function.body:
            stmt.accept(self)

        # check for valid return
        if not isinstance(self.current.expected_return_type,type_ast.ReturnTypeVoid): 
            if len(function.body) == 0 or not self.valid_return(function.body[-1]):
                self.errors.append(f"ERROR. function does not return. #{function.linenum}")
                # return typechecking happens when visiting return statements

        self.current = self.global_symtab

    def valid_return(self, statement: statement_ast.Statement):
        """Recursively check last statements/blocks of a function for valid return behavior."""
        match statement:
            case statement_ast.ReturnStatement(): #definitely a valid return
                return True
            case statement_ast.ReturnEmptyStatement(): #definitely a valid return
                return True
            case statement_ast.ConditionalStatement():
                if statement.else_block.linenum == -1: #no else block: not valid
                    return False
                else:
                    #check if then-block returns
                    then_returns = self.valid_return(statement.then_block.statements[-1]) if (len(statement.then_block.statements) != 0) else False
                    #check if else-block returns
                    else_returns = self.valid_return(statement.else_block.statements[-1]) if (len(statement.else_block.statements) != 0) else False
                    #return true if both then and else return
                    return then_returns and else_returns
            case statement_ast.BlockStatement():
                return self.valid_return(statement.statements[-1]) #check if last statement within block returns? idk
            case _:
                return False #anything else (assignment statement etc): not valid

    def visit_assignment_statement(self, assignment_statement: statement_ast.AssignmentStatement):
        """Visit a statement_ast.AssignmentStatement node."""
        target_type = assignment_statement.target.get_type(self)
        source_type = assignment_statement.source.get_type(self)

        if isinstance(target_type, type_ast.NotDeclaredType) or isinstance(source_type, type_ast.NotDeclaredType):
            return #already caught when visiting expr

        #check if target is null
        if not target_type:
            self.errors.append(f"ERROR. target cannot be null. #{assignment_statement.linenum}")
        
        # #only acceptable type mismatch: null and struct
        # elif not source_type:
        #     if not (isinstance(target_type,type_ast.StructType)):
        #         self.errors.append(f"ERROR. only structs can be assigned null. #{assignment_statement.linenum}")
        #     else:
        #         return #null assigned to struct, that is fine, and we dont need to check that types match
        #otherwise, types have to match
        elif not self.check_type_equality(target_type,source_type):
            self.errors.append(f"ERROR. {source_type} cannot be assigned to {target_type}. #{assignment_statement.linenum}")


    def visit_block_statement(self, block_statement: statement_ast.BlockStatement):
        """Visit a statement_ast.BlockStatement node."""
        #visit all statements in block
        for stmt in block_statement.statements:
            stmt.accept(self)

    def visit_conditional_statement(self, conditional_statement: statement_ast.ConditionalStatement):
        """Visit a statement_ast.ConditionalStatement node."""
        #check if guard is a boolean
        if not isinstance(conditional_statement.guard.get_type(self), type_ast.BoolType) or conditional_statement.guard is None:
            self.errors.append(f"ERROR. guard must be a boolean. #{conditional_statement.linenum}")
        #visit then and else blocks
        conditional_statement.then_block.accept(self)
        conditional_statement.else_block.accept(self)

    def visit_while_statement(self, while_statement: statement_ast.WhileStatement):
        """Visit a statement_ast.WhileStatement node."""
        #check if guard is a boolean
        if not isinstance(while_statement.guard.get_type(self), type_ast.BoolType):
            self.errors.append(f"ERROR. guard must be a boolean. #{while_statement.linenum}")
        #visit statements in loop body
        while_statement.body.accept(self)

    def visit_delete_statement(self, delete_statement: statement_ast.DeleteStatement):
        """Visit a statement_ast.DeleteStatement node."""
        #get type of expression (variable) from symbol table
        expr_type = delete_statement.expression.get_type(self)
        if isinstance(expr_type,type_ast.NotDeclaredType):
            return #error already raised
        elif not isinstance(expr_type, type_ast.StructType):
            self.errors.append(f"ERROR. delete can only take a struct. #{delete_statement.linenum}")

    def visit_invocation_statement(self, invocation_statement: statement_ast.InvocationStatement):
        """Visit a statement_ast.InvocationStatement node."""
        #delegate error checking to below and throw out type
        self.get_function_invocation_type(invocation_statement.expression)

    def visit_println_statement(self, println_statement: statement_ast.PrintLnStatement):
        """Visit a statement_ast.PrintLnStatement node."""
        #check if argument is an int
        arg_type = println_statement.expression.get_type(self)
        if not isinstance(arg_type, type_ast.IntType):
            self.errors.append(f"ERROR. println requires an int. #{println_statement.linenum}")

    def visit_print_statement(self, print_statement: statement_ast.PrintStatement):
        """Visit a statement_ast.PrintStatement node."""
        #check if argument is an int
        arg_type = print_statement.expression.get_type(self)
        if not isinstance(arg_type, type_ast.IntType):
            self.errors.append(f"ERROR. print statement requires an int argument. #{print_statement.linenum}")
    
    def visit_return_empty_statement(self, return_empty_statement: statement_ast.ReturnEmptyStatement):
        """Visit a statement_ast.ReturnEmptyStatement node."""
        if not isinstance(self.current.expected_return_type, type_ast.ReturnTypeVoid):
            self.errors.append(f"ERROR. unexpected void return. #{return_empty_statement.linenum}")

    def visit_return_statement(self, return_statement: statement_ast.ReturnStatement):
        """Visit a statement_ast.ReturnStatement node."""
        #get the type of the expression in this return statement
        given_ret_type = return_statement.expression.get_type(self)
        #compare to expected (declared) return type
        #this kind of return statement is not empty so raise error if we were expecting void return
        if isinstance(self.current.expected_return_type, type_ast.ReturnTypeVoid):
            self.errors.append(f"ERROR. expected void return. #{return_statement.linenum}")
        elif not self.check_type_equality(self.current.expected_return_type, given_ret_type):
            self.errors.append(f"ERROR. {self.current.name} expects {self.current.expected_return_type} return type but got {given_ret_type}. #{return_statement.linenum}")

    def visit_unary_expression(self, unary_expression: expression_ast.UnaryExpression):
        """Visit an expression_ast.UnaryExpression node."""
        #pass error checking through to type method
        self.get_unary_expression_type(unary_expression)

    def visit_binary_expression(self, binary_expression: expression_ast.BinaryExpression):
        """Visit an expression_ast.BinaryExpression node."""
        #pass error checking through to type method
        self.get_binary_expression_type(binary_expression)

    def get_identifier_type(self, identifier: expression_ast.IdentifierExpression) -> type_ast.Type | None:
        """Returns type of IdentifierExpression."""
        #first check in locals
        if identifier.id in self.current.data:
            #make sure we have declared it earlier than where it is used
            if identifier.linenum < self.current.data[identifier.id].line_num:
                self.errors.append(f"ERROR. {identifier.id} used before declared. #{identifier.linenum}")
                return type_ast.NotDeclaredType()
            return self.current.data[identifier.id].type
        #then check in globals
        elif identifier.id in self.global_symtab.data:
            #make sure we have declared it earlier than where it is used 
            if identifier.linenum < self.global_symtab.data[identifier.id].line_num:
                self.errors.append(f"ERROR. {identifier.id} used before declared. #{identifier.linenum}")
                return type_ast.NotDeclaredType()
            return self.global_symtab.data[identifier.id].type
        else:
            #if not in either symtab, it's not declared
            self.errors.append(f"ERROR. {identifier.id} not declared or not in scope. #{identifier.linenum}")
            return type_ast.NotDeclaredType()

    def get_function_invocation_type(self, function: expression_ast.InvocationExpression) -> type_ast.Type | None:
        """Returns evaluation type of function InvocationExpression."""
        # not sure if this error would make it into this function but still
        if function.name.id in self.current.data:
            self.errors.append(f"ERROR. {function.name.id} redeclared as local. #{function.linenum}")
            return type_ast.NotDeclaredType()
        #check line number of function decl
        elif function.name.id in self.function_symtab.data:
            if function.linenum < self.function_symtab.data[function.name.id].line_num:
                self.errors.append(f"ERROR. {function.name.id} used before declared. #{function.linenum}")
                return type_ast.NotDeclaredType()
            #check number of arguments
            expected_params = self.function_symtab.data[function.name.id].params
            if len(expected_params) != len(function.arguments):
                self.errors.append(f"ERROR. {function.name.id} expects {len(expected_params)} params but got {len(function.arguments)}. #{function.linenum}")
            else:
                #check types/ordering of parameters
                for arg, param in zip(function.arguments,expected_params):
                    arg_type = arg.get_type(self)
                    if isinstance(arg_type, type_ast.NotDeclaredType):
                        continue
                    if not self.check_type_equality(param.type, arg_type):
                        self.errors.append(f"ERROR. parameter {param.name.id} to function {function.name.id} should be an {param.type}. #{arg.linenum}")
            #if all good, return the return type of function
            return self.function_symtab.data[function.name.id].type
        else:
            self.errors.append(f"ERROR. {function.name.id} not declared. #{function.linenum}")
            return type_ast.NotDeclaredType()

    def get_new_expression_type(self, new_expression: expression_ast.NewExpression) -> type_ast.Type | None:
        """Returns type of new expression (a struct)."""
        name = new_expression.id.id
        if name not in self.struct_symtab.data:
            self.errors.append(f"ERROR. struct type {name} has not been declared. #{new_expression.linenum}")
            return type_ast.NotDeclaredType()
        elif self.struct_symtab.data[name].line_num > new_expression.linenum:
            self.errors.append(f"ERROR. struct type {name} is not in scope yet. #{new_expression.linenum}")
            return type_ast.NotDeclaredType()
        return self.struct_symtab.data[name].type

    def binary_result_type(self, expression: expression_ast.BinaryExpression) -> type_ast.Type | None:
        """Returns type of result of operator, or None if unable to be inferred."""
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
                print(f"ERROR. operator type not defined.... weird. #{expression.linenum}")
                return None
    
    def get_binary_expression_type(self, expression: expression_ast.BinaryExpression) -> type_ast.Type | None:
        """Type-check binary expression and return evaluation type."""
        left_type = expression.left.get_type(self)
        right_type = expression.right.get_type(self)
        result_type = self.binary_result_type(expression) #type of result of operator or None

        if isinstance(left_type, type_ast.NotDeclaredType) or isinstance(right_type, type_ast.NotDeclaredType):
            return type_ast.NotDeclaredType() #already caught, but return early
        
        #get expected type of operands
        op_type = self.get_operator_type(expression.operator)

        #make sure types match
        if left_type and right_type and not self.check_type_equality(left_type, right_type):
            self.errors.append(f"ERROR. type mismatch in binary expression. #{expression.linenum}")
            return
        #check if operands are expected type
        elif op_type and not (isinstance(left_type, type(op_type)) and isinstance(right_type, type(op_type))):
            #we only want one error even if both operands are bad
            bad_type = left_type if not isinstance(left_type, type(op_type)) else right_type
            self.errors.append(f"ERROR. {bad_type} can't be used with {expression.operator.value}. #{expression.linenum}")
            return None
        
        elif not op_type: #equality operators
            #equality operators can't be used with bool
            if isinstance(left_type, type_ast.BoolType) or isinstance(right_type, type_ast.BoolType):
                self.errors.append(f"ERROR. bool can't be used with {expression.operator.value}. #{expression.linenum}")
                return None
            # #if one side is null the other side must be a struct
            # elif not left_type and not isinstance(right_type, type_ast.StructType):
            #     self.errors.append(f"ERROR. null can't be compared to non-struct. #{expression.linenum}")
            #     return None
            # #if one side is null the other side must be a struct
            # elif not right_type and not isinstance(left_type, type_ast.StructType):
            #     self.errors.append(f"ERROR. null can't be compared to non-struct. #{expression.linenum}")
            #     return None
        #bool or int, depending on the operator
        return result_type

    def unary_result_type(self, expression: expression_ast.UnaryExpression) -> type_ast.Type | None:
        """Returns type of result of operator."""
        match expression.operator:
            case expression_ast.Operator.NOT:
                return type_ast.BoolType()
            case expression_ast.Operator.MINUS:
               return type_ast.IntType() 
            case _:
                return None

    def get_unary_expression_type(self, expression: expression_ast.UnaryExpression) -> type_ast.Type | None:
        """Type-check unary expression and return evaluation type."""
        operand_type = expression.operand.get_type(self)
        operator_type = self.get_operator_type(expression.operator) #type of operands
        if isinstance(operand_type, type_ast.NotDeclaredType):
            return type_ast.NotDeclaredType() #already caught
        if operator_type and not isinstance(operand_type,type(operator_type)):
            self.errors.append(f"ERROR. {operand_type} can't be used with {expression.operator.value}. #{expression.linenum}")
            return None
        #type of result: bool or int
        return self.unary_result_type(expression)
        
    def get_operator_type(self, op: expression_ast.Operator) -> type_ast.Type | None:
        """Returns type of operand specified operator can take. Equality operators return None."""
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

    def get_lvalue_type(self, lvalue: lvalue_ast.LValueID) -> type_ast.Type | None:
        """Returns type of non-dotted LValue expression."""
        #get type of expression in LValue
        return lvalue.id.get_type(self)

    def get_lvalue_dot_type(self, lvalue: lvalue_ast.LValueDot) -> type_ast.Type | None:
        """Returns type of dotted expression LValue."""
        #first check left side to see if it exists
        left_type = lvalue.left.get_type(self)
        if isinstance(left_type,type_ast.NotDeclaredType):
            return type_ast.NotDeclaredType()
        #then get field type
        return self.get_field_type(left_type, lvalue.id.id, lvalue.linenum)
    
    def get_dot_expression_type(self, expression: expression_ast.DotExpression) -> type_ast.Type | None:
            """Returns type of dotted expression."""
            left_type = expression.left.get_type(self)
            if isinstance(left_type, type_ast.NotDeclaredType):
                return type_ast.NotDeclaredType() #already caught
            return self.get_field_type(left_type, expression.id.id, expression.linenum)
    
    def get_field_type(self, left_type: type_ast.Type, field_name: str, linenum: int) -> type_ast.Type | None:
        """Returns type of field in dotted expression."""
        if isinstance(left_type, type_ast.NotDeclaredType):
            return type_ast.NotDeclaredType() #already caught... maybe caught... thrice?
        
        #left has to be a struct
        if not isinstance(left_type, type_ast.StructType):
            self.errors.append(f"ERROR. left side of dot access must be struct. #{linenum}")
            return type_ast.NotDeclaredType()

        struct_name = left_type.name.id
        #check linenum of struct... should be in struct symtab, though (if not would have been caught earlier i think)
        if self.struct_symtab.data[struct_name].line_num > linenum:
            self.errors.append(f"ERROR. struct type {struct_name} used before declared. #{linenum}")
            return type_ast.NotDeclaredType()

        fields = self.struct_symtab.data[struct_name].fields

        #get type of field based on name and fields list in symtab entry
        for f in fields:
            if f.name.id == field_name:
                return f.type

        #field not found in struct field list in symtab
        self.errors.append(f"ERROR. {field_name} is not a field of {struct_name}. #{linenum}")
        return type_ast.NotDeclaredType()

    def check_type_equality(self, left_type: type_ast.Type, right_type: type_ast.Type) -> bool:
        """Check type equality between two type_ast Types, returns true or false."""
        match left_type:
            case type_ast.IntType():
                return isinstance(right_type, type_ast.IntType)
            case type_ast.BoolType():
                return isinstance(right_type, type_ast.BoolType)
            case type_ast.StructType():
                #one side can be null
                #None type = null btw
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

    def valid_struct_type(self, declaration: program_ast.Declaration):
        """Check if struct type has been declared."""
        if declaration.type.name.id not in self.struct_symtab.data:
            self.errors.append(f"ERROR. struct type {declaration.type.name.id} has not been declared. #{declaration.linenum}")
            return False
        elif self.struct_symtab.data[declaration.type.name.id].line_num > declaration.linenum:
            self.errors.append(f"ERROR. must declare struct type before declaring struct instance. #{declaration.linenum}")
            return False
        return True
    

    def visit_int_type(self, int_type: type_ast.IntType): pass

    def visit_lvalue_dot(self, lvalue_dot: lvalue_ast.LValueDot): pass
    
    def visit_lvalue_id(self, lvalue_id: lvalue_ast.LValueID): pass
    
    def visit_bool_type(self, bool_type: type_ast.BoolType): pass

    def visit_struct_type(self, struct_type: type_ast.StructType): pass

    def visit_return_type_real(self, return_type_real: type_ast.ReturnTypeReal): pass

    def visit_return_type_void(self, return_type_void: type_ast.ReturnTypeVoid): pass

    def visit_dot_expression(self, dot_expression: expression_ast.DotExpression): pass
    
    def visit_false_expression(self, false_expression: expression_ast.FalseExpression): pass

    def visit_true_expression(self, true_expression: expression_ast.TrueExpression): pass

    def visit_identifier_expression(self, identifier_expression: expression_ast.IdentifierExpression): pass

    def visit_new_expression(self, new_expression: expression_ast.NewExpression): pass

    def visit_null_expression(self, null_expression: expression_ast.NullExpression): pass

    def visit_read_expression(self, read_expression: expression_ast.ReadExpression): pass

    def visit_integer_expression(self, integer_expression: expression_ast.IntegerExpression): pass

    def visit_invocation_expression(self, invocation_expression: expression_ast.InvocationExpression): pass