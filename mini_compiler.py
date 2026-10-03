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
    parser = argparse.ArgumentParser(description="a compiler for Mini.")
    parser.add_argument("file", help="name of Mini input file")
    parser.add_argument("-p", "--prettyprint", action="store_true", help="turn on AST pretty printer")
    parser.add_argument("-s","--symtab",action="store_true",help="print symbol tables")
    return parser.parse_args(argv)

def main(argv):
    args = parse_args(argv[1:])
    input_stream = FileStream(args.file)  # create a stream of characters from the input file (e.g., test.mini)
    lexer = MiniLexer(input_stream)     # create a lexer for the input stream
    stream = CommonTokenStream(lexer)   
    parser = MiniParser(stream)         # create a parser for the stream of tokens
    program_ctx = parser.program()      # recursively parse, starting with the top-level 'program' construct of Mini.g4

    if parser.getNumberOfSyntaxErrors() > 0:
        print("Syntax errors.")
    else:
        print("Parse successful.")
        """Create AST."""
        mini_ast_visitor = MiniToASTVisitor()
        mini_ast = mini_ast_visitor.visitProgram(program_ctx)
        print("AST created.")

        """[optional] Pretty print AST."""
        if args.prettyprint:
            pp_visitor = PPASTVisitor()
            pp_str = mini_ast.accept(pp_visitor)
            print(pp_str)
            print("Done pretty printing.")

        """Create symbol tables."""
        symtabs, errors = mini_ast.accept(SemAnalysisASTVisitor())

        """[optional] pretty print symbol tables."""
        if args.symtab:
            print(*symtabs,sep="\n===========")

        if errors:
            """Print errors."""
            print(*errors, sep="\n")
        
        print(f"ERRORS FOUND {len(errors)}")

if __name__ == '__main__':
    main(sys.argv)


