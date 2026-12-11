def apply_discount(amount, percent):
    return amount - amount * percent / 100


def add_tax(amount):
    return amount * 1.18


def line_total(price, qty, discount=0):
    return apply_discount(price * qty, discount)
