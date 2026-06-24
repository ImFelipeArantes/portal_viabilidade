from django import template
register = template.Library()

@register.filter
def has_perm(user_perms, perm_string):
    try:
        interface, action = perm_string.split(".")
        return user_perms.get(interface, {}).get(action, False)
    except (ValueError, AttributeError):
        return False
