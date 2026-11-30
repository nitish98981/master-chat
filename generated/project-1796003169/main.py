"""
main.py – Simple command‑line interface for the calculator.

Run:
    python main.py <operation> <num1> <num2>

Supported operations:
    +   addition
    -   subtraction
    *   multiplication
    /   division
"""

import sys
from calc import add, sub, mul, div

def print_usage() -> None:
    print("Usage: python main.py <operation> <num1> <num2>")
    print("Operations:")
    print("  +   addition")
    print("  -   subtraction")
    print("  *   multiplication")
    print("  /   division")

def parse_args(args):
    if len(args) != 4:
        print_usage()
        sys.exit(1)

    op = args[1]
    try:
        a = float(args[2])
        b = float(args[3])
    except ValueError:
        print("Error: <num1> and <num2> must be numbers.")
        sys.exit(1)

    return op, a, b

def main():
    op, a, b = parse_args(sys.argv)

    try:
        if op == "+":
            result = add(a, b)
        elif op == "-":
            result = sub(a, b)
        elif op == "*":
            result = mul(a, b)
        elif op == "/":
            result = div(a, b)
        else:
            print(f"Unsupported operation: {op}")
            print_usage()
            sys.exit(1)

        print(f"Result: {result}")
    except ZeroDivisionError as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
