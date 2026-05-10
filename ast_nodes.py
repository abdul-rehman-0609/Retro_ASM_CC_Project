"""
RetroASM - Abstract Syntax Tree (AST) Node Definitions
CS4031 Compiler Construction Project

This module defines all AST node types used after parsing.
Member 1 Responsibility: Lexer/Parser Lead (Muhammad Abdul Rehman)
"""

from dataclasses import dataclass


# ─────────────────────────────────────────────
#  AST NODES
# ─────────────────────────────────────────────

@dataclass
class Program:
    """Root AST node representing a complete program."""
    body: list


@dataclass
class FunctionDef:
    """Function definition: def name(params): body end"""
    name: str
    params: list[str]
    body: list


@dataclass
class VarDecl:
    """Variable declaration: let name = expr"""
    name: str
    expr: object


@dataclass
class Assign:
    """Variable assignment: name = expr"""
    name: str
    expr: object


@dataclass
class IfStmt:
    """If/else statement: if cond: then_body else: else_body end"""
    cond: object
    then_body: list
    else_body: list


@dataclass
class LoopWhile:
    """While loop: loop while cond: body end"""
    cond: object
    body: list


@dataclass
class ReturnStmt:
    """Return statement: return expr"""
    expr: object


@dataclass
class OutStmt:
    """Output statement: out expr"""
    expr: object


@dataclass
class InStmt:
    """Input statement: in name"""
    name: str


@dataclass
class HaltStmt:
    """Halt statement: halt"""
    pass


@dataclass
class FuncCall:
    """Function call: name(arg1, arg2, ...)"""
    name: str
    args: list


@dataclass
class BinOp:
    """Binary operation: left op right"""
    op: str
    left: object
    right: object


@dataclass
class Var:
    """Variable reference: name"""
    name: str


@dataclass
class Num:
    """Numeric literal: 42"""
    value: int
