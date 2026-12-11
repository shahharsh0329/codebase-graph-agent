from app.parser import parse_repo


def test_sample_shop():
    functions, calls = parse_repo("repos/sample_shop")
    assert len(functions) == 8
    assert ("shop.pricing.line_total", "shop.pricing.apply_discount") in calls
    assert ("shop.billing.Invoice.total", "shop.billing.Invoice.subtotal") in calls
    assert ("shop.billing.create_invoice", "shop.billing.Invoice.__init__") in calls
    assert ("shop.api.checkout", "shop.billing.create_invoice") in calls
    assert ("shop.billing.create_invoice", "shop.billing.Invoice.total") in calls
