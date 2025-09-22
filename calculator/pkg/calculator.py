import ast
import operator as op

# supported operators
operators = {
    ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul,
    ast.Div: op.truediv, ast.Pow: op.pow, ast.BitXor: op.xor,
    ast.USub: op.neg
}

class Calculator:
    def evaluate(self, expression):
        if not expression or expression.isspace():
            return None
        return self._eval(ast.parse(expression, mode='eval').body)

    def _eval(self, node):
        if isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.BinOp):
            return operators[type(node.op)](self._eval(node.left), self._eval(node.right))
        elif isinstance(node, ast.UnaryOp):
            return operators[type(node.op)](self._eval(node.operand))
        elif isinstance(node, ast.Name):
            # Attempt to resolve the name as a variable
            if node.id == "pi":
                return 3.14159
            elif node.id == "e":
                return 2.71828
            else:
                raise NameError(f"Variable '{node.id}' is not defined")
        else:
            raise TypeError(node)
