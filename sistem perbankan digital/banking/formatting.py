from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")


def rupiah(value):
    """Format a number using Indonesian Rupiah separators."""
    amount = Decimal(str(value or 0)).quantize(CENT, rounding=ROUND_HALF_UP)
    formatted = f"{amount:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"Rp {formatted}"


def tanggal(value):
    """Format a date or datetime for display."""
    return value.strftime("%d %b %Y, %H:%M") if value else "-"


def register_template_filters(app):
    """Make display-formatting helpers available in Jinja templates."""
    app.add_template_filter(rupiah, "rupiah")
    app.add_template_filter(tanggal, "tanggal")
