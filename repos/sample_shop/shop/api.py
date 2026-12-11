from shop import billing


def checkout(cart):
    return {"total": billing.create_invoice(cart)}
