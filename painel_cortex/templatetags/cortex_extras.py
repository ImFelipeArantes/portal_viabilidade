from django import template

register = template.Library()


@register.filter(name="get_item")
def get_item(obj, key):
    """Acessa dict[key] em template. Ex: {{ dict|get_item:chave }}"""
    if obj is None:
        return ""
    try:
        return obj[key]
    except (KeyError, IndexError, TypeError):
        try:
            return getattr(obj, key)
        except AttributeError:
            return ""