"""
RetroASM - Lexical Analyzer (Lexer)
CS4031 Compiler Construction Project

Converts source code into a stream of tokens.
Member 1 Responsibility: Lexer/Parser Lead (Muhammad Abdul Rehman)
"""

from tokens import Token, TokenType, KEYWORDS


class LexerError(Exception):
    """Exception raised during lexical analysis."""
    pass


class Lexer:
    """Tokenizes RetroASM source code into a stream of tokens."""
    
    def __init__(self, src: str):
        self.src = src
        self.pos = 0
        self.line = 1
        self.tokens: list[Token] = []

    def error(self, msg):
        raise LexerError(f"[Lexer] Line {self.line}: {msg}")

    def peek(self, offset=0):
        p = self.pos + offset
        return self.src[p] if p < len(self.src) else '\0'

    def advance(self):
        ch = self.src[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
        return ch

    def tokenize(self) -> list[Token]:
        """Tokenize the entire source code."""
        while self.pos < len(self.src):
            ch = self.peek()

            # Skip spaces/tabs
            if ch in ' \t\r':
                self.advance()
                continue

            # Comments
            if ch == '/' and self.peek(1) == '/':
                while self.pos < len(self.src) and self.peek() != '\n':
                    self.advance()
                continue

            # Newline
            if ch == '\n':
                self.tokens.append(Token(TokenType.NEWLINE, '\n', self.line))
                self.advance()
                continue

            # Number
            if ch.isdigit():
                start = self.pos
                while self.peek().isdigit():
                    self.advance()
                self.tokens.append(Token(TokenType.NUMBER, int(self.src[start:self.pos]), self.line))
                continue

            # Identifier / keyword
            if ch.isalpha() or ch == '_':
                start = self.pos
                while self.peek().isalnum() or self.peek() == '_':
                    self.advance()
                word = self.src[start:self.pos]
                ttype = KEYWORDS.get(word, TokenType.IDENT)
                self.tokens.append(Token(ttype, word, self.line))
                continue

            # Two-char operators
            two = self.src[self.pos:self.pos+2]
            if two == '==':
                self.tokens.append(Token(TokenType.EQEQ, '==', self.line))
                self.pos += 2; continue
            if two == '!=':
                self.tokens.append(Token(TokenType.NEQ, '!=', self.line))
                self.pos += 2; continue
            if two == '<=':
                self.tokens.append(Token(TokenType.LE, '<=', self.line))
                self.pos += 2; continue
            if two == '>=':
                self.tokens.append(Token(TokenType.GE, '>=', self.line))
                self.pos += 2; continue

            # Single-char operators
            single = {
                '=': TokenType.EQ, '<': TokenType.LT, '>': TokenType.GT,
                '+': TokenType.PLUS, '-': TokenType.MINUS,
                '*': TokenType.STAR, '/': TokenType.SLASH,
                '(': TokenType.LPAREN, ')': TokenType.RPAREN,
                ',': TokenType.COMMA, ':': TokenType.COLON,
            }
            if ch in single:
                self.tokens.append(Token(single[ch], ch, self.line))
                self.advance()
                continue

            self.error(f"Unknown character '{ch}'")

        self.tokens.append(Token(TokenType.EOF, '', self.line))
        return self.tokens
