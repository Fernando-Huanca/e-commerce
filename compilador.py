# Fixed compiler code with support for keyword-named function calls (e.g., NAND(a,b))
# (same as before but parser.parse_primary updated to accept keyword tokens as function names)

class Token:
    def __init__(self, kind, value=None, pos=0):
        self.kind = kind
        self.value = value
        self.pos = pos
    def __repr__(self):
        return f"Token({self.kind!r}, {self.value!r})"

KEYWORDS = {
    'AND': 'AND', 'OR': 'OR', 'XOR': 'XOR', 'NOT': 'NOT',
    'NAND': 'NAND', 'NOR': 'NOR',
    'PRINT': 'PRINT'
}

SYMBOLS = {
    '=': 'EQ', '(': 'LPAREN', ')': 'RPAREN', ';': 'SEMI', ',': 'COMMA'
}

def is_ident_char(c):
    return c.isalpha() or c == '_'

def lex(text):
    i = 0
    n = len(text)
    tokens = []
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c == '/' and i+1 < n and text[i+1] == '/':
            i += 2
            while i < n and text[i] != '\n':
                i += 1
            continue
        if c.isdigit():
            j = i
            while j < n and text[j].isdigit():
                j += 1
            val = int(text[i:j], 10)
            tokens.append(Token('NUMBER', val, i))
            i = j
            continue
        if is_ident_char(c):
            j = i
            while j < n and (text[j].isalnum() or text[j] == '_'):
                j += 1
            raw = text[i:j].upper()
            kind = KEYWORDS.get(raw, 'IDENT')
            tokens.append(Token(kind, text[i:j], i))
            i = j
            continue
        if c in SYMBOLS:
            tokens.append(Token(SYMBOLS[c], c, i))
            i += 1
            continue
        raise SyntaxError(f"Unexpected character {c!r} at position {i}")
    tokens.append(Token('EOF', None, i))
    return tokens

class ASTNode: pass
class Program(ASTNode):
    def __init__(self, stmts): self.stmts = stmts
class Assign(ASTNode):
    def __init__(self, name, expr): self.name = name; self.expr = expr
class Print(ASTNode):
    def __init__(self, expr): self.expr = expr
class Var(ASTNode):
    def __init__(self, name): self.name = name
class Num(ASTNode):
    def __init__(self, value): self.value = 1 if value != 0 else 0
class UnaryOp(ASTNode):
    def __init__(self, op, expr): self.op = op; self.expr = expr
class BinaryOp(ASTNode):
    def __init__(self, left, op, right): self.left = left; self.op = op; self.right = right
class FuncCall(ASTNode):
    def __init__(self, name, args): self.name = name; self.args = args

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
    def cur(self):
        return self.tokens[self.pos]
    def eat(self, kind=None):
        t = self.cur()
        if kind and t.kind != kind:
            raise SyntaxError(f"Expected {kind} but got {t.kind} at pos {t.pos}")
        self.pos += 1
        return t
    def parse(self):
        stmts = []
        while self.cur().kind != 'EOF':
            if self.cur().kind == 'SEMI':
                self.eat('SEMI'); continue
            stmt = self.parse_stmt()
            stmts.append(stmt)
            if self.cur().kind == 'SEMI':
                self.eat('SEMI')
            else:
                raise SyntaxError(f"Missing semicolon at pos {self.cur().pos}")
        return Program(stmts)
    def parse_stmt(self):
        t = self.cur()
        if t.kind == 'IDENT' and self.tokens[self.pos+1].kind == 'EQ':
            name = self.eat('IDENT').value
            self.eat('EQ')
            expr = self.parse_expr()
            return Assign(name, expr)
        if t.kind == 'PRINT':
            self.eat('PRINT')
            self.eat('LPAREN')
            expr = self.parse_expr()
            self.eat('RPAREN')
            return Print(expr)
        raise SyntaxError(f"Unknown statement starting with {t.kind} at pos {t.pos}")

    def parse_expr(self):
        return self.parse_xor()
    def parse_xor(self):
        node = self.parse_or()
        while self.cur().kind == 'XOR':
            op = self.eat().kind
            right = self.parse_or()
            node = BinaryOp(node, op, right)
        return node
    def parse_or(self):
        node = self.parse_and()
        while self.cur().kind == 'OR':
            op = self.eat().kind
            right = self.parse_and()
            node = BinaryOp(node, op, right)
        return node
    def parse_and(self):
        node = self.parse_nand()
        while self.cur().kind == 'AND':
            op = self.eat().kind
            right = self.parse_nand()
            node = BinaryOp(node, op, right)
        return node
    def parse_nand(self):
        node = self.parse_nor()
        while self.cur().kind == 'NAND':
            op = self.eat().kind
            right = self.parse_nor()
            node = BinaryOp(node, op, right)
        return node
    def parse_nor(self):
        node = self.parse_not()
        while self.cur().kind == 'NOR':
            op = self.eat().kind
            right = self.parse_not()
            node = BinaryOp(node, op, right)
        return node
    def parse_not(self):
        if self.cur().kind == 'NOT':
            op = self.eat().kind
            expr = self.parse_not()
            return UnaryOp(op, expr)
        return self.parse_primary()
    def parse_primary(self):
        t = self.cur()
        if t.kind == 'NUMBER':
            v = self.eat('NUMBER').value
            return Num(v)
        # allow IDENT or keyword-named functions like NAND(...)
        if t.kind == 'IDENT' or t.kind in ('AND','OR','XOR','NAND','NOR','NOT'):
            # variable or function call
            name = self.eat().value
            if self.cur().kind == 'LPAREN':
                self.eat('LPAREN')
                args = []
                if self.cur().kind != 'RPAREN':
                    args.append(self.parse_expr())
                    while self.cur().kind == 'COMMA':
                        self.eat('COMMA')
                        args.append(self.parse_expr())
                self.eat('RPAREN')
                return FuncCall(name, args)
            # if it was IDENT then it's variable; if it was a keyword (e.g., AND) but not followed by LPAREN, that's invalid
            if t.kind == 'IDENT':
                return Var(name)
            raise SyntaxError(f"Unexpected keyword {t.kind} used as a primary at pos {t.pos}")
        if t.kind == 'LPAREN':
            self.eat('LPAREN')
            e = self.parse_expr()
            self.eat('RPAREN')
            return e
        raise SyntaxError(f"Unexpected token {t.kind} at pos {t.pos} in primary")

