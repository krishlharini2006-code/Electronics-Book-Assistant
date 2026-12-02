
import sympy as sp


def calculate_voltage(current, resistance):
    I = sp.sympify(current)
    R = sp.sympify(resistance)

    V = I * R

    return {
        "formula": "V = I × R",
        "substitution": f"V = {I} × {R}",
        "answer": f"{V} V"
    }


def calculate_current(voltage, resistance):
    V = sp.sympify(voltage)
    R = sp.sympify(resistance)

    if R == 0:
        raise ValueError("Resistance cannot be zero.")

    I = V / R

    return {
        "formula": "I = V / R",
        "substitution": f"I = {V} / {R}",
        "answer": f"{I} A"
    }


def calculate_resistance(voltage, current):
    V = sp.sympify(voltage)
    I = sp.sympify(current)

    if I == 0:
        raise ValueError("Current cannot be zero.")

    R = V / I

    return {
        "formula": "R = V / I",
        "substitution": f"R = {V} / {I}",
        "answer": f"{R} Ω"
    }


if __name__ == "__main__":
    result = calculate_voltage(2, 5)

    print("Electronics Calculator")
    print("Formula:", result["formula"])
    print("Substitution:", result["substitution"])
    print("Answer:", result["answer"])
