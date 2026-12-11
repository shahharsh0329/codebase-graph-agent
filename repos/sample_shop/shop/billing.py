from .pricing import add_tax, line_total


class Invoice:
    def __init__(self, items):
        self.items = items

    def subtotal(self):
        return sum(line_total(i["price"], i["qty"]) for i in self.items)

    def total(self):
        return add_tax(self.subtotal())


def create_invoice(items):
    return Invoice(items).total()
