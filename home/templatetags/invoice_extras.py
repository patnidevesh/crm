from django import template

register = template.Library()

@register.filter
def sum_field(queryset, field_name):
    """Sum a numeric field across a queryset."""
    return sum(getattr(obj, field_name, 0) for obj in queryset)

@register.filter
def multiply(value, arg):
    """Multiply value by arg."""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def add(value, arg):
    """Add two numbers."""
    try:
        return float(value) + float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def floatformat_custom(value, precision=2):
    """Format a number with fixed decimal places."""
    try:
        return f"{float(value):.{int(precision)}f}"
    except (ValueError, TypeError):
        return f"{0:.{int(precision)}f}"
