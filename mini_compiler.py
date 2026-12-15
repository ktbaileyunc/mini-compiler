import sys
from antlr4 import *
from MiniLexer import MiniLexer
from MiniParser import MiniParser
from code_generation_visitor import CodeGenVisitor
from mini_ast_visitor import MiniToASTVisitor
from pretty_print_ast_visitor import PPASTVisitor
from semantic_analysis_visitor import SemAnalysisASTVisitor
from peephole_optimizer import Optimizer
import argparse

def parse_args(argv):
    # add command line arguments
    argparser = argparse.ArgumentParser(description="a compiler for Mini")
    argparser.add_argument("file", help="name of Mini input file")
    argparser.add_argument("-p", "--prettyprint", action="store_true", help="pretty print AST")
    argparser.add_argument("-s","--symtab",action="store_true",help="pretty(ish) print symbol tables")
    argparser.add_argument("-l","--linear",action="store_true",help="print linear IR")
    argparser.add_argument("-O","--optimize",action="store_true",help="perform peephole optimization")
    # parse arguments
    return argparser.parse_args(argv)

def main(argv):
    args = parse_args(argv[1:])
    input_stream = FileStream(args.file)  # create a stream of characters from the input file (e.g., test.mini)
    lexer = MiniLexer(input_stream)     # create a lexer for the input stream
    stream = CommonTokenStream(lexer)   
    parser = MiniParser(stream)         # create a parser for the stream of tokens
    program_ctx = parser.program()      # recursively parse, starting with the top-level 'program' construct of Mini.g4

    if parser.getNumberOfSyntaxErrors() > 0:
        print("Syntax errors.")
        return
    
    print("Parse successful.")

    # create AST
    mini_ast_visitor = MiniToASTVisitor()
    mini_ast = mini_ast_visitor.visitProgram(program_ctx)
    print("AST created.")

    # pretty print AST [-p]
    if args.prettyprint:
        pp_visitor = PPASTVisitor()
        pp_str = mini_ast.accept(pp_visitor)
        print(pp_str)
        print("Done pretty printing AST.\n")

    # semantic analysis
    semantic_analysis_visitor = SemAnalysisASTVisitor()
    symtabs, sem_errors = mini_ast.accept(semantic_analysis_visitor)
    print("Semantic analysis complete.")

    # pretty print symbol tables [-s]
    if args.symtab:
        print(*symtabs,sep="\n--------------------------------")
        print("Done pretty printing symbol tables.\n")

    # print semantic analysis errors
    if sem_errors:
        print(*sem_errors, sep="\n")
        print(f"ERRORS FOUND {len(sem_errors)}") 
        return

    # create linear IR that is also executable asm
    code_gen_visitor = CodeGenVisitor(semantic_analysis_visitor)
    mini_ast.accept(code_gen_visitor)
    
    # print linear IR [-l]
    if args.linear:
        print(*code_gen_visitor.code,sep="\n")

    # optional optimization pass [-O]
    if args.optimize:
        optimizer = Optimizer(code_gen_visitor.code) 
        optimizer.peephole()
        #write optimized code to <filename>.s
        with open(f"{args.file[:-5]}.s", "w", encoding="utf-8") as file:
            file.write("\n".join(map(repr, optimizer.code)))
        return

    #write to <filename>.s
    with open(f"{args.file[:-5]}.s", "w", encoding="utf-8") as file:
        file.write("\n".join(map(repr, code_gen_visitor.code)))

if __name__ == '__main__':
    main(sys.argv)