class Compiler:
    def __init__(self):
        self.code = []
    def emit(self, op, arg=None):
        self.code.append((op, arg))
    def compile_program(self, program):
        for s in program.stmts:
            self.compile_stmt(s)
        return self.code
    def compile_stmt(self, s):
        if isinstance(s, Assign):
            self.compile_expr(s.expr)
            self.emit('STORE_VAR', s.name)
            return
        if isinstance(s, Print):
            self.compile_expr(s.expr)
            self.emit('PRINT')
            return
        raise RuntimeError("Unknown stmt type " + str(type(s)))
    def compile_expr(self, node):
        if isinstance(node, Num):
            self.emit('PUSH_CONST', node.value)
            return
        if isinstance(node, Var):
            self.emit('LOAD_VAR', node.name)
            return
        if isinstance(node, UnaryOp):
            self.compile_expr(node.expr)
            if node.op == 'NOT':
                self.emit('NOT')
                return
            raise RuntimeError(f"Unknown unary op {node.op}")
        if isinstance(node, BinaryOp):
            self.compile_expr(node.left)
            self.compile_expr(node.right)
            if node.op in ('AND','OR','XOR','NAND','NOR'):
                self.emit(node.op)
                return
            raise RuntimeError(f"Unknown binary op {node.op}")
        if isinstance(node, FuncCall):
            name = node.name.upper()
            for a in node.args:
                self.compile_expr(a)
            if name in ('AND','OR','XOR','NAND','NOR'):
                if len(node.args) != 2:
                    raise RuntimeError(f"{name} expects 2 args")
                self.emit(name)
                return
            if name == 'NOT':
                if len(node.args) != 1:
                    raise RuntimeError("NOT expects 1 arg")
                self.emit('NOT')
                return
            raise RuntimeError(f"Unknown function {node.name}")
        raise RuntimeError("Unknown expr node: " + str(type(node)))

class VM:
    def __init__(self):
        self.stack = []
        self.vars = {}
    def push(self, v):
        self.stack.append(1 if v != 0 else 0)
    def pop(self):
        if not self.stack:
            raise RuntimeError("Stack underflow")
        return self.stack.pop()
    def run(self, code):
        for op, arg in code:
            if op == 'PUSH_CONST':
                self.push(arg)
            elif op == 'LOAD_VAR':
                val = self.vars.get(arg, 0)
                self.push(1 if val != 0 else 0)
            elif op == 'STORE_VAR':
                val = self.pop()
                self.vars[arg] = 1 if val != 0 else 0
            elif op == 'PRINT':
                val = self.pop()
                print(val)
            elif op == 'NOT':
                a = self.pop()
                self.push(0 if a else 1)
            elif op == 'AND':
                b = self.pop(); a = self.pop()
                self.push(1 if (a and b) else 0)
            elif op == 'OR':
                b = self.pop(); a = self.pop()
                self.push(1 if (a or b) else 0)
            elif op == 'XOR':
                b = self.pop(); a = self.pop()
                self.push(1 if ((a and not b) or (not a and b)) else 0)
            elif op == 'NAND':
                b = self.pop(); a = self.pop()
                self.push(0 if (a and b) else 1)
            elif op == 'NOR':
                b = self.pop(); a = self.pop()
                self.push(0 if (a or b) else 1)
            else:
                raise RuntimeError(f"Unknown op {op!r}")

def compile_and_run(text, show_bytecode=False):
    tokens = lex(text)
    parser = Parser(tokens)
    prog = parser.parse()
    comp = Compiler()
    bytecode = comp.compile_program(prog)
    if show_bytecode:
        print("BYTECODE:")
        for i, instr in enumerate(bytecode):
            print(f"{i:03}: {instr}")
    vm = VM()
    vm.run(bytecode)
    return vm

if __name__ == '__main__':
    demo = r"""
    // demo: logical operations
    a = 1;
    b = 0;
    x = a AND b;
    y = a OR b;
    z = a XOR b;
    nx = NOT a;
    mix = (a AND 1) OR (b XOR 1);
    n1 = a NAND b;
    n2 = NAND(a, b);
    nr = a NOR b;
    p = NOT(NAND(a, b));
    print(x);
    print(y);
    print(z);
    print(nx);
    print(mix);
    print(n1);
    print(n2);
    print(nr);
    print(p);
    """
    print("Running demo program...")
    compile_and_run(demo, show_bytecode=True)
