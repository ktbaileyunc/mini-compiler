from dataclasses import dataclass

from miniast import program_ast, type_ast, statement_ast, expression_ast, lvalue_ast 
from typing import Any, ClassVar

from miniast import mini_ast
from semantic_analysis_visitor import SemAnalysisASTVisitor, SymTab

@dataclass
class IREntry:
    """Catch-all dataclass for IR entries."""
    pass

@dataclass
class Instr(IREntry):
    """Dataclass for three address code instructions in IR."""
    op: str
    ops: tuple = ()

    def __repr__(self):
        if self.op == "lw" or self.op == "sw": # display offset
            repr = f"{self.op} {self.ops[0]} {self.ops[1]}({self.ops[2]})"
        else:
            repr = f"{self.op}"
            for op in self.ops:
                repr += f" {op}"
        return repr

@dataclass
class Label(IREntry):
    """Dataclass for labels in IR."""
    name: str

    def __repr__(self):
        return f"{self.name}:"

@dataclass
class ActivationRecord:
    """Dataclass for activation records (stack frames)."""
    # definitely could simplify this, ended up needing less data here than I thought
    locals_offsets: dict[str,int] 

class CodeGenVisitor(mini_ast.ASTVisitor):
    """Generates code as Three-Address Code Linear IR that is also executable RISC-V assembly."""

    def __init__(self, semantic_analysis: SemAnalysisASTVisitor):
        self.semantic_analysis = semantic_analysis
        self.struct_symtab: SymTab = semantic_analysis.struct_symtab
        self.global_symtab: SymTab = semantic_analysis.global_symtab
        self.function_symtab: SymTab = semantic_analysis.function_symtab
        self.code: list[IREntry] = []
        self.num_labels: int = 0 # to disambiguate labels

        #Function stuff
        self.local_symtab = None
        self.local_ar: ActivationRecord = None
        self.highest_addr_used: int = 0 # for prologue and epilogue
        self.temp_start: int = 0 #base of temp stack slots
        self.temp_curr: int = 0 #top of stack of temps
        self.exit_label = "" #exit label of current function, for return statements
        self.stack_arg_words = 0 #max number of stack args to allow for

    def emit(self, op: str, *ops) -> None:
        """Add line of Linear IR to code list"""
        self.code.append(Instr(op, ops))

    def emit_label(self, name: str) -> None:
        """Add label to code list"""
        self.code.append(Label(name))

    def new_label(self, desc: str) -> str:
        """Return mangled label as str"""
        label = f".L{desc}{self.num_labels}"
        self.num_labels += 1
        return label

    def load(self, rd: str, imm: int, rs1: str):
        """Emit code for rd = 4 bytes of memory starting at address rs1 + imm"""
        self.emit("lw",rd,str(imm),rs1)

    def store(self, rs2: str, imm: int, rs1: str):
        """Emit code to store rs2 starting at the address rs1 + imm in memory"""
        self.emit("sw",rs2, str(imm),rs1)

    def get_location(self, name: str):
        """Get AR offset or global label for local variable."""
        if name in self.local_ar.locals_offsets:
            return (self.local_ar.locals_offsets[name] * 4, "sp")
        else:
            return name

    def new_temp_slot(self):
        """Allocate new temp slot on stack and return location."""
        slot = (self.temp_curr * 4,"sp")
        self.temp_curr += 1
        self.highest_addr_used = max(self.highest_addr_used,self.temp_curr)
        return slot

    def store_immediate(self,imm: str):
        """Store an immediate on the stack and return its location."""
        slot = self.new_temp_slot()
        self.emit("li","t0",imm) #put imm into reg
        self.store("t0",*slot)
        return slot

    def get_var_slot(self,name:str):
        """Get location of variable. If it's a global, also load it onto the stack."""
        if name in self.local_ar.locals_offsets:
            return self.get_location(name)
        slot = self.new_temp_slot()
        self.emit("la","t0", name)
        self.load("t0",0,"t0")
        self.store("t0", *slot)
        return slot

    
    def visit_program(self, program: program_ast.Program) -> Any:
        """Visit a program_ast.Program node."""

        self.emit(".globl","main") # we already checked that main exists...
        self.emit(".import", "berkeley_utils.s")
        self.emit(".import", "read_int.s")

        # global declarations
        self.emit(".data")

        #input file pointer
        self.emit_label("Linput_file_ptr")
        self.emit(".word",0)

        for decl in program.declarations:
            self.visit_declaration(decl)

        for fn in program.functions:
            self.stack_arg_words = max(self.stack_arg_words, len(fn.params)-8)

        # function declarations
        self.emit(".text")
        for func in program.functions:
            self.visit_function(func)

    def visit_declaration(self, declaration: program_ast.Declaration) -> Any:
        """Visit a program_ast.Declaration node."""
        #adding stuff to .data area
        self.emit_label(declaration.name.id)
        self.emit(".word", 0)

    def visit_function(self, function: program_ast.Function) -> Any:
        """Visit a program_ast.Function node."""
        # Find local symtab for function
        saved_scope = self.semantic_analysis.current
        for symtab in self.semantic_analysis.symtabs:
            if symtab.parent is self.global_symtab and symtab.name == function.name.id:
                self.local_symtab = symtab
                break
        #set local symtab in semantic analysis visitor
        #needed for when we use methods from this visitor
        self.semantic_analysis.current = self.local_symtab
        self.local_ar = ActivationRecord({}) #new AR, initialized w/ empty contents

        # Allocate space in AR for params and locals
        for param in function.params: 
            self.local_ar.locals_offsets[param.name.id] = len(self.local_ar.locals_offsets) + 1 + self.stack_arg_words

        for local in function.locals:
            self.local_ar.locals_offsets[local.name.id] = len(self.local_ar.locals_offsets) + 1 + self.stack_arg_words

        self.temp_base = len(self.local_ar.locals_offsets) + 1 + self.stack_arg_words #this is where we can begin to store temp variables in memory
        self.temp_curr = self.temp_base #current lowest slot
        self.highest_addr_used = self.temp_base #keep track of highest temp addr used, so we know how much space to allocate for AR

        self.emit_label(function.name.id) #Not mangling b/c .globl main 
        self.exit_label = self.new_label(f"exit_{function.name.id}")

        # PROLOGUE
        prologue = Instr("addi",("sp","sp",0)) #we will fix the space needed later
        self.code.append(prologue)
        self.store("ra",4*self.stack_arg_words,"sp") # Store value in ra on stack, above overflow args

        # move values from a0-a7 reg to AR
        spilled_args = []
        for i in range(0,len(function.params)):
            if i<8:
                self.store(f"a{i}", *self.get_location(function.params[i].name.id))
            else:
                spill = Instr("lw",("t0",0,"sp")) #not real address, fixed once we know frame size
                self.code.append(spill)
                spilled_args.append(spill)
                self.store("t0",*self.get_location(function.params[i].name.id)) #move to permanent stack home

        if function.name.id == "main":
            #load ptr to input file
            label_main_start = self.new_label("mainstart")
            self.emit("addi","t0","zero","2") #if there are 2 args, we have an input file
            self.emit("bne","a0","t0",label_main_start) #if not, skip this stuff
            self.load("a0",4,"a1") # load the filepath 
            self.emit("la","t0","Linput_file_ptr") # load address of filepath home location in globals
            self.store("a0",0,"t0") # save the filepath to its home location
            self.emit("j",label_main_start)
            self.emit_label(label_main_start)
            
        for stmt in function.body:
            self.add_stmt_code(stmt)


        self.emit_label(self.exit_label)

        # EPILOGUE
        self.load("ra",4*self.stack_arg_words,"sp") 
        frame_size = (self.highest_addr_used * 4)
        self.emit("addi","sp","sp",frame_size) #pop AR
        if function.name.id == "main":
            self.emit("addi","a0","zero","0") #do we need this?
            self.emit("jal","exit") #ecall
        else:
            self.emit("ret")

        prologue.ops = ("sp","sp",-frame_size) # update prologue now that we know frame size

        for i in range(0,len(spilled_args)): #fix loads for spilled args
            spilled_args[i].ops = ("t0",str(frame_size + 4 * i),"sp")

        #restore semantic analysis symbol table 
        self.semantic_analysis.current = saved_scope

    def add_stmt_code(self, stmt: statement_ast.Statement):
        self.temp_curr = self.temp_base #no need for temps from other statements... Should be in source code variables
        stmt.accept(self) #visit stmt

    def visit_assignment_statement(self, assignment_statement: statement_ast.AssignmentStatement) -> Any:
        """Visit a statement_ast.AssignmentStatement node."""
        #get location of RHS
        source_slot = assignment_statement.source.accept(self)
        if isinstance(assignment_statement.target,lvalue_ast.LValueID): #simple store (LHS on stack)
            self.load("t0", *source_slot)
            name = assignment_statement.target.id.id
            if name in self.local_ar.locals_offsets:
                self.store("t0", *self.get_location(name))
            else:
                self.emit("la", "t1", name)
                self.store("t0", 0, "t1")
        else: #dotted, have to do offset stuff
            base_loc = assignment_statement.target.left.accept(self)
            offset = self.get_field_offset(self.get_struct_type(assignment_statement.target.left),assignment_statement.target.id.id)
            self.load("t0", *source_slot)  
            self.load("t1",*base_loc) #get base addr of obj
            self.store("t0",offset,"t1")

    def visit_block_statement(self, block_statement: statement_ast.BlockStatement) -> Any:
        """Visit a statement_ast.BlockStatement node."""
        for stmt in block_statement.statements:
            self.add_stmt_code(stmt)

    def visit_conditional_statement(self, conditional_statement: statement_ast.ConditionalStatement) -> Any:
        """Visit a statement_ast.ConditionalStatement node."""
        #make labels
        label_else = self.new_label("else")
        label_post_cf = self.new_label("post_cf")
        #evaluate guard and get stack slot for result
        guard_slot = conditional_statement.guard.accept(self)
        self.load("t0",*guard_slot) #put guard in register
        self.emit("beqz","t0",label_else) #if guard evaluates to zero, branch to else block 
        conditional_statement.then_block.accept(self) #if block: fall-through case
        self.emit("j",label_post_cf)
        self.emit_label(label_else) #else block
        if conditional_statement.else_block.linenum != -1: #-1 means else block is empty
            conditional_statement.else_block.accept(self)
        self.emit_label(label_post_cf)

    def visit_while_statement(self, while_statement: statement_ast.WhileStatement) -> Any:
        """Visit a statement_ast.WhileStatement node."""
        #one test loop. sorry!
        #make labels
        label_loop_start = self.new_label("loop")
        label_post_loop = self.new_label("postloop")

        self.emit_label(label_loop_start)
        guard_slot = while_statement.guard.accept(self) #evaluate guard expr
        self.load("t0",*guard_slot) #load result of guard expr
        self.emit("beqz","t0",label_post_loop) #branch to post-loop if guard= 0
        
        while_statement.body.accept(self) #Visit statements in loop
        self.emit("j",label_loop_start) #jump to loop start
        
        self.emit_label(label_post_loop)


    def visit_delete_statement(self, delete_statement: statement_ast.DeleteStatement) -> Any:
        """Visit a statement_ast.DeleteStatement node."""
        self.load("t0", *delete_statement.expression.accept(self))
        self.emit("mv","a0","t0")
        self.emit("jal","free")

    def visit_invocation_statement(self, invocation_statement: statement_ast.InvocationStatement) -> Any:
        """Visit a statement_ast.InvocationStatement node."""
        invocation_statement.expression.accept(self)

    def visit_println_statement(self, println_statement: statement_ast.PrintLnStatement) -> Any:
        """Visit a statement_ast.PrintLnStatement node."""
        #berkeley utils
        self.load("a0", *println_statement.expression.accept(self))
        self.emit("jal","print_int")
        self.emit("addi","a0","zero","10") #10 is newline
        self.emit("jal","print_char")

    def visit_print_statement(self, print_statement: statement_ast.PrintStatement) -> Any:
        """Visit a statement_ast.PrintStatement node."""
        self.load("a0", *print_statement.expression.accept(self))
        self.emit("jal","print_int")

    def visit_return_empty_statement(self, return_empty_statement: statement_ast.ReturnEmptyStatement) -> Any:
        """Visit a statement_ast.ReturnEmptyStatement node."""
        self.emit("j",self.exit_label)

    def visit_return_statement(self, return_statement: statement_ast.ReturnStatement) -> Any:
        """Visit a statement_ast.ReturnStatement node."""
        self.load("a0", *return_statement.expression.accept(self))
        self.emit("j", self.exit_label)


    def visit_dot_expression(self, dot_expression: expression_ast.DotExpression) -> Any:
        """Visit an expression_ast.DotExpression node"""
        base_loc = dot_expression.left.accept(self) #Returns memory loc of base struct, will recurse if left is also a dotexpression
        offset = self.get_field_offset(self.get_struct_type(dot_expression.left), dot_expression.id.id)
        slot = self.new_temp_slot()
        self.load("t0",*base_loc) #load ptr to struct
        self.load("t1",offset,"t0") #load actual field
        self.store("t1",*slot) #put field in stack slot
        return slot

    def visit_false_expression(self, false_expression: expression_ast.FalseExpression) -> Any:
        """Visit an expression_ast.FalseExpression node."""
        return self.store_immediate(0) 

    def visit_true_expression(self, true_expression: expression_ast.TrueExpression) -> Any:
        """Visit an expression_ast.TrueExpression node."""
        return self.store_immediate(1) 

    def visit_identifier_expression(self, identifier_expression: expression_ast.IdentifierExpression) -> Any:
        """Visit an expression_ast.IdentifierExpression node."""
        return self.get_var_slot(identifier_expression.id)

    def visit_new_expression(self, new_expression: expression_ast.NewExpression) -> Any:
        """Visit an expression_ast.NewExpression node."""
        size = len(self.struct_symtab.data[new_expression.id.id].fields) * 4
        #every field is 1 word, either an int/bool or a ptr
        slot = self.new_temp_slot()
        #put size in t0
        self.emit("li","t0",size)
        #put on heap
        self.emit("li", "a0", size)
        self.emit("jal", "malloc")
        self.store("a0", *slot)
        return slot

    def visit_null_expression(self, null_expression: expression_ast.NullExpression) -> Any:
        """Visit an expression_ast.NullExpression node."""
        return self.store_immediate(0) 

    def visit_read_expression(self, read_expression: expression_ast.ReadExpression) -> Any:
        """Visit an expression_ast.ReadExpression node."""
        #load addr to input file ptr
        self.emit("la","t1","Linput_file_ptr")
        self.load("a0",0,"t1")
        self.emit("jal","read_int") #call read_int
        slot = self.new_temp_slot()
        self.store("a0",*slot)
        return slot

    def visit_integer_expression(self, integer_expression: expression_ast.IntegerExpression) -> Any:
        """Visit an expression_ast.IntegerExpression node."""
        return self.store_immediate(integer_expression.value) 

    def visit_invocation_expression(self, invocation_expression: expression_ast.InvocationExpression) -> Any:
        """Visit an expression_ast.InvocationExpression node."""
        arg_slots = [arg.accept(self) for arg in invocation_expression.arguments]
        for i in range(0,len(arg_slots)): #put args in a0-a7
            if i<8:
                self.load(f"a{i}",*arg_slots[i])
            else:
                self.load("t0",*arg_slots[i])
                self.store("t0",4*(i-8),"sp")
        self.emit("jal",invocation_expression.name.id) #call function

        #store return value
        if isinstance(self.function_symtab.data[invocation_expression.name.id].type, type_ast.ReturnTypeVoid):
            return #if return type is void, don't do anything
        rv_slot = self.new_temp_slot()
        self.store("a0",*rv_slot) #put rv in a0 reg into stack slot
        return rv_slot

    def visit_unary_expression(self, unary_expression: expression_ast.UnaryExpression) -> Any:
        """Visit an expression_ast.UnaryExpression node."""
        operand_slot = unary_expression.operand.accept(self) #store location of operand
        result_slot = self.new_temp_slot() 
        self.load("t0",*operand_slot)
        #emit code to evaluate expr
        match unary_expression.operator:
            case expression_ast.Operator.MINUS:
                self.emit("sub","t1","zero","t0") #subtract from 0 to negate
            case expression_ast.Operator.NOT:
                 self.emit("xori","t1","t0","1") #xor with 1 to flip bit
        self.store("t1",*result_slot)
        return result_slot

    def visit_binary_expression(self, binary_expression: expression_ast.BinaryExpression) -> Any:
        """Visit an expression_ast.BinaryExpression node."""
        left_slot = binary_expression.left.accept(self) #store location of L operand
        right_slot = binary_expression.right.accept(self) #store location of R operand 
        result_slot = self.new_temp_slot()
        self.load("t0",*left_slot)
        self.load("t1",*right_slot)
        #emit code to evaluate expr 
        match binary_expression.operator:
            case expression_ast.Operator.AND:
                self.emit("and","t2","t0","t1")
            case expression_ast.Operator.OR:
                self.emit("or","t2","t0","t1")
            case expression_ast.Operator.EQ:
                self.emit("xor","t2","t0","t1")
                self.emit("sltu","t2", "zero","t2") # NE
                self.emit("xori","t2", "t2",1) #flip
            case expression_ast.Operator.NE:
                self.emit("xor","t2","t0","t1")
                self.emit("sltu","t2","zero","t2") #if t2 is not zero, t0 and t1 are not equal
            case expression_ast.Operator.GE:
                self.emit("slt","t2","t0","t1")
                self.emit("xori","t2","t2",1)
            case expression_ast.Operator.GT:
                self.emit("slt","t2","t1","t0")
            case expression_ast.Operator.LE:
                self.emit("slt","t2","t1","t0")
                self.emit("xori","t2","t2",1)
            case expression_ast.Operator.LT:
                self.emit("slt","t2","t0","t1")
            case expression_ast.Operator.MINUS:
                self.emit("sub","t2","t0","t1")
            case expression_ast.Operator.PLUS:
                self.emit("add","t2","t0","t1")
            case expression_ast.Operator.DIVIDE:
                self.emit("div","t2","t0","t1")
            case expression_ast.Operator.TIMES:
                self.emit("mul","t2","t0","t1")
        self.store("t2",*result_slot)
        return result_slot

    def get_struct_type(self, obj) -> str:
        """Return string name of type of struct object"""
        return obj.get_type(self.semantic_analysis).name.id

    def get_field_offset(self, struct: str, field: str) -> int:
        """Get memory offset of field in struct."""
        for i, decl in enumerate(self.struct_symtab.data[struct].fields):
            if decl.name.id == field:
                return i * 4

    def visit_lvalue_dot(self, lvalue_dot: lvalue_ast.LValueDot) -> Any:
        """Visit a lvalue_ast.LValueDot node."""
        base_loc = lvalue_dot.left.accept(self) #Returns memory loc of base struct, will recurse if left is also a lvalueDot
        offset = self.get_field_offset(self.get_struct_type(lvalue_dot.left), lvalue_dot.id.id)
        slot = self.new_temp_slot()
        self.load("t0",*base_loc) #load ptr to struct
        self.load("t1",offset,"t0") #load actual field
        self.store("t1",*slot) #put field in stack slot
        return slot

    def visit_lvalue_id(self, lvalue_id: lvalue_ast.LValueID) -> Any:
        """Visit a lvalue_ast.LValueID node."""
        return self.get_var_slot(lvalue_id.id.id) #puts lvalue on stack

    # we don't need to implement any of these

    def visit_int_type(self, int_type: type_ast.IntType) -> Any:
        """Visit a type_ast.IntType node."""
        pass

    def visit_bool_type(self, bool_type: type_ast.BoolType) -> Any:
        """Visit a type_ast.BoolType node."""
        pass

    def visit_struct_type(self, struct_type: type_ast.StructType) -> Any:
        """Visit a type_ast.StructType node."""
        pass

    def visit_return_type_real(self, return_type_real: type_ast.ReturnTypeReal) -> Any:
        """Visit a type_ast.ReturnTypeReal"""
        pass

    def visit_return_type_void(self, return_type_void: type_ast.ReturnTypeVoid) -> Any:
        """Visit a type_ast.ReturnTypeVoid"""
        pass

    def visit_type_declaration(self, type_declaration: program_ast.TypeDeclaration) -> Any:
        """Visit a program_ast.TypeDeclaration node."""
        pass