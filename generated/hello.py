# hello.py
def greet(name: str = "World") -> None:
    """
    Print a greeting message.

    Parameters
    ----------
    name : str
        Name to greet. Defaults to "World".
    """
    print(f"Hello, {name}!")


if __name__ == "__main__":
    # Simple usage: python hello.py
    greet()                # -> Hello, World!
    # You can also pass a custom name:
    # greet("Alice")       # -> Hello, Alice!