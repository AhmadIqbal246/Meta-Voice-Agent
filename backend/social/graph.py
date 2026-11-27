import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.shortcuts import redirect


class GraphAPIError(Exception):
    pass


def frontend_redirect(query, path="/auth/callback"):
    frontend = settings.FRONTEND_URL.rstrip("/")
    return redirect(f"{frontend}{path}?{query}")


def graph_get(path, params=None):
    version = settings.FACEBOOK_GRAPH_VERSION.strip("/")
    query = urllib.parse.urlencode(params or {})
    url = f"https://graph.facebook.com/{version}/{path.lstrip('/')}?{query}"
    request = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode()
        try:
            message = json.loads(body).get("error", {}).get("message", body)
        except json.JSONDecodeError:
            message = body or "Facebook Graph request failed."
        raise GraphAPIError(message) from exc
    except urllib.error.URLError as exc:
        raise GraphAPIError("Could not reach Facebook Graph API.") from exc
    if isinstance(payload, dict) and payload.get("error"):
        raise GraphAPIError(payload["error"].get("message", "Facebook Graph request failed."))
    return payload


def graph_get_all(path, access_token, fields=None, limit=100):
    items = []
    after = None
    while True:
        params = {"access_token": access_token, "limit": limit}
        if fields:
            params["fields"] = fields
        if after:
            params["after"] = after
        payload = graph_get(path, params)
        items.extend(payload.get("data") or [])
        paging = payload.get("paging") or {}
        after = (paging.get("cursors") or {}).get("after")
        if not after or not paging.get("next"):
            break
    return items


def graph_post(path, access_token, payload=None):
    version = settings.FACEBOOK_GRAPH_VERSION.strip("/")
    query = urllib.parse.urlencode({"access_token": access_token})
    url = f"https://graph.facebook.com/{version}/{path.lstrip('/')}?{query}"
    body = json.dumps(payload or {}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            message = json.loads(raw).get("error", {}).get("message", raw)
        except json.JSONDecodeError:
            message = raw or "Facebook Graph request failed."
        raise GraphAPIError(message) from exc
    except urllib.error.URLError as exc:
        raise GraphAPIError("Could not reach Facebook Graph API.") from exc
    if isinstance(result, dict) and result.get("error"):
        raise GraphAPIError(result["error"].get("message", "Facebook Graph request failed."))
    return result
