DEFAULT_BUSINESS_NAME = "our business"


def get_business_name(user_id):
    """Best-effort display name for the business owned by ``user_id``.

    Uses the first synced Facebook Page or WhatsApp business name.
    """
    from social.models import FacebookPage, WhatsAppPhoneNumber

    page_name = (
        FacebookPage.objects.filter(user_id=user_id)
        .exclude(name="")
        .order_by("-synced_at")
        .values_list("name", flat=True)
        .first()
    )
    if page_name:
        return page_name
    verified_name = (
        WhatsAppPhoneNumber.objects.filter(user_id=user_id)
        .exclude(verified_name="")
        .order_by("-synced_at")
        .values_list("verified_name", flat=True)
        .first()
    )
    return verified_name or DEFAULT_BUSINESS_NAME
