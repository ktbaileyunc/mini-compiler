from pprint import pprint
import sys
from antlr4 import *
from MiniLexer import MiniLexer
from MiniParser import MiniParser
from mini_ast_visitor import MiniToASTVisitor
from pretty_print_ast_visitor import PPASTVisitor
from semantic_analysis_visitor import SemAnalysisASTVisitor
import argparse

def parse_args(argv):
    # add command line arguments
    argparser = argparse.ArgumentParser(description="a compiler for Mini")
    argparser.add_argument("file", help="name of Mini input file")
    argparser.add_argument("-p", "--prettyprint", action="store_true", help="pretty print AST")
    argparser.add_argument("-s","--symtab",action="store_true",help="pretty(ish) print symbol tables")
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

    # Create AST
    mini_ast_visitor = MiniToASTVisitor()
    mini_ast = mini_ast_visitor.visitProgram(program_ctx)
    print("AST created.")

    # Pretty print AST [-p]
    if args.prettyprint:
        pp_visitor = PPASTVisitor()
        pp_str = mini_ast.accept(pp_visitor)
        print(pp_str)
        print("Done pretty printing AST.\n")

    # Semantic analysis
    symtabs, sem_errors = mini_ast.accept(SemAnalysisASTVisitor())

    # Pretty print symbol tables [-s]
    if args.symtab:
        print(*symtabs,sep="\n--------------------------------")
        print("Done pretty printing symbol tables.\n")

    # print semantic analysis errors
    if sem_errors:
        print(*sem_errors, sep="\n")

    print(f"ERRORS FOUND {len(sem_errors)}") # will eventually move this into above if block but necessary for ms1 autograder?

    if sem_errors:
        return

if __name__ == '__main__':
    main(sys.argv)


