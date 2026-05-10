"""
RetroASM - Syntax Parser (Recursive Descent)
CS4031 Compiler Construction Project

Converts token stream into an Abstract Syntax Tree (AST).
Member 1 Responsibility: Lexer/Parser Lead (Muhammad Abdul Rehman)
"""

from tokens import Token, TokenType
from ast_nodes import (
    Program, FunctionDef, VarDecl, Assign, IfStmt, LoopWhile,
    ReturnStmt, OutStmt, InStmt, HaltStmt, FuncCall, BinOp, Var, Num
)


class ParseError(Exception):
    """Exception raised during parsing."""
    pass


class Parser:
    """Recursive descent parser for RetroASM language."""
    
    def __init__(self, tokens: list[Token]):
        # Filter out NEWLINE tokens for easier parsing
        self.tokens = [t for t in tokens if t.type != TokenType.NEWLINE]
        self.pos = 0

    def error(self, msg):
        t = self.current()
        raise ParseError(f"[Parser] Line {t.line}: {msg} (got '{t.value}')")

    def current(self) -> Token:
        """Get current token without consuming it."""
        return self.tokens[self.pos] if self.pos < len(self.tokens) else self.tokens[-1]

    def peek(self, offset=1) -> Token:
        """Look ahead at token without consuming."""
        p = self.pos + offset
        return self.tokens[p] if p < len(self.tokens) else self.tokens[-1]

    def advance(self) -> Token:
        """Consume and return current token."""
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def expect(self, ttype) -> Token:
        """Expect a specific token type and consume it."""
        t = self.current()
        if t.type != ttype:
            self.error(f"Expected {ttype}")
        return self.advance()

    def match(self, *types) -> bool:
        """Check if current token matches any of given types."""
        return self.current().type in types

    # ── Top level ──

    def parse(self) -> Program:
        """Parse entire program."""
        body = []
        while not self.match(TokenType.EOF):
            body.append(self.parse_top())
        return Program(body)

    def parse_top(self):
        """Parse top-level item (function or statement)."""
        if self.match(TokenType.DEF):
            return self.parse_funcdef()
        return self.parse_stmt()

    def parse_funcdef(self) -> FunctionDef:
        """Parse function definition: def name(params): body end"""
        self.expect(TokenType.DEF)
        name = self.expect(TokenType.IDENT).value
        params = []
        if self.match(TokenType.LPAREN):
            self.advance()
            while not self.match(TokenType.RPAREN):
                params.append(self.expect(TokenType.IDENT).value)
                if self.match(TokenType.COMMA):
                    self.advance()
            self.expect(TokenType.RPAREN)
        self.expect(TokenType.COLON)
        body = self.parse_block()
        return FunctionDef(name, params, body)

    def parse_block(self) -> list:
        """Parse statement block until 'end', 'else', or EOF."""
        stmts = []
        while not self.match(TokenType.END, TokenType.ELSE, TokenType.EOF):
            stmts.append(self.parse_stmt())
        if self.match(TokenType.END):
            self.advance()
        return stmts

    def parse_stmt(self):
        """Parse a single statement."""
        t = self.current()

        if t.type == TokenType.LET:
            return self.parse_vardecl()
        if t.type == TokenType.IF:
            return self.parse_if()
        if t.type == TokenType.LOOP:
            return self.parse_loop()
        if t.type == TokenType.OUT:
            self.advance()
            return OutStmt(self.parse_expr())
        if t.type == TokenType.IN:
            self.advance()
            name = self.expect(TokenType.IDENT).value
            return InStmt(name)
        if t.type == TokenType.HALT:
            self.advance()
            return HaltStmt()
        if t.type == TokenType.RETURN:
            self.advance()
            return ReturnStmt(self.parse_expr())
        if t.type == TokenType.IDENT:
            # Could be assign or function call
            if self.peek().type == TokenType.EQ:
                return self.parse_assign()
            if self.peek().type == TokenType.LPAREN:
                name = self.advance().value
                return self.parse_call_stmt(name)
        self.error("Unexpected token in statement")

    def parse_vardecl(self) -> VarDecl:
        """Parse variable declaration: let name = expr"""
        self.expect(TokenType.LET)
        name = self.expect(TokenType.IDENT).value
        self.expect(TokenType.EQ)
        expr = self.parse_expr()
        return VarDecl(name, expr)

    def parse_assign(self) -> Assign:
        """Parse assignment: name = expr"""
        name = self.advance().value
        self.expect(TokenType.EQ)
        expr = self.parse_expr()
        return Assign(name, expr)

    def parse_call_stmt(self, name) -> FuncCall:
        """Parse function call statement: name(arg1, arg2, ...)"""
        self.expect(TokenType.LPAREN)
        args = []
        while not self.match(TokenType.RPAREN):
            args.append(self.parse_expr())
            if self.match(TokenType.COMMA):
                self.advance()
        self.expect(TokenType.RPAREN)
        return FuncCall(name, args)

    def parse_if(self) -> IfStmt:
        """Parse if/else statement: if cond: then_body else: else_body end"""
        self.expect(TokenType.IF)
        cond = self.parse_cond()
        self.expect(TokenType.COLON)
        then_body = []
        while not self.match(TokenType.ELSE, TokenType.END, TokenType.EOF):
            then_body.append(self.parse_stmt())
        else_body = []
        if self.match(TokenType.ELSE):
            self.advance()
            self.expect(TokenType.COLON)
            while not self.match(TokenType.END, TokenType.EOF):
                else_body.append(self.parse_stmt())
        if self.match(TokenType.END):
            self.advance()
        return IfStmt(cond, then_body, else_body)

    def parse_loop(self) -> LoopWhile:
        """Parse loop statement: loop while cond: body end"""
        self.expect(TokenType.LOOP)
        self.expect(TokenType.WHILE)
        cond = self.parse_cond()
        self.expect(TokenType.COLON)
        body = []
        while not self.match(TokenType.END, TokenType.EOF):
            body.append(self.parse_stmt())
        if self.match(TokenType.END):
            self.advance()
        return LoopWhile(cond, body)

    def parse_cond(self) -> BinOp:
        """Parse condition: expr op expr"""
        left = self.parse_expr()
        op_map = {
            TokenType.EQEQ: '==', TokenType.NEQ: '!=',
            TokenType.LT: '<',   TokenType.GT: '>',
            TokenType.LE: '<=',  TokenType.GE: '>=',
        }
        if self.current().type not in op_map:
            self.error("Expected comparison operator")
        op = op_map[self.advance().type]
        right = self.parse_expr()
        return BinOp(op, left, right)

    # ── Expressions (arithmetic) ──

    def parse_expr(self):
        """Parse arithmetic expression with precedence."""
        return self.parse_additive()

    def parse_additive(self):
        """Parse + and - operations."""
        left = self.parse_multiplicative()
        while self.match(TokenType.PLUS, TokenType.MINUS):
            op = self.advance().value
            right = self.parse_multiplicative()
            left = BinOp(op, left, right)
        return left

    def parse_multiplicative(self):
        """Parse * and / operations."""
        left = self.parse_primary()
        while self.match(TokenType.STAR, TokenType.SLASH):
            op = self.advance().value
            right = self.parse_primary()
            left = BinOp(op, left, right)
        return left

    def parse_primary(self):
        """Parse primary expression: number, variable, function call, or parenthesized expr."""
        t = self.current()
        
        # Number literal
        if t.type == TokenType.NUMBER:
            self.advance()
            return Num(t.value)
        
        # Identifier: variable or function call
        if t.type == TokenType.IDENT:
            if self.peek().type == TokenType.LPAREN:
                name = self.advance().value
                self.expect(TokenType.LPAREN)
                args = []
                while not self.match(TokenType.RPAREN):
                    args.append(self.parse_expr())
                    if self.match(TokenType.COMMA):
                        self.advance()
                self.expect(TokenType.RPAREN)
                return FuncCall(name, args)
            self.advance()
            return Var(t.value)
        
        # Parenthesized expression
        if t.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expr()
            self.expect(TokenType.RPAREN)
            return expr
        
        # Unary minus
        if t.type == TokenType.MINUS:
            self.advance()
            return BinOp('-', Num(0), self.parse_primary())
        
        self.error(f"Expected expression")
