import logging

from django.conf import settings
from django.db import transaction

from social.constants import (
    BUSINESS_FIELDS,
    BUSINESS_PAGE_FIELDS,
    PAGE_FIELDS,
    PHONE_NUMBER_FIELDS,
    WABA_FIELDS,
)
from social.graph import GraphAPIError, graph_get, graph_get_all
from social.models import BusinessPortfolio, FacebookPage, WhatsAppPhoneNumber
from social.services import SocialServiceError, get_facebook_account

logger = logging.getLogger(__name__)


def collect_pages_from_token(access_token):
    pages_by_id = {}
    try:
        for page in graph_get_all("me/accounts", access_token, fields=PAGE_FIELDS):
            page_id = str(page.get("id") or "")
            if page_id:
                pages_by_id[page_id] = page
    except GraphAPIError as exc:
        logger.warning("me/accounts failed: %s", exc)
    try:
        businesses = graph_get_all("me/businesses", access_token, fields=BUSINESS_FIELDS)
    except GraphAPIError as exc:
        logger.warning("me/businesses failed during page sync: %s", exc)
        businesses = []
    for business in businesses:
        business_id = str(business.get("id") or "")
        if not business_id:
            continue
        for endpoint in (
            f"{business_id}/owned_pages",
            f"{business_id}/client_pages",
        ):
            try:
                for page in graph_get_all(endpoint, access_token, fields=BUSINESS_PAGE_FIELDS):
                    page_id = str(page.get("id") or "")
                    if page_id:
                        pages_by_id[page_id] = page
            except GraphAPIError as exc:
                logger.warning("Page list failed for %s: %s", endpoint, exc)
    return list(pages_by_id.values())


@transaction.atomic
def sync_facebook_pages(user):
    account = get_facebook_account(user)
    pages = collect_pages_from_token(account.access_token)
    seen_ids = []
    for page in pages:
        page_id = str(page.get("id") or "")
        if not page_id:
            continue
        seen_ids.append(page_id)
        FacebookPage.objects.update_or_create(
            user=user,
            page_id=page_id,
            defaults={
                "facebook_account": account,
                "name": page.get("name") or "",
                "category": page.get("category") or "",
                "page_access_token": page.get("access_token") or "",
                "tasks": page.get("tasks") or [],
                "raw_data": page,
            },
        )
    FacebookPage.objects.filter(user=user).exclude(page_id__in=seen_ids).delete()
    return list(FacebookPage.objects.filter(user=user).order_by("name"))


def collect_phones_for_waba(business, access_token, waba_id, waba_name=""):
    phones = []
    try:
        numbers = graph_get_all(
            f"{waba_id}/phone_numbers",
            access_token,
            fields=PHONE_NUMBER_FIELDS,
        )
    except GraphAPIError as exc:
        logger.warning("Phone list failed for WABA %s: %s", waba_id, exc)
        return phones
    for number in numbers:
        phone_number_id = str(number.get("id") or "")
        if not phone_number_id:
            continue
        phones.append(
            {
                "business": business,
                "waba_id": waba_id,
                "waba_name": waba_name,
                "phone_number_id": phone_number_id,
                "display_phone_number": number.get("display_phone_number") or "",
                "verified_name": number.get("verified_name") or "",
                "quality_rating": number.get("quality_rating") or "",
                "code_verification_status": number.get("code_verification_status") or "",
                "raw_data": number,
            }
        )
    return phones


def collect_waba_phones(business, access_token, endpoint):
    phones = []
    try:
        wabas = graph_get_all(endpoint, access_token, fields=WABA_FIELDS)
    except GraphAPIError as exc:
        logger.warning("WABA list failed for %s: %s", endpoint, exc)
        return phones
    for waba in wabas:
        waba_id = str(waba.get("id") or "")
        if not waba_id:
            continue
        phones.extend(
            collect_phones_for_waba(
                business,
                access_token,
                waba_id,
                waba.get("name") or "",
            )
        )
    return phones


def collect_configured_waba_phones(business, access_token):
    waba_id = (settings.FACEBOOK_WABA_ID or "").strip()
    if not waba_id:
        return []
    waba_name = ""
    try:
        waba = graph_get(
            waba_id,
            {"access_token": access_token, "fields": WABA_FIELDS},
        )
        waba_name = waba.get("name") or ""
    except GraphAPIError as exc:
        logger.warning("Configured WABA lookup failed for %s: %s", waba_id, exc)
    return collect_phones_for_waba(business, access_token, waba_id, waba_name)


@transaction.atomic
def sync_whatsapp_discovery(user):
    account = get_facebook_account(user)
    try:
        businesses = graph_get_all("me/businesses", account.access_token, fields=BUSINESS_FIELDS)
    except GraphAPIError as exc:
        raise SocialServiceError(str(exc), "business_sync_failed") from exc
    seen_business_ids = []
    phone_rows = []
    for item in businesses:
        business_id = str(item.get("id") or "")
        if not business_id:
            continue
        seen_business_ids.append(business_id)
        business, _created = BusinessPortfolio.objects.update_or_create(
            user=user,
            business_id=business_id,
            defaults={
                "facebook_account": account,
                "name": item.get("name") or "",
                "raw_data": item,
            },
        )
        phone_rows.extend(
            collect_waba_phones(
                business,
                account.access_token,
                f"{business_id}/owned_whatsapp_business_accounts",
            )
        )
        phone_rows.extend(
            collect_waba_phones(
                business,
                account.access_token,
                f"{business_id}/client_whatsapp_business_accounts",
            )
        )
    if seen_business_ids:
        first_business = BusinessPortfolio.objects.get(
            user=user,
            business_id=seen_business_ids[0],
        )
        configured_rows = collect_configured_waba_phones(
            first_business,
            account.access_token,
        )
        existing_ids = {row["phone_number_id"] for row in phone_rows}
        for row in configured_rows:
            if row["phone_number_id"] not in existing_ids:
                phone_rows.append(row)
    BusinessPortfolio.objects.filter(user=user).exclude(business_id__in=seen_business_ids).delete()
    seen_phone_ids = []
    for row in phone_rows:
        phone_number_id = row["phone_number_id"]
        seen_phone_ids.append(phone_number_id)
        WhatsAppPhoneNumber.objects.update_or_create(
            user=user,
            phone_number_id=phone_number_id,
            defaults={
                "business": row["business"],
                "waba_id": row["waba_id"],
                "waba_name": row["waba_name"],
                "display_phone_number": row["display_phone_number"],
                "verified_name": row["verified_name"],
                "quality_rating": row["quality_rating"],
                "code_verification_status": row["code_verification_status"],
                "raw_data": row["raw_data"],
            },
        )
    WhatsAppPhoneNumber.objects.filter(user=user).exclude(phone_number_id__in=seen_phone_ids).delete()
    return {
        "businesses": list(BusinessPortfolio.objects.filter(user=user).order_by("name")),
        "phone_numbers": list(
            WhatsAppPhoneNumber.objects.filter(user=user)
            .select_related("business")
            .order_by("display_phone_number")
        ),
    }
