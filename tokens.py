"""
RetroASM - Token Definitions
CS4031 Compiler Construction Project

This module defines all token types used in the RetroASM language.
Member 1 Responsibility: Lexer/Parser Lead (Muhammad Abdul Rehman)
"""

from dataclasses import dataclass
from typing import Union


class TokenType:
    """Token type constants for the RetroASM lexer."""
    # Literals
    NUMBER   = 'NUMBER'
    IDENT    = 'IDENT'
    STRING   = 'STRING'
    # Keywords
    DEF      = 'DEF'
    END      = 'END'
    LET      = 'LET'
    IF       = 'IF'
    ELSE     = 'ELSE'
    LOOP     = 'LOOP'
    WHILE    = 'WHILE'
    OUT      = 'OUT'
    IN       = 'IN'
    HALT     = 'HALT'
    RETURN   = 'RETURN'
    # Operators
    PLUS     = 'PLUS'
    MINUS    = 'MINUS'
    STAR     = 'STAR'
    SLASH    = 'SLASH'
    EQ       = 'EQ'       # =
    EQEQ     = 'EQEQ'    # ==
    NEQ      = 'NEQ'      # !=
    LT       = 'LT'
    GT       = 'GT'
    LE       = 'LE'
    GE       = 'GE'
    LPAREN   = 'LPAREN'
    RPAREN   = 'RPAREN'
    COMMA    = 'COMMA'
    COLON    = 'COLON'
    # Meta
    NEWLINE  = 'NEWLINE'
    EOF      = 'EOF'


KEYWORDS = {
    'def': TokenType.DEF, 'end': TokenType.END,
    'let': TokenType.LET, 'if': TokenType.IF,
    'else': TokenType.ELSE, 'loop': TokenType.LOOP,
    'while': TokenType.WHILE, 'out': TokenType.OUT,
    'in': TokenType.IN, 'halt': TokenType.HALT,
    'return': TokenType.RETURN,
}


@dataclass
class Token:
    """Represents a single token from the source code."""
    type: str
    value: Union[str, int]
    line: int
