"""
Custom template filters for VisionCaption AI.
"""

from django import template

register = template.Library()


@register.filter
def multiply(value, arg):
    """
    Multiplies the value by the arg.
    Usage: {{ value|multiply:arg }}
    """
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0


@register.filter
def percentage(value):
    """
    Converts a decimal (0-1) to percentage (0-100).
    Usage: {{ value|percentage }}
    """
    try:
        return float(value) * 100
    except (ValueError, TypeError):
        return 0


@register.filter
def divisibleby(value, arg):
    """
    Divides the value by the arg.
    Usage: {{ value|divisibleby:arg }}
    """
    try:
        return int(float(value) / float(arg))
    except (ValueError, TypeError, ZeroDivisionError):
        return 0


@register.filter
def default_color(value):
    """
    Returns the value or a default hex color if the value is empty/None.
    Usage: {{ color.hex_code|default_color }}
    """
    if value:
        return value
    return '#888888'


@register.filter
def fmt(value, digits=0):
    """
    Formats a number with specified decimal places.
    Usage: {{ value|fmt:1 }} or {{ value|fmt }}
    """
    try:
        return f"{float(value):.{digits}f}"
    except (ValueError, TypeError):
        return f"{0:.{digits}f}"
